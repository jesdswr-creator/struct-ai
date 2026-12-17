"""Explicit, bounded linear combinations of two experimental frame cases.

Units: kN, m and radians. No prescribed code cases or member design are provided.
"""

from __future__ import annotations

import math
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from struct_ai.arms.frame_models import GridFrameInput, GridFrameRun
from struct_ai.arms.frame_pair_models import GridFramePairInput, GridFramePairRun
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.serialization import content_hash

LOAD_FIELDS = (
    "x_beam_down_kn_m",
    "y_beam_down_kn_m",
    "joint_fx_kn",
    "joint_fy_kn",
    "joint_fz_kn",
)


class GridFrameCombinationInput(FrozenModel):
    """Both cases and both signed factors are explicit; limits are not code provisions."""

    pair: GridFramePairInput
    factor_a: Annotated[float, Field(ge=-10, le=10)]
    factor_b: Annotated[float, Field(ge=-10, le=10)]

    def combined_input(self) -> GridFrameInput:
        """Factor loads, not extrema, and retain the exact same geometry. Units: kN, m."""
        a, b = self.pair.case_a, self.pair.case_b
        loads = {
            name: math.fsum((self.factor_a * getattr(a, name), self.factor_b * getattr(b, name)))
            for name in LOAD_FIELDS
        }
        return GridFrameInput.model_validate(a.model_dump() | loads)

    @model_validator(mode="after")
    def combination_within_frame_bounds(self) -> Self:
        """Refuse a combined load outside the original solver's numerical domain."""
        self.combined_input()
        return self


class GridFrameCombinationResult(FrozenModel):
    """Original pair and a separately solved concurrent, manually factored load pattern."""

    kind: Literal["EXPERIMENTAL_GRID_FRAME_COMBINATION"]
    analysis_revision: Literal["regular-elastic-grid-manual-combination-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    inputs: GridFrameCombinationInput
    pair: GridFramePairRun
    combined: GridFrameRun

    @model_validator(mode="after")
    def consistency(self) -> Self:
        """Recheck the nested source cases, combined loads and every response vector."""
        from struct_ai.arms.frame_combination import verify_combination

        if self.pair.result.inputs != self.inputs.pair:
            raise ValueError("Combination source cases do not match the explicit input")
        if self.combined.result.inputs != self.inputs.combined_input():
            raise ValueError("Combined result inputs do not match the factored loads")
        verify_combination(self.inputs, self.pair, self.combined)
        return self


class GridFrameCombinationRun(FrozenModel):
    """Hash-bound mechanics evidence; the digest is not a signature or design approval."""

    result: GridFrameCombinationResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Experimental frame combination hash does not match its contents")
        return self
