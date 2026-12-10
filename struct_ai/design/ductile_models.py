"Explicit IS 13920 component contracts; not automatic member or building design. Units: suffixes."

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from struct_ai.checks import CheckResult, FrozenModel, NonEmptyText
from struct_ai.codes.registry import CodeUsageSnapshot, Digest
from struct_ai.design.beam_check_models import TraceQuantity
from struct_ai.serialization import content_hash

# Software domains only; no code/project default is supplied by these types.
Length = Annotated[float, Field(gt=0, le=30_000)]
Dimension = Annotated[float, Field(ge=100, le=3_000)]
Diameter = Annotated[float, Field(ge=1, le=50)]
Area = Annotated[float, Field(gt=0, le=10_000_000)]
Force = Annotated[float, Field(ge=0, le=1_000_000)]
Moment = Annotated[float, Field(ge=0, le=1_000_000)]
PositiveMoment = Annotated[float, Field(gt=0, le=1_000_000)]
ConcreteGrade = Literal["M25", "M30", "M35", "M40"]


class DuctileCheck(CheckResult):
    """Keep strict code comparisons explicit, without epsilon or changed demand/capacity."""

    comparison: Literal["LE", "LT"]

    def satisfies_limit(self) -> bool:
        """Only this new subtype selects a comparator; old payloads retain their exact shape."""
        return (
            self.demand < self.capacity if self.comparison == "LT" else self.demand <= self.capacity
        )


class TestedSteel(FrozenModel):
    """User-supplied material test evidence; grade alone does not prove seismic ductility."""

    grade: Literal["Fe415", "Fe500", "Fe550"]
    actual_proof_stress_n_mm2: Annotated[float, Field(gt=0, le=1_500)]
    actual_ultimate_stress_n_mm2: Annotated[float, Field(gt=0, le=2_000)]
    elongation_percent: Annotated[float, Field(gt=0, le=100)]
    is1786_conformity_declared: bool
    material_test_reference: NonEmptyText


class DuctileInputBase(FrozenModel):
    """Explicit source selection and scope, not current-code approval. Units: labels."""

    calculation_label: NonEmptyText
    source_basis: Literal["IS13920_2016_AMENDMENTS_1_2_DRAFT", "CURRENT_AMENDED_CODE"]
    acknowledge_unverified: bool
    concrete_grade: ConcreteGrade
    component_scope: Literal["SUPPLIED_COMPONENT_SUBCHECKS_ONLY"]

    @model_validator(mode="after")
    def acknowledged(self) -> Self:
        if not self.acknowledge_unverified:
            raise ValueError("Explicit acknowledge_unverified=true is required")
        return self


class BeamDuctileGeometry(FrozenModel):
    """Uniform rectangle; separate conservative depths for strength/spacing and zone length."""

    web_width_mm: Dimension
    overall_depth_mm: Dimension
    minimum_effective_depth_mm: Dimension
    maximum_effective_depth_mm: Dimension
    clear_span_mm: Length
    support_width_a_mm: Dimension
    support_width_b_mm: Dimension
    factored_axial_compression_kn: Force
    scope: Literal["UNIFORM_RECTANGLE_CENTERED_SUPPORTS_NO_TORSION"]

    @model_validator(mode="after")
    def meaningful_depth(self) -> Self:
        if not (
            self.minimum_effective_depth_mm
            <= self.maximum_effective_depth_mm
            < self.overall_depth_mm
        ):
            raise ValueError(
                "Require minimum effective depth <= maximum effective depth < overall depth"
            )
        if self.clear_span_mm <= self.overall_depth_mm:
            raise ValueError("Clear span must exceed overall depth in this software domain")
        return self


class UniformBeamLayers(FrozenModel):
    """Physical full-length/face bar counts, one explicit diameter per face. Units: mm, count."""

    top_count: Annotated[int, Field(ge=1, le=60)]
    top_diameter_mm: Diameter
    bottom_count: Annotated[int, Field(ge=1, le=60)]
    bottom_diameter_mm: Diameter


