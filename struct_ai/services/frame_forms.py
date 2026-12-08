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


def parse_combination_fields(
    fields: dict[str, str],
    case_b_fields: dict[str, str],
    factor_fields: dict[str, str],
    confirmed: bool,
) -> Any:
    """Require both manual factors; no code-defined cases or zeros are inferred."""
    from struct_ai.services import engine_service

    pair = parse_pair_fields(fields, case_b_fields, confirmed)
    if set(factor_fields) != {"factor_a", "factor_b"}:
        raise InputOutOfRange(
            "Enter both explicit manual combination factors.",
            clause="EXPERIMENTAL FRAME COMBINATION FORM (software contract)",
            value=list(factor_fields),
            limit="factor A and factor B, including explicit zeros",
        )
    factors = {}
    for key, text in factor_fields.items():
        try:
            if not isinstance(text, str) or not text.strip() or len(text) > 80:
                raise ValueError("factor is blank or too long")
            factors[key] = float(text.strip())
        except (ValueError, OverflowError) as error:
            raise InputOutOfRange(
                f"Enter an explicit number for {key.replace('_', ' ')}.",
                clause="EXPERIMENTAL FRAME COMBINATION FORM (software contract)",
                value=text,
                limit="a finite signed number from -10 to 10; explicit 0 if omitted",
            ) from error
    return engine_service.validate_grid_frame_combination_input(
        {"pair": pair.model_dump(), **factors}
    )


def parse_lateral_fields(
    fields: dict[str, str], lateral_fields: dict[str, str], confirmed: bool
) -> Any:
    """Require the full manually specified lateral pattern, never code defaults."""
    from struct_ai.services import engine_service

    grid = parse_fields(fields, confirmed)
    required = {
        "direction",
        "signed_total_force_kn",
        "eccentricity_m",
        "height_exponent",
        "storey_weights_kn",
    }
    if set(lateral_fields) != required:
        raise InputOutOfRange(
            "Enter every prescribed lateral-pattern field.",
            clause="PRESCRIBED LATERAL FORM (software contract)",
            value=list(lateral_fields),
            limit="direction, total force, manual offset, exponent and one weight per storey",
        )
    try:
        if any(
            not isinstance(value, str) or not value.strip() or len(value) > 160
            for value in lateral_fields.values()
        ):
            raise ValueError("all fields must contain bounded explicit text")
        weights = lateral_fields["storey_weights_kn"].split(",")
        if not 1 <= len(weights) <= 4 or any(not item.strip() for item in weights):
            raise ValueError("one to four comma-separated weights are required")
        payload = {
            "grid": grid.model_dump(),
            "direction": lateral_fields["direction"].strip(),
            "signed_total_force_kn": float(lateral_fields["signed_total_force_kn"].strip()),
            "eccentricity_m": float(lateral_fields["eccentricity_m"].strip()),
            "height_exponent": float(lateral_fields["height_exponent"].strip()),
            "storey_weights_kn": [float(item.strip()) for item in weights],
        }
    except (ValueError, OverflowError) as error:
        raise InputOutOfRange(
            "Enter explicit finite lateral values and comma-separated weights.",
            clause="PRESCRIBED LATERAL FORM (software contract)",
            value=lateral_fields,
            limit="signed total force, manual offset, direction/exponent and storey weights",
        ) from error
    return engine_service.validate_prescribed_lateral_input(payload)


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
