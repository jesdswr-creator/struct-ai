"""Deterministic square-pad subchecks; clients use engine_service. Internally N, mm, N/mm².

No building reaction, SBC, ground condition or code value is inferred. Inputs are essentials;
geometry/actions/steel search are calculated here, never in the GUI or a language model.
"""

from __future__ import annotations

import math

from struct_ai import __version__
from struct_ai.checks import CheckResult
from struct_ai.codes.registry import CodeRegistry
from struct_ai.design.beam_check_models import TraceQuantity
from struct_ai.design.beam_checks import BeamCheckData
from struct_ai.design.beam_flexure import DRAFT_NOTICE, _check
from struct_ai.design.beam_materials import ConcreteLaw, FlexureData, SteelLaw
from struct_ai.design.footing_models import (
    FootingBarTrial,
    FootingLayout,
    FootingResult,
    FootingRun,
    SquareFootingInput,
)
from struct_ai.exceptions import CodeDataError, InputOutOfRange, ScopeRefusal, SolverFailure
from struct_ai.serialization import content_hash
from struct_ai.units import kn_to_n, m_to_mm, mm2_to_m2, mm_to_m, n_mm_to_kn_m, n_to_kn

# Disclosed construction-size search grid and numerical effort bounds, NOT code coefficients.
PLAN_GRID_MM = 50.0
MAX_PLAN_MM = 20_000.0
MAX_BAR_COUNT = 2_000
MAX_BAR_TRIALS = 256  # Bound the complete auditable payload below the workspace transport limit.


