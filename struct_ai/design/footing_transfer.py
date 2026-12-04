"""Bearing and straight continuous-bar transfer, NOT complete footing/connection design."""

from __future__ import annotations

import math

from struct_ai import __version__
from struct_ai.codes.registry import CodeRegistry
from struct_ai.design.beam_check_models import TraceQuantity
from struct_ai.design.beam_checks import BeamCheckData
from struct_ai.design.beam_flexure import DRAFT_NOTICE, _check
from struct_ai.design.beam_materials import FlexureData
from struct_ai.design.footing_transfer_models import (
    FootingTransferInput,
    FootingTransferResult,
    FootingTransferRun,
)
from struct_ai.exceptions import CodeDataError, InputOutOfRange, ScopeRefusal
from struct_ai.serialization import content_hash
from struct_ai.units import kn_to_n, n_to_kn


def assess_transfer(request: FootingTransferInput, registry: CodeRegistry) -> FootingTransferRun:
    """Return deterministic force bounds and full-stress Ld. Internal units: N, mm, N/mm²."""
    tracker = registry.new_tracker()
    base, material = BeamCheckData(registry, tracker), FlexureData(registry, tracker)

    def number(key: str, units: str = "1") -> float:
        value = registry.require(
            "is456_2000.footing_transfer." + key, tracker, expected_units=units
        )
        if value <= 0:
            raise CodeDataError(
                "Nonpositive transfer data: " + key,
                clause="IS456 FOOTING TRANSFER DATA DOMAIN",
                value=value,
                limit="positive " + units,
            )
        return value

    if request.source_basis == "CURRENT_AMENDED_CODE":
        registry.require("is456_2000.applicability.current_amendment_review", tracker)
        raise NotImplementedError(
            "Controlled-current-edition foundation transfer is not implemented"
        )
    if not request.straight_continuous_axial_scope_confirmed:
        raise ScopeRefusal(
            "Confirm concentric compression and straight, uniform, unbundled continued bars "
            "whose layout/clearances/continuity are externally checked. Do not discard actual "
            "moments, lateral/uplift forces, laps, dowels or bends to fit this tool.",
            clause="IS456 34.4 / straight continued-bar sub-scope",
            value=False,
            limit="explicit external scope/drawing confirmation; no seismic connection approval",
        )
    c, p, bars = request.column, request.pad, request.bars
    if p.square_width_mm < max(c.width_x_mm, c.depth_y_mm):
        raise ScopeRefusal(
            "The supplied square pad does not cover the complete column footprint; "
            "the full-area bearing model cannot be used.",
            clause="IS456 34.4 / CENTRED FULL-FOOTPRINT BEARING SCOPE",
            value={
                "pad_square_width_mm": p.square_width_mm,
                "column_width_x_mm": c.width_x_mm,
                "column_depth_y_mm": c.depth_y_mm,
            },
            limit="actual square pad width >= both column dimensions (mm)",
        )
    area = c.width_x_mm * c.depth_y_mm
    steel_area = bars.count * math.pi * bars.diameter_mm**2 / 4
    if steel_area >= area:
        raise InputOutOfRange(
            "Continued steel occupies the entire loaded column area or more.",
            clause="TRANSFER PHYSICAL GEOMETRY (not a code steel-ratio allowance)",
            value=steel_area,
            limit={"strictly_less_than_column_area_mm2": area},
        )
    column_fck = base.number(f"concrete.{c.concrete_grade.lower()}.strength", "N/mm²")
    pad_fck = base.number(f"concrete.{p.concrete_grade.lower()}.strength", "N/mm²")
    bearing_factor = number("bearing_stress_factor")
    compression_factor = number("compression_steel_factor")
    minimum_ratio = number("interface_steel_min_ratio")
    minimum_bars = number("interface_bar_count_min")
    fy = material.number(f"steel.{bars.steel_grade.lower()}.yield_strength", "N/mm²")
    gamma_s = material.number("steel.partial_factor")
    compression_stress, full_stress = compression_factor * fy, fy / gamma_s
    if (
        bearing_factor > 1
        or minimum_ratio >= 1
        or minimum_bars != int(minimum_bars)
        or gamma_s < 1
        or compression_stress > full_stress
    ):
        raise CodeDataError(
            "Transfer/material records violate their finite physical domain.",
            clause="IS456 TRANSFER DATA CONSISTENCY (not automatic code verification)",
            value={"bearing_factor": bearing_factor, "compression_factor": compression_factor},
            limit="bounded factors, integer count and compression credit <= nominal design stress",
        )
    # Full loaded area per 34.4; explicitly take NO supporting-area enhancement.
    column_bearing, pad_bearing = (
        bearing_factor * column_fck * area,
        bearing_factor * pad_fck * area,
    )
    controlling = min(column_bearing, pad_bearing)
    force = kn_to_n(c.factored_compression_kn)
    excess = max(force - controlling, 0.0)  # Definition of excess, not clamping an overload.
    minimum_steel = minimum_ratio * area
    force_steel = excess / compression_stress
    required_steel = max(minimum_steel, force_steel)
    steel_capacity = compression_stress * steel_area
    bond = base.number(f"bond.plain_tension.{p.concrete_grade.lower()}", "N/mm²")
    bond *= base.number("bond.deformed_multiplier") * base.number("bond.compression_multiplier")
    # Four is circular area/perimeter equilibrium. No assumed incoming bar stress/load sharing.
    required_length = bars.diameter_mm * full_stress / (4 * bond)
    maximum_length = p.thickness_mm - p.bottom_cover_mm
    cover = registry.require("is456_2000.footing.cover_min", tracker, expected_units="mm")
    if cover <= 0:
        raise CodeDataError(
            "Footing cover datum must be positive.",
            clause="IS456 26.4.2.2",
            value=cover,
            limit="positive mm",
        )
    values = (
        ("loaded_area_mm2", area, "mm²", "gross loaded rectangular column area; no enhancement"),
        ("column_bearing_capacity_kn", n_to_kn(column_bearing), "kN", "34.4; supported column"),
        ("pad_bearing_capacity_kn", n_to_kn(pad_bearing), "kN", "34.4; unenhanced supporting pad"),
        ("controlling_bearing_capacity_kn", n_to_kn(controlling), "kN", "smaller member bearing"),
        ("excess_force_kn", n_to_kn(excess), "kN", "34.4.1; nonnegative Pu minus smaller bearing"),
        ("compression_steel_stress_n_mm2", compression_stress, "N/mm²", "NPTEL L29: 0.67 fy"),
        ("force_required_steel_mm2", force_steel, "mm²", "excess axial force / compression credit"),
        ("minimum_steel_mm2", minimum_steel, "mm²", "34.4.3; interface minimum even if excess=0"),
        ("required_steel_mm2", required_steel, "mm²", "larger force or interface minimum"),
        ("provided_steel_mm2", steel_area, "mm²", "actual uniform continued bar count/diameter"),
        ("provided_steel_capacity_kn", n_to_kn(steel_capacity), "kN", "0.67 fy times actual area"),
        ("full_design_bar_stress_n_mm2", full_stress, "N/mm²", "nominal fy/gamma_m, no reduction"),
        ("compression_bond_stress_n_mm2", bond, "N/mm²", "26.2.1.1; deformed/compression factors"),
        ("required_straight_development_length_mm", required_length, "mm", "26.2; full stress"),
        ("maximum_straight_embedment_mm", maximum_length, "mm", "pad depth minus bottom cover"),
    )
    check_data = (
        (
            "Excess axial force through continued steel",
            "IS456 34.4.1; NPTEL L29 compression credit",
            n_to_kn(excess),
            n_to_kn(steel_capacity),
            "kN",
        ),
        ("Minimum continued steel at interface", "IS456 34.4.3", minimum_steel, steel_area, "mm²"),
        ("Minimum continued bar count", "IS456 34.4.3", minimum_bars, bars.count, "bars"),
        (
            "Full-stress straight compression development",
            "IS456 34.4.2 / 26.2.1 / 26.2.2.2",
            required_length,
            bars.straight_embedment_mm,
            "mm",
        ),
        (
            "Straight embedment within pad cover",
            "SUPPLIED PHYSICAL DEPTH / IS456 26.4",
            bars.straight_embedment_mm,
            maximum_length,
            "mm",
        ),
        (
            "Pad base cover",
            "IS456 26.4.1 / 26.4.2.2; not full durability",
            max(cover, bars.diameter_mm),
            p.bottom_cover_mm,
            "mm",
        ),
        (
            "Supported-column concrete share",
            "IS456 34.4 / 34.4.1",
            n_to_kn(min(force, controlling)),
            n_to_kn(column_bearing),
            "kN",
        ),
        (
            "Supporting-pad concrete share",
            "IS456 34.4 / 34.4.1; no bearing enhancement",
            n_to_kn(min(force, controlling)),
            n_to_kn(pad_bearing),
            "kN",
        ),
        (
            "Material axial transfer bound",
            "IS456 34.4.1; anchorage and all other checks separate",
            c.factored_compression_kn,
            n_to_kn(controlling + steel_capacity),
            "kN",
        ),
    )
    checks = tuple(_check(*row) for row in check_data)
    passed = all(check.ok for check in checks)
    usage = tracker.snapshot()
    result = FootingTransferResult(
        kind="DRAFT_COLUMN_FOOTING_TRANSFER",
        analysis_revision="axial-continued-bars-full-stress-draft-v1",
        engine_version=__version__,
        building_design_available=False,
        complete_member_design_available=False,
        complete_connection_design_available=False,
        complete_foundation_design_available=False,
        verified_code_compliance=False,
        inputs=request,
        quantities=tuple(TraceQuantity(name=n, value=v, units=u, basis=b) for n, v, u, b in values),
        checks=checks,
        code_usage=usage,
        status="DRAFT_TRANSFER_SUBCHECKS_PASS" if passed else "REVISE_SECTION",
        summary=(
            "Draft bearing/straight continued-bar subchecks pass. Not complete column, connection "
            "or foundation design; read the external drawing prerequisites."
            if passed
            else "REVISE SECTION — one or more bearing/continued-bar subchecks fail. "
            "No connection approval; revise explicit facts and rerun all affected calculations."
        ),
        warnings=(DRAFT_NOTICE,) + ((usage.warning,) if usage.warning else ()),
        limitations=(
            "Concentric axial compression, centred rectangular column and uniform unbundled "
            "straight deformed bars continuous into the pad ONLY. No moment, lateral/uplift "
            "action, separate dowels, laps, hooks/bends, mechanical anchors, pedestal or seismic "
            "connection approval. All bars must meet the entered embedment, not an average.",
            "The centred square pad must cover the entire column footprint; neither geometry "
            "nor bearing enhancement is assumed. Both supported and supporting concrete bearing "
            "are checked; NO supporting-area "
            "enhancement is credited. Minimum interface area/count remain required when "
            "concrete bearing alone suffices. Compression steel uses sourced 0.67 fy, not "
            "the biaxial Puz steel coefficient or a tension-yield capacity.",
            "Straight compression development uses full nominal fy/1.15, never a reduced "
            "stress from excess-force/Pu or assumed arriving column force sharing. This is "
            "conservative and may fail examples that rely on reduced stress or bent anchorage.",
            "Actual layout, continuity, cover/clearance around bottom mats, tie restraint and "
            "drawing validity are EXTERNAL prerequisites, not verified by a checkbox/reference. "
            "The depth bound alone does not prove bars fit the drawing. No column cage, splice "
            "confinement, durability/serviceability or construction/BBS layout is designed.",
            "This is not a combined pad/connection approval. Soil, settlement, pad flexure/shear "
            "and building reactions are not recalculated here. If copied load/material/geometry "
            "changes, rerun the pad and every affected check independently.",
            "Public-source numeric records remain UNVERIFIED; no controlled-current-edition, "
            "scan-image or licensed-engineer verification is claimed.",
        ),
    )
    return FootingTransferRun(result=result, result_hash=content_hash(result))
