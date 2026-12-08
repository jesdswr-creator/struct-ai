"""Strict two-case experimental-frame records. Units: as suffixed, not design actions."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from struct_ai.arms.frame_models import GridFrameInput, GridFrameResultV2, GridFrameRun
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.serialization import content_hash


class FrameLoadCase(FrozenModel):
    """Five explicitly supplied loads on the existing uniform-grid model. Units: kN, m."""

    x_beam_down_kn_m: Annotated[float, Field(ge=-1000, le=1000)]
    y_beam_down_kn_m: Annotated[float, Field(ge=-1000, le=1000)]
    joint_fx_kn: Annotated[float, Field(ge=-10000, le=10000)]
    joint_fy_kn: Annotated[float, Field(ge=-10000, le=10000)]
    joint_fz_kn: Annotated[float, Field(ge=-10000, le=10000)]


class GridFramePairInput(FrozenModel):
    """Same explicitly confirmed grid for case A and a fully specified second case."""

    case_a: GridFrameInput
    case_b: FrameLoadCase

    def case_b_input(self) -> GridFrameInput:
        """Replace loads only; never infer geometry, factors or code cases. Units: kN, m."""
        return GridFrameInput.model_validate(self.case_a.model_dump() | self.case_b.model_dump())


class FrameEnvelopePoint(FrozenModel):
    """One signed component at its controlling case and centreline location."""

    value: float
    x_m: Annotated[float, Field(ge=0)]
    case: Literal["A", "B"]


class FrameEnvelopeComponent(FrozenModel):
    """Independent component extrema, not a concurrent six-component load vector."""

    component: Literal["Fx", "Fy", "Fz", "Mx", "My", "Mz"]
    units: Literal["kN", "kN·m"]
    minimum: FrameEnvelopePoint
    maximum: FrameEnvelopePoint


class FrameMemberEnvelope(FrozenModel):
    """A centreline member's two-case component extrema. Units: suffixes."""

    member_tag: int
    length_m: Annotated[float, Field(gt=0)]
    components: tuple[FrameEnvelopeComponent, ...]


class GridFramePairResult(FrozenModel):
    """Two complete independently solved cases and their derived component extrema."""

    kind: Literal["EXPERIMENTAL_GRID_FRAME_PAIR"]
    analysis_revision: Literal["regular-elastic-grid-two-case-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    inputs: GridFramePairInput
    case_a: GridFrameRun
    case_b: GridFrameRun
    member_envelopes: tuple[FrameMemberEnvelope, ...]

    @model_validator(mode="after")
    def case_and_envelope_consistency(self) -> Self:
        """Check inputs/topology and recompute comparisons, without claiming authenticity."""
        from struct_ai.arms.frame_pair import calculate_pair_envelopes

        a, b = self.case_a.result, self.case_b.result
        if not isinstance(a, GridFrameResultV2) or not isinstance(b, GridFrameResultV2):
            raise ValueError("Both cases must include the current single-case station results")
        if a.inputs != self.inputs.case_a or b.inputs != self.inputs.case_b_input():
            raise ValueError("Case result inputs do not match the two explicitly entered cases")
        if (a.engine_version, a.solver_version, a.solver_package_version, a.code_usage) != (
            b.engine_version,
            b.solver_version,
            b.solver_package_version,
            b.code_usage,
        ):
            raise ValueError("Cases must use the same engine, solver and code snapshot")
        if (a.beam, a.column) != (b.beam, b.column):
            raise ValueError("Cases must use the same section and material properties")
        if tuple((n.tag, n.storey, n.position_m) for n in a.nodes) != tuple(
            (n.tag, n.storey, n.position_m) for n in b.nodes
        ):
            raise ValueError("Case node topology differs")
        if tuple((s.node, s.position_m) for s in a.supports) != tuple(
            (s.node, s.position_m) for s in b.supports
        ):
            raise ValueError("Case support topology differs")
        if tuple((m.tag, m.kind, m.node_i, m.node_j, m.length_m) for m in a.members) != tuple(
            (m.tag, m.kind, m.node_i, m.node_j, m.length_m) for m in b.members
        ):
            raise ValueError("Case member topology differs")
        if self.member_envelopes != calculate_pair_envelopes(a.member_stations, b.member_stations):
            raise ValueError("Case component extrema do not match the source cases")
        return self


class GridFramePairRun(FrozenModel):
    """Hash-bound pair; neither this hash nor the per-case hashes are signatures."""

    result: GridFramePairResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Experimental two-case result hash does not match its contents")
        return self
