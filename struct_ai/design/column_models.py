"""Strict rectangular column section contracts; not a frame design. Units: suffixes."""

from __future__ import annotations

import math
from itertools import combinations
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from struct_ai.checks import CheckResult, FrozenModel, NonEmptyText, NonNegative, Positive
from struct_ai.codes.registry import CodeUsageSnapshot, Digest
from struct_ai.design.beam_check_models import TraceQuantity
from struct_ai.design.beam_models import BeamMaterialInput
from struct_ai.serialization import content_hash

Axis = Literal["X", "Y"]
# Software test/transport bounds, not permissions from IS 456.
ColumnLength = Annotated[float, Field(ge=1, le=30_000)]


class ColumnGeometry(FrozenModel):
    """Local x width / y depth; no major-axis inference. Units: mm.

    Positive Mx compresses the +y face; positive My compresses the +x face.
    This explicit section convention is not yet a frame solver's local-axis mapping.
    """

    width_x_mm: Annotated[float, Field(ge=150, le=2_000)]
    depth_y_mm: Annotated[float, Field(ge=150, le=2_000)]


class ColumnCage(FrozenModel):
    """Symmetric uniform perimeter cage; counts include the corners on EACH face. Units: mm.

    Centroid offsets are from their own face, NOT nominal covers. No ties, cover,
    clear-spacing adequacy, lap zone or confinement is inferred from these offsets.
    """

    arrangement: Literal["SYMMETRIC_RECTANGULAR_PERIMETER"]
    bar_diameter_mm: Annotated[float, Field(ge=1, le=50)]
    bars_per_width_face: Annotated[int, Field(ge=2, le=10)]
    bars_per_depth_face: Annotated[int, Field(ge=2, le=10)]
    centroid_from_x_face_mm: ColumnLength
    centroid_from_y_face_mm: ColumnLength
    section_location: Literal["OUTSIDE_LAP_ZONE"]


class AlternatingColumnCage(ColumnCage):
    """Two explicitly placed diameters, not an equivalent uniform cage. Units: mm.

    Primary bars occupy all corners and even-index positions on each face. Alternate
    bars occupy odd-index positions. Both face counts must be odd for reflection
    symmetry; there is no general arbitrary/asymmetric cage capacity in this tool.
    """

    arrangement: Literal["SYMMETRIC_ALTERNATING_PERIMETER"]
    alternate_bar_diameter_mm: Annotated[float, Field(ge=1, le=50)]

    @model_validator(mode="after")
    def distinct_diameters_and_mirrored_positions(self) -> Self:
        """Do not approve an asymmetric cage using symmetric P-M branches. Units: counts, mm."""
        if self.bar_diameter_mm == self.alternate_bar_diameter_mm:
            raise ValueError("Equal diameters require the explicit uniform cage arrangement")
        if self.bars_per_width_face % 2 == 0 or self.bars_per_depth_face % 2 == 0:
            raise ValueError("Alternating cages require odd bar counts on BOTH faces")
        return self


class ColumnLengths(FrozenModel):
    """Externally established lengths; the app does not choose k factors. Units: mm."""

    end_restraint: Literal["LATERALLY_RESTRAINED_BOTH_ENDS"]
    unsupported_length_mm: ColumnLength
    effective_length_for_x_bending_mm: ColumnLength
    effective_length_for_y_bending_mm: ColumnLength
    effective_length_reference: Annotated[str, Field(min_length=1, max_length=1000, pattern=r"\S")]


class ColumnAssessmentInput(FrozenModel):
    """Supplied nonnegative compression and signed factored moments. Units: kN, kN m, mm."""

    operation: Literal["COLUMN_INTERACTION"]
    calculation_label: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    source_basis: Literal["PUBLIC_TEACHING_DRAFT", "CURRENT_AMENDED_CODE"]
    acknowledge_unverified: bool
    method: Literal[
        "STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR",
        "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR",
    ]
    action_basis: Literal["FACTORED_ULS"]
    geometry: ColumnGeometry
    materials: BeamMaterialInput
    cage: Annotated[ColumnCage | AlternatingColumnCage, Field(discriminator="arrangement")]
    lengths: ColumnLengths
    factored_compression_kn: Annotated[float, Field(ge=0, le=100_000)]
    factored_moment_x_kn_m: Annotated[float, Field(ge=-1_000_000, le=1_000_000)]
    factored_moment_y_kn_m: Annotated[float, Field(ge=-1_000_000, le=1_000_000)]

    @model_validator(mode="after")
    def explicit_acknowledgement_and_physical_cage(self) -> Self:
        """Reject bars crossing faces/each other, not code detailing adequacy. Units: mm."""
        if not self.acknowledge_unverified:
            raise ValueError("Explicit acknowledge_unverified=true is required")
        from struct_ai.design.column_cage import perimeter_points

        cage, geometry = self.cage, self.geometry
        if not (
            cage.centroid_from_x_face_mm < geometry.width_x_mm / 2
            and cage.centroid_from_y_face_mm < geometry.depth_y_mm / 2
        ):
            raise ValueError("Each centroid offset must lie before the section centre")
        points = perimeter_points(geometry, cage)
        for bar in points:
            if (
                abs(bar.x_mm) + bar.diameter_mm / 2 >= geometry.width_x_mm / 2
                or abs(bar.y_mm) + bar.diameter_mm / 2 >= geometry.depth_y_mm / 2
            ):
                raise ValueError("Every bar must lie strictly inside ALL section faces")
        for a, b in combinations(points, 2):
            if math.hypot(a.x_mm - b.x_mm, a.y_mm - b.y_mm) <= (a.diameter_mm + b.diameter_mm) / 2:
                raise ValueError(
                    "Every bar pair, including across corners, requires a positive geometric "
                    "clear gap; this is not a code spacing-adequacy check"
                )
        return self


