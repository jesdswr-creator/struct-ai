"""Service-owned desktop form contracts; no Qt, defaults or new design maths. Units: suffixes."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Any, Literal

from pydantic import BaseModel

from struct_ai.design.beam_check_models import (
    BeamShearTorsionInput,
    CoverSpacingInput,
    DeflectionCheckInput,
    DevelopmentLengthInput,
)
from struct_ai.design.beam_models import BeamFlexureAssessmentInput, BeamFlexureDesignInput
from struct_ai.design.column_models import ColumnAssessmentInput
from struct_ai.design.ductile_models import DuctileBeamInput, DuctileColumnInput, DuctileJointInput
from struct_ai.design.footing_models import SquareFootingInput
from struct_ai.design.footing_transfer_models import FootingTransferInput
from struct_ai.exceptions import InputOutOfRange


@dataclass(frozen=True)
class SectionTool:
    """An implemented operation, not a promised building capability. Units: description."""

    id: str
    title: str
    description: str
    milestone: str
    page: Literal["Beams", "Columns"]


TOOLS = (
    SectionTool(
        "flexure_design",
        "Flexure · size continuous steel",
        "Rectangular, doubly reinforced and T/L section sizing under one supplied factored "
        "moment. Continuous areas only, not selected bars or a building design.",
        "M1 DRAFT",
        "Beams",
    ),
    SectionTool(
        "flexure_assessment",
        "Flexure · assess supplied steel",
        "Check explicitly supplied top/bottom steel areas and one bending direction using "
        "the same strain-compatible section service.",
        "M1 DRAFT",
        "Beams",
    ),
    SectionTool(
        "shear_torsion",
        "Shear & torsion",
        "One non-earthquake station in a caller-classified frame beam: Table 19/20 shear, "
        "supplied stirrups and restricted rectangular torsion. Slabs/strips, wall coupling "
        "beams and earthquake actions are refused. Not full-member approval.",
        "M2 SCOPED DRAFT",
        "Beams",
    ),
    SectionTool(
        "development_length",
        "Development length",
        "Straight development length for manually confirmed uncoated deformed bars, from "
        "supplied stress/state/bundle. Coated, other and unknown bars refuse; no lap, hook, "
        "support extension or seismic joint detailing.",
        "M2 SCOPED DRAFT",
        "Beams",
    ),
    SectionTool(
        "cover_spacing",
        "Cover & clear spacing",
        "Base exposure cover and minimum clear spacings only. Fire cover and maximum "
        "crack-spacing requests remain blocked by missing code data.",
        "M2 SCOPED DRAFT",
        "Beams",
    ),
    SectionTool(
        "deflection_limits",
        "Supplied deflection limits",
        "Compare documented externally calculated service deflections with limits. "
        "This does not calculate deflections; the chart method remains blocked.",
        "M2 SCOPED DRAFT",
        "Beams",
    ),
    SectionTool(
        "column_interaction",
        "Column · P-M and biaxial assessment",
        "Supplied short rectangular column and symmetric perimeter cage: strain-compatible "
        "P-M curves, minimum eccentricity and IS 456 load-contour checks. No frame stability, "
        "ties, shear, ductile detailing or automatic bar selection.",
        "M3 SCOPED DRAFT",
        "Columns",
    ),
    SectionTool(
        "ductile_beam",
        "Ductile beam · supplied subchecks",
        "IS 13920:2016 + Amendments 1/2 draft: material, longitudinal, link-only "
        "capacity-shear and 7.6 confinement subchecks. External strengths/actions and "
        "core/link layout required. NOT full beam design, anchorage or drawing approval.",
        "M4 COMPONENT DRAFT",
        "Beams",
    ),
    SectionTool(
        "ductile_column",
        "Column · confinement subchecks",
        "Rectangular column transverse checks using external core/layout h, seismic "
        "actions and shear-area demand. Both single-bar Ash branches, lengths and amended "
        "spacing. NOT full column design, generated shear or a validated cage drawing.",
        "M4 COMPONENT DRAFT",
        "Columns",
    ),
    SectionTool(
        "ductile_joint",
        "Joint · supplied strength & shear",
        "Four-direction SCWB and joint-shear subchecks on EXTERNAL capacities, joint "
        "forces and effective areas. Strict shear equality fails. Automatic joint-width "
        "derivation and complete joint detailing remain unavailable.",
        "M4 COMPONENT DRAFT",
        "Columns",
    ),
    SectionTool(
        "square_footing",
        "Square footing · size pad & bottom steel",
        "Dry soil, centred axial load only. Supply soil-report capacity/basis, column loads/size "
        "and physical materials/limits. The service calculates width, bar count, spacing and "
        "pad checks. Column connection and settlement remain unchecked; NOT complete design.",
        "FOOTING SUBCHECK DRAFT",
        "Columns",
    ),
    SectionTool(
        "footing_transfer",
        "Column→footing · axial transfer",
        "Concentric axial force through column/pad concrete bearing and actual straight continued "
        "column bars. Full-stress anchorage, unenhanced pad bearing and interface minimum. "
        "No dowels, laps, bends, moments or seismic connection approval; NOT complete design.",
        "TRANSFER SUBCHECK DRAFT",
        "Columns",
    ),
)
# These are manual engineering classifications, not facts inferred from geometry or loads.
SHEAR_SCOPE_FIELDS = frozenset({"member_role", "action_scope"})

_MODELS: dict[str, type[BaseModel]] = dict(
    zip(
        (tool.id for tool in TOOLS),
        (
            BeamFlexureDesignInput,
            BeamFlexureAssessmentInput,
            BeamShearTorsionInput,
            DevelopmentLengthInput,
            CoverSpacingInput,
            DeflectionCheckInput,
            ColumnAssessmentInput,
            DuctileBeamInput,
            DuctileColumnInput,
            DuctileJointInput,
            SquareFootingInput,
            FootingTransferInput,
        ),
        strict=True,
    )
)


@dataclass(frozen=True)
class FormNode:
    """Immutable presentation metadata derived from the actual strict schema. Units: label."""

    path: str
    label: str
    kind: Literal["object", "number", "integer", "text", "choice", "boolean", "constant"]
    hint: str = ""
    nullable: bool = False
    constant: Any = None
    choices: tuple[str, ...] = ()
    children: tuple[FormNode, ...] = ()
    active_when: tuple[str, tuple[str, ...]] | None = None


FOOTING_LABELS = {
    "column": "Column size & checked reactions",
    "soil": "Soil report",
    "provision": "Materials & site limits",
    "width_x_mm": "Column size X (mm)",
    "depth_y_mm": "Column size Y (mm)",
    "service_compression_kn": "Service axial reaction (kN)",
    "factored_compression_kn": "Factored design axial reaction (kN)",
    "reaction_reference": "Checked load calculation reference",
    "allowable_bearing_pressure_kpa": "Allowable soil bearing capacity (kPa)",
    "bearing_basis": "Soil report capacity is…",
    "founding_depth_mm": "Depth below ground to footing base (mm)",
    "dry_soil_unit_weight_kn_m3": "Uniform dry soil / backfill weight (kN/m³)",
    "geotechnical_report_reference": "Soil report reference",
    "thickness_mm": "Proposed footing thickness (mm)",
    "available_square_width_mm": "Available square width on site (mm)",
    "bar_diameter_mm": "Bottom bar diameter (mm)",
    "cover_mm": "Specified concrete cover (mm)",
    "axial_only_dry_isolated_scope_confirmed": "I have checked that this limited scope applies",
}
FOOTING_HINTS = {
    "column": "Use externally checked reactions at the pad top, including supported column "
    "weight. The building solver cannot supply these yet; no load factor is guessed.",
    "soil": "Use the applicable geotechnical report. Capacity and its net/gross basis must "
    "come from it; do not guess soil values.",
    "provision": "Deformed Fe415/Fe500 bars and normal-weight RC only. Thickness and site "
    "limits stay as entered; width, bar count and spacing are calculated.",
    "allowable_bearing_pressure_kpa": "Enter allowable pressure, not ultimate soil strength.",
    "dry_soil_unit_weight_kn_m3": "One uniform unit weight must apply to both the original "
    "overburden and backfill. Different/layered weights require a separate foundation model.",
    "bearing_basis": "Gross includes footing and backfill weights. Net excludes the original "
    "overburden. Select the convention stated by the geotechnical engineer; do not guess.",
    "founding_depth_mm": "Measured to the bottom of the pad, not its top; groundwater excluded.",
    "service_compression_kn": "Unfactored service reaction for soil pressure. Include the "
    "supported column weight, but not the pad/backfill weights calculated here.",
    "factored_compression_kn": "Separate governing ULS reaction from checked analysis. No "
    "automatic multiplier is applied to the service load or soil capacity.",
    "cover_mm": "Use the specified project cover. The minimum check is not a durability review.",
    "thickness_mm": "This limited tool supports 300-1000 mm, not thin or very thick pad rules.",
    "axial_only_dry_isolated_scope_confirmed": "Review the stated scope. Stop if any excluded "
    "action or site condition applies. Never discard loads or footing interaction to fit the tool.",
}


TRANSFER_LABELS = {
    "column": "Column face & checked reaction",
    "pad": "Supporting pad",
    "bars": "Continued column bars",
    "width_x_mm": "Column size X (mm)",
    "depth_y_mm": "Column size Y (mm)",
    "concrete_grade": "Concrete grade (M20-M40)",
    "factored_compression_kn": "Factored axial compression Pu (kN)",
    "reaction_reference": "Checked reaction calculation reference",
    "square_width_mm": "Actual square pad width (mm)",
    "thickness_mm": "Actual pad thickness (mm)",
    "bottom_cover_mm": "Actual pad bottom cover (mm)",
    "steel_grade": "Column bar grade",
    "diameter_mm": "Uniform continued bar diameter (mm)",
    "count": "Continued bar count",
    "straight_embedment_mm": "Straight embedment into pad (mm)",
    "straight_continuous_axial_scope_confirmed": (
        "I have checked the straight continued-bar axial scope and drawing"
    ),
    "external_drawing_reference": "External drawing / layout check reference",
    "scope": "Limited connection scope",
}
TRANSFER_HINTS = {
    "column": "Supported column facts and the governing POSITIVE factored compression from "
    "checked analysis. No load factor or moment/lateral/uplift action is inferred.",
    "pad": "Actual square pad width, material, full thickness and bottom cover. The centred "
    "pad must cover the full column footprint. Bearing is NOT enhanced for extra pad area.",
    "bars": "One uniform, unbundled, straight deformed bar set that actually continues into the "
    "pad. Enter every bar's actual embedment, not an average or an assumed arriving stress.",
    "straight_continuous_axial_scope_confirmed": "Stop if separate dowels, laps, bends, moments, "
    "lateral/uplift actions, pedestal or seismic connection design apply. A checkbox does not "
    "verify the drawing.",
    "straight_embedment_mm": "Actual straight vertical length below the column base, before any "
    "bend. No hook/90-degree tail credit is taken.",
}

LABELS = {
    "confinement": "Beam 7.6 · EXTERNAL core and link layout",
    "core_outer_width_mm": "Core OUTER width (mm)",
    "core_outer_depth_mm": "Core OUTER depth (mm)",
    "uniform_link_bar_diameter_matches_links_declared": (
        "All confinement bars use the entered link diameter · externally confirmed"
    ),
    "component_scope": "Limited component scope — not complete design",
    "longitudinal_steel": "Longitudinal steel · external test evidence",
    "transverse_steel": "Transverse steel · external test evidence",
    "actual_proof_stress_n_mm2": "Measured proof stress (N/mm²)",
    "actual_ultimate_stress_n_mm2": "Measured ultimate stress (N/mm²)",
    "end_a_bars": "End A · supplied uniform face bars",
    "end_b_bars": "End B · supplied uniform face bars",
    "minimum_bars_along_span": "Minimum counts anywhere along span · same face diameters",
    "maximum_bars_along_span": "Maximum counts anywhere along span · same face diameters",
    "actions": "External nominal end strengths and action envelopes",
    "links": "Supplied transverse links · no automatic bar selection",
    "minimum_effective_depth_mm": "Minimum effective depth over faces / stations (mm)",
    "maximum_effective_depth_mm": "Maximum effective depth over faces / stations (mm)",
    "effective_link_dimension_mm": "EXTERNAL effective confinement dimension h (mm)",
    "external_link_layout_reference": "External link-layout / h determination reference",
    "external_shear_required_single_link_bar_area_mm2": (
        "EXTERNAL shear-required ONE-bar area (mm²)"
    ),
    "request_effective_link_h_derivation": "Request automatic link h — currently BLOCKED",
    "request_effective_width_derivation": "Request automatic joint width — currently BLOCKED",
    "effective_joint_area_x_mm2": "EXTERNAL effective joint area for X shear (mm²)",
    "effective_joint_area_y_mm2": "EXTERNAL effective joint area for Y shear (mm²)",
    "joint_shear_tensile_stress_factor": (
        "EXTERNAL joint-shear tensile-stress factor (dimensionless)"
    ),
    "x_positive": "X+ shaking · external nominal capacities and joint shear",
    "x_negative": "X- shaking · external nominal capacities and joint shear",
    "y_positive": "Y+ shaking · external nominal capacities and joint shear",
    "y_negative": "Y- shaking · external nominal capacities and joint shear",
    "column_above_min_capacity_kn_m": "Column above · least nominal capacity (kN·m)",
    "column_below_min_capacity_kn_m": "Column below · least nominal capacity (kN·m)",
    "beam_left_nominal_capacity_kn_m": "Beam left · nominal capacity (kN·m; 0 if absent)",
    "beam_right_nominal_capacity_kn_m": "Beam right · nominal capacity (kN·m; 0 if absent)",
    "calculation_label": "Calculation / member reference",
    "source_basis": "Code-data basis",
    "acknowledge_unverified": "I acknowledge all code data is UNVERIFIED",
    "member_role": "Member role · classify manually",
    "action_scope": "Contents of supplied actions · classify manually",
    "geometry": "Section geometry",
    "materials": "Materials and curve",
    "flange": "Flange participation",
    "flexure": "Supplied longitudinal section / equivalent flexure",
    "reinforcement": "Supplied physical layer areas",
    "stirrups": "Supplied vertical stirrups",
    "torsion_geometry": "Closed torsion-cage geometry",
    "side_faces": "Additional side-face steel",
    "web_width_mm": "Web width b (mm)",
    "overall_depth_mm": "Overall depth D (mm)",
    "top_centroid_from_top_mm": "Top-layer centroid from top (mm)",
    "bottom_centroid_from_bottom_mm": "Bottom-layer centroid from bottom (mm)",
    "fck_n_mm2": "Concrete strength fck (N/mm²)",
    "factored_moment_kn_m": "Signed factored moment (kN·m)",
    "factored_shear_kn": "Signed factored shear (kN)",
    "factored_torsion_kn_m": "Signed factored torsion (kN·m)",
    "axial_force_kn": "Axial force (kN) — only explicit zero supported",
    "top_mm2": "Top-layer area (mm²)",
    "bottom_mm2": "Bottom-layer area (mm²)",
    "nominal_cover_to_outermost_steel_mm": "Cover to outermost steel, including links (mm)",
    "minimum_vertical_clear_mm": "Minimum vertical clear distance (mm)",
    "design_bar_stress_n_mm2": "Supplied design bar stress (N/mm²)",
    "bar_surface_condition": "Bar surface condition · confirm from project documents",
    "external_calculation_reference": "External deflection calculation reference",
    "cage": "Supplied symmetric column cage",
    "arrangement": "Cage arrangement — select explicitly",
    "alternate_bar_diameter_mm": "Alternate-position bar diameter (mm)",
    "lengths": "External column lengths and restraints",
    "width_x_mm": "Section width along x (mm)",
    "depth_y_mm": "Section depth along y (mm)",
    "factored_compression_kn": "Factored compression Pu (kN; positive)",
    "factored_moment_x_kn_m": "Signed Mx (kN·m; positive compresses +y face)",
    "factored_moment_y_kn_m": "Signed My (kN·m; positive compresses +x face)",
    "bars_per_width_face": "Bars on EACH width face, including corners",
    "bars_per_depth_face": "Bars on EACH depth face, including corners",
    "effective_length_for_x_bending_mm": "Effective length for X bending (mm)",
    "effective_length_for_y_bending_mm": "Effective length for Y bending (mm)",
    "request_fire_check": "Request fire cover — currently BLOCKED",
    "request_maximum_crack_spacing_check": "Request maximum crack spacing — currently BLOCKED",
}
HINTS = {
    "confinement": (
        "One uniform supplied core/layout at both beam ends. All values and confirmations are "
        "manual-only. No core dimension, effective h, cross-tie engagement or drawing is inferred."
    ),
    "uniform_link_bar_diameter_matches_links_declared": (
        "Required for this limited model: every hoop and cross-tie uses links.diameter_mm. "
        "Confinement credits ONE bar, never the sum of effective shear legs."
    ),
    "provided_close_length_a_mm": (
        "Same end region must meet both 6.3.5 close-zone and 7.6 special-confinement lengths."
    ),
    "provided_close_length_b_mm": (
        "Same end region must meet both 6.3.5 close-zone and 7.6 special-confinement lengths."
    ),
    "minimum_effective_depth_mm": (
        "Externally established minimum; used conservatively for shear and spacing."
    ),
    "maximum_effective_depth_mm": (
        "Externally established maximum; used for required close-zone length, not minimum d."
    ),
    "minimum_bars_along_span": (
        "Counts must be lower bounds at every station, not merely midspan. One diameter per "
        "face throughout."
    ),
    "maximum_bars_along_span": (
        "Counts must bound every station and both ends. No max reinforcement is inferred from"
        " end sections alone."
    ),
    "material_test_reference": (
        "Identify the actual external tensile-test record. Grade alone does not prove ductility."
    ),
    "capacity_basis": (
        "Manual external nominal IS456 strengths. Never use applied moments or reduced "
        "inner-domain capacity to generate capacity-design demand."
    ),
    "linear_shear_envelope_anywhere_kn": (
        "External maximum over ALL stations/load cases; cannot be less than either end envelope."
    ),
    "remaining_spacing_mm": (
        "Explicit None only if provided close end regions meet/overlap; otherwise supply a spacing."
    ),
    "ordinary_spacing_mm": (
        "Explicit None only if supplied special end regions meet/overlap; a required "
        "full-height region cannot leave a gap."
    ),
    "effective_link_dimension_mm": (
        "Manual external layout input, NOT average bar pitch. For a lone hoop, this software "
        "requires h to equal the larger outer core dimension. Amended Figure 10 measurement "
        "points need independent review; cross-tie topology is not verified."
    ),
    "external_shear_required_single_link_bar_area_mm2": (
        "Manual external shear design must cover ALL selected spacings; supply ONE-bar area, "
        "not summed legs. No column shear is calculated here."
    ),
    "provided_footing_extension_mm": (
        "Supply a value only for a column terminating in a footing; otherwise explicitly "
        "choose None. This does not design the footing."
    ),
    "confinement_classification": (
        "Manual external classification, not merely a count of framing beams; the declared "
        "faces must actually be confined."
    ),
    "effective_joint_area_x_mm2": (
        "Manual EXTERNAL effective area; no automatic width formula is assumed. A "
        "supplied-area check does not validate its derivation."
    ),
    "effective_joint_area_y_mm2": (
        "Manual EXTERNAL effective area for the other direction; not automatically copied from X."
    ),
    "column_above_min_capacity_kn_m": (
        "Manual least value across ALL factored axial combinations, for this shaking sense. "
        "Not a zero-Pu fallback."
    ),
    "column_below_min_capacity_kn_m": (
        "Manual least value across ALL factored axial combinations, for this shaking sense. "
        "Separate minima may be conservative."
    ),
    "joint_shear_tensile_stress_factor": (
        "Manual basis of the EXTERNALLY calculated shear. Must match sourced overstrength; "
        "force is NOT factored again here."
    ),
    "cage": (
        "Uniform: one diameter. Alternating: primary bars at every corner and even-index "
        "position, alternate bars at odd-index positions along each face; BOTH face counts "
        "must be odd. Positions are equally spaced. No bar placement is inferred from a PDF. "
        "Check the returned bar coordinates/areas in Trace. Offsets are not nominal cover."
    ),
    "arrangement": "Choose the physical bar pattern manually; no equivalent diameter is used.",
    "alternate_bar_diameter_mm": (
        "Required only for the alternating arrangement; distinct from the primary diameter."
    ),
    "centroid_from_x_face_mm": "Bar-centre offset from EACH x face, not cover to links.",
    "centroid_from_y_face_mm": "Bar-centre offset from EACH y face, not cover to links.",
    "effective_length_reference": (
        "Identify the external effective-length calculation; no k factor is assumed."
    ),
    "unsupported_length_mm": "Clear length between restraints, not the effective buckling length.",
    "factored_compression_kn": (
        "No tension-member design. Minimum eccentricity is always considered."
    ),
    "source_basis": (
        "Only source documents/amendments available and explicitly identified for this result are "
        "used. Unavailable or unidentified amendment sheets are not considered; current-code "
        "compliance is not established."
    ),
    "bar_surface_condition": (
        "Inspect the project documents and manually confirm UNCOATED. Coated, other, unknown, "
        "or unclassified bars are refused. This declaration does not verify the actual bars."
    ),
    "acknowledge_unverified": "Select Yes explicitly. A passing result is not code verification.",
    "member_role": (
        "The user classifies the actual member; the app cannot infer or verify its role. "
        "Slabs/strips, shear-wall coupling beams and unknown/other members are refused."
    ),
    "action_scope": (
        "The user classifies the supplied actions. Earthquake or unknown action content is "
        "refused; even a gravity-only case may require separate seismic/system design."
    ),
    "top_centroid_from_top_mm": "Reinforcement centroid offset, NOT nominal cover.",
    "bottom_centroid_from_bottom_mm": "Reinforcement centroid offset, NOT nominal cover.",
    "factored_moment_kn_m": "Positive: top compression / bottom tension. Negative reverses faces.",
    "axial_force_kn": "No assumed zero: enter it explicitly. Nonzero axial action is unsupported.",
    "fck_n_mm2": "M2 shear uses discrete sourced grades; do not infer grade interpolation.",
    "steel_curve": "The representative cold-worked curve is not a default TMT/product curve.",
    "flange": "Choose None for a rectangle, or Supplied and declare every flange assumption.",
    "zero_moment_distance_mm": "Supply the distance between zero moments, not an unlabelled span.",
    "torsion_geometry": (
        "None is required when torsion is zero. Nonzero torsion needs a closed cage."
    ),
    "corner_bar_width_mm": "Between corner-bar centrelines; not the stirrup centreline width.",
    "side_faces": "Additional areas; do not include principal top/bottom steel again.",
    "minimum_vertical_clear_mm": (
        "None for one row. An explicit value is required for multiple rows."
    ),
    "method": "Fixed/selected method is shown explicitly; unavailable chart routes are refused.",
    "effective_span_mm": (
        "Externally established serviceability span; no analysis is performed here."
    ),
    "final_all_effects_deflection_mm": (
        "Externally calculated, including all stated long-term effects."
    ),
    "after_partitions_finishes_deflection_mm": (
        "Increment after partitions/finishes, not total deflection."
    ),
    "external_calculation_reference": "Identify the independent calculation, not a guessed value.",
}
SURFACE_CONDITION_LABELS = {
    "UNCOATED": "Uncoated · manually confirm from project documents",
    "COATED": "Coated · BLOCKED",
    "OTHER": "Other surface condition · BLOCKED",
    "UNKNOWN": "Unknown / not confirmed · BLOCKED",
}

CHOICE_LABELS = {
    "FRAME_BEAM": "Frame beam · caller-declared",
    "SOLID_SLAB_OR_SLAB_STRIP": "Slab / strip · BLOCKED",
    "SHEAR_WALL_COUPLING_BEAM": "Wall coupling beam · BLOCKED",
    "OTHER_OR_UNKNOWN": "Other / unknown · BLOCKED",
    "NON_SEISMIC_ONLY": "No earthquake · caller-declared",
    "INCLUDES_EARTHQUAKE": "Earthquake actions · BLOCKED",
    "UNKNOWN": "Unknown action · BLOCKED",
    "GROSS_ALLOWABLE": "Gross allowable pressure",
    "NET_ALLOWABLE": "Net allowable pressure",
    "SQUARE_UNIFORM_PAD_CENTERED_COLUMN_NO_MOMENT_SHEAR_UPLIFT_OR_GROUNDWATER": (
        "Uniform square RC pad on a level, dry site; one soil/backfill unit weight. "
        "Centred column only. No moments, horizontal/uplift loads, surcharge, groundwater, "
        "pedestal or interacting footings. Not seismic foundation design."
    ),
    "confinement": "Beam 7.6 · EXTERNAL core and link layout",
    "core_outer_width_mm": "Core OUTER width (mm)",
    "core_outer_depth_mm": "Core OUTER depth (mm)",
    "uniform_link_bar_diameter_matches_links_declared": (
        "All confinement bars use the entered link diameter · externally confirmed"
    ),
    "IS13920_2016_AMENDMENTS_1_2_DRAFT": "IS 13920:2016 + Amd 1/2 · draft",
    "SUPPLIED_COMPONENT_SUBCHECKS_ONLY": "Supplied component subchecks ONLY · not complete M4",
    "UNIFORM_RECTANGLE_CENTERED_SUPPORTS_NO_TORSION": (
        "Uniform rectangle · centred supports at least as wide · no torsion"
    ),
    "UNFACTORED_SIMPLY_SUPPORTED_END_REACTIONS": (
        "Unfactored simply-supported dead / live reactions"
    ),
    "NOMINAL_IS456_CAPACITIES_NOT_REDUCED_DOMAIN": (
        "External nominal IS456 capacities · NOT reduced-domain values"
    ),
    "EXTERNALLY_ESTABLISHED_7_6_1_C_2_H_NOT_DERIVED": (
        "External 7.6.1(c)(2) h · NOT derived by this app"
    ),
    "CENTERED_BEAMS_NOT_WIDER_THAN_RECTANGULAR_COLUMN": (
        "Centred narrow beams · rectangular column · supplied joint areas"
    ),
    "FOUR_FACES": "Four confined faces (external)",
    "THREE_FACES": "Three confined faces (external)",
    "OTHER": "Other class (external)",
    "SYMMETRIC_RECTANGULAR_PERIMETER": "Uniform diameter · symmetric perimeter",
    "SYMMETRIC_ALTERNATING_PERIMETER": "Alternating diameters · odd face counts",
    "PUBLIC_TEACHING_DRAFT": "Public teaching draft · UNVERIFIED",
    "CURRENT_AMENDED_CODE": "Current amended code · BLOCKED",
    "REPRESENTATIVE_COLD_WORKED": "Representative cold-worked steel (only implemented curve)",
    "CONTINUOUS_STRAIN_COMPATIBILITY": "Continuous strain compatibility",
    "STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR": ("Direct strain curve · fail on nonconvexity"),
    "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR": (
        "Conservative inner domain · reduced capacity"
    ),
    "FACTORED_ULS": "Supplied factored ULS actions",
    "SERVICE_UNFACTORED": "Supplied unfactored service actions",
    "SINGLE_ONLY": "Singly reinforced only; refuse overload",
    "ALLOW_COMPRESSION_STEEL": "Allow continuous compression-steel sizing",
    "UNIFORM_NO_AXIAL_NO_ENHANCEMENT_NO_CURTAILMENT": (
        "Uniform section · no axial action, support enhancement or curtailment"
    ),
    "BASE_COVER_AND_MINIMUM_CLEAR_SPACING_ONLY": "Base cover and minimum clear spacing ONLY",
    "SUPPLIED_FINAL_DEFLECTIONS": "Documented external final deflections",
    "SPAN_DEPTH_CHARTS": "Span/depth charts · BLOCKED",
    "AS_CAST_SUPPORTS": "As-cast support reference level",
    "DEFORMED_IS1786": "Declared deformed bar to IS 1786",
    "UNCOATED": "Uncoated · manually confirmed",
    "COATED": "Coated · BLOCKED",
}


def choice_label(value: str, *, tool_id: str | None = None, field_path: str | None = None) -> str:
    """Translate identifiers for display, not numerical interpretation. Units: unchanged."""
    if tool_id == "development_length" and field_path == "bar_surface_condition":
        return SURFACE_CONDITION_LABELS.get(value, value.replace("_", " ").capitalize())
    return CHOICE_LABELS.get(value, value.replace("_", " ").capitalize() if "_" in value else value)


def field_label(name: str) -> str:
    """Supply readable field units without introducing engineering values. Units: suffixes."""
    if name in LABELS:
        return LABELS[name]
    for suffix, unit in (
        ("_kpa", "kPa"),
        ("_kn_m3", "kN/m³"),
        ("_n_mm2", "N/mm²"),
        ("_mm2_per_m", "mm²/m"),
        ("_mm2", "mm²"),
        ("_kn_m", "kN·m"),
        ("_kn", "kN"),
        ("_mm", "mm"),
        ("_percent", "%"),
        ("_degrees", "degree"),
    ):
        if name.endswith(suffix):
            return name[: -len(suffix)].replace("_", " ").capitalize() + f" ({unit})"
    return name.replace("_", " ").capitalize()


def tool_model(tool_id: str) -> type[BaseModel]:
    """Reject unknown tools, never substitute a default. Units: none."""
    if not isinstance(tool_id, str) or tool_id not in _MODELS:
        raise InputOutOfRange(
            "Choose an implemented section calculation.",
            clause="DESKTOP TOOL CONTRACT",
            value=tool_id,
            limit=tuple(_MODELS),
        )
    return _MODELS[tool_id]


def presentation_schema(tool_id: str) -> dict[str, Any]:
    """Expand actual schemas into conditionally visible fields, NEVER a second validator.

    A discriminated object union is supported only when shared fields have identical
    scalar contracts. Branch-only fields retain an explicit activation condition.
    Validation always returns to the original Pydantic model. Units: schema labels.
    """
    schema = tool_model(tool_id).model_json_schema()
    definitions = schema.get("$defs", {})

    def expand(raw: dict[str, Any], path: str) -> dict[str, Any]:
        if "$ref" in raw:
            raw = definitions[raw["$ref"].rsplit("/", 1)[-1]]
        if "anyOf" in raw:
            return raw | {"anyOf": [expand(item, path) for item in raw["anyOf"]]}
        if "discriminator" in raw:
            discriminator = raw["discriminator"]["propertyName"]
            branches = [expand(item, path) for item in raw["oneOf"]]
            tags = tuple(branch["properties"][discriminator]["const"] for branch in branches)
            properties: dict[str, Any] = {}
            membership: dict[str, list[str]] = {}
            for tag, branch in zip(tags, branches, strict=True):
                if branch["type"] != "object":
                    raise NotImplementedError(f"Non-object discriminated form union at {path}")
                for key, value in branch["properties"].items():
                    membership.setdefault(key, []).append(tag)
                    if key == discriminator:
                        properties[key] = {"type": "string", "enum": list(tags)}
                    elif key in properties and properties[key] != value:
                        raise NotImplementedError(
                            f"Conflicting form branch contract at {path}.{key}"
                        )
                    else:
                        properties[key] = value
            for key, members in membership.items():
                if len(members) != len(tags):
                    properties[key] = properties[key] | {
                        "x-form-active-when": (f"{path}.{discriminator}", tuple(members))
                    }
            return {"type": "object", "properties": properties}
        if raw.get("type") == "object":
            return {key: value for key, value in raw.items() if key != "$defs"} | {
                "properties": {
                    key: expand(value, f"{path}.{key}" if path else key)
                    for key, value in raw["properties"].items()
                }
            }
        return dict(raw)

    return expand(schema, "")


@lru_cache(maxsize=len(TOOLS))
def definition(tool_id: str) -> FormNode:
    """
    Derive form structure from the engine model, not a second input specification. Units:
    labels.
    """
    schema = presentation_schema(tool_id)

    def build(raw: dict[str, Any], path: str, name: str) -> FormNode:
        nullable = False
        if "anyOf" in raw:
            nonnull = [item for item in raw["anyOf"] if item.get("type") != "null"]
            if len(nonnull) != 1:
                raise NotImplementedError(f"Unsupported desktop schema union at {path}")
            nullable = len(nonnull) != len(raw["anyOf"])
            raw = nonnull[0]
            # New runs must choose a surface; None is reserved for pre-safeguard history.
            if tool_id == "development_length" and name == "bar_surface_condition":
                nullable = False
        common = {
            "path": path,
            "label": (
                "Primary / corner bar diameter (mm)"
                if tool_id == "column_interaction" and name == "bar_diameter_mm"
                else FOOTING_LABELS.get(name, field_label(name))
                if tool_id == "square_footing"
                else TRANSFER_LABELS.get(name, field_label(name))
                if tool_id == "footing_transfer"
                else field_label(name)
            ),
            "hint": (
                "Select manually: direct mode fails on detected raw nonconvexity; conservative "
                "mode restricts capacity using an inner domain and the same-Pu raw root. "
                "This is an extra software restriction, NOT a code factor."
                if tool_id == "column_interaction" and name == "method"
                else (
                    "Explicit draft base IS13920:2016 plus Amendments 1 and 2; "
                    "current-code completeness is NOT established."
                )
                if tool_id.startswith("ductile_") and name == "source_basis"
                else FOOTING_HINTS.get(name, HINTS.get(name, ""))
                if tool_id == "square_footing"
                else TRANSFER_HINTS.get(name, HINTS.get(name, ""))
                if tool_id == "footing_transfer"
                else HINTS.get(name, "")
            ),
            "nullable": nullable,
            "active_when": raw.get("x-form-active-when"),
        }
        if "const" in raw:
            return FormNode(**common, kind="constant", constant=raw["const"])
        if "enum" in raw:
            return FormNode(**common, kind="choice", choices=tuple(raw["enum"]))
        kind = raw["type"]
        if kind == "object":
            properties = raw["properties"]
            # Put the two applicability declarations ahead of the large nested beam form.
            if not path and tool_id == "shear_torsion":
                first = (
                    "calculation_label",
                    "source_basis",
                    "acknowledge_unverified",
                    "operation",
                    "member_role",
                    "action_scope",
                )
                keys = (*first, *(key for key in properties if key not in first))
            else:
                keys = tuple(properties)
            children = tuple(
                build(properties[key], f"{path}.{key}" if path else key, key) for key in keys
            )
            return FormNode(**common, kind="object", children=children)
        if kind not in ("number", "integer", "string", "boolean"):
            raise NotImplementedError(f"Unsupported desktop schema kind {kind} at {path}")
        return FormNode(**common, kind="text" if kind == "string" else kind)

    return build(schema, "", "Explicit section inputs")


def walk(node: FormNode) -> tuple[FormNode, ...]:
    """Flatten metadata only, preserving parent/child order. Units: none."""
    return (node, *(child for item in node.children for child in walk(item)))


def blank_fields(tool_id: str) -> dict[str, str]:
    """
    All editable values start empty, including optional/null and Yes/No choices. Units: labels.
    """
    result: dict[str, str] = {}
    for node in walk(definition(tool_id)):
        if node.nullable:
            result[node.path + "?presence"] = ""
        if node.kind not in ("object", "constant"):
            result[node.path] = ""
    return result


def validate_draft_fields(tool_id: str, fields: Mapping[str, str]) -> dict[str, str]:
    """
    Bound saved draft text without pretending incomplete fields are engineering inputs. Units:
    text.
    """
    allowed = blank_fields(tool_id)
    if not isinstance(fields, Mapping) or set(fields) != set(allowed):
        raise InputOutOfRange(
            "Form fields must match the selected tool; unknown or missing fields were not ignored.",
            clause="DESKTOP FORM STRUCTURE",
            value=list(fields)[:150] if isinstance(fields, Mapping) else type(fields).__name__,
            limit=tuple(allowed),
        )
    for key, value in fields.items():
        if not isinstance(value, str) or len(value) > 2000:
            raise InputOutOfRange(
                f"{key}: draft fields require bounded text.",
                clause="DESKTOP FORM TEXT DOMAIN",
                value={"field": key, "type": type(value).__name__},
                limit="text, at most 2000 characters",
            )
    return dict(fields)


def parse_fields(tool_id: str, fields: Mapping[str, str]) -> dict[str, Any]:
    """
    Parse explicit text; final model/domain validation is still through engine_service. Units:
    labels.
    """
    return _parse_nodes(definition(tool_id), validate_draft_fields(tool_id, fields))


def parse_legacy_shear_history_fields(fields: Mapping[str, str]) -> dict[str, Any]:
    """Parse saved v1 inputs only; member/action classifications must remain blank."""
    checked = validate_draft_fields("shear_torsion", fields)
    added = {key: checked[key] for key in SHEAR_SCOPE_FIELDS}
    if any(added.values()):
        raise InputOutOfRange(
            "A historical shear result cannot attest newly entered member/action scope.",
            clause="SECTION WORKSPACE / HISTORICAL SHEAR SCOPE",
            value=added,
            limit="new scope fields blank with old history, or discard history and rerun",
        )
    current = definition("shear_torsion")
    legacy = replace(current, children=tuple(n for n in current.children if n.path not in added))
    return _parse_nodes(legacy, checked)


def parse_legacy_development_history_fields(fields: Mapping[str, str]) -> dict[str, Any]:
    """Parse pre-safeguard development inputs without assigning a bar-surface condition."""
    checked = validate_draft_fields("development_length", fields)
    surface = checked["bar_surface_condition"]
    if surface:
        raise InputOutOfRange(
            "Historical development-length results cannot receive a new surface classification.",
            clause="SECTION WORKSPACE / HISTORICAL DEVELOPMENT LENGTH",
            value=surface,
            limit="leave the newly added bar-surface field blank; rerun separately for new work",
        )
    current = definition("development_length")
    legacy = replace(
        current,
        children=tuple(node for node in current.children if node.path != "bar_surface_condition"),
    )
    return _parse_nodes(legacy, checked)


def parse_legacy_ductile_beam_fields(fields: Mapping[str, str]) -> dict[str, Any]:
    """Validate only saved v1-result inputs. New scope must remain blank, never filled/defaulted."""
    checked = validate_draft_fields("ductile_beam", fields)
    added = {key: value for key, value in checked.items() if key.startswith("confinement.")}
    if any(added.values()):
        raise InputOutOfRange(
            "A historical beam result cannot describe newly entered confinement data.",
            clause="SECTION WORKSPACE / HISTORICAL BEAM SCOPE",
            value=added,
            limit="new confinement fields blank with old history, or discard history and rerun",
        )
    current = definition("ductile_beam")
    legacy = replace(
        current, children=tuple(n for n in current.children if n.path != "confinement")
    )
    return _parse_nodes(legacy, checked)


def _parse_nodes(root: FormNode, fields: Mapping[str, str]) -> dict[str, Any]:
    """Scalar parsing only; the caller supplies a validated exact current/historical field set."""

    def error(node: FormNode, value: str, requirement: str) -> InputOutOfRange:
        return InputOutOfRange(
            f"{node.label}: {requirement}",
            clause="DESKTOP FORM INPUT (not an IS-code allowance)",
            value={"field": node.path, "entered": value},
            limit=requirement,
        )

    def parse(node: FormNode) -> Any:
        if node.nullable:
            present = fields[node.path + "?presence"]
            if present == "null":
                return None
            if present != "value":
                raise error(node, present, "choose None / not applicable or Supplied explicitly")
        if node.kind == "object":
            return {
                child.path.rsplit(".", 1)[-1]: parse(child)
                for child in node.children
                if child.active_when is None or fields[child.active_when[0]] in child.active_when[1]
            }
        if node.kind == "constant":
            return node.constant
        text = fields[node.path]
        if node.kind == "text":
            if not text.strip():
                raise error(node, text, "enter a nonempty explicit value")
            return text
        if node.kind == "boolean":
            if text not in ("true", "false"):
                raise error(node, text, "select Yes or No explicitly")
            return text == "true"
        if node.kind == "choice":
            if text not in node.choices:
                raise error(node, text, "select one of the listed options")
            return text
        try:
            if node.kind == "integer":
                if not re.fullmatch(r"[+-]?[0-9]+", text.strip()):
                    raise ValueError("integer required")
                return int(text)
            value = float(text)
            if not math.isfinite(value):
                raise ValueError("finite number required")
            return value
        except (ValueError, OverflowError) as exc:
            raise error(node, text, "enter a finite decimal number in the labelled units") from exc

    return parse(root)


def fields_from_input(tool_id: str, payload: Mapping[str, Any]) -> dict[str, str]:
    """
    Encode a previously validated input into editable form text, without calculation. Units:
    source.
    """
    fields = blank_fields(tool_id)

    def fill(node: FormNode, value: Any) -> None:
        if node.nullable:
            fields[node.path + "?presence"] = "null" if value is None else "value"
            if value is None:
                return
        if node.kind == "object":
            for child in node.children:
                key = child.path.rsplit(".", 1)[-1]
                if child.active_when is not None and key not in value:
                    continue  # Only an explicitly inactive branch of an ALREADY validated input.
                if (
                    tool_id == "development_length"
                    and key == "bar_surface_condition"
                    and key not in value
                ):
                    fields[child.path] = ""
                    continue  # Historical input omitted this later-added field; do not classify it.
                fill(child, value[key])
        elif node.kind == "boolean":
            fields[node.path] = "true" if value else "false"
        elif node.kind != "constant":
            fields[node.path] = str(value)

    fill(definition(tool_id), payload)
    return fields
