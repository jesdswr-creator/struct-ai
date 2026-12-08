"""Explicit opt-in synthetic / historical-reference inputs; never project defaults. Units: JSON."""

from __future__ import annotations

from dataclasses import dataclass

from struct_ai.exceptions import InputOutOfRange
from struct_ai.resources import resource_path


@dataclass(frozen=True)
class SectionSample:
    """A whitelisted demonstration input, not a suggested design. Units: input-specific."""

    id: str
    tool_id: str
    title: str
    description: str = (
        "Synthetic demonstration only, not a project design. Review every explicit value and "
        "acknowledge unverified data. No sample is loaded or run automatically."
    )
    historical_reference: bool = False


DUCTILE_SAMPLE_NOTICE = (
    "SAMPLE arithmetic demonstration ONLY. Nominal strengths/actions, material test values "
    "and layout declarations are synthetic external inputs, NOT independently verified "
    "physical capacities, product certificates or project drawings. No complete M4, member "
    "or building approval. Inspect every declaration and reference before using real inputs."
)

SAMPLES = (
    SectionSample(
        "SAMPLE_footing_transfer",
        "footing_transfer",
        "SAMPLE · continued-bar axial transfer",
        "SAMPLE uses NPTEL L29 P2 force/bar facts with an explicitly synthetic deeper pad and "
        "760 mm straight embedment. It is NOT a drawing or site record. Full-stress anchorage is "
        "deliberately conservative; complete connection, dowels, laps, settlement and foundation "
        "design remain unchecked. Never use it as project defaults.",
    ),
    SectionSample(
        "SAMPLE_square_footing",
        "square_footing",
        "SAMPLE · axial square pad",
        "SAMPLE based on NPTEL L29 P2 axial geometry with explicit weight/pressure conventions. "
        "No actual site report or independently checked project loads. Inspect the reference "
        "discrepancies; column connection, settlement and complete foundation design remain "
        "unchecked. Never use this sample as project defaults.",
    ),
    SectionSample(
        "SAMPLE_ductile_beam",
        "ductile_beam",
        "SAMPLE · ductile beam subchecks",
        DUCTILE_SAMPLE_NOTICE,
    ),
    SectionSample(
        "SAMPLE_ductile_column",
        "ductile_column",
        "SAMPLE · column confinement subchecks",
        DUCTILE_SAMPLE_NOTICE,
    ),
    SectionSample(
        "SAMPLE_ductile_joint",
        "ductile_joint",
        "SAMPLE · external joint strength / shear",
        DUCTILE_SAMPLE_NOTICE,
    ),
    SectionSample("SAMPLE_beam_rectangular", "flexure_design", "SAMPLE · rectangular flexure"),
    SectionSample("SAMPLE_beam_doubly_reinforced", "flexure_design", "SAMPLE · doubly reinforced"),
    SectionSample("SAMPLE_beam_T", "flexure_design", "SAMPLE · T-beam flexure"),
    SectionSample("SAMPLE_beam_L", "flexure_design", "SAMPLE · L-beam flexure"),
    SectionSample("SAMPLE_beam_assessment", "flexure_assessment", "SAMPLE · supplied layer areas"),
    SectionSample("SAMPLE_beam_shear", "shear_torsion", "SAMPLE · shear and vertical stirrups"),
    SectionSample("SAMPLE_beam_torsion", "shear_torsion", "SAMPLE · rectangular torsion"),
    SectionSample("SAMPLE_beam_development_length", "development_length", "SAMPLE · straight Ld"),
    SectionSample("SAMPLE_beam_cover_spacing", "cover_spacing", "SAMPLE · base cover / spacing"),
    SectionSample(
        "SAMPLE_beam_deflection_limits", "deflection_limits", "SAMPLE · external deflections"
    ),
    SectionSample(
        "SAMPLE_column_biaxial", "column_interaction", "SAMPLE · conservative-domain column"
    ),
)


def listed_samples() -> tuple[SectionSample, ...]:
    """Append only supported, explicitly labelled historical inputs with their assumptions."""
    from struct_ai.services.section_references import catalogue

    return SAMPLES + tuple(
        SectionSample(case.id, case.tool_id, case.title, case.description, True)
        for case in catalogue().cases
        if case.ui_available
    )


def sample_json(tool_id: str, sample_id: str) -> str:
    """
    Read only the requested whitelisted sample resource; no relative path fallback. Units: JSON.
    """
    if isinstance(sample_id, str) and sample_id.startswith("EQ26_"):
        from struct_ai.services.section_references import reference_input_json

        return reference_input_json(tool_id, sample_id)
    if not any(sample.tool_id == tool_id and sample.id == sample_id for sample in SAMPLES):
        raise InputOutOfRange(
            "Choose a listed SAMPLE for the selected tool.",
            clause="DESKTOP SAMPLE CONTRACT",
            value={"tool": tool_id, "sample": sample_id},
            limit="explicit listed synthetic SAMPLE, not a project or arbitrary resource path",
        )
    return resource_path(f"gui/resources/section_samples/{sample_id}.json").read_text(
        encoding="utf-8"
    )