class ColumnBar(FrozenModel):
    """Generated from the declared symmetric cage, no selected reinforcement. Units: suffixes."""

    x_mm: float
    y_mm: float
    area_mm2: Positive


class ColumnBarState(FrozenModel):
    """Concentrated-bar fibre state and displaced concrete subtraction. Units: suffixes."""

    depth_from_compression_face_mm: Positive
    strain: float
    steel_stress_n_mm2: float
    displaced_concrete_stress_n_mm2: NonNegative
    net_force_n: float


class ColumnSectionState(FrozenModel):
    """One equilibrium point; positive force is compression. Units: suffixes."""

    axis: Axis
    regime: Literal["UNIFORM_COMPRESSION", "FULL_COMPRESSION", "PARTIAL_COMPRESSION"]
    depth_over_neutral_axis: NonNegative
    neutral_axis_mm: Positive | None
    compression_edge_strain: Positive
    opposite_edge_strain: float
    concrete_force_n: Positive
    concrete_first_moment_n_mm: NonNegative
    steel_net_force_n: float
    axial_force_kn: float
    moment_kn_m: NonNegative
    bars: tuple[ColumnBarState, ...]


class ColumnCapacity(FrozenModel):
    """Same-Pu conservative bracket capacity, no acceptance tolerance. Units: SI."""

    state: ColumnSectionState
    target_axial_force_kn: NonNegative
    axial_residual_n: float
    axial_numerical_tolerance_n: Positive
    moment_bracket_width_kn_m: NonNegative
    root_iterations: Annotated[int, Field(ge=1, le=100)]
    conservative_domain_bound_kn_m: Positive | None
    used_moment_capacity_kn_m: Positive
    conservative_reduction_kn_m: NonNegative

    @model_validator(mode="after")
    def equilibrium(self) -> Self:
        """Do not allow a capacity that failed the stated root tolerance. Units: N."""
        if abs(self.axial_residual_n) > self.axial_numerical_tolerance_n:
            raise ValueError("Column capacity axial equilibrium has not converged")
        expected = self.state.moment_kn_m
        if self.conservative_domain_bound_kn_m is not None:
            expected = min(expected, self.conservative_domain_bound_kn_m)
        if self.used_moment_capacity_kn_m != expected:
            raise ValueError(
                "Used capacity must be the lesser of raw root and explicit domain bound"
            )
        if self.conservative_reduction_kn_m != self.state.moment_kn_m - expected:
            raise ValueError("Every conservative reduction must be returned explicitly")
        return self


class InteractionCoordinate(FrozenModel):
    """Returned plot point only; no UI interpolation is used for design. Units: kN, kN m."""

    axial_force_kn: float
    moment_kn_m: float


class ColumnCurve(FrozenModel):
    """Closed signed curve; tension endpoint is diagnostic, not tension-member design. Units: SI."""

    axis: Axis
    coordinates: tuple[InteractionCoordinate, ...]
    conservative_coordinates: tuple[InteractionCoordinate, ...]
    verification_point_count: Annotated[int, Field(ge=161)]
    conservative_vertex_count: Annotated[int, Field(ge=4)]
    conservative_domain_convex: bool
    conservative_domain_minimum_turn: float
    conservative_axial_lower_kn: float
    conservative_axial_upper_kn: Positive
    pure_compression_kn: Positive
    pure_tension_kn: Positive
    pure_bending_capacity: ColumnCapacity
    axial_ordered: Literal[True]
    signed_curve_closed: Literal[True]
    convexity_checked: Literal[True]
    sampled_convex: bool
    minimum_normalised_turn: float
    convexity_roundoff_tolerance: Positive

    @model_validator(mode="after")
    def closed(self) -> Self:
        """Reject empty/open plot data; convexity is reported, never manufactured. Units: source."""
        if len(self.coordinates) < 5 or self.coordinates[0] != self.coordinates[-1]:
            raise ValueError("Interaction curve must be explicitly closed")
        if self.sampled_convex != (
            self.minimum_normalised_turn >= -self.convexity_roundoff_tolerance
        ):
            raise ValueError("Curve convexity verdict must agree with its numerical diagnostic")
        if (
            len(self.conservative_coordinates) < 5
            or self.conservative_coordinates[0] != self.conservative_coordinates[-1]
        ):
            raise ValueError("Conservative domain must also be explicitly closed")
        if self.conservative_domain_convex != (
            self.conservative_domain_minimum_turn >= -self.convexity_roundoff_tolerance
        ):
            raise ValueError("Conservative domain verdict must match its numerical diagnostic")
        return self