class BeamEndActions(FrozenModel):
    """External capacities are nominal, not reduced demand values or source-chart guesses."""

    a_sagging_capacity_kn_m: PositiveMoment
    a_hogging_capacity_kn_m: PositiveMoment
    b_sagging_capacity_kn_m: PositiveMoment
    b_hogging_capacity_kn_m: PositiveMoment
    dead_reaction_a_kn: Force
    live_reaction_a_kn: Force
    dead_reaction_b_kn: Force
    live_reaction_b_kn: Force
    linear_shear_envelope_a_kn: Force
    linear_shear_envelope_b_kn: Force
    linear_shear_envelope_anywhere_kn: Force
    all_gravity_loads_downward_declared: bool
    gravity_basis: Literal["UNFACTORED_SIMPLY_SUPPORTED_END_REACTIONS"]
    capacity_basis: Literal["NOMINAL_IS456_CAPACITIES_NOT_REDUCED_DOMAIN"]
    capacities_match_supplied_bars_declared: bool
    external_actions_and_capacity_reference: NonEmptyText

    @model_validator(mode="after")
    def whole_member_envelope(self) -> Self:
        if self.linear_shear_envelope_anywhere_kn < max(
            self.linear_shear_envelope_a_kn, self.linear_shear_envelope_b_kn
        ):
            raise ValueError(
                "Linear all-station shear envelope cannot be smaller than an end envelope"
            )
        return self


class BeamDuctileLinks(FrozenModel):
    """Same closed vertical link throughout; spacings may vary by region. Units: mm."""

    diameter_mm: Diameter
    effective_legs: Annotated[int, Field(ge=2, le=8)]
    end_a_spacing_mm: Length
    end_b_spacing_mm: Length
    remaining_spacing_mm: Length | None
    provided_close_length_a_mm: Length
    provided_close_length_b_mm: Length
    first_link_a_mm: Annotated[float, Field(ge=0, le=3_000)]
    first_link_b_mm: Annotated[float, Field(ge=0, le=3_000)]
    hook_angle_degrees: Annotated[float, Field(gt=0, le=180)]
    hook_tail_mm: Length
    closed_vertical_links_and_core_anchorage_declared: bool


class LegacyDuctileBeamInput(DuctileInputBase):
    """Historical v1 result contract only; fresh service runs require confinement inputs."""

    operation: Literal["DUCTILE_BEAM"]
    geometry: BeamDuctileGeometry
    longitudinal_steel: TestedSteel
    transverse_steel: TestedSteel
    end_a_bars: UniformBeamLayers
    end_b_bars: UniformBeamLayers
    minimum_bars_along_span: UniformBeamLayers
    maximum_bars_along_span: UniformBeamLayers
    bar_count_envelopes_and_uniform_face_diameters_declared: bool
    actions: BeamEndActions
    links: BeamDuctileLinks
    no_splices_or_construction_joints_declared: bool
    potential_hinges_only_at_ends_declared: bool

    @model_validator(mode="after")
    def link_regions_inside_member(self) -> Self:
        if (
            max(self.links.provided_close_length_a_mm, self.links.provided_close_length_b_mm)
            > self.geometry.clear_span_mm
        ):
            raise ValueError("Supplied close-link length cannot exceed the clear span")
        has_remaining = (
            self.links.provided_close_length_a_mm + self.links.provided_close_length_b_mm
            < self.geometry.clear_span_mm
        )
        if has_remaining != (self.links.remaining_spacing_mm is not None):
            raise ValueError(
                "Provide remaining spacing iff the declared end zones leave a gap; otherwise "
                "explicitly use null"
            )
        for face in ("top", "bottom"):
            groups = (
                self.end_a_bars,
                self.end_b_bars,
                self.minimum_bars_along_span,
                self.maximum_bars_along_span,
            )
            if len({getattr(g, face + "_diameter_mm") for g in groups}) != 1:
                raise ValueError(
                    "One diameter per face throughout the beam is required; mixed face bars are "
                    "not represented"
                )
            low, high = (
                getattr(self.minimum_bars_along_span, face + "_count"),
                getattr(self.maximum_bars_along_span, face + "_count"),
            )
            if not all(low <= getattr(g, face + "_count") <= high for g in groups):
                raise ValueError(
                    "Supplied minimum/maximum count envelopes must bound both end sections"
                )
        return self


