"""Service, files and reports for explicit experimental multi-frame combinations."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from struct_ai.arms.frame_multicase import member_cut, member_extrema, source_frame
from struct_ai.arms.frame_multicase_models import MAX_MULTICASE_ROWS, MultiFrameInput, MultiFrameRun
from struct_ai.exceptions import InputOutOfRange
from struct_ai.services.frame_files import FRAME_FILE_BYTES
from struct_ai.services.frame_files import validate_run as validate_frame_run
from struct_ai.services.section_workspace import _decode_object, _write_new, read_text

MULTICASE_FILE_BYTES = 32_000_000


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="MULTICASE FRAME MECHANICS (software contract, not a code clause)",
        value=value,
        limit="compatible intact single-case snapshots, explicit bounded factors and scope",
    )


def validate_input(value: Any) -> MultiFrameInput:
    try:
        if isinstance(value, MultiFrameInput):
            value = value.model_dump(mode="json", warnings="error")
        return MultiFrameInput.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError, ArithmeticError) as error:
        raise _error(
            "Multi-case inputs are incomplete or incompatible; no result published.", str(error)
        ) from error


def parse_fields(
    basis_reference: str,
    sources: list[dict[str, Any]],
    rows: list[list[str]],
    confirmed: bool,
) -> MultiFrameInput:
    """Parse the visible factor table; missing cells are never treated as zero."""
    if (
        not isinstance(basis_reference, str)
        or not basis_reference.strip()
        or len(basis_reference) > 500
    ):
        raise _error("Enter a bounded, explicit combination-basis note.", basis_reference)
    if not isinstance(sources, list) or not isinstance(rows, list):
        raise _error("Enter explicit source cases and combination rows.", "invalid table")
    try:
        combinations = []
        if not 1 <= len(rows) <= MAX_MULTICASE_ROWS:
            raise ValueError(f"Enter 1 to {MAX_MULTICASE_ROWS} explicit combination rows")
        for row in rows:
            if not isinstance(row, list) or len(row) != len(sources) + 1:
                raise ValueError("Each row needs a name and one factor per source")
            if any(not isinstance(text, str) or not text.strip() or len(text) > 80 for text in row):
                raise ValueError("Each name and factor cell is required, including explicit zeros")
            combinations.append(
                {"name": row[0].strip(), "factors": [float(text.strip()) for text in row[1:]]}
            )
        return validate_input(
            {
                "basis_reference": basis_reference.strip(),
                "sources": sources,
                "combinations": combinations,
                "scope_confirmed": confirmed,
            }
        )
    except (ValueError, TypeError, OverflowError) as error:
        raise _error(
            "Enter a name and an explicit finite factor in every table cell.", str(error)
        ) from error


def validate_run(value: Any) -> MultiFrameRun:
    try:
        if isinstance(value, MultiFrameRun):
            value = value.model_dump(mode="json", warnings="error")
        return MultiFrameRun.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError, ArithmeticError) as error:
        raise _error("Invalid or altered multi-case result; not accepted.", str(error)) from error


def open_source(path: Path) -> Any:
    """Read and check ONE complete single case, never a pair or manual combination."""
    decoded = _decode_object(
        read_text(path, max_bytes=FRAME_FILE_BYTES), max_bytes=FRAME_FILE_BYTES
    )
    source = validate_frame_run(decoded)
    try:
        source_frame(source)
    except (ValueError, TypeError) as error:
        raise _error(
            "Choose a complete single-case frame result, not a pair or combination.", str(error)
        ) from error
    return source


def illustrative_iitgn_table_12(names: list[str] | tuple[str, ...]) -> list[dict[str, Any]]:
    """Table 1.2 illustration ONLY; no 100:30, wind, torsion, vertical or completeness."""
    if len(names) != 4 or set(names) != {"DL", "LL", "EQX", "EQY"}:
        raise _error(
            "The illustration needs exactly four sources named DL, LL, EQX and EQY.", list(names)
        )
    rows: list[tuple[float, float, float, float]] = [(1.5, 1.5, 0.0, 0.0)]
    for dead, live, lateral in ((1.2, 1.2, 1.2), (1.5, 0.0, 1.5), (0.9, 0.0, 1.5)):
        for x, y in ((lateral, 0.0), (-lateral, 0.0), (0.0, lateral), (0.0, -lateral)):
            rows.append((dead, live, x, y))
    order = ("DL", "LL", "EQX", "EQY")
    return [
        {
            "name": f"IITGN_{index:02d}",
            "factors": [dict(zip(order, row, strict=True))[name] for name in names],
        }
        for index, row in enumerate(rows, 1)
    ]


def run(inputs: Any, *, progress: Any = None) -> MultiFrameRun:
    from struct_ai.arms.frame_multicase import solve_multi_frame

    return solve_multi_frame(
        validate_input(inputs), progress if progress is not None else lambda _message: None
    )


def save_result(path: Path, value: Any) -> str:
    checked = validate_run(value)
    return _write_new(
        path, checked.model_dump_json(indent=2) + "\n", max_bytes=MULTICASE_FILE_BYTES
    )


def open_inputs(path: Path) -> MultiFrameInput:
    decoded = _decode_object(
        read_text(path, max_bytes=MULTICASE_FILE_BYTES), max_bytes=MULTICASE_FILE_BYTES
    )
    return validate_run(decoded).result.inputs


def report(value: Any) -> str:
    checked = validate_run(value)
    data = checked.result.inputs
    first = source_frame(data.sources[0].source).result
    lines = [
        "EXPERIMENTAL CONCURRENT MULTI-CASE FRAME RESPONSES — NOT A BUILDING DESIGN",
        "NO CODE-COMPLETE COMBINATIONS · NO SEISMIC ANALYSIS · NO MEMBER DESIGN",
        "Signed user factors combine separately solved, compatible linear elastic source "
        "responses.",
        "The source contributions, classification, project factors and omissions require "
        "independent review.",
        "Do not add individual extrema or assume they occur simultaneously. This model has "
        "no diaphragm,",
        "cracked stiffness, P-delta, code loading, physical joint offsets, or construction "
        "detailing.",
        f"User basis note: {data.basis_reference}",
        "Source input replay is required by the run; a file hash is a change detector, "
        "not authentication.",
        f"Grid: {first.inputs.x_bays} x {first.inputs.y_bays} bays, {first.inputs.storeys} levels; "
        f"{len(first.members)} members; {len(data.sources)} sources; "
        f"{len(data.combinations)} combinations.",
        "Units: global forces kN and moments kN·m; displacement m, rotation rad.",
        "Full local end-action vectors and displacement/reaction responses are in the JSON.",
        "Use Inspect member to view concurrent local cuts at a chosen centreline location.",
        "",
        "SOURCE SNAPSHOTS (classification is user-supplied and not verified):",
    ]
    for entry in data.sources:
        frame = source_frame(entry.source)
        a = frame.result.applied_resultant
        lines.append(
            f"{entry.name}: {entry.source.result.analysis_revision}; "
            f"source hash {entry.source.result_hash}; "
            f"single-frame hash {frame.result_hash}; global applied "
            + ", ".join(f"{x:.9g}" for x in a)
        )
    lines += ["", "COMBINATIONS — explicitly entered factors, including zeros:"]
    for specification, response in zip(data.combinations, checked.result.combinations, strict=True):
        terms = "; ".join(
            f"{entry.name}={factor:.9g}"
            for entry, factor in zip(data.sources, specification.factors, strict=True)
        )
        lines.append(f"{specification.name}: {terms}")
        lines.append(
            "  Global applied (Fx,Fy,Fz,Mx,My,Mz): "
            + ", ".join(f"{v:.9g}" for v in response.applied_resultant)
        )
        lines.append(
            "  Support equilibrium residuals: "
            + ", ".join(f"{c.component}={c.residual:.5g}" for c in response.equilibrium)
        )
        for support in response.supports:
            lines.append(
                f"  Support {support.node} reaction: "
                + ", ".join(f"{v:.9g}" for v in support.reaction)
            )
    lines += [
        "",
        "The 13-row IITGN example, when selected, omits 100:30, wind, torsion and vertical action.",
        "Every required project action, sign, eccentricity and service/stability case remains "
        "a manual obligation.",
        "Component results and this arithmetic are NOT member or seismic design. "
        "Not for construction.",
        f"Result SHA-256: {checked.result_hash} (change detector, not a signature)",
    ]
    return "\n".join(lines) + "\n"


def relative_translations(value: Any) -> Any:
    """Validate the complete source result before deriving unamplified joint differences."""
    from struct_ai.arms.frame_multicase_translations import calculate_relative_translations

    return calculate_relative_translations(validate_run(value))


def translation_report(value: Any) -> str:
    """Report every concurrent pair and independently governing signed scalar extrema."""
    from struct_ai.arms.frame_multicase_translations import calculate_relative_translations

    checked = validate_run(value)
    data = checked.result.inputs
    derived = calculate_relative_translations(checked)
    first = source_frame(data.sources[0].source).result
    lines = [
        "EXPERIMENTAL MULTI-CASE RELATIVE JOINT TRANSLATIONS — NOT CODE DRIFT CHECKS",
        "NOT SEISMIC ANALYSIS · NOT A BUILDING DESIGN · NOT FOR CONSTRUCTION",
        "For each column: dx = global ux(upper) - ux(lower); dy = global uy(upper) - uy(lower).",
        "Ratios are signed dx/h and dy/h using the explicitly entered uniform storey height h.",
        "Displacements and height are in metres; ratios are dimensionless. X and Y shown on",
        "each line are concurrent at the SAME column and in the SAME entered combination.",
        "Responses are first-order elastic, unamplified, and only for the supplied combinations.",
        "No applicable drift factors, service combinations, thresholds or pass/fail are supplied.",
        "No rigid diaphragm, cracked stiffness, P-delta, automatic accidental or dynamic torsion,",
        "centre-of-mass response, seismic applicability or code-completeness is established.",
        "The source loads, combinations, model and any drift check require independent review.",
        f"User basis note: {data.basis_reference}",
        f"Grid: {first.inputs.x_bays} x {first.inputs.y_bays} bays; "
        f"{first.inputs.storeys} storeys; h={first.inputs.storey_height_m:.17g} m; "
        f"{len(data.sources)} sources; {len(data.combinations)} combinations.",
        f"Multi-case result SHA-256: {derived.source_result_hash} "
        "(change detector, not authentication).",
        "A hash alone does not prove source replay or engineering correctness; rerun sources.",
        "",
        "SOURCE SNAPSHOTS:",
    ]
    for entry in data.sources:
        lines.append(f"{entry.name}: {entry.source.result_hash}")
    lines += [
        "",
        "INDEPENDENT SIGNED EXTREMA BY STOREY — supplied combinations and column lines only:",
        "X and Y extrema can govern at different columns and combinations; NEVER combine them.",
        "Each line retains the concurrent pair. Exact ties use the first entered combination, then",
        "the frame's column order. Largest absolute value is displayed with its original sign.",
    ]

    def details(record: Any) -> str:
        return (
            f"{record.combination}, column {record.column_tag}, "
            f"nodes {record.lower_node}->{record.upper_node}, "
            f"xy=({record.position_xy_m[0]:.17g}, {record.position_xy_m[1]:.17g}) m, "
            f"h={record.height_m:.17g} m; dx={record.dx_m:.17g} m, dy={record.dy_m:.17g} m; "
            f"dx/h={record.dx_over_height:.17g}, dy/h={record.dy_over_height:.17g}"
        )

    for extreme in derived.extrema:
        lines.append(f"Storey {extreme.storey}, global {extreme.direction}:")
        lines.append("  Minimum: " + details(extreme.minimum))
        lines.append("  Maximum: " + details(extreme.maximum))
        lines.append("  Largest absolute: " + details(extreme.absolute_maximum))
    lines += ["", "ALL CONCURRENT JOINT PAIRS BY COMBINATION:"]
    by_combination: dict[str, list[Any]] = {row.name: [] for row in data.combinations}
    for record in derived.records:
        by_combination[record.combination].append(record)
    for specification in data.combinations:
        factors = "; ".join(
            f"{source.name}={factor:.17g}"
            for source, factor in zip(data.sources, specification.factors, strict=True)
        )
        lines.append(f"{specification.name}: {factors}")
        for record in by_combination[specification.name]:
            lines.append(f"  Storey {record.storey}: " + details(record))
    lines += ["", "End of experimental translations; no code drift check has been performed."]
    return "\n".join(lines) + "\n"


def selected_member_report(value: Any, member_tag: int, x_m: float) -> str:
    checked = validate_run(value)
    if isinstance(member_tag, bool) or not isinstance(member_tag, int):
        raise _error("Enter a whole-number member tag.", member_tag)
    if isinstance(x_m, bool) or not isinstance(x_m, int | float) or not math.isfinite(x_m):
        raise _error("Enter a finite centreline position.", x_m)
    base = source_frame(checked.result.inputs.sources[0].source).result
    member = next((m for m in base.members if m.tag == member_tag), None)
    if member is None:
        raise _error("Member tag is not present in this grid.", member_tag)
    try:
        cuts = [
            (case.name, member_cut(checked, case.name, member_tag, x_m))
            for case in checked.result.combinations
        ]
        extrema = member_extrema(checked, member_tag)
    except (ValueError, ArithmeticError) as error:
        raise _error("Could not evaluate the selected concurrent cut.", str(error)) from error
    lines = [
        "CONCURRENT EXPERIMENTAL MEMBER CUTS — NOT MEMBER DESIGN",
        f"Member {member.tag}: {member.kind}, nodes {member.node_i} → {member.node_j}, "
        f"length {member.length_m:.12g} m; selected x={x_m:.12g} m from i.",
        "Positive-face local cuts act on the +local-x face of the i-to-x segment.",
        "Columns: local x=global +Z, local y=global -Y, local z=global +X.",
        "Beams: local x follows i→j; local z=global +Z; local y=local z cross local x.",
        "Fx/Fy/Fz in kN; Mx/My/Mz in kN·m. All six entries in each line are concurrent.",
        "Positions are centrelines, not column/beam faces. No design transformation "
        "or approval is implied.",
        "",
        "SELECTED x: combination | Fx, Fy, Fz, Mx, My, Mz",
    ]
    for name, actions in cuts:
        lines.append(f"{name} | " + ", ".join(f"{v:.12g}" for v in actions))
    lines += ["", "COMPONENT EXTREMA ACROSS ONLY THE ENTERED COMBINATIONS:"]
    for extreme in extrema:
        for label, key in (("min", "minimum"), ("max", "maximum")):
            name, position, actions = extreme[key]
            lines.append(
                f"{extreme['component']} {label}: {name}, x={position:.12g} m; concurrent vector "
                + ", ".join(f"{v:.12g}" for v in actions)
            )
    lines += [
        "",
        "Extrema belong to the stated combination and location; NEVER join unrelated extrema.",
        "No check establishes a complete load set, design section, shear, torsion, stability "
        "or detailing.",
        "Section tools require independent reviewed inputs and scope; no actions are auto-copied.",
        f"Result SHA-256: {checked.result_hash}",
    ]
    return "\n".join(lines) + "\n"


def prepare_section_action_draft(
    value: Any, combination_name: str, member_tag: int, x_m: float
) -> dict[str, Any]:
    """Prepare ONLY an explicitly selected cut for an existing scoped section form.

    Factors are not classified as ULS; the caller must require an explicit human review.
    No section, material, length, code basis, approval or other action is inferred.
    """
    checked = validate_run(value)
    base = source_frame(checked.result.inputs.sources[0].source).result
    member = next((item for item in base.members if item.tag == member_tag), None)
    if member is None:
        raise _error("Member tag is not present in this frame.", member_tag)
    try:
        vector = member_cut(checked, combination_name, member_tag, x_m)
    except (ValueError, ArithmeticError) as error:
        raise _error("Could not prepare the selected concurrent cut.", str(error)) from error
    fx, _fy, _fz, mx, my, mz = vector
    label = (
        f"UNVERIFIED frame {checked.result_hash[:16]} / {combination_name} / "
        f"member {member_tag} / x={x_m:.12g} m"
    )
    if member.kind == "column":
        if fx > 0:
            raise _error(
                "The selected column cut has axial tension; the short-column P-M tool "
                "supports compression only. Nothing was transferred.",
                {"local_Fx_kn": fx},
            )
        tool = "column_interaction"
        # Column local axes: x=+global Z, y=-global Y, z=+global X.
        # The section's +Mx compresses +global Y and +My compresses +global X.
        # For a +Z-face physical cut: P=-local Fx; Mx=-local Mz; My=-local My.
        fields = {
            "calculation_label": label,
            "factored_compression_kn": repr(-fx),
            "factored_moment_x_kn_m": repr(-mz),
            "factored_moment_y_kn_m": repr(-my),
        }
        mapping = "Column section: P=-local Fx; Mx=-local Mz; My=-local My."
    else:
        # This pure in-plane section tool cannot represent coupled axial, minor-axis
        # bending or torsion. Do not round nonzero actions away, even numerical noise.
        if fx != 0 or mx != 0 or mz != 0:
            raise _error(
                "The beam flexure tool cannot represent the selected nonzero axial, "
                "torsional or out-of-plane bending actions. Nothing was transferred.",
                {"local_Fx_kn": fx, "local_Mx_kn_m": mx, "local_Mz_kn_m": mz},
            )
        if abs(my) < 1e-6:
            raise _error(
                "The selected beam moment is outside the flexure tool's numerical domain.",
                {"local_My_kn_m": my},
            )
        tool = "flexure_assessment"
        fields = {
            "calculation_label": label,
            "factored_moment_kn_m": repr(-my),
            "axial_force_kn": repr(fx),
        }
        mapping = "Beam section: positive top compression is -local My; axial = local Fx."
    return {
        "tool_id": tool,
        "fields": fields,
        "member_tag": member_tag,
        "member_kind": member.kind,
        "x_m": x_m,
        "combination_name": combination_name,
        "result_hash": checked.result_hash,
        "local_cut_actions": vector,
        "mapping": mapping,
    }


def save_report(path: Path, value: Any) -> str:
    return _write_new(path, report(value), max_bytes=MULTICASE_FILE_BYTES)


def save_translation_report(path: Path, value: Any) -> str:
    return _write_new(path, translation_report(value), max_bytes=MULTICASE_FILE_BYTES)


def save_member_report(path: Path, value: Any, member_tag: int, x_m: float) -> str:
    return _write_new(
        path, selected_member_report(value, member_tag, x_m), max_bytes=MULTICASE_FILE_BYTES
    )