class ColumnLoadCase(FrozenModel):
    """Actual and independent minimum-eccentricity cases. Units: kN m and dimensionless."""

    name: NonEmptyText
    moment_x_kn_m: NonNegative
    moment_y_kn_m: NonNegative
    x_term: NonNegative
    y_term: NonNegative
    utilisation: NonNegative


class ColumnParameters(FrozenModel):
    """Actual material/code and numerical conventions, not report literals. Units: suffixes."""

    concrete_peak_factor: Positive
    concrete_peak_stress_n_mm2: Positive
    axial_ultimate_strain: Positive
    bending_ultimate_strain: Positive
    plateau_strain: Positive
    least_compressed_strain_multiplier: Positive
    steel_design_yield_n_mm2: Positive
    puz_kn: Positive
    pu_over_puz: NonNegative
    biaxial_alpha: Positive
    minimum_eccentricity_x_mm: Positive
    minimum_eccentricity_y_mm: Positive
    gross_area_mm2: Positive
    longitudinal_area_mm2: Positive
    net_concrete_area_mm2: Positive
    steel_fraction: Positive


class ColumnAssessmentResult(FrozenModel):
    """Draft capacity assessment, not reinforcement design or approval. Units: fields."""

    kind: Literal["DRAFT_COLUMN_INTERACTION"]
    analysis_revision: Literal[
        "column-interaction-draft-v1", "column-interaction-mixed-cage-draft-v1"
    ]
    engine_version: str
    building_design_available: Literal[False]
    complete_member_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    inputs: ColumnAssessmentInput
    bars: tuple[ColumnBar, ...]
    parameters: ColumnParameters
    x_capacity: ColumnCapacity
    y_capacity: ColumnCapacity
    curves: tuple[ColumnCurve, ...]
    load_cases: tuple[ColumnLoadCase, ...]
    quantities: tuple[TraceQuantity, ...]
    checks: tuple[CheckResult, ...]
    code_usage: CodeUsageSnapshot
    status: Literal["DRAFT_COLUMN_CHECKS_PASS", "REVISE_SECTION"]
    warnings: tuple[str, ...]
    limitations: tuple[str, ...]

    @model_validator(mode="after")
    def honest_status(self) -> Self:
        """No false pass or hidden code warning. Units: none."""
        if (
            self.inputs.cage.arrangement == "SYMMETRIC_ALTERNATING_PERIMETER"
            and self.analysis_revision != "column-interaction-mixed-cage-draft-v1"
        ):
            raise ValueError("Mixed-cage results require the explicit mixed-cage revision")
        if not self.checks:
            raise ValueError("A column result requires explicit checks")
        expected = (
            "DRAFT_COLUMN_CHECKS_PASS" if all(c.ok for c in self.checks) else "REVISE_SECTION"
        )
        if self.status != expected:
            raise ValueError("Column status must agree with every CheckResult")
        if self.code_usage.warning and self.code_usage.warning not in self.warnings:
            raise ValueError("Actual-use unverified warning must be visible")
        if tuple(curve.axis for curve in self.curves) != ("X", "Y"):
            raise ValueError("Both explicitly ordered section axes must be returned")
        restricted = self.inputs.method == "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"
        for axis, capacity, curve in zip(
            ("X", "Y"), (self.x_capacity, self.y_capacity), self.curves, strict=True
        ):
            if capacity.state.axis != axis:
                raise ValueError("Capacity axis must agree with the explicit convention")
            if capacity.target_axial_force_kn != self.inputs.factored_compression_kn:
                raise ValueError("Both capacities must be assessed at the supplied Pu")
            if restricted != (capacity.conservative_domain_bound_kn_m is not None):
                raise ValueError(
                    "Conservative restriction must match the explicitly selected method"
                )
            convex = curve.conservative_domain_convex if restricted else curve.sampled_convex
            if not convex and self.status != "REVISE_SECTION":
                raise ValueError(
                    "A failed selected-domain diagnostic cannot return a passing status"
                )
        return self


class ColumnAssessmentRun(FrozenModel):
    """Immutable integrity-bound column result, including failed checks. Units: payload."""

    result: ColumnAssessmentResult
    result_hash: Digest

    @model_validator(mode="after")
    def integrity(self) -> Self:
        """Reject result corruption; a hash does not certify engineering. Units: none."""
        if content_hash(self.result) != self.result_hash:
            raise ValueError("Column result hash mismatch")
        return self