class BeamConfinementGeometry(FrozenModel):
    """One explicit external layout at both ends; no generated core, h or bar engagements."""

    core_outer_width_mm: Length
    core_outer_depth_mm: Length
    effective_link_dimension_mm: Length
    effective_dimension_basis: Literal["EXTERNALLY_ESTABLISHED_7_6_1_C_2_H_NOT_DERIVED"]
    crossties_or_overlapping_links_present: bool
    request_effective_link_h_derivation: bool
    external_link_layout_reference: NonEmptyText
    all_longitudinal_bars_restrained_and_hooks_anchored_declared: bool
    uniform_link_bar_diameter_matches_links_declared: bool


class DuctileBeamInput(LegacyDuctileBeamInput):
    """Fresh beam subchecks include supplied 7.6 confinement; not complete member design."""

    confinement: BeamConfinementGeometry

    @model_validator(mode="after")
    def physical_confinement_layout(self) -> Self:
        c, g = self.confinement, self.geometry
        if not (
            c.core_outer_width_mm < g.web_width_mm and c.core_outer_depth_mm < g.overall_depth_mm
        ):
            raise ValueError(
                "Beam core outer dimensions must lie strictly inside its gross section"
            )
        if min(c.core_outer_width_mm, c.core_outer_depth_mm, c.effective_link_dimension_mm) <= (
            2 * self.links.diameter_mm
        ):
            raise ValueError("Beam outer link dimensions require two bar diameters and inner space")
        longer = max(c.core_outer_width_mm, c.core_outer_depth_mm)
        if c.effective_link_dimension_mm > longer:
            raise ValueError("Effective beam link h cannot exceed the overall core")
        if not c.crossties_or_overlapping_links_present and c.effective_link_dimension_mm != longer:
            raise ValueError(
                "This software requires a single closed rectangular beam hoop's h to equal its "
                "longer outer core dimension; amended Figure 10 measurements need review"
            )
        return self


class ColumnConfinementGeometry(FrozenModel):
    """Gross/core outer dimensions; effective link h is externally established, not invented."""

    width_x_mm: Dimension
    depth_y_mm: Dimension
    clear_height_mm: Length
    core_outer_width_mm: Length
    core_outer_depth_mm: Length
    effective_link_dimension_mm: Length
    effective_dimension_basis: Literal["EXTERNALLY_ESTABLISHED_7_6_1_C_2_H_NOT_DERIVED"]
    crossties_or_overlapping_links_present: bool
    request_effective_link_h_derivation: bool
    maximum_parallel_leg_spacing_mm: Length
    external_link_layout_reference: NonEmptyText
    all_longitudinal_bars_restrained_and_hooks_anchored_declared: bool

    @model_validator(mode="after")
    def physical_core(self) -> Self:
        if not (
            self.core_outer_width_mm < self.width_x_mm
            and self.core_outer_depth_mm < self.depth_y_mm
        ):
            raise ValueError("Core dimensions must be strictly inside the gross rectangle")
        if self.clear_height_mm <= max(self.width_x_mm, self.depth_y_mm):
            raise ValueError(
                "This software domain requires clear height above both lateral dimensions"
            )
        if self.effective_link_dimension_mm > max(
            self.core_outer_width_mm, self.core_outer_depth_mm
        ):
            raise ValueError("Effective link dimension cannot exceed the overall core")
        if self.maximum_parallel_leg_spacing_mm > max(
            self.core_outer_width_mm, self.core_outer_depth_mm
        ):
            raise ValueError("Parallel-leg spacing cannot exceed the overall core")
        if (
            not self.crossties_or_overlapping_links_present
            and self.effective_link_dimension_mm
            != max(self.core_outer_width_mm, self.core_outer_depth_mm)
        ):
            raise ValueError(
                "This software requires a single closed rectangular hoop's h to equal its longer "
                "outer core dimension; amended Figure 10 measurements need review"
            )
        return self


class ColumnDuctileLinks(FrozenModel):
    """One declared hoop diameter; effective h/cross-tie topology is NOT generated. Units: mm."""

    diameter_mm: Diameter
    special_spacing_mm: Length
    ordinary_spacing_mm: Length | None
    special_length_bottom_mm: Length
    special_length_top_mm: Length
    hook_angle_degrees: Annotated[float, Field(gt=0, le=180)]
    hook_tail_mm: Length
    external_shear_required_single_link_bar_area_mm2: Annotated[float, Field(ge=0, le=100_000)]
    shear_checked_at_all_selected_spacings_declared: bool
    external_shear_design_reference: NonEmptyText
    no_construction_joints_in_special_zones_declared: bool


