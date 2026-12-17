"""Forms and readable evidence for the separate modal mechanics experiment."""

from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from struct_ai.arms.frame_modal_models import ModalFrameInput, ModalFrameRun
from struct_ai.exceptions import InputOutOfRange

FLOOR_FIELDS = (
    "mass_kn_s2_per_m",
    "polar_mass_kn_m_s2",
    "centre_x_m",
    "centre_y_m",
    "beam_inertia_factor",
    "column_inertia_factor",
)


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="MODAL FRAME (software contract, not a code provision)",
        value=value,
        limit="zero-load grid, one complete explicit mass/centre/stiffness row per floor, "
        "and separate scope confirmation",
    )


def validate_input(value: Any) -> ModalFrameInput:
    try:
        if isinstance(value, ModalFrameInput):
            value = value.model_dump(mode="json", warnings="error")
        return ModalFrameInput.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error(
            "Modal input is incomplete or inconsistent; nothing was run.", str(error)
        ) from error


def parse_fields(
    grid_fields: dict[str, str], fields: dict[str, str], confirmed: bool
) -> ModalFrameInput:
    """Parse one explicitly supplied comma-separated value per floor and field."""
    from struct_ai.services import engine_service

    if not isinstance(fields, dict) or set(fields) != set(FLOOR_FIELDS):
        raise _error("Enter all and only the six modal floor fields.", repr(fields))
    try:
        if any(
            not isinstance(text, str) or not text.strip() or len(text) > 320
            for text in fields.values()
        ):
            raise ValueError("Every modal field needs bounded explicit text")
        grid = engine_service.parse_grid_frame_fields(grid_fields, confirmed)
        columns: dict[str, list[float]] = {}
        for key in FLOOR_FIELDS:
            parts = fields[key].split(",")
            if len(parts) != grid.storeys or any(not part.strip() for part in parts):
                raise ValueError(f"{key}: enter exactly one value per floor, bottom to top")
            columns[key] = [float(part.strip()) for part in parts]
        floors = [
            {key: columns[key][index] for key in FLOOR_FIELDS} for index in range(grid.storeys)
        ]
        return validate_input(
            {
                "grid": grid.model_dump(mode="json"),
                "modal_floors": floors,
                "scope_confirmed": confirmed,
            }
        )
    except (ValueError, TypeError, OverflowError) as error:
        raise _error("Enter explicit finite modal values for every floor.", str(error)) from error


def fields_for_open(value: Any) -> dict[str, str] | None:
    """Return editable inputs only; reopening never restores a calculated result."""
    if not isinstance(value, ModalFrameInput) and not (
        isinstance(value, dict) and "modal_floors" in value and "grid" in value
    ):
        return None
    data = validate_input(value)
    return {
        key: ", ".join(str(getattr(floor, key)) for floor in data.modal_floors)
        for key in FLOOR_FIELDS
    }


def report(run: ModalFrameRun) -> str:
    r, data, grid = run.result, run.result.inputs, run.result.inputs.grid
    lines = [
        "EXPERIMENTAL RIGID-FLOOR EIGENMODES · MASS AND STIFFNESS SUPPLIED BY USER",
        "NOT SEISMIC CODE ANALYSIS / NOT A BUILDING DESIGN / NOT FOR CONSTRUCTION",
        f"Result SHA-256: {run.result_hash}",
        f"Analysis revision: {r.analysis_revision}",
        f"Engine {r.engine_version}; OpenSees {r.solver_version}; "
        f"package {r.solver_package_version}",
        "",
        "SCOPE AND LIMITATIONS",
        "- Fixed-base regular centreline frame; one rigid in-plane diaphragm per level.",
        "- Lateral mass and polar mass moment are explicitly supplied at each mass centre.",
        "- The polar mass moment is about the supplied mass centre; it is NOT stiffness.",
        "- Vertical mass and member self-mass are absent; mass centres, mass and stiffness",
        "  multipliers are not taken from a standard or independently checked for realism.",
        "- Per-floor beam/column factors multiply BOTH bending inertias only; "
        "A, J and G remain gross.",
        "  Beam factors apply at each floor; column factors apply to the columns below it.",
        "- No seismic weight take-down, spectrum, damping, modal combination, accidental torsion,",
        "  earthquake forces, code drift, project load combinations, member design or P-delta.",
        "- Modal shapes are mass-normalised mathematical vectors, NOT physical displacements.",
        "- An individual shape within a repeated-eigenvalue subspace is not uniquely oriented.",
        "- Modal peaks do not constitute concurrent signed member actions and "
        "cannot be transferred",
        "  to the existing static-combination or member-design workflows.",
        "- Eigen-equilibrium, mass orthogonality and complete X/Y participation were software",
        "  checks of the stated idealisation, not independent engineering or code approval.",
        "",
        "GRID INPUTS (field names carry units; all applied static loads must be zero)",
        *[f"{key}: {val}" for key, val in grid.model_dump().items()],
        "",
        "FLOOR INPUTS · bottom to top (mass kN s²/m; polar moment kN m s²; centre m)",
    ]
    for level, floor in enumerate(data.modal_floors, start=1):
        lines.append(
            f"{level}: mass={floor.mass_kn_s2_per_m:.10g}, "
            f"polar moment={floor.polar_mass_kn_m_s2:.10g}, "
            f"centre=({floor.centre_x_m:.10g}, {floor.centre_y_m:.10g}), "
            f"beam factor={floor.beam_inertia_factor:.10g}, "
            f"column factor={floor.column_inertia_factor:.10g}"
        )
    lines.extend(
        [
            "",
            f"Total supplied lateral mass: {r.total_mass_kn_s2_per_m:.10g} kN s²/m",
            f"All-mode effective mass ratio X: {r.cumulative_effective_mass_ratio_x:.10g}",
            f"All-mode effective mass ratio Y: {r.cumulative_effective_mass_ratio_y:.10g}",
            "",
            "MODES · eigenvalue s⁻²; frequency Hz; period s; effective mass ratios dimensionless",
        ]
    )
    for mode in r.modes:
        lines.append(
            f"Mode {mode.number}: eigenvalue={mode.eigenvalue_per_s2:.10g}; "
            f"frequency={mode.frequency_hz:.10g}; period={mode.period_s:.10g}; "
            f"mass ratio X={mode.effective_mass_ratio_x:.10g}, "
            f"Y={mode.effective_mass_ratio_y:.10g}"
        )
        lines.append(
            f"  participation X={mode.participation_x:.10g}, Y={mode.participation_y:.10g}; "
            f"effective mass X={mode.effective_mass_x_kn_s2_per_m:.10g}, "
            f"Y={mode.effective_mass_y_kn_s2_per_m:.10g} kN s²/m"
        )
        for floor in mode.floor_shapes:
            lines.append(
                f"  floor {floor.storey}: normalised Ux={floor.ux:.10g}, "
                f"Uy={floor.uy:.10g}, Rz={floor.rz:.10g}"
            )
    lines.extend(
        [
            "",
            "Complete unrounded nodal mode shapes and inputs are retained in the JSON evidence.",
            "A content hash detects changes, not authorship or approval.",
            "",
        ]
    )
    return "\n".join(lines)
