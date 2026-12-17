"""Amended-source component subchecks, NOT complete ductile design. Clients use engine_service.

Section arithmetic: N, mm, N/mm². Public actions: kN, kN m. All normative numbers
come through the registry; area/diameter geometry is mathematical, not code data.
External capacities, action envelopes, effective joint areas and cross-tie h remain
explicit external inputs. They are not calculated/verified by this module.
"""

from __future__ import annotations

import math
from typing import Literal

from struct_ai import __version__
from struct_ai.codes.registry import CodeRegistry, CodeUseTracker
from struct_ai.design.beam_check_models import TraceQuantity
from struct_ai.design.beam_checks import BeamCheckData
from struct_ai.design.beam_flexure import DRAFT_NOTICE
from struct_ai.design.ductile_models import (
    DuctileBeamInput,
    DuctileCheck,
    DuctileColumnInput,
    DuctileInput,
    DuctileJointInput,
    DuctileResult,
    DuctileRun,
    TestedSteel,
)
from struct_ai.exceptions import CodeDataError, ScopeRefusal
from struct_ai.serialization import content_hash
from struct_ai.units import kn_m_to_n_mm, kn_to_n, n_to_kn


class DuctileData:
    """Run-local, unit-enforced source access with no missing-value/default fallback."""

    def __init__(self, registry: CodeRegistry, tracker: CodeUseTracker) -> None:
        self.registry, self.tracker = registry, tracker

    def number(
        self, key: str, units: str = "1", *, namespace: str = "is13920_2016.ductile"
    ) -> float:
        value = self.registry.require(namespace + "." + key, self.tracker, expected_units=units)
        if value <= 0:
            raise CodeDataError(
                f"Nonpositive ductile-check code value: {key}",
                clause=f"CODE DATA DOMAIN: {namespace}.{key}",
                value=value,
                limit=f"positive {units}",
            )
        return value