class DuctileColumnInput(DuctileInputBase):
    """Rectangular lateral-resisting column subchecks; not P-M, shear or full detailing design."""

    operation: Literal["DUCTILE_COLUMN"]
    geometry: ColumnConfinementGeometry
    transverse_steel: TestedSteel
    links: ColumnDuctileLinks
    largest_beam_longitudinal_bar_mm: Diameter
    smallest_column_longitudinal_bar_mm: Diameter
    largest_column_longitudinal_bar_mm: Diameter
    seismic_axial_compression_envelope_kn: Force
    external_seismic_action_reference: NonEmptyText
    inflection_within_middle_half_all_cases_declared: bool
    significant_stiffness_variation_present: bool
    supported_or_supporting_discontinued_stiff_member: bool
    terminates_in_footing: bool
    provided_footing_extension_mm: Length | None
    all_splices_absent_declared: bool

    @model_validator(mode="after")
    def physical_ranges(self) -> Self:
        if self.smallest_column_longitudinal_bar_mm > self.largest_column_longitudinal_bar_mm:
            raise ValueError("Smallest supplied longitudinal diameter exceeds largest")
        if (
            max(self.links.special_length_bottom_mm, self.links.special_length_top_mm)
            > self.geometry.clear_height_mm
        ):
            raise ValueError("Special end length cannot exceed clear height")
        has_ordinary = (
            self.links.special_length_bottom_mm + self.links.special_length_top_mm
            < self.geometry.clear_height_mm
        )
        if has_ordinary != (self.links.ordinary_spacing_mm is not None):
            raise ValueError(
                "Provide ordinary spacing iff declared special end zones leave a gap; "
                "otherwise explicitly use null"
            )
        if self.terminates_in_footing != (self.provided_footing_extension_mm is not None):
            raise ValueError(
                "Provide explicit footing extension only when the column terminates in a footing"
            )
        if (
            min(
                self.geometry.core_outer_width_mm,
                self.geometry.core_outer_depth_mm,
                self.geometry.effective_link_dimension_mm,
            )
            <= 2 * self.links.diameter_mm
        ):
            raise ValueError(
                "Outer link dimensions must accommodate two bar diameters and a positive "
                "inner space"
            )
        return self


class JointDirection(FrozenModel):
    """A signed shaking case with EXTERNAL nominal capacities/overstrength joint shear."""

    column_above_min_capacity_kn_m: PositiveMoment
    column_below_min_capacity_kn_m: PositiveMoment
    beam_left_nominal_capacity_kn_m: Moment
    beam_right_nominal_capacity_kn_m: Moment
    horizontal_joint_shear_kn: Annotated[float, Field(ge=-1_000_000, le=1_000_000)]

    @model_validator(mode="after")
    def at_least_one_beam(self) -> Self:
        if self.beam_left_nominal_capacity_kn_m + self.beam_right_nominal_capacity_kn_m <= 0:
            raise ValueError(
                "Each checked principal direction requires a nonzero beam capacity sum"
            )
        return self


