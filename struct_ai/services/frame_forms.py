"""Human-facing explicit inputs for the experimental frame; no inferred engineering data."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from struct_ai.arms.frame_models import GridFrameInput
from struct_ai.exceptions import InputOutOfRange


@dataclass(frozen=True)
class FrameField:
    key: str
    label: str
    group: str
    kind: Literal["int", "float"]
    hint: str


FIELDS = (
    FrameField("x_bays", "X bays", "Grid", "int", "Integer 1-3"),
    FrameField("y_bays", "Y bays", "Grid", "int", "Integer 1-3"),
    FrameField("storeys", "Storeys", "Grid", "int", "Integer 1-4"),
    FrameField("bay_x_m", "Each X bay (m)", "Grid", "float", "1-12 m, centreline to centreline"),
    FrameField("bay_y_m", "Each Y bay (m)", "Grid", "float", "1-12 m, centreline to centreline"),
    FrameField("storey_height_m", "Each storey height (m)", "Grid", "float", "2-6 m"),
    FrameField("beam_width_mm", "Beam width (mm)", "Sections / material", "float", "100-1200 mm"),
    FrameField("beam_depth_mm", "Beam depth (mm)", "Sections / material", "float", "100-1800 mm"),
    FrameField(
        "column_x_mm", "Column X dimension (mm)", "Sections / material", "float", "100-1800 mm"
    ),
    FrameField(
        "column_y_mm", "Column Y dimension (mm)", "Sections / material", "float", "100-1800 mm"
    ),
    FrameField(
        "elastic_modulus_mpa",
        "Elastic modulus E (MPa)",
        "Sections / material",
        "float",
        "1000-100000 MPa",
    ),
    FrameField("poisson_ratio", "Poisson ratio", "Sections / material", "float", "0-0.49"),
    FrameField(
        "x_beam_down_kn_m",
        "Each X beam downward load (kN/m)",
        "Case A / single case",
        "float",
        "Signed; positive downward; explicit 0 if none",
    ),
    FrameField(
        "y_beam_down_kn_m",
        "Each Y beam downward load (kN/m)",
        "Case A / single case",
        "float",
        "Signed; positive downward; explicit 0 if none",
    ),
    FrameField(
        "joint_fx_kn",
        "Each elevated joint Fx (kN)",
        "Case A / single case",
        "float",
        "Signed global X; explicit 0 if none",
    ),
    FrameField(
        "joint_fy_kn",
        "Each elevated joint Fy (kN)",
        "Case A / single case",
        "float",
        "Signed global Y; explicit 0 if none",
    ),
    FrameField(
        "joint_fz_kn",
        "Each elevated joint Fz (kN)",
        "Case A / single case",
        "float",
        "Signed global Z (up positive); explicit 0 if none",
    ),
)


CASE_B_FIELDS = tuple(field for field in FIELDS if field.group == "Case A / single case")


def parse_pair_fields(
    fields: dict[str, str], case_b_fields: dict[str, str], confirmed: bool
) -> Any:
    """Parse both fully explicit cases; no inferred zeros, factors or project values."""
    from struct_ai.services import engine_service

    case_a = parse_fields(fields, confirmed)
    if set(case_b_fields) != {field.key for field in CASE_B_FIELDS}:
        raise InputOutOfRange(
            "Case B fields do not match this version; nothing was run.",
            clause="EXPERIMENTAL TWO-CASE FRAME FORM (software contract)",
            value=list(case_b_fields),
            limit="all and only the five explicit case B loads",
        )
    case_b: dict[str, float] = {}
    for field in CASE_B_FIELDS:
        text = case_b_fields[field.key]
        try:
            if not isinstance(text, str) or not text.strip() or len(text) > 80:
                raise ValueError("value is blank or too long")
            case_b[field.key] = float(text.strip())
        except (ValueError, OverflowError) as error:
            raise InputOutOfRange(
                f"Enter a valid explicit number for case B: {field.label}.",
                clause="EXPERIMENTAL TWO-CASE FRAME FORM (software contract)",
                value=text,
                limit=field.hint,
            ) from error
    return engine_service.validate_grid_frame_pair_input(
        {"case_a": case_a.model_dump(), "case_b": case_b}
    )


def parse_fields(fields: dict[str, str], confirmed: bool) -> GridFrameInput:
    """Parse only explicit text and report missing/malformed inputs before any child starts."""
    from struct_ai.services import engine_service

    if set(fields) != {field.key for field in FIELDS}:
        raise InputOutOfRange(
            "Frame input fields do not match this version; nothing was run.",
            clause="EXPERIMENTAL GRID FORM (software contract)",
            value=list(fields),
            limit="all and only the current explicit field names",
        )
    payload: dict[str, Any] = {}
    for field in FIELDS:
        text = fields[field.key]
        try:
            if not isinstance(text, str) or not text.strip() or len(text) > 80:
                raise ValueError("value is blank or too long")
            payload[field.key] = int(text.strip()) if field.kind == "int" else float(text.strip())
        except (ValueError, OverflowError) as error:
            raise InputOutOfRange(
                f"Enter a valid explicit number for {field.label}.",
                clause="EXPERIMENTAL GRID FORM (software contract)",
                value=text,
                limit=field.hint,
            ) from error
    payload["scope_confirmed"] = confirmed
    return engine_service.validate_grid_frame_input(payload)


def format_fields(inputs: GridFrameInput) -> dict[str, str]:
    """Restore exactly saved numeric inputs, not result or scope acknowledgement."""
    return {field.key: str(getattr(inputs, field.key)) for field in FIELDS}