class FootingCalculation:
    def __init__(self, request: SquareFootingInput, registry: CodeRegistry) -> None:
        self.r, self.registry = request, registry
        self.tracker = registry.new_tracker()
        self.base = BeamCheckData(registry, self.tracker)
        self.flexure = FlexureData(registry, self.tracker)
        self.quantities: list[TraceQuantity] = []
        self.checks: list[CheckResult] = []
        self.trials: list[FootingBarTrial] = []
        self.unperformed: list[str] = []
        self.layout: FootingLayout | None = None

    def number(self, key: str, units: str = "1") -> float:
        value = self.registry.require(
            "is456_2000.footing." + key, self.tracker, expected_units=units
        )
        if value <= 0:
            raise CodeDataError(
                "Nonpositive footing code data: " + key,
                clause="IS456 FOOTING DATA DOMAIN: " + key,
                value=value,
                limit="positive " + units,
            )
        return value

    def quantity(self, name: str, value: float, units: str, basis: str) -> None:
        self.quantities.append(TraceQuantity(name=name, value=value, units=units, basis=basis))

    def check(self, name: str, demand: float, capacity: float, units: str, clause: str) -> None:
        self.checks.append(_check(name, clause, demand, capacity, units))

    def calculate(self) -> None:
        r, p, col, soil = self.r, self.r.provision, self.r.column, self.r.soil
        if r.source_basis == "CURRENT_AMENDED_CODE":
            self.registry.require("is456_2000.applicability.current_amendment_review", self.tracker)
            raise NotImplementedError(
                "Current controlled-edition footing design is not implemented"
            )
        if not r.axial_only_dry_isolated_scope_confirmed:
            raise ScopeRefusal(
                "This footing calculation requires confirmed concentric compression, dry soil "
                "and an isolated uniform pad. Moments, lateral loads, uplift or groundwater "
                "must NOT be removed from the model to use this tool.",
                clause="SQUARE FOOTING SCOPE / IS456 34.1",
                value=False,
                limit="explicit externally checked axial-only, dry, full-contact isolated scope",
            )
        minimum_depth = self.number("slab_k_unenhanced_min_depth", "mm")
        maximum_depth = self.number("thick_section_threshold", "mm")
        if not minimum_depth <= p.thickness_mm <= maximum_depth:
            raise ScopeRefusal(
                "Thin-slab enhancement or thick-footing face reinforcement is not implemented.",
                clause="IS456 40.2.1.1 / 34.5.2; restricted footing depth domain",
                value=p.thickness_mm,
                limit={"minimum_mm": minimum_depth, "maximum_mm": maximum_depth},
            )
        fck = self.base.number(f"concrete.{p.concrete_grade.lower()}.strength", "N/mm²")
        concrete = ConcreteLaw.load(self.flexure, fck)
        steel = SteelLaw.load(self.flexure, p.steel_grade)
        # Validate the cited representative curve at the limiting tensile strain; no
        # untracked assumption that an unvalidated steel curve has reached design yield.
        if steel.stress(steel.minimum_tension_strain) != steel.design_yield:
            raise CodeDataError(
                "Steel curve does not reach declared design yield at the ductility limit.",
                clause="IS456 38.1(e)/(f) / footing material domain",
                value=steel.minimum_tension_strain,
                limit="consistent cited steel curve",
            )
        # Integral coefficients from the EXISTING continuous law, not rounded Annex-G factors.
        force_coefficient, first_coefficient = concrete.strip_integrals(1.0, 0.0, 1.0)
        d_lower = p.thickness_mm - p.cover_mm - p.bar_diameter_mm / 2
        d = p.thickness_mm - p.cover_mm - 1.5 * p.bar_diameter_mm
        x_limit = (
            concrete.ultimate_strain * d / (concrete.ultimate_strain + steel.minimum_tension_strain)
        )
        while concrete.ultimate_strain * (d / x_limit - 1) < steel.minimum_tension_strain:
            x_limit = math.nextafter(
                x_limit, 0.0
            )  # representable conservative domain, not a tolerance
        gamma_c = self.number("rc_unit_weight", "kN/m³")
        cover_soil_m = mm_to_m(soil.founding_depth_mm - p.thickness_mm)
        cover_pressure = soil.dry_soil_unit_weight_kn_m3 * cover_soil_m
        overburden = soil.dry_soil_unit_weight_kn_m3 * mm_to_m(soil.founding_depth_mm)
        column_area_m2 = mm2_to_m2(col.width_x_mm * col.depth_y_mm)
        allowable = soil.allowable_bearing_pressure_kpa + (
            overburden if soil.bearing_basis == "NET_ALLOWABLE" else 0.0
        )
        footing_pressure = gamma_c * mm_to_m(p.thickness_mm)
        denominator = allowable - footing_pressure - cover_pressure
        numerator = col.service_compression_kn - cover_pressure * column_area_m2
        if denominator <= 0 or numerator <= 0:
            raise ScopeRefusal(
                "No positive finite area solution for the supplied dry-soil pressure model.",
                clause="FOOTING VERTICAL EQUILIBRIUM / supplied geotechnical basis",
                value={"available_pressure_kpa": denominator, "net_column_term_kn": numerator},
                limit="both terms positive; revise actual project conditions, no clamp",
            )
        required_area_m2 = numerator / denominator
        raw_width = m_to_mm(math.sqrt(required_area_m2))
        # A candidate must contain the column and positive bottom-bar spread; not a code minimum.
        minimum_geometric_width = max(
            col.width_x_mm, col.depth_y_mm, 2 * p.cover_mm + p.bar_diameter_mm
        )
        width = PLAN_GRID_MM * math.ceil(max(raw_width, minimum_geometric_width) / PLAN_GRID_MM)
        if width <= minimum_geometric_width:
            width += PLAN_GRID_MM
        area_m2 = mm2_to_m2(width**2)
        gross = numerator / area_m2 + footing_pressure + cover_pressure
        # Check the exact selected geometry; a rounded root may not pass the original inequality.
        while gross > allowable and width <= MAX_PLAN_MM:
            width += PLAN_GRID_MM
            area_m2 = mm2_to_m2(width**2)
            gross = numerator / area_m2 + footing_pressure + cover_pressure
        if width > MAX_PLAN_MM:
            raise InputOutOfRange(
                "Required pad exceeds this tool's finite plan-size domain.",
                clause="FOOTING SOFTWARE DOMAIN (not a code limit)",
                value=width,
                limit=MAX_PLAN_MM,
            )
        punching_offset = self.number("punching_critical_depth_factor") * d
        if max(col.width_x_mm, col.depth_y_mm) + 2 * punching_offset >= width:
            raise ScopeRefusal(
                "The full interior punching perimeter does not fit inside the selected pad. "
                "Edge-perimeter/very-deep-pad treatment is not implemented.",
                clause="IS456 31.6 / square-footing software scope",
                value={
                    "critical_larger_side_mm": max(col.width_x_mm, col.depth_y_mm)
                    + 2 * punching_offset
                },
                limit={"strictly_inside_width_mm": width},
            )
        weight = area_m2 * footing_pressure
        backfill = (area_m2 - column_area_m2) * cover_pressure
        total_service = col.service_compression_kn + weight + backfill
        self.check(
            "Service soil bearing",
            gross,
            allowable,
            "kN/m²",
            "IS456 34.1 / external allowable bearing pressure; service, not ULS",
        )
        self.check(
            "Available square footprint",
            width,
            p.available_square_width_mm,
            "mm",
            "PROJECT SPACE CONSTRAINT (not a code allowance)",
        )
        self.check(
            "Footing edge thickness",
            self.number("edge_thickness_min", "mm"),
            p.thickness_mm,
            "mm",
            "IS456 34.1.2",
        )
        self.check(
            "Footing minimum cover",
            max(self.number("cover_min", "mm"), p.bar_diameter_mm),
            p.cover_mm,
            "mm",
            "IS456 26.4.1 / 26.4.2.2; project durability may govern",
        )
        self.check(
            "Slab maximum bar diameter",
            p.bar_diameter_mm,
            self.number("bar_depth_fraction_max") * p.thickness_mm,
            "mm",
            "IS456 26.5.2.2",
        )
        # Conservative net ULS upward pressure; NO service SBC/load-factor substitution.
        pressure_n_mm2 = kn_to_n(col.factored_compression_kn) / width**2
        projections = [(width - c) / 2 for c in (col.width_x_mm, col.depth_y_mm)]
        moments = [pressure_n_mm2 * width * a**2 / 2 for a in projections]
        one_way_offset = self.number("one_way_critical_depth_factor") * d
        # An outside section has no outboard tributary area: geometry, not a capacity clamp.
        shears = [
            pressure_n_mm2 * width * (a - one_way_offset) if a > one_way_offset else 0.0
            for a in projections
        ]
        critical_sides = [c + 2 * punching_offset for c in (col.width_x_mm, col.depth_y_mm)]
        critical_area = math.prod(critical_sides)
        perimeter = 2 * sum(critical_sides)
        punch_demand = pressure_n_mm2 * (width**2 - critical_area)
        shape = min(
            self.number("punching_shape_max"),
            self.number("punching_shape_offset")
            + min(col.width_x_mm, col.depth_y_mm) / max(col.width_x_mm, col.depth_y_mm),
        )
        punching_stress = (
            shape * self.number("punching_strength_coefficient", "sqrt(N/mm²)") * math.sqrt(fck)
        )
        self.check(
            "Punching shear",
            n_to_kn(punch_demand),
            n_to_kn(punching_stress * perimeter * d),
            "kN",
            "IS456 34.2.4.1(b) / 31.6.3.1; smaller effective depth, no shear reinforcement",
        )
        max_shear_stress = self.number("slab_max_shear_fraction") * self.base.number(
            f"shear.table20.{p.concrete_grade.lower()}", "N/mm²"
        )
        for axis, shear in zip(("X", "Y"), shears, strict=True):
            self.check(
                axis + " slab maximum shear",
                n_to_kn(shear),
                n_to_kn(max_shear_stress * width * d),
                "kN",
                "IS456 40.2.3.1: HALF Table 20",
            )
        for name, value, units, basis in (
            (
                "required_bearing_area",
                required_area_m2,
                "m²",
                "exact service equilibrium including self-weight/backfill; no percentage allowance",
            ),
            (
                "selected_square_width",
                width,
                "mm",
                "50 mm SOFTWARE grid, rechecked against actual soil pressure; not a code increment",
            ),
            (
                "plan_sizing_grid",
                PLAN_GRID_MM,
                "mm",
                "disclosed software choice, not a normative coefficient",
            ),
            ("selected_area", area_m2, "m²", "selected width squared"),
            (
                "concrete_unit_weight",
                gamma_c,
                "kN/m³",
                "IS456 19.2.1 normal-weight RC assumption, explicit tool scope",
            ),
            ("footing_self_weight", weight, "kN", "actual selected volume times sourced density"),
            ("backfill_weight", backfill, "kN", "dry soil over pad, EXCLUDING column footprint"),
            (
                "total_service_vertical_load",
                total_service,
                "kN",
                "column service reaction + actual pad/backfill weights",
            ),
            (
                "gross_service_pressure",
                gross,
                "kN/m²",
                "vertical force equilibrium / selected area",
            ),
            (
                "net_service_pressure",
                gross - overburden,
                "kN/m²",
                "gross minus dry pre-excavation overburden",
            ),
            (
                "gross_allowable_pressure",
                allowable,
                "kN/m²",
                "external gross capacity, or external net plus stated dry overburden",
            ),
            (
                "dry_overburden_pressure",
                overburden,
                "kN/m²",
                "supplied dry unit weight times founding depth; groundwater excluded",
            ),
            ("lower_layer_effective_depth", d_lower, "mm", "D-cover-phi/2"),
            (
                "governing_effective_depth",
                d,
                "mm",
                "D-cover-3phi/2; conservatively used for BOTH directions and punching",
            ),
            (
                "factored_net_upward_pressure_bound",
                col.factored_compression_kn / area_m2,
                "kN/m²",
                "Pu/A; no favourable relief for omitted backfill above column footprint",
            ),
            (
                "punching_critical_area",
                critical_area,
                "mm²",
                "(column_x+2offset)*(column_y+2offset)",
            ),
            (
                "punching_perimeter",
                perimeter,
                "mm",
                "full interior rectangular perimeter at sourced offset",
            ),
            (
                "punching_shape_factor",
                shape,
                "1",
                "min(sourced upper bound, sourced offset + short/long column ratio)",
            ),
            (
                "punching_design_stress",
                punching_stress,
                "N/mm²",
                "shape factor * sourced stress coefficient * sqrt(fck)",
            ),
            (
                "neutral_axis_limit",
                x_limit,
                "mm",
                "existing integrated concrete/steel strain-compatible ductility limit",
            ),
        ):
            self.quantity(name, value, units, basis)
        for axis, a, moment, shear in zip(("x", "y"), projections, moments, shears, strict=True):
            self.quantity(axis + "_cantilever_projection", a, "mm", "column face to pad edge")
            self.quantity(
                axis + "_column_face_moment",
                n_mm_to_kn_m(moment),
                "kN m",
                "net pressure * full width * projection²/2",
            )
            self.quantity(
                axis + "_one_way_shear",
                n_to_kn(shear),
                "kN",
                "outboard pressure area at d from column face; no support enhancement",
            )
        limit_moment = width * (force_coefficient * x_limit * d - first_coefficient * x_limit**2)
        maximum_moment = max(moments)
        self.check(
            "Singly reinforced flexural domain",
            n_mm_to_kn_m(maximum_moment),
            n_mm_to_kn_m(limit_moment),
            "kN m",
            "IS456 38.1; integrated concrete law and minimum tensile strain",
        )
        if maximum_moment > limit_moment:
            self.unperformed.append(
                "Bottom bar selection / provided-bar flexure and Table-19 shear: revise depth "
                "before sizing"
            )
            return
        self.size_bars(
            width,
            d,
            force_coefficient,
            first_coefficient,
            steel,
            x_limit,
            maximum_moment,
            shears,
            projections,
        )

    def size_bars(
        self,
        width: float,
        d: float,
        a: float,
        b: float,
        steel: SteelLaw,
        x_limit: float,
        moment: float,
        shears: list[float],
        projections: list[float],
    ) -> None:
        p = self.r.provision
        # Stable quadratic root from integrated compression moment, independent of slab minimum.
        discriminant = (a * d) ** 2 - 4 * b * moment / width
        if discriminant < 0:
            raise SolverFailure(
                "No real flexural sizing root",
                clause="FOOTING ROOT DOMAIN",
                value=discriminant,
                limit="nonnegative discriminant; no clipping",
            )
        x = (2 * moment / width) / (a * d + math.sqrt(discriminant))
        area_flexure = a * width * x / steel.design_yield
        area_minimum = self.number("slab_minimum_steel_ratio") * width * p.thickness_mm
        required = max(area_flexure, area_minimum)
        bar_area = math.pi * p.bar_diameter_mm**2 / 4
        spread = width - 2 * p.cover_mm - p.bar_diameter_mm
        clear_min = max(
            p.bar_diameter_mm,
            p.nominal_maximum_aggregate_mm
            + self.base.number("spacing.horizontal_aggregate_addition", "mm"),
        )
        spacing_max = min(
            self.number("main_spacing_depth_factor") * d, self.number("main_spacing_max", "mm")
        )
        # Start no higher than the analytical lower bounds, then test actual inequalities.
        start = max(2, math.floor(required / bar_area), math.floor(spread / spacing_max) + 1)
        stop = math.floor(spread / (clear_min + p.bar_diameter_mm)) + 2
        if max(start, stop) > MAX_BAR_COUNT:
            raise InputOutOfRange(
                "Bar search exceeds finite software domain",
                clause="FOOTING SEARCH DOMAIN",
                value={"start": start, "stop": stop},
                limit=MAX_BAR_COUNT,
            )
        grade = p.concrete_grade.lower()
        k_slab = self.number("slab_k_unenhanced")
        bond = self.base.number(f"bond.plain_tension.{grade}", "N/mm²") * self.base.number(
            "bond.deformed_multiplier"
        )
        ld = p.bar_diameter_mm * steel.design_yield / (4 * bond)  # perimeter/area derivation
        for axis, length in zip(("X", "Y"), projections, strict=True):
            self.check(
                axis + " straight bottom-bar development",
                ld,
                length - p.cover_mm,
                "mm",
                "IS456 34.2.4.3 / 26.2.1; full design stress, no bends/laps/curtailment",
            )
        for name, value, units, basis in (
            (
                "flexure_required_steel",
                area_flexure,
                "mm²",
                "stable root of integrated concrete moment; nominal fy/1.15",
            ),
            (
                "minimum_slab_steel",
                area_minimum,
                "mm²",
                "sourced deformed-slab ratio * B*D, NOT beam minimum",
            ),
            (
                "required_bottom_steel_each_direction",
                required,
                "mm²",
                "larger flexural demand, smaller d, and slab minimum; shear may require more",
            ),
            (
                "maximum_main_bar_spacing",
                spacing_max,
                "mm",
                "min(sourced depth factor*d, sourced absolute cap)",
            ),
            (
                "minimum_parallel_bar_clear_spacing",
                clear_min,
                "mm",
                "max(phi, aggregate plus sourced addition)",
            ),
            (
                "required_straight_development_length",
                ld,
                "mm",
                "phi*(fy/1.15)/(4*bond); conservative full nominal design stress",
            ),
        ):
            self.quantity(name, value, units, basis)
        if start > stop:
            self.check(
                "Steel can fit at minimum clear spacing",
                required,
                (stop - 1) * bar_area,
                "mm²",
                "IS456 26.3.2; physical bar-fit domain",
            )
            self.unperformed.append(
                "No integer bar layout can meet minimum clear spacing; revise section/bar size"
            )
            return
        for count in range(start, stop + 1):
            if len(self.trials) >= MAX_BAR_TRIALS:
                raise InputOutOfRange(
                    "Footing search exceeds its trial budget; no partial result published.",
                    clause="FOOTING SOFTWARE SEARCH BUDGET (not a code allowance)",
                    value=len(self.trials),
                    limit=MAX_BAR_TRIALS,
                )
            area = count * bar_area
            spacing = spread / (count - 1)
            neutral = area * steel.design_yield / (a * width)
            trial_checks = [
                _check(
                    "Required bottom steel in each direction",
                    "IS456 34.3 / 34.5 / 26.5.2.1",
                    required,
                    area,
                    "mm²",
                ),
                _check("Main-bar spacing", "IS456 26.3.3(b)(1)", spacing, spacing_max, "mm"),
                _check(
                    "Parallel-bar clear spacing",
                    "IS456 26.3.2(a)",
                    clear_min + p.bar_diameter_mm,
                    spacing,
                    "mm",
                ),
                _check(
                    "Provided steel ductility",
                    "IS456 38.1(f); no yielded-capacity credit beyond domain",
                    neutral,
                    x_limit,
                    "mm",
                ),
            ]
            if neutral <= x_limit:
                capacity = width * (a * neutral * d - b * neutral**2)
                trial_checks.append(
                    _check(
                        "Provided bottom-steel flexure",
                        "IS456 38.1 integrated law, both directions bounded",
                        n_mm_to_kn_m(moment),
                        n_mm_to_kn_m(capacity),
                        "kN m",
                    )
                )
            percentage = 100 * area / (width * d)
            tau, low, high = self.base.shear_strength(grade, percentage)
            for axis, shear in zip(("X", "Y"), shears, strict=True):
                trial_checks.append(
                    _check(
                        axis + " one-way concrete shear",
                        "IS456 34.2.4.1(a) / 40.2.1.1 / Table 19; actual selected steel",
                        n_to_kn(shear),
                        n_to_kn(k_slab * tau * width * d),
                        "kN",
                    )
                )
            passed = all(c.ok for c in trial_checks)
            trial = FootingBarTrial(
                bars_each_direction=count,
                provided_area_each_direction_mm2=area,
                centre_spacing_mm=spacing,
                neutral_axis_mm=neutral,
                checks=tuple(trial_checks),
                accepted_for_subchecks=passed,
            )
            self.trials.append(trial)
            if passed or neutral > x_limit or spacing < clear_min + p.bar_diameter_mm:
                break  # More bars only worsen ductility or fit; never tune a capacity.
        self.checks.extend(self.trials[-1].checks)
        if neutral > x_limit:
            self.unperformed.append(
                "Provided-bar flexural capacity: selected trial is outside the admissible "
                "ductility domain; no yielded-steel moment capacity is reported"
            )
        self.quantity(
            "selected_trial_steel_percent",
            percentage,
            "%",
            "actual trial steel/(B*d)*100; not an assumed p",
        )
        self.quantity(
            "selected_trial_table19_strength",
            tau,
            "N/mm²",
            f"actual p interpolated on sourced rows {low:g}..{high:g} percent",
        )
        if all(c.ok for c in self.checks):
            last = self.trials[-1]
            self.layout = FootingLayout(
                square_width_mm=width,
                thickness_mm=p.thickness_mm,
                bars_each_direction=last.bars_each_direction,
                diameter_mm=p.bar_diameter_mm,
                centre_spacing_mm=last.centre_spacing_mm,
                bottom_cover_mm=p.cover_mm,
            )

    def finish(self) -> FootingRun:
        usage = self.tracker.snapshot()
        passed = all(c.ok for c in self.checks) and not self.unperformed
        if passed and self.layout is None:
            raise SolverFailure(
                "Passing footing lacks a checked bar layout",
                clause="FOOTING RESULT CONTRACT",
                value=None,
                limit="actual checked candidate",
            )
        if self.layout is not None:
            layout = self.layout
            summary = (
                f"Draft pad: {layout.square_width_mm:g} x {layout.square_width_mm:g} "
                f"x {layout.thickness_mm:g} mm. "
                f"{layout.bars_each_direction} bars Ø{layout.diameter_mm:g} EACH way, "
                f"uniformly at {layout.centre_spacing_mm:.6g} mm centres. "
                "Bottom-steel candidate only; column connection, settlement and complete "
                "foundation design remain unchecked."
            )
        else:
            summary = (
                "REVISE SECTION — no passing bottom-steel layout published. "
                "Review the failed checks; change explicit inputs and rerun."
            )
        warnings = (
            DRAFT_NOTICE,
            "SUPPLIED AXIAL PAD SUBCHECKS ONLY — NOT COMPLETE FOUNDATION OR BUILDING DESIGN.",
        )
        if usage.warning:
            warnings += (usage.warning,)
        result = FootingResult(
            kind="DRAFT_SQUARE_FOOTING_CHECKS",
            analysis_revision="square-pad-integrated-concrete-draft-v1",
            engine_version=__version__,
            building_design_available=False,
            complete_member_design_available=False,
            verified_code_compliance=False,
            inputs=self.r,
            layout=self.layout,
            bar_trials=tuple(self.trials),
            quantities=tuple(self.quantities),
            checks=tuple(self.checks),
            code_usage=usage,
            status="DRAFT_FOOTING_SUBCHECKS_PASS" if passed else "REVISE_SECTION",
            summary=summary,
            warnings=warnings,
            unperformed_checks=tuple(self.unperformed),
            limitations=(
                "Only a uniform square pad, directly supported centred rectangular column, "
                "full contact and level dry site, with checked concentric axial envelopes. "
                "No pedestal or external surface surcharge. No moments, lateral "
                "forces, uplift, groundwater, nearby-footing interaction, property-line/edge, "
                "combined, raft, piles or seismic foundation approval.",
                "One uniform dry unit weight applies to BOTH original overburden and backfill; "
                "layered/different weights are unsupported. SBC and its net/gross convention, "
                "settlement applicability, founding depth/soil weight, reactions and references "
                "are EXTERNAL. A checkbox/reference "
                "is not independent report or analysis verification. No building reaction or "
                "load factor is inferred.",
                "Width uses a disclosed 50 mm SOFTWARE grid and exact self-weight/backfill "
                "equilibrium. The entered thickness, site width, cover, grade and bar diameter "
                "are never automatically altered. Failed revisions require an explicit edit and "
                "complete rerun, not a hidden resize.",
                "Two orthogonal full-length bottom layers share one diameter/count. The smaller "
                "effective depth and larger moment are conservatively used for both directions. "
                "Pu/A bounds net upward ULS pressure without favourable backfill-footprint "
                "relief; gross service pressure is separate.",
                "Flexure uses the existing NPTEL rounded-peak INTEGRATED concrete law and "
                "nominal fy/1.15, not the rounded Annex G stress block. Minimum steel is the "
                "SLAB ratio. Every trial uses actual provided steel for Table 19; no assumed "
                "percentage, support enhancement, summed-leg or stirrup credit.",
                "Straight bottom-bar development is checked at full nominal design stress from "
                "both column faces. No column-bearing/dowel/column-bar force transfer, "
                "laps/hooks, crack-width, settlement, chemical durability, fire, differential "
                "movement or construction/BBS drawing is designed. Even a passing candidate is "
                "NOT a complete footing.",
                "Public OCR/secondary numeric records remain UNVERIFIED; primary 34.2.4 "
                "soil/pile wording is damaged and the d-for-soil reading is explicitly "
                "corroborated by NPTEL. No controlled/current-amendment or scan-image "
                "verification is claimed.",
            ),
        )
        return FootingRun(result=result, result_hash=content_hash(result))


def calculate_square_footing(request: SquareFootingInput, registry: CodeRegistry) -> FootingRun:
    calculation = FootingCalculation(request, registry)
    calculation.calculate()
    return calculation.finish()