class DuctileJointInput(DuctileInputBase):
    """Four external shaking cases; no roof waiver, automatic reassignment or joint-width guess."""

    operation: Literal["DUCTILE_JOINT"]
    joint_scope: Literal["CENTERED_BEAMS_NOT_WIDER_THAN_RECTANGULAR_COLUMN"]
    column_width_x_mm: Dimension
    column_depth_y_mm: Dimension
    largest_beam_bar_x_mm: Diameter
    largest_beam_bar_y_mm: Diameter
    effective_joint_area_x_mm2: Area
    effective_joint_area_y_mm2: Area
    confinement_classification: Literal["FOUR_FACES", "THREE_FACES", "OTHER"]
    x_positive: JointDirection
    x_negative: JointDirection
    y_positive: JointDirection
    y_negative: JointDirection
    all_factored_axial_combinations_enveloped_declared: bool
    beam_nominal_capacities_not_reduced_declared: bool
    joint_shear_overstrength_basis_declared: bool
    joint_shear_tensile_stress_factor: Annotated[float, Field(gt=0, le=10)]
    effective_area_and_confinement_classification_declared: bool
    beam_column_opposing_moment_senses_declared: bool
    external_capacity_and_joint_shear_reference: NonEmptyText
    external_effective_area_and_confinement_reference: NonEmptyText
    request_effective_width_derivation: bool

    @model_validator(mode="after")
    def areas_within_gross_column(self) -> Self:
        gross = self.column_width_x_mm * self.column_depth_y_mm
        if max(self.effective_joint_area_x_mm2, self.effective_joint_area_y_mm2) > gross:
            raise ValueError(
                "Effective joint area exceeds gross column area in this narrow-beam software scope"
            )
        present = []
        for positive, negative in (
            (self.x_positive, self.x_negative),
            (self.y_positive, self.y_negative),
        ):
            for side in ("left", "right"):
                a = getattr(positive, f"beam_{side}_nominal_capacity_kn_m") > 0
                b = getattr(negative, f"beam_{side}_nominal_capacity_kn_m") > 0
                if a != b:
                    raise ValueError("Beam presence cannot change between shaking directions")
                present.append(a)
        if self.confinement_classification == "FOUR_FACES" and not all(present):
            raise ValueError(
                "Four-face confinement requires beams on all four faces, plus external "
                "classification"
            )
        if self.confinement_classification == "THREE_FACES" and sum(present) < 3:
            raise ValueError(
                "Three-face confinement requires at least three framing beams, plus external "
                "classification"
            )
        return self


DuctileInput = Annotated[
    DuctileBeamInput | DuctileColumnInput | DuctileJointInput, Field(discriminator="operation")
]


class DuctileResult(FrozenModel):
    """Requested subchecks only; no current-code, full M4 or building approval."""

    kind: Literal["DRAFT_DUCTILE_COMPONENT_CHECKS"]
    analysis_revision: Literal[
        "ductile-amendments-1-2-draft-v1",
        "ductile-beam-confinement-amendments-1-2-draft-v2",
    ]
    engine_version: str
    building_design_available: Literal[False]
    complete_member_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    # The legacy branch is for validated historical results ONLY, never fresh ingress.
    inputs: DuctileInput | LegacyDuctileBeamInput
    quantities: tuple[TraceQuantity, ...]
    checks: tuple[DuctileCheck, ...]
    code_usage: CodeUsageSnapshot
    status: Literal["DRAFT_DUCTILE_SUBCHECKS_PASS", "REVISE_SECTION"]
    warnings: tuple[str, ...]
    limitations: tuple[str, ...]

    @model_validator(mode="after")
    def honest_status(self) -> Self:
        expected_revision = (
            "ductile-beam-confinement-amendments-1-2-draft-v2"
            if isinstance(self.inputs, DuctileBeamInput)
            else "ductile-amendments-1-2-draft-v1"
        )
        if self.analysis_revision != expected_revision:
            raise ValueError("Analysis revision must match the explicit input/scope contract")
        if not self.checks or not self.quantities or not self.limitations:
            raise ValueError("Subchecks require complete trace and explicit limits")
        expected = (
            "DRAFT_DUCTILE_SUBCHECKS_PASS" if all(c.ok for c in self.checks) else "REVISE_SECTION"
        )
        if self.status != expected:
            raise ValueError("Status must agree with EVERY returned check")
        if self.code_usage.warning and self.code_usage.warning not in self.warnings:
            raise ValueError("Missing mandatory actual-use warning")
        if len({q.name for q in self.quantities}) != len(self.quantities):
            raise ValueError("Duplicate trace quantity names")
        if len({c.name for c in self.checks}) != len(self.checks):
            raise ValueError("Duplicate check names")
        return self


class DuctileRun(FrozenModel):
    """Integrity-bound service payload; a hash is not independent engineering verification."""

    result: DuctileResult
    result_hash: Digest

    @model_validator(mode="after")
    def intact_payload(self) -> Self:
        if content_hash(self.result) != self.result_hash:
            raise ValueError("Ductile subcheck hash differs from payload")
        return self