class DuctileCalculation:
    """One input, one complete trace; never imports GUI, solver or language model."""

    def __init__(self, request: DuctileInput, registry: CodeRegistry) -> None:
        self.request = request
        self.tracker = registry.new_tracker()
        self.data = DuctileData(registry, self.tracker)
        self.base = BeamCheckData(registry, self.tracker)
        self.quantities: list[TraceQuantity] = []
        self.checks: list[DuctileCheck] = []
        self.limits: list[str] = []
        if request.source_basis == "CURRENT_AMENDED_CODE":
            self.data.number("applicability.current_amendment_review")
            raise NotImplementedError(
                "Current controlled/amended code compliance is not implemented"
            )
        self.fck = self.base.number(f"concrete.{request.concrete_grade.lower()}.strength", "N/mm²")
        self.quantity("concrete_characteristic_strength", self.fck, "N/mm²", "declared grade")

    def quantity(self, name: str, value: float, units: str, basis: str) -> None:
        self.quantities.append(TraceQuantity(name=name, value=value, units=units, basis=basis))

    def check(
        self,
        name: str,
        demand: float,
        capacity: float,
        units: str,
        clause: str,
        *,
        comparison: Literal["LE", "LT"] = "LE",
    ) -> None:
        """Literal comparison in stated units; no rounding, epsilon, clamp or resize."""
        self.checks.append(
            DuctileCheck(
                name=name,
                demand=demand,
                capacity=capacity,
                ratio=demand / capacity,
                ok=demand < capacity if comparison == "LT" else demand <= capacity,
                units=units,
                clause=clause,
                comparison=comparison,
            )
        )

    @staticmethod
    def require_declaration(value: bool, name: str, clause: str) -> None:
        if not value:
            raise ScopeRefusal(
                f"Unsupported or unconfirmed external condition: {name}.",
                clause=clause,
                value={name: value},
                limit="explicit true declaration supported by an external record; no inference",
            )

    def steel(self, steel: TestedSteel, label: str) -> float:
        """Test evidence checks, not a product certificate. Design uses NOMINAL strength."""
        self.require_declaration(
            steel.is1786_conformity_declared,
            f"{label} IS1786 conformity",
            "IS 13920:2016 5.3.1(d), Amendment 2",
        )
        fy = self.data.number(f"steel.{steel.grade.lower()}", "N/mm²")
        lo = self.data.number("steel.ultimate_to_proof_min")
        hi = self.data.number("steel.ultimate_to_proof_max")
        if lo > hi:
            raise CodeDataError(
                "Ultimate/proof interval is reversed.",
                clause="IS 13920:2016 5.3.1, Amendment 2 / catalogue consistency",
                value={"minimum": lo, "maximum": hi},
                limit="minimum <= maximum",
            )
        proof, ultimate = steel.actual_proof_stress_n_mm2, steel.actual_ultimate_stress_n_mm2
        for suffix, demand, capacity, units, clause in (
            ("minimum proof stress", fy, proof, "N/mm²", "5.3.1(d), Amendment 2"),
            (
                "maximum actual proof stress",
                proof,
                self.data.number("steel.proof_to_nominal_max") * fy,
                "N/mm²",
                "5.3.2, terminology Amendment 2",
            ),
            ("minimum ultimate stress", lo * proof, ultimate, "N/mm²", "5.3.1(c), Amendment 2"),
            ("maximum ultimate stress", ultimate, hi * proof, "N/mm²", "5.3.1(b), Amendment 2"),
            (
                "minimum elongation",
                self.data.number("steel.elongation_min", "%"),
                steel.elongation_percent,
                "%",
                "5.3.1(a), Amendment 2",
            ),
        ):
            self.check(f"{label} / {suffix}", demand, capacity, units, "IS 13920:2016 " + clause)
        self.quantity(
            label + "_nominal_yield", fy, "N/mm²", "nominal grade, NOT measured overstrength"
        )
        self.quantity(
            label + "_ultimate_proof_ratio", ultimate / proof, "1", "supplied test stresses"
        )
        return fy

    def base_tie_limits(
        self, dimension: float, smallest_bar: float, largest_bar: float
    ) -> tuple[float, float]:
        """Retain sourced IS456 base rules as well as seismic limits. Units: mm, mm."""

        def value(key: str, units: str = "1") -> float:
            return self.data.number(key, units, namespace="is456_2000.transverse")

        diameter = max(
            value("tie_diameter_longitudinal_factor") * largest_bar,
            value("tie_diameter_minimum", "mm"),
        )
        pitch = min(
            dimension,
            value("tie_pitch_longitudinal_factor") * smallest_bar,
            value("tie_pitch_maximum", "mm"),
        )
        self.quantity("base_lateral_tie_diameter_minimum", diameter, "mm", "IS456 26.5.3.2(c)(2)")
        self.quantity("base_lateral_tie_pitch_maximum", pitch, "mm", "IS456 26.5.3.2(c)(1)")
        return diameter, pitch

    def hooks(self, diameter: float, angle: float, tail: float) -> None:
        "Closed-loop ends are exactly 135 degrees, not merely 'at least 135'. Units: mm, degree."
        required_angle = self.data.number("links.hook_angle", "degree")
        self.check(
            "Closed-link hook angle / lower bound",
            required_angle,
            angle,
            "degree",
            "IS 13920:2016 6.3.1(a) / 7.4.1; closed hoop, not cross-tie hook",
        )
        self.check(
            "Closed-link hook angle / upper bound",
            angle,
            required_angle,
            "degree",
            "IS 13920:2016 6.3.1(a) / 7.4.1; closed hoop, not cross-tie hook",
        )
        required_tail = max(
            self.data.number("links.tail_diameter_factor") * diameter,
            self.data.number("links.tail_min", "mm"),
        )
        self.quantity(
            "required_closed_link_hook_tail", required_tail, "mm", "Amendment 1: max(8db,75mm)"
        )
        self.check(
            "Closed-link hook tail",
            required_tail,
            tail,
            "mm",
            "IS 13920:2016 6.3.1(a) / 7.4.1, Amendment 1",
        )

    def beam(self, r: DuctileBeamInput) -> None:
        """Gross-area ratios and link-only shear; externally supplied actions and flexure."""
        for value, name, clause in (
            (
                r.no_splices_or_construction_joints_declared,
                "no splices or construction joints",
                "6.2.6 / 6.3.5.3; restricted software domain",
            ),
            (
                r.potential_hinges_only_at_ends_declared,
                "no potential interior hinges",
                "6.3.5.2; interior hinge locations not modelled",
            ),
            (
                r.bar_count_envelopes_and_uniform_face_diameters_declared,
                "all-station count envelopes and one diameter per face",
                "6.2; restricted physical bar model",
            ),
            (
                r.actions.capacities_match_supplied_bars_declared,
                "nominal capacities match supplied end bars",
                "6.3.3 / IS 456 external capacity basis",
            ),
            (
                r.actions.all_gravity_loads_downward_declared,
                "all gravity loads downward",
                "6.3.3; monotone gravity-shear software domain",
            ),
            (
                r.links.closed_vertical_links_and_core_anchorage_declared,
                "closed vertical link anchorage",
                "6.3.1; external drawing declaration",
            ),
        ):
            self.require_declaration(value, name, "IS 13920:2016 " + clause)
        g, links, actions = r.geometry, r.links, r.actions
        b, depth, d = g.web_width_mm, g.overall_depth_mm, g.minimum_effective_depth_mm
        if b > min(g.support_width_a_mm, g.support_width_b_mm):
            raise ScopeRefusal(
                (
                    "Wide beams require additional joint/core detailing; this tool supports "
                    "centred narrow beams only."
                ),
                clause="IS 13920:2016 6.1.4 / narrow-beam software scope",
                value={"beam_width_mm": b},
                limit={
                    "maximum_supported_width_mm": min(g.support_width_a_mm, g.support_width_b_mm)
                },
            )
        fy = self.steel(r.longitudinal_steel, "longitudinal_steel")
        link_fy = self.steel(r.transverse_steel, "transverse_steel")
        gross = b * depth
        self.quantity("gross_section_area", gross, "mm²", "b*D; ratio denominator per clause 4")
        self.quantity(
            "minimum_effective_depth",
            d,
            "mm",
            "external minimum over faces/stations; strength and spacing",
        )
        self.quantity(
            "maximum_effective_depth",
            g.maximum_effective_depth_mm,
            "mm",
            "external maximum; never use minimum d for required close-zone length",
        )
        self.check(
            "Beam minimum width",
            self.data.number("beam.width_min", "mm"),
            b,
            "mm",
            "IS 13920:2016 6.1.2",
        )
        self.check(
            "Beam maximum overall depth",
            depth,
            self.data.number("beam.depth_span_ratio_max") * g.clear_span_mm,
            "mm",
            "IS 13920:2016 6.1.3",
        )
        self.check(
            "Beam axial-class applicability",
            g.factored_axial_compression_kn,
            n_to_kn(self.data.number("beam.axial_stress_ratio_max") * self.fck * gross),
            "kN",
            "IS 13920:2016 6.1; failure requires clause 7, not beam approval",
        )
        minimum_area = (
            self.data.number("beam.longitudinal_ratio_coefficient", "sqrt(N/mm²)")
            * math.sqrt(self.fck)
            / fy
            * gross
        )
        maximum_area = self.data.number("beam.longitudinal_ratio_max") * gross
        self.quantity(
            "minimum_face_area_gross_basis",
            minimum_area,
            "mm²",
            "6.2.1(b), clause 4: 0.24*sqrt(fck)/fy*bD, NOT bd",
        )
        self.quantity(
            "maximum_face_area_gross_basis",
            maximum_area,
            "mm²",
            "6.2.2, clause 4: 0.025*bD per face",
        )
        areas: dict[str, tuple[float, float]] = {}
        for location, bars in (
            ("end_a", r.end_a_bars),
            ("end_b", r.end_b_bars),
            ("minimum_span", r.minimum_bars_along_span),
            ("maximum_span", r.maximum_bars_along_span),
        ):
            top = bars.top_count * math.pi * bars.top_diameter_mm**2 / 4
            bottom = bars.bottom_count * math.pi * bars.bottom_diameter_mm**2 / 4
            areas[location] = (top, bottom)
            for face, area in (("top", top), ("bottom", bottom)):
                self.quantity(
                    f"{location}_{face}_area",
                    area,
                    "mm²",
                    "declared count*pi*diameter²/4; not bar-layout validation",
                )
        continuity_area = self.data.number("beam.continuity_top_max_fraction") * max(
            areas["end_a"][0], areas["end_b"][0]
        )
        self.quantity(
            "minimum_continuity_area",
            continuity_area,
            "mm²",
            "6.2.4: quarter of larger top support area",
        )
        for index, face in enumerate(("top", "bottom")):
            minimum = r.minimum_bars_along_span
            self.check(
                f"{face} full-length minimum count",
                self.data.number("beam.face_bar_count_min", "count"),
                getattr(minimum, face + "_count"),
                "count",
                "IS 13920:2016 6.2.1(a)",
            )
            self.check(
                f"{face} minimum longitudinal diameter",
                self.data.number("beam.longitudinal_diameter_min", "mm"),
                getattr(minimum, face + "_diameter_mm"),
                "mm",
                "IS 13920:2016 6.2.1(a); one diameter per face throughout",
            )
            self.check(
                f"{face} minimum longitudinal area",
                minimum_area,
                areas["minimum_span"][index],
                "mm²",
                "IS 13920:2016 6.2.1(b), clause 4 gross-area definition",
            )
            self.check(
                f"{face} maximum longitudinal area",
                areas["maximum_span"][index],
                maximum_area,
                "mm²",
                "IS 13920:2016 6.2.2, clause 4 gross-area definition",
            )
            self.check(
                f"{face} minimum continuity area",
                continuity_area,
                areas["minimum_span"][index],
                "mm²",
                "IS 13920:2016 6.2.4; externally declared all-station minimum",
            )
        for end in ("end_a", "end_b"):
            top, bottom = areas[end]
            self.check(
                f"{end} bottom/top area",
                self.data.number("beam.bottom_to_top_min") * top,
                bottom,
                "mm²",
                "IS 13920:2016 6.2.3",
            )
        factor = self.data.number("beam.capacity_shear_factor")
        gravity = self.data.number("beam.gravity_factor")
        ga = gravity * (actions.dead_reaction_a_kn + actions.live_reaction_a_kn)
        gb = gravity * (actions.dead_reaction_b_kn + actions.live_reaction_b_kn)
        right = n_to_kn(
            factor
            * kn_m_to_n_mm(actions.a_sagging_capacity_kn_m + actions.b_hogging_capacity_kn_m)
            / g.clear_span_mm
        )
        left = n_to_kn(
            factor
            * kn_m_to_n_mm(actions.a_hogging_capacity_kn_m + actions.b_sagging_capacity_kn_m)
            / g.clear_span_mm
        )
        signed = {
            "right_a": ga - right,
            "right_b": gb + right,
            "left_a": ga + left,
            "left_b": gb - left,
        }
        for name, value in (
            ("factored_gravity_a", ga),
            ("factored_gravity_b", gb),
            ("right_hinge_shear", right),
            ("left_hinge_shear", left),
            *signed.items(),
        ):
            self.quantity(
                name,
                value,
                "kN",
                "6.3.3; corrected left-sway signs per Amendment 2; signed values retained",
            )
        end_a = max(
            actions.linear_shear_envelope_a_kn, abs(signed["right_a"]), abs(signed["left_a"])
        )
        end_b = max(
            actions.linear_shear_envelope_b_kn, abs(signed["right_b"]), abs(signed["left_b"])
        )
        whole = max(end_a, end_b, actions.linear_shear_envelope_anywhere_kn)
        self.quantity(
            "end_a_shear_envelope", end_a, "kN", "max(linear end A, abs(right A), abs(left A))"
        )
        self.quantity(
            "end_b_shear_envelope", end_b, "kN", "max(linear end B, abs(right B), abs(left B))"
        )
        self.quantity(
            "whole_span_shear_bound",
            whole,
            "kN",
            (
                "conservative full-span bound: both plastic end envelopes and external "
                "all-station linear envelope"
            ),
        )
        credited_fy = min(link_fy, self.base.number("shear.maximum_credited_fy", "N/mm²"))
        link_stress = self.base.number("steel.design_stress_factor") * credited_fy
        asv = links.effective_legs * math.pi * links.diameter_mm**2 / 4
        self.quantity(
            "link_effective_area",
            asv,
            "mm²",
            "effective vertical legs*pi*diameter²/4; declared layout",
        )
        self.quantity(
            "link_credited_yield",
            credited_fy,
            "N/mm²",
            "IS 456:2000 40.4 / 26.5.1.6 explicit fy ceiling",
        )
        self.quantity(
            "link_design_stress",
            link_stress,
            "N/mm²",
            "IS 456:2000 40.4: 0.87*credited fy; concrete ignored",
        )
        minimum_rate = self.base.number("shear.minimum_stress", "N/mm²") * b / link_stress
        bar_diameters = (
            r.minimum_bars_along_span.top_diameter_mm,
            r.minimum_bars_along_span.bottom_diameter_mm,
        )
        tie_diameter, tie_pitch = self.base_tie_limits(
            min(b, depth), min(bar_diameters), max(bar_diameters)
        )
        self.check(
            "Beam compression-bar tie diameter",
            tie_diameter,
            links.diameter_mm,
            "mm",
            "IS 456:2000 26.5.1.2 / 26.5.3.2(c)(2); both faces may be compression faces",
        )
        regions = [("end_a", links.end_a_spacing_mm), ("end_b", links.end_b_spacing_mm)]
        if links.remaining_spacing_mm is not None:
            regions.append(("remaining", links.remaining_spacing_mm))
        for location, spacing in regions:
            self.check(
                location + " compression-bar tie spacing",
                spacing,
                tie_pitch,
                "mm",
                "IS 456:2000 26.5.1.2 / 26.5.3.2(c)(1)",
            )
            capacity = n_to_kn(link_stress * asv * d / spacing)
            self.quantity(
                location + "_link_only_shear_capacity",
                capacity,
                "kN",
                "0.87*min(fy,415)*Asv*d_min/s; zero concrete contribution",
            )
            self.check(
                location + " link-only shear",
                whole,
                capacity,
                "kN",
                (
                    "IS 13920:2016 6.3.3-6.3.4 / IS 456:2000 40.4; conservative full-span "
                    "envelope in each region; capacity must EXCEED demand"
                ),
                comparison="LT",
            )
            self.check(
                location + " minimum stirrup rate",
                minimum_rate,
                asv / spacing,
                "mm²/mm",
                "IS 456:2000 26.5.1.6; IS 13920:2016 5.1",
            )
        tau_max = self.base.number(f"shear.table20.{r.concrete_grade.lower()}", "N/mm²")
        self.check(
            "Maximum shear force / Table 20",
            whole,
            n_to_kn(tau_max * b * d),
            "kN",
            "IS 456:2000 40.2.3 / Table 20; not a concrete shear contribution",
        )
        self.check(
            "Beam link diameter",
            self.data.number("beam.link_diameter_min", "mm"),
            links.diameter_mm,
            "mm",
            "IS 13920:2016 6.3.2",
        )
        smallest_bar = min(
            r.minimum_bars_along_span.top_diameter_mm, r.minimum_bars_along_span.bottom_diameter_mm
        )
        end_spacing = min(
            self.data.number("beam.end_spacing_depth_fraction") * d,
            self.data.number("beam.end_spacing_bar_factor") * smallest_bar,
            self.data.number("beam.end_spacing_max", "mm"),
        )
        close_length = (
            self.data.number("beam.close_zone_depth_factor") * g.maximum_effective_depth_mm
        )
        self.quantity(
            "maximum_end_link_spacing",
            end_spacing,
            "mm",
            "6.3.5, Amendment 1: min(d_min/4,6*smallest db,100mm)",
        )
        self.quantity(
            "required_close_length_each_end",
            close_length,
            "mm",
            "6.3.5: 2*d_max; larger d used conservatively",
        )
        for end, spacing, length, first in (
            ("A", links.end_a_spacing_mm, links.provided_close_length_a_mm, links.first_link_a_mm),
            ("B", links.end_b_spacing_mm, links.provided_close_length_b_mm, links.first_link_b_mm),
        ):
            self.check(
                f"End {end} close-link spacing",
                spacing,
                end_spacing,
                "mm",
                "IS 13920:2016 6.3.5, Amendment 1",
            )
            self.check(
                f"End {end} close-link length",
                close_length,
                length,
                "mm",
                "IS 13920:2016 6.3.5; conservative maximum effective depth",
            )
            self.check(
                f"End {end} first-link distance",
                first,
                self.data.number("beam.first_link_max", "mm"),
                "mm",
                "IS 13920:2016 6.3.5.1",
            )
        if links.remaining_spacing_mm is not None:
            remaining_spacing = min(
                self.data.number("beam.remaining_spacing_depth_fraction") * d,
                self.base.number("shear.maximum_spacing_depth_factor") * d,
                self.base.number("shear.maximum_spacing", "mm"),
            )
            self.quantity(
                "maximum_remaining_link_spacing",
                remaining_spacing,
                "mm",
                "6.3.5.2 plus IS456 26.5.1.5; smaller d used conservatively",
            )
            self.check(
                "Remaining link spacing",
                links.remaining_spacing_mm,
                remaining_spacing,
                "mm",
                "IS 13920:2016 6.3.5.2 / IS 456:2000 26.5.1.5",
            )
        self.beam_confinement(r, link_fy, close_length, smallest_bar)
        self.hooks(links.diameter_mm, links.hook_angle_degrees, links.hook_tail_mm)
        self.limits.extend(
            (
                (
                    "BEAM SUBCHECKS ONLY, including supplied rectangular 7.6 confinement. "
                    "No complete beam, anchorage/development, bar-fit, cover, laps, "
                    "side-face steel, deflection or "
                    "flexural capacity design is performed. No torsion, wide/eccentric beams or "
                    "intermediate plastic hinges are supported."
                ),
                (
                    "Nominal end moments and all-station linear shear come from the identified "
                    "external calculation. They are not generated from bar counts here. Do not "
                    "substitute applied moments or a reduced inner-domain capacity for nominal "
                    "strength in capacity-design demand."
                ),
                (
                    "All-station count envelopes are external declarations, with one diameter per"
                    " face. Gross bD is used for clause 6.2 ratios per clause 4; tutorials using "
                    "bd are not silently adopted."
                ),
                (
                    "Minimum supplied effective depth controls shear/spacing; maximum supplied "
                    "depth controls close-zone length. In EVERY supplied region the full-span "
                    "shear envelope is deliberately applied conservatively; no demand reduction "
                    "based on an unprovided load diagram is made."
                ),
                (
                    "The 0.08fck applicability check does not authorise the clause-6 beam rules "
                    "above that limit; failure requires column/member design under clause 7, "
                    "which is not supplied by this beam tool."
                ),
                (
                    "The preferred width/depth proportion in 6.1.1 is not treated as an "
                    "unconditional mandatory code failure. Closed-hoop geometry declarations are "
                    "not independent drawing inspection."
                ),
            )
        )

    def beam_confinement(
        self, r: DuctileBeamInput, nominal_link_fy: float, close_length: float, smallest_bar: float
    ) -> None:
        """7.6 applies to beams per Amd2. The existing column-prefixed records cite 7.6 itself."""
        g, c, links = r.geometry, r.confinement, r.links
        if c.request_effective_link_h_derivation:
            self.data.number("column.derived_effective_link_h", "mm")
            raise NotImplementedError("Automatic beam cross-tie h derivation is not implemented")
        for value, name in (
            (
                c.all_longitudinal_bars_restrained_and_hooks_anchored_declared,
                "external beam bar restraint and hoop/cross-tie hook anchorage",
            ),
            (
                c.uniform_link_bar_diameter_matches_links_declared,
                "uniform entered diameter for all beam confinement links and cross-ties",
            ),
        ):
            self.require_declaration(
                value, name, "IS 13920:2016 7.6.1(c)(2) / supplied-layout scope"
            )
        gross = g.web_width_mm * g.overall_depth_mm
        core = c.core_outer_width_mm * c.core_outer_depth_mm
        h = c.effective_link_dimension_mm
        spacing_limit = self.data.number("column.confinement_spacing_bar_factor") * smallest_bar
        lo = max(
            g.web_width_mm,
            g.overall_depth_mm,
            g.clear_span_mm / self.data.number("column.confinement_length_divisor"),
            self.data.number("column.confinement_length_min", "mm"),
        )
        provided = math.pi * links.diameter_mm**2 / 4
        self.check(
            "Beam effective confinement-link dimension h",
            h,
            self.data.number("column.confinement_effective_link_max", "mm"),
            "mm",
            "IS 13920:2016 7.6.1(c)(2), beam application Amendment 2; EXTERNAL h, not derived",
        )
        for name, value, units, basis in (
            (
                "beam_confined_core_area",
                core,
                "mm²",
                "overall outer core, regardless of link arrangement",
            ),
            (
                "beam_external_effective_link_h",
                h,
                "mm",
                "external layout record; no mean-pitch inference",
            ),
            (
                "beam_provided_single_link_bar_area",
                provided,
                "mm²",
                "pi*diameter²/4; ONE bar, not all legs",
            ),
            (
                "beam_special_spacing_limit",
                spacing_limit,
                "mm",
                "7.6.1(b) replaced by Amendment 1: 6*smallest db",
            ),
            ("beam_required_special_end_length", lo, "mm", "7.6.1(a): max(b,D,Lclear/6,450mm)"),
            (
                "beam_required_combined_end_length",
                max(lo, close_length),
                "mm",
                "single supplied end region must satisfy BOTH 6.3.5 and 7.6.1(a)",
            ),
        ):
            self.quantity(name, value, units, basis)
        for end, spacing, length in (
            ("A", links.end_a_spacing_mm, links.provided_close_length_a_mm),
            ("B", links.end_b_spacing_mm, links.provided_close_length_b_mm),
        ):
            self.check(
                f"End {end} special confinement spacing",
                spacing,
                spacing_limit,
                "mm",
                "IS 13920:2016 7.6.1(b), replaced by Amendment 1; independent 6.3.5 check retained",
            )
            self.check(
                f"End {end} special confinement length",
                lo,
                length,
                "mm",
                "IS 13920:2016 7.6.1(a), beam application Amendment 2; "
                "independent 2d zone retained",
            )
            common = spacing * h * self.fck / nominal_link_fy
            first = (
                self.data.number("column.confinement_area_coefficient")
                * common
                * (gross / core - 1)
            )
            second = self.data.number("column.confinement_area_floor_coefficient") * common
            for label, name, demand in (
                ("core-ratio", "core_ratio_branch", first),
                ("minimum", "minimum_branch", second),
            ):
                self.check(
                    f"End {end} confinement area / {label} branch",
                    demand,
                    provided,
                    "mm²",
                    "IS 13920:2016 7.6.1(c)(2), Amendment 2 beam application; "
                    "ONE link bar, not summed legs",
                )
                self.quantity(
                    f"end_{end.lower()}_confinement_area_{name}",
                    demand,
                    "mm²",
                    "7.6.1(c)(2); entered end pitch, overall core, EXTERNAL h, nominal fy",
                )
            self.quantity(
                f"end_{end.lower()}_confinement_area_required",
                max(first, second),
                "mm²",
                "max(two confinement branches); separate strict link-only shear checks still apply",
            )
        self.limits.append(
            "Beam 7.6 checks use ONE externally documented uniform outer core/link layout and "
            "link-bar diameter at both supplied ends. Both Ash branches use one bar, not the "
            "summed effective shear legs. Full-span link-only shear and both 6.3.5/7.6 end-zone "
            "requirements are separately retained; passing confinement cannot waive shear or "
            "vice versa. External h, cross-tie engagements and hook arrangements are NOT "
            "independently derived or verified. Column-only full-height/footing rules are not "
            "applied to beams. No interior hinge, variable section or automatic layout "
            "is supported."
        )

    def column(self, r: DuctileColumnInput) -> None:
        """Single-bar Ash (never sum of legs); externally established complex cross-tie h."""
        g, links = r.geometry, r.links
        if g.request_effective_link_h_derivation:
            self.data.number("column.derived_effective_link_h", "mm")
            raise NotImplementedError(
                "Automatic cross-tie effective h derivation is not implemented"
            )
        for value, name, clause in (
            (
                g.all_longitudinal_bars_restrained_and_hooks_anchored_declared,
                "all bars restrained and hooks anchored",
                "7.4.1-7.4.2 / 7.6.1(c)(2)",
            ),
            (
                links.shear_checked_at_all_selected_spacings_declared,
                "external shear area covers all selected spacings",
                "7.5 / 7.6 (Amendment 2)",
            ),
            (
                links.no_construction_joints_in_special_zones_declared,
                "no construction joints in special zones",
                "7.4.2(e), Amendment 1",
            ),
            (r.all_splices_absent_declared, "all splices absent", "7.3.2; splices not implemented"),
        ):
            self.require_declaration(value, name, "IS 13920:2016 " + clause)
        if r.supported_or_supporting_discontinued_stiff_member:
            raise ScopeRefusal(
                (
                    "Discontinued stiff-member detailing needs extension beyond the "
                    "discontinuity; it is not implemented."
                ),
                clause="IS 13920:2016 7.6.5 / scope excludes walls and discontinuous stiff members",
                value=True,
                limit=(
                    "no supported/supporting discontinued stiff member; no fabricated development"
                    " length"
                ),
            )
        fy = self.steel(r.transverse_steel, "transverse_steel")
        gross = g.width_x_mm * g.depth_y_mm
        core = g.core_outer_width_mm * g.core_outer_depth_mm
        smaller, larger = sorted((g.width_x_mm, g.depth_y_mm))
        limit_dimension = max(
            self.data.number("column.dimension_min", "mm"),
            self.data.number("column.beam_bar_factor") * r.largest_beam_longitudinal_bar_mm,
        )
        self.check(
            "Column minimum lateral dimension",
            limit_dimension,
            smaller,
            "mm",
            "IS 13920:2016 7.1.1, corrected Fig.7 Amendment 1",
        )
        self.check(
            "Column minimum aspect ratio",
            self.data.number("column.aspect_ratio_min") * larger,
            smaller,
            "mm",
            "IS 13920:2016 7.1.2, Amendment 1; required ratio times larger dimension",
        )
        axial_limit = n_to_kn(self.data.number("column.axial_stress_ratio_max") * self.fck * gross)
        self.check(
            "Column seismic axial envelope",
            r.seismic_axial_compression_envelope_kn,
            axial_limit,
            "kN",
            "IS 13920:2016 7.1, Amendment 2; no gravity-column exception",
        )
        threshold = self.data.number("column.longitudinal_diameter_threshold", "mm")
        link_minimum = self.data.number(
            "column.link_diameter_small"
            if r.largest_column_longitudinal_bar_mm <= threshold
            else "column.link_diameter_large",
            "mm",
        )
        self.check(
            "Column link diameter", link_minimum, links.diameter_mm, "mm", "IS 13920:2016 7.4.2(a)"
        )
        tie_diameter, tie_pitch = self.base_tie_limits(
            smaller, r.smallest_column_longitudinal_bar_mm, r.largest_column_longitudinal_bar_mm
        )
        self.check(
            "Column base lateral-tie diameter",
            tie_diameter,
            links.diameter_mm,
            "mm",
            "IS 456:2000 26.5.3.2(c)(2); IS 13920:2016 5.1",
        )
        self.check(
            "Column base special-zone tie spacing",
            links.special_spacing_mm,
            tie_pitch,
            "mm",
            "IS 456:2000 26.5.3.2(c)(1); IS 13920:2016 5.1",
        )
        parallel_limit = self.data.number("column.parallel_leg_spacing_max", "mm")
        if (
            max(g.core_outer_width_mm, g.core_outer_depth_mm) > parallel_limit
            and not g.crossties_or_overlapping_links_present
        ):
            raise ScopeRefusal(
                (
                    "A column with an outer core side above the limit and no declared "
                    "cross-ties/overlapping links is outside this software's scope. "
                    "Amended Figure 10 measurement points require independent review."
                ),
                clause="IS 13920:2016 7.4.2(c), Amendment 1 / software scope restriction",
                value={"maximum_outer_side_mm": max(g.core_outer_width_mm, g.core_outer_depth_mm)},
                limit={"software_maximum_outer_side_without_cross_ties_mm": parallel_limit},
            )
        self.check(
            "Parallel link-leg spacing",
            g.maximum_parallel_leg_spacing_mm,
            parallel_limit,
            "mm",
            "IS 13920:2016 7.4.2(b)",
        )
        self.check(
            "Effective confinement-link dimension h",
            g.effective_link_dimension_mm,
            self.data.number("column.confinement_effective_link_max", "mm"),
            "mm",
            "IS 13920:2016 7.6.1(c)(2); h externally established, NOT automatically derived",
        )
        special_limit = (
            self.data.number("column.confinement_spacing_bar_factor")
            * r.smallest_column_longitudinal_bar_mm
        )
        self.check(
            "Special confinement spacing",
            links.special_spacing_mm,
            special_limit,
            "mm",
            "IS 13920:2016 7.6.1(b), REPLACED by Amendment 1; shear may govern",
        )
        if links.ordinary_spacing_mm is not None:
            ordinary_limit = min(
                self.data.number("column.ordinary_spacing_dimension_fraction") * smaller,
                tie_pitch,
            )
            self.check(
                "Ordinary link spacing",
                links.ordinary_spacing_mm,
                ordinary_limit,
                "mm",
                "IS 13920:2016 7.4.2(d) / IS 456:2000 26.5.3.2(c)(1)",
            )
            self.quantity(
                "ordinary_spacing_limit",
                ordinary_limit,
                "mm",
                "7.4.2(d) half least dimension AND IS456 base pitch bound",
            )
        lo = max(
            larger,
            g.clear_height_mm / self.data.number("column.confinement_length_divisor"),
            self.data.number("column.confinement_length_min", "mm"),
        )
        full_height = (
            not r.inflection_within_middle_half_all_cases_declared
            or r.significant_stiffness_variation_present
        )
        if full_height:
            self.check(
                "Full-height special confinement coverage",
                g.clear_height_mm,
                links.special_length_bottom_mm + links.special_length_top_mm,
                "mm",
                "IS 13920:2016 7.6.3 / 7.6.4; contiguous end regions must meet or overlap",
            )
        else:
            for end, length in (
                ("bottom", links.special_length_bottom_mm),
                ("top", links.special_length_top_mm),
            ):
                self.check(
                    end + " special confinement length",
                    lo,
                    length,
                    "mm",
                    "IS 13920:2016 7.6.1(a), Amendment 1 renumbering",
                )
        common = links.special_spacing_mm * g.effective_link_dimension_mm * self.fck / fy
        first = (
            self.data.number("column.confinement_area_coefficient") * common * (gross / core - 1)
        )
        second = self.data.number("column.confinement_area_floor_coefficient") * common
        provided = math.pi * links.diameter_mm**2 / 4
        self.check(
            "Confinement area / core-ratio branch",
            first,
            provided,
            "mm²",
            "IS 13920:2016 7.6.1(c)(2): area of ONE bar forming link, not sum of legs",
        )
        self.check(
            "Confinement area / minimum branch",
            second,
            provided,
            "mm²",
            "IS 13920:2016 7.6.1(c)(2): independent second branch is not omitted",
        )
        self.check(
            "External shear-required single-bar area",
            links.external_shear_required_single_link_bar_area_mm2,
            provided,
            "mm²",
            (
                "IS 13920:2016 7.5 / 7.6 Amendment 2; externally established required area at"
                " all selected spacings"
            ),
        )
        if r.terminates_in_footing:
            self.check(
                "Confinement extension into footing",
                self.data.number("column.footing_extension_min", "mm"),
                r.provided_footing_extension_mm,
                "mm",
                "IS 13920:2016 7.6.2",
            )
        self.hooks(links.diameter_mm, links.hook_angle_degrees, links.hook_tail_mm)
        for name, value, units, basis in (
            ("gross_section_area", gross, "mm²", "overall width*depth"),
            (
                "overall_confined_core_area",
                core,
                "mm²",
                "outer core width*depth, regardless of cross-tie arrangement",
            ),
            (
                "external_effective_link_h",
                g.effective_link_dimension_mm,
                "mm",
                "external 7.6.1(c)(2) layout reference; no averaging/inference",
            ),
            ("minimum_column_dimension", limit_dimension, "mm", "max(300mm,20*largest beam db)"),
            (
                "seismic_axial_capacity_limit",
                axial_limit,
                "kN",
                "0.40*fck*Ag; seismic combination envelope",
            ),
            (
                "special_spacing_limit",
                special_limit,
                "mm",
                (
                    "Amendment 1 replaces entire 7.6.1(b) with 6*smallest db; shear still "
                    "separately required"
                ),
            ),
            (
                "minimum_special_end_length",
                lo,
                "mm",
                "max(larger dimension,H/6,450mm); full-height conditions may supersede",
            ),
            (
                "full_height_required",
                float(full_height),
                "1",
                "1=yes, 0=no, based solely on external inflection/stiffness declarations",
            ),
            (
                "confinement_area_core_ratio_branch",
                first,
                "mm²",
                "0.18*s*h*fck/fy*(Ag/Ak-1), one link bar",
            ),
            ("confinement_area_minimum_branch", second, "mm²", "0.05*s*h*fck/fy, one link bar"),
            (
                "required_single_link_bar_area",
                max(first, second, links.external_shear_required_single_link_bar_area_mm2),
                "mm²",
                "maximum of both confinement branches and external shear area",
            ),
            (
                "provided_single_link_bar_area",
                provided,
                "mm²",
                "pi*db²/4; NOT multiplied by number of legs",
            ),
        ):
            self.quantity(name, value, units, basis)
        self.limits.extend(
            (
                (
                    "COLUMN TRANSVERSE SUBCHECKS ONLY. Column P-M/biaxial capacity, shear "
                    "actions/capacity, longitudinal percentages, splices, joint ties, anchorage, "
                    "cover and whole-member approval are not supplied by this tool."
                ),
                (
                    "Effective confinement dimension h and all bar engagements/alternating "
                    "cross-tie hooks are externally established and referenced. Only a lone "
                    "rectangular hoop has its h identity checked automatically. No cross-tie "
                    "arrangement, average pitch or cage drawing is generated or verified."
                ),
                (
                    "Confinement Ash is the area of ONE bar forming the link, not the sum of "
                    "legs. Overall outer core area is retained for a declared cross-tied layout. "
                    "Nominal transverse-steel grade, not measured overstrength, is credited in "
                    "this equation."
                ),
                (
                    "Amendment 1 replaces 7.6.1(b) by the 6db spacing limit; the old "
                    "quarter-dimension and 100mm caps are not retained as code requirements. More"
                    " onerous shear reinforcement is an EXTERNAL prerequisite; supplied area must"
                    " cover all selected spacings."
                ),
                (
                    "Full-height confinement follows external all-combination "
                    "inflection/stiffness declarations. End-region lengths must meet/overlap; "
                    "gaps are not ignored. Discontinued stiff-member extension design is refused,"
                    " not approximated."
                ),
                (
                    "The footing extension check, when requested, does not design a footing or "
                    "establish its depth, anchorage or capacity. Source/edition, material and "
                    "external drawing declarations need independent review."
                ),
            )
        )

    def joint(self, r: DuctileJointInput) -> None:
        "Supplied nominal capacity sums and supplied-area shear only; no guessed effective width."
        if r.request_effective_width_derivation:
            self.data.number("joint.derived_effective_width", "mm")
            raise NotImplementedError("Automatic effective joint width is not implemented")
        for value, name, clause in (
            (
                r.all_factored_axial_combinations_enveloped_declared,
                "least column capacity over all factored axial combinations",
                "7.2.1.1, Amendment 1",
            ),
            (
                r.beam_nominal_capacities_not_reduced_declared,
                "beam nominal capacities, not reduced-domain or demand values",
                "7.2.1 / 7.2.1.1",
            ),
            (
                r.joint_shear_overstrength_basis_declared,
                "joint shear computed at declared sourced tensile-bar overstrength",
                "9.1.2(b)",
            ),
            (
                r.effective_area_and_confinement_classification_declared,
                "external effective area and face-confinement classification",
                "9.1.1 / 9.1.2(a), Amendment 2",
            ),
            (
                r.beam_column_opposing_moment_senses_declared,
                "matching beam/column opposing moment senses in every case",
                "7.2.1.2",
            ),
        ):
            self.require_declaration(value, name, "IS 13920:2016 " + clause)
        scwb = self.data.number("joint.scwb_factor")
        overstrength = self.data.number("joint.beam_overstrength_stress_factor")
        if r.joint_shear_tensile_stress_factor != overstrength:
            raise ScopeRefusal(
                (
                    "The declared external joint-shear tensile-stress basis differs from the "
                    "sourced overstrength factor."
                ),
                clause="IS 13920:2016 9.1.2(b)",
                value=r.joint_shear_tensile_stress_factor,
                limit=overstrength,
            )
        strength_factor = self.data.number(
            "joint.shear_strength." + r.confinement_classification.lower(), "sqrt(N/mm²)"
        )
        strength = strength_factor * math.sqrt(self.fck)
        self.quantity(
            "scwb_required_capacity_ratio",
            scwb,
            "1",
            "7.2.1: column sum >= factor*nominal beam sum",
        )
        self.quantity(
            "external_joint_shear_required_stress_factor",
            overstrength,
            "1",
            "9.1.2(b): external joint shear basis; NOT multiplied into force again",
        )
        self.quantity(
            "joint_concrete_shear_strength",
            strength,
            "N/mm²",
            "9.1.1 Amendment 2: k*sqrt(fck); stress, not area-multiplied stress",
        )
        # 7.1.1's 20db record is the same sourced geometry factor; 9.1.3 also applies.
        bar_factor = self.data.number("column.beam_bar_factor")
        for axis, dimension, bar in (
            ("x", r.column_width_x_mm, r.largest_beam_bar_x_mm),
            ("y", r.column_depth_y_mm, r.largest_beam_bar_y_mm),
        ):
            self.check(
                axis + " joint longitudinal-bar width",
                bar_factor * bar,
                dimension,
                "mm",
                "IS 13920:2016 9.1.3 / 7.1.1; column dimension parallel to beam",
            )
        for name, case, area in (
            ("x_positive", r.x_positive, r.effective_joint_area_x_mm2),
            ("x_negative", r.x_negative, r.effective_joint_area_x_mm2),
            ("y_positive", r.y_positive, r.effective_joint_area_y_mm2),
            ("y_negative", r.y_negative, r.effective_joint_area_y_mm2),
        ):
            columns = case.column_above_min_capacity_kn_m + case.column_below_min_capacity_kn_m
            beams = case.beam_left_nominal_capacity_kn_m + case.beam_right_nominal_capacity_kn_m
            capacity = n_to_kn(strength * area)
            self.check(
                name + " strong-column weak-beam",
                scwb * beams,
                columns,
                "kN m",
                (
                    "IS 13920:2016 7.2.1 / 7.2.1.1 Amendment 1 / 7.2.1.2; all factored axial "
                    "combinations"
                ),
            )
            self.check(
                name + " joint shear",
                abs(case.horizontal_joint_shear_kn),
                capacity,
                "kN",
                "IS 13920:2016 9.1.1 / 9.1.2(a), Amendment 2; capacity must EXCEED demand",
                comparison="LT",
            )
            for suffix, value, units, basis in (
                (
                    "column_nominal_sum",
                    columns,
                    "kN m",
                    (
                        "sum of externally established column minima; may be conservative "
                        "noncoincident minima"
                    ),
                ),
                (
                    "beam_nominal_sum",
                    beams,
                    "kN m",
                    "externally established nominal beam moments, not applied demands",
                ),
                ("required_column_sum", scwb * beams, "kN m", "7.2.1: 1.4*nominal beam sum"),
                (
                    "signed_joint_shear",
                    case.horizontal_joint_shear_kn,
                    "kN",
                    "external sign retained; check uses magnitude",
                ),
                (
                    "effective_joint_area",
                    area,
                    "mm²",
                    "EXTERNAL area reference; automatic effective width is blocked",
                ),
                (
                    "joint_shear_stress",
                    kn_to_n(abs(case.horizontal_joint_shear_kn)) / area,
                    "N/mm²",
                    "Vj/Aej; decision made in public force units to retain overload/equality",
                ),
                ("joint_shear_capacity", capacity, "kN", "k*sqrt(fck)*EXTERNAL effective area"),
            ):
                self.quantity(name + "_" + suffix, value, units, basis)
        self.limits.extend(
            (
                (
                    "JOINT SUPPLIED-STRENGTH SUBCHECKS ONLY. Automatic effective width/area, "
                    "joint shear demand, nominal beam/column capacities, slab participation and "
                    "joint confinement/anchorage are not calculated or verified."
                ),
                (
                    "Effective area and confined-face class come from the named external "
                    "assessment, not a guessed Fig.15 interpretation. A supplied-area pass is NOT"
                    " approval of that geometry or class. Requested automatic area derivation "
                    "refuses through a missing code-data record."
                ),
                (
                    "Column capacities must be least values over ALL factored axial combinations "
                    "under Amendment 1, for both axes and both shaking senses. A zero-Pu fallback"
                    " is not used. Opposing moment senses and beam capacity basis require "
                    "explicit external confirmation."
                ),
                (
                    "Joint shear must already include the 1.25fy tensile-bar overstrength basis. "
                    "The service displays this required factor but does not multiply the force a "
                    "second time. Signed input forces and every direction are retained."
                ),
                (
                    "SCWB equality is inclusive (at least 1.4); joint shear capacity is strictly "
                    "greater than demand. Failed joints remain REVISE_SECTION. No automatic "
                    "gravity-column reassignment, roof waiver, resizing or building rerun is "
                    "performed."
                ),
            )
        )

    def finish(self) -> DuctileRun:
        usage = self.tracker.snapshot()
        warnings = (
            DRAFT_NOTICE,
            "SUPPLIED COMPONENT SUBCHECKS ONLY — NOT COMPLETE M4 OR BUILDING DESIGN.",
        )
        if usage.warning:
            warnings += (usage.warning,)
        result = DuctileResult(
            kind="DRAFT_DUCTILE_COMPONENT_CHECKS",
            analysis_revision=(
                "ductile-beam-confinement-amendments-1-2-draft-v2"
                if isinstance(self.request, DuctileBeamInput)
                else "ductile-amendments-1-2-draft-v1"
            ),
            engine_version=__version__,
            building_design_available=False,
            complete_member_design_available=False,
            verified_code_compliance=False,
            inputs=self.request,
            quantities=tuple(self.quantities),
            checks=tuple(self.checks),
            code_usage=usage,
            status="DRAFT_DUCTILE_SUBCHECKS_PASS"
            if all(c.ok for c in self.checks)
            else "REVISE_SECTION",
            warnings=warnings,
            limitations=(
                *self.limits,
                (
                    "Public-source draft: IS 13920:2016 plus Amendments 1 (2017) and 2 (2020), "
                    "and explicitly traced IS 456 data. Retrieval/parsing is not visual-scan, "
                    "controlled-edition, amendment-completeness or independent numeric "
                    "verification. ALL consumed records remain unverified."
                ),
                (
                    "M25-M40 is this tool's limited software grade domain, not a statement that "
                    "grade alone satisfies exposure, durability or full IS 13920 applicability. "
                    "External material/drawing/action references are declarations, not verified "
                    "documents."
                ),
                DRAFT_NOTICE,
            ),
        )
        return DuctileRun(result=result, result_hash=content_hash(result))


def calculate_ductile_checks(request: DuctileInput, registry: CodeRegistry) -> DuctileRun:
    """Pure deterministic operation dispatch; public callers must use engine_service."""
    calculation = DuctileCalculation(request, registry)
    if isinstance(request, DuctileBeamInput):
        calculation.beam(request)
    elif isinstance(request, DuctileColumnInput):
        calculation.column(request)
    elif isinstance(request, DuctileJointInput):
        calculation.joint(request)
    else:
        raise TypeError("An explicitly validated ductile component input is required")
    return calculation.finish()
