"""The ONLY engine entry point for GUI, CLI and future LLM tools. Units: API-specific."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Never, TypeVar

from pydantic import BaseModel, ValidationError
from pydantic_core import PydanticSerializationError

from struct_ai import __version__
from struct_ai.arms.diagnostic_models import DiagnosticInput, DiagnosticResult, DiagnosticRun
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import CataloguedConstant, CodeRegistry, Digest
from struct_ai.exceptions import InputOutOfRange, ScopeRefusal, SolverFailure
from struct_ai.resources import resource_path
from struct_ai.serialization import content_hash

if TYPE_CHECKING:
    from struct_ai.design.beam_check_models import BeamCheckInput, BeamCheckRun
    from struct_ai.design.beam_models import (
        BeamFlexureAssessmentInput,
        BeamFlexureDesignInput,
        BeamFlexureRun,
    )
    from struct_ai.design.column_models import ColumnAssessmentInput, ColumnAssessmentRun
    from struct_ai.design.ductile_models import DuctileInput, DuctileRun
    from struct_ai.design.footing_models import FootingRun, SquareFootingInput
    from struct_ai.design.footing_transfer_models import FootingTransferInput, FootingTransferRun
    from struct_ai.design.load_combination_models import LoadCombinationInput, LoadCombinationRun
    from struct_ai.services.assistant_jobs import AssistantJob
    from struct_ai.services.assistant_models import AssistantPacket, AssistantRequest
    from struct_ai.services.diagnostic_jobs import DiagnosticJob
    from struct_ai.services.section_forms import FormNode, SectionTool
    from struct_ai.services.section_jobs import SectionJob
    from struct_ai.services.section_samples import SectionSample
    from struct_ai.services.section_workspace import WorkspaceFile
    from struct_ai.services.selftest import SelftestReport


class EngineStatus(FrozenModel):
    """Truthful implemented capabilities, not a design result. Units: counts only."""

    version: str
    state: Literal["DRAFT_SECTIONS_AND_LOAD_COMBINATIONS"]
    building_design_available: Literal[False]
    draft_uls_load_effect_combinations_available: Literal[True]
    draft_beam_flexure_available: Literal[True]
    draft_beam_component_checks_available: Literal[True]
    draft_column_interaction_available: Literal[True]
    draft_ductile_component_checks_available: Literal[True]
    draft_beam_confinement_checks_available: Literal[True]
    draft_square_footing_checks_available: Literal[True]
    draft_footing_transfer_checks_available: Literal[True]
    complete_foundation_design_available: Literal[False]
    complete_ductile_design_available: Literal[False]
    ollama_integration_available: Literal[True]
    whole_building_assistant_available: Literal[False]
    model_weights_bundled: Literal[False]
    message: str


class CodeAudit(FrozenModel):
    """Catalogue inventory, distinct from constants used in a run. Units: per record."""

    data_digest: Digest
    records: tuple[CataloguedConstant, ...]

    @property
    def unverified(self) -> tuple[CataloguedConstant, ...]:
        """List all unverified catalogue records, including missing values. Units: per record."""
        return tuple(record for record in self.records if not record.data.verified)


def get_engine_status() -> EngineStatus:
    """Report capability without importing Qt, OpenSeesPy or an LLM. Units: none."""
    return EngineStatus(
        version=__version__,
        state="DRAFT_SECTIONS_AND_LOAD_COMBINATIONS",
        building_design_available=False,
        draft_uls_load_effect_combinations_available=True,
        draft_beam_flexure_available=True,
        draft_beam_component_checks_available=True,
        draft_column_interaction_available=True,
        draft_ductile_component_checks_available=True,
        draft_beam_confinement_checks_available=True,
        draft_square_footing_checks_available=True,
        draft_footing_transfer_checks_available=True,
        complete_foundation_design_available=False,
        complete_ductile_design_available=False,
        ollama_integration_available=True,
        whole_building_assistant_available=False,
        model_weights_bundled=False,
        message=(
            "Unverified draft beam flexure, scoped component checks and short rectangular "
            "column interaction are available through the service. A separate Table 18 effect "
            "combiner, with a native one-location form, applies draft factors to externally "
            "supplied unfactored linear effects; it generates no loads and is not integrated "
            "with the experimental frame. Amended-source ductile "
            "component subchecks include supplied beam 7.6 confinement, NOT complete M4 "
            "or full-member design. A bounded dry-soil axial square-pad tool calculates "
            "width and bottom-steel candidates from external reactions and soil data; "
            "straight continued-bar axial transfer has separate supplied subchecks. "
            "Complete connection, dowels/splices, settlement and foundation design remain "
            "unavailable. "
            "Optional Ollama section "
            "assistance requires an explicit local "
            "server/model "
            "and human review; no weights are bundled. Whole-building analysis/design and "
            "BuildingInput assistance are not implemented. Only explicitly listed source data "
            "are used; unprovided amendment sheets are not considered. No IS-code compliance is "
            "claimed; the user's engineering team must review each project."
        ),
    )


def list_code_constants(*, data_root: Path | None = None) -> CodeAudit:
    """Audit source data, without treating unused records as consumed. Units: per record."""
    root = resource_path("codes") if data_root is None else data_root
    registry = CodeRegistry.load(root)
    return CodeAudit(data_digest=registry.data_digest, records=registry.records)


def validate_load_combination_input(
    data: LoadCombinationInput | Mapping[str, Any],
) -> LoadCombinationInput:
    """Validate explicit M5 action effects only; this does not create BuildingInput."""
    from struct_ai.design.load_combinations import validate_load_combination_input as validate

    return validate(data)


def make_load_combination_input(
    *,
    calculation_label: str,
    location_id: str,
    dead: Mapping[str, str],
    imposed: Mapping[str, str],
    lateral_cases: tuple[Mapping[str, str], ...],
    acknowledge_unverified: bool,
    linear_superposition_confirmed: bool,
) -> LoadCombinationInput:
    """Parse native M5 text fields through the same strict service validator as JSON."""
    from struct_ai.services.load_combination_forms import make_load_combination_input as make

    return make(
        calculation_label=calculation_label,
        location_id=location_id,
        dead=dead,
        imposed=imposed,
        lateral_cases=lateral_cases,
        acknowledge_unverified=acknowledge_unverified,
        linear_superposition_confirmed=linear_superposition_confirmed,
    )


def combine_load_effects(
    data: LoadCombinationInput | Mapping[str, Any], *, data_root: Path | None = None
) -> LoadCombinationRun:
    """Draft Table 18 arithmetic on external linear effects; no load/building analysis."""
    from struct_ai.design.load_combinations import combine_load_effects as combine

    return combine(data, data_root=data_root)


def load_combination_form_values(data: Any) -> dict[str, Any]:
    """Map a validated one-location draft to editable text, without restoring acknowledgements."""
    from struct_ai.services.load_combination_forms import (
        load_combination_form_values as format_values,
    )

    return format_values(data)


def save_load_combination_input(path: Path, data: Any) -> str:
    """Save an integrity-bound M5 request to a new file; it is not a building project."""
    from struct_ai.design.load_combination_models import LoadCombinationInputDocument
    from struct_ai.services.section_workspace import MAX_FILE_BYTES, _write_new

    request = validate_load_combination_input(data)
    document = LoadCombinationInputDocument(
        kind="DRAFT_LOAD_COMBINATION_INPUT",
        schema_revision="load-combination-input-v1",
        inputs=request,
        document_hash=content_hash(request),
    )
    return _write_new(path, document.model_dump_json(indent=2) + "\n", max_bytes=MAX_FILE_BYTES)


def open_load_combination_input(path: Path) -> LoadCombinationInput:
    """
    Read a strict integrity-bound M5 input; results/acknowledgements are not restored as current.
    """
    from struct_ai.design.load_combination_models import LoadCombinationInputDocument
    from struct_ai.services.section_workspace import MAX_FILE_BYTES, _decode_object, read_text

    try:
        payload = _decode_object(
            read_text(path, max_bytes=MAX_FILE_BYTES), max_bytes=MAX_FILE_BYTES
        )
        text = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        document = LoadCombinationInputDocument.model_validate_json(text)
        return validate_load_combination_input(document.inputs)
    except InputOutOfRange as error:
        raise InputOutOfRange(
            "Cannot open this load-combination input; nothing was replaced.",
            clause="M5 LOAD-COMBINATION INPUT FILE (software contract)",
            value=error.as_dict(),
            limit="bounded versioned JSON with exact fields, consistent effects and matching hash",
        ) from error
    except (ValidationError, TypeError, ValueError) as error:
        raise InputOutOfRange(
            "Cannot open this load-combination input; nothing was replaced.",
            clause="M5 LOAD-COMBINATION INPUT FILE (software contract)",
            value=str(error),
            limit="bounded versioned JSON with exact fields, consistent effects and matching hash",
        ) from error


def load_combination_report(run: LoadCombinationRun | Mapping[str, Any]) -> str:
    """Render the exact unrounded M5 factors, sources, result vectors and limitations."""
    from struct_ai.reporting.load_combinations import render_load_combination_report

    return render_load_combination_report(run)


def save_load_combination_artifact(path: Path, kind: str, run: LoadCombinationRun) -> str:
    """Write a validated M5 JSON or Markdown trace to a new file only."""
    from struct_ai.exceptions import InputOutOfRange
    from struct_ai.reporting.load_combinations import validate_load_combination_run
    from struct_ai.services.section_workspace import _write_new

    checked = validate_load_combination_run(run)
    if kind == "json":
        text = checked.model_dump_json(indent=2) + "\n"
    elif kind == "report":
        text = load_combination_report(checked) + "\n"
    else:
        raise InputOutOfRange(
            "Unsupported load-combination export format.",
            clause="M5 LOAD-COMBINATION EXPORT (software contract)",
            value=kind,
            limit="json or report",
        )
    return _write_new(path, text, max_bytes=2_000_000)


def design_building(building_input: object) -> Never:
    """Refuse design until the validated pipeline exists. Units: not accepted yet."""
    raise NotImplementedError(
        "Building analysis/design is not implemented; draft sections and separate experimental "
        "mechanics are not building design. "
        "BuildingInput, scope screening and engineering milestones must be completed first. "
        "No design or partial building result has been produced."
    )


def diagnostic_example_input() -> DiagnosticInput:
    """Return explicitly SYNTHETIC benchmark inputs, never building defaults. Units: kN, m."""
    return DiagnosticInput(
        length_m=3.0,
        force_kn=12.0,
        area_m2=0.12,
        elastic_modulus_kn_m2=25_000_000.0,
        inertia_m4=0.0008,
    )


def validate_diagnostic_input(data: DiagnosticInput | Mapping[str, Any]) -> DiagnosticInput:
    """Bound strict inputs and translate failures with context. Units: field suffixes."""
    if not isinstance(data, DiagnosticInput | Mapping):
        raise InputOutOfRange(
            "Diagnostic input must be a named input object, not an implicit sequence or null.",
            clause="DIAGNOSTIC INPUT DOMAIN (not an IS-code clause)",
            value=data,
            limit="DiagnosticInput or a mapping with all five explicit numerical fields",
        )
    payload = data.model_dump() if isinstance(data, DiagnosticInput) else dict(data)
    try:
        return DiagnosticInput.model_validate(payload)
    except ValidationError as error:
        raise InputOutOfRange(
            "Invalid synthetic diagnostic input. These are software bounds, not IS-code limits.",
            clause="DIAGNOSTIC INPUT DOMAIN (not an IS-code clause)",
            value=payload,
            limit=error.errors(include_url=False),
        ) from error


def parse_diagnostic_form(fields: Mapping[str, str]) -> DiagnosticInput:
    """Parse explicit decimal-point form text in the service, never in GUI code. Units: suffixes."""
    parsed: dict[str, float] = {}
    for key, text in fields.items():
        try:
            if not isinstance(text, str) or not text.strip():
                raise ValueError("a nonempty decimal number is required")
            parsed[key] = float(text)
        except (ValueError, TypeError, OverflowError) as error:
            raise InputOutOfRange(
                f"{key}: enter a finite decimal number using a decimal point.",
                clause="DIAGNOSTIC INPUT FORMAT (not an IS-code clause)",
                value={key: text},
                limit="explicit finite numeric input; no silent defaults",
            ) from error
    return validate_diagnostic_input(parsed)


def run_diagnostic(
    data: DiagnosticInput | Mapping[str, Any],
    *,
    progress: Callable[[str], None] | None = None,
) -> DiagnosticRun:
    """Fixed validate → model → static → independent-check pipeline. Units: kN, m, rad."""
    from struct_ai.arms.diagnostic_verification import analytical_reference, verify_observations
    from struct_ai.arms.solver_diagnostic import solve_cantilever

    def notify(stage: str) -> None:
        """Forward progress only when a client subscribes. Units: none."""
        if progress is not None:
            progress(stage)

    notify("Validating synthetic inputs")
    inputs = validate_diagnostic_input(data)
    registry = CodeRegistry.load(resource_path("codes"))
    usage = registry.new_tracker().snapshot()  # No code constants are used by this diagnostic.
    observations, solver_version, package_version = solve_cantilever(inputs, notify)
    notify("Checking independent analytical solution")
    reference = analytical_reference(inputs)
    checks = verify_observations(observations, reference)
    if not all(check.ok for check in checks):
        raise SolverFailure(
            "Independent diagnostic verification failed. No verified result was published.",
            clause="ANALYTIC CANTILEVER / GLOBAL EQUILIBRIUM (not an IS-code check)",
            value=[check.model_dump(mode="json") for check in checks],
            limit="every numerical verification check must pass",
        )
    result = DiagnosticResult(
        kind="SYNTHETIC_SOLVER_DIAGNOSTIC",
        building_design_available=False,
        analysis_revision="cantilever-diagnostic-v1",
        engine_version=__version__,
        solver_version=solver_version,
        solver_package_version=package_version,
        inputs=inputs,
        observations=observations,
        analytical_reference=reference,
        checks=checks,
        code_usage=usage,
        limitations=(
            "DIAGNOSTIC ONLY: synthetic two-node elastic cantilever, not a building.",
            "This solver diagnostic performs no Indian Standard checks and consumes no code "
            "constants.",
            "No self-weight, shear deformation, mass, seismic or member design is included.",
            "The numerical-error checks are not structural utilisation checks.",
            "DRAFT: must be reviewed and sealed by a licensed structural engineer.",
        ),
    )
    return DiagnosticRun(result=result, result_hash=content_hash(result))


def run_diagnostic_form(
    fields: Mapping[str, str], *, progress: Callable[[str], None] | None = None
) -> DiagnosticRun:
    """Validate a form then execute the same fixed service pipeline. Units: field suffixes."""
    return run_diagnostic(parse_diagnostic_form(fields), progress=progress)


def start_diagnostic_job(fields: dict[str, str]) -> DiagnosticJob:
    """Start a process-isolated service job; no GUI or LLM is imported. Units: field suffixes."""
    from struct_ai.services.diagnostic_jobs import DiagnosticJob

    return DiagnosticJob(fields)


def get_diagnostics_text() -> str:
    """Return copyable operational information, not engineering results. Units: none."""
    from struct_ai.services.diagnostics import diagnostics_text

    return diagnostics_text()


def initialise_logging() -> Path:
    """Initialise local operational logs through the service boundary. Units: none."""
    from struct_ai.services.diagnostics import configure_logging

    return configure_logging()


def run_packaging_selftest() -> SelftestReport:
    """Run the M0b solver/resource diagnostic, not the future M14 design test. Units: kN, m."""
    from struct_ai.services.selftest import run_selftest

    return run_selftest()


def write_diagnostic_evidence(path: Path, payload: BaseModel | dict[str, Any]) -> None:
    """Save diagnostic evidence via the sole service entry point. Units: payload-specific."""
    from struct_ai.services.project_io import write_evidence

    write_evidence(path, payload)


_SectionInput = TypeVar("_SectionInput", bound=BaseModel)


def _validate_section_input(
    data: BaseModel | Mapping[str, Any], model: type[_SectionInput], *, milestone: str = "M1"
) -> _SectionInput:
    """Revalidate even constructed model instances; preserve all context. Units: field suffixes."""
    if not isinstance(data, BaseModel | Mapping):
        raise InputOutOfRange(
            "Section input must be a complete named object.",
            clause=f"{milestone} SECTION INPUT DOMAIN (software bounds, not code allowances)",
            value=data,
            limit="explicit geometry, strengths/curve, factored actions and draft acknowledgement",
        )
    payload: Any = data
    try:
        payload = data.model_dump(warnings="error") if isinstance(data, BaseModel) else dict(data)
        return model.model_validate(payload)
    except (ValidationError, PydanticSerializationError) as error:
        raise InputOutOfRange(
            "Invalid section input; no defaults or coerced values were used.",
            clause=f"{milestone} SECTION INPUT DOMAIN (software bounds, not code allowances)",
            value=payload,
            limit=error.errors(include_url=False)
            if isinstance(error, ValidationError)
            else str(error),
        ) from error


def validate_beam_flexure_design(
    data: BeamFlexureDesignInput | Mapping[str, Any],
) -> BeamFlexureDesignInput:
    """Validate inverse inputs without calculating a section. Units: field suffixes."""
    from struct_ai.design.beam_models import BeamFlexureDesignInput

    return _validate_section_input(data, BeamFlexureDesignInput)


def validate_beam_flexure_assessment(
    data: BeamFlexureAssessmentInput | Mapping[str, Any],
) -> BeamFlexureAssessmentInput:
    """Validate supplied areas and explicit bending direction. Units: field suffixes."""
    from struct_ai.design.beam_models import BeamFlexureAssessmentInput

    return _validate_section_input(data, BeamFlexureAssessmentInput)


def _run_beam_section(
    request: BeamFlexureDesignInput | BeamFlexureAssessmentInput, data_root: Path | None
) -> BeamFlexureRun:
    """Execute only deterministic code; no solver, GUI or assistant import. Units: API-specific."""
    from struct_ai.design.beam_flexure import calculate_beam_flexure

    registry = CodeRegistry.load(resource_path("codes") if data_root is None else data_root)
    try:
        return calculate_beam_flexure(request, registry)
    except (ArithmeticError, ValidationError) as error:
        raise SolverFailure(
            "Section arithmetic/result-contract failure; no draft result was published.",
            clause="M1 NUMERICAL RESULT DOMAIN (not a code allowance)",
            value=str(error),
            limit="finite, self-consistent section results within the supported numerical domain",
        ) from error


def design_beam_flexure(
    data: BeamFlexureDesignInput | Mapping[str, Any], *, data_root: Path | None = None
) -> BeamFlexureRun:
    """Draft continuous steel sizing then forward equilibrium/checks. Units: input mm, N/mm², kN m.

    No analysis, action factoring, bars, detailing or code-compliance certification.
    An alternate data root is explicit and validated, never a missing-data fallback.
    """
    return _run_beam_section(validate_beam_flexure_design(data), data_root)


def assess_beam_flexure(
    data: BeamFlexureAssessmentInput | Mapping[str, Any], *, data_root: Path | None = None
) -> BeamFlexureRun:
    """Draft assessment of supplied physical top/bottom areas. Units: mm, mm², N/mm², kN m."""
    return _run_beam_section(validate_beam_flexure_assessment(data), data_root)


def _parse_section_json(text: str, operations: tuple[str, ...]) -> dict[str, Any]:
    """Reject duplicate, nonfinite or oversized JSON. Units: explicit field suffixes."""

    def unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        """Disallow ambiguous duplicate fields, including nested objects. Units: none."""
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON field: {key}")
            result[key] = value
        return result

    def reject_constant(token: str) -> Never:
        """Reject NaN/Infinity tokens. Units: none."""
        raise ValueError(f"Non-finite JSON token: {token}")

    try:
        if not isinstance(text, str) or len(text.encode("utf-8")) > 1_000_000:
            raise ValueError("Request must be UTF-8 JSON text of at most 1,000,000 bytes")
        payload = json.loads(text, object_pairs_hook=unique_pairs, parse_constant=reject_constant)
        if not isinstance(payload, dict) or payload.get("operation") not in operations:
            raise ValueError(f"operation must explicitly be one of {operations}")
    except (ValueError, TypeError, UnicodeError, RecursionError) as error:
        raise InputOutOfRange(
            "Cannot parse beam-section JSON; no calculation was started.",
            clause="SECTION JSON INPUT FORMAT (not a code clause)",
            value=str(error),
            limit="unambiguous finite JSON object with an explicit operation",
        ) from error
    return payload


def run_beam_flexure_json(text: str) -> BeamFlexureRun:
    """Parse strict JSON then use the same service pipeline. Units: field suffixes."""
    payload = _parse_section_json(text, ("DESIGN", "ASSESS"))
    if payload["operation"] == "DESIGN":
        return design_beam_flexure(payload)
    return assess_beam_flexure(payload)


def beam_flexure_report(run: BeamFlexureRun) -> str:
    """Render revalidated results, failures and warnings. Units: payload-defined."""
    from struct_ai.design.beam_models import BeamFlexureRun
    from struct_ai.reporting.beam_flexure import render_beam_report

    if not isinstance(run, BeamFlexureRun):
        raise InputOutOfRange(
            "A beam report requires a completed, hashed beam-section run.",
            clause="M1 REPORT INPUT CONTRACT (not an engineering code clause)",
            value=type(run).__name__,
            limit="BeamFlexureRun from the deterministic service",
        )
    try:
        checked_run = BeamFlexureRun.model_validate(run.model_dump(warnings="error"))
    except (ValidationError, PydanticSerializationError) as error:
        raise InputOutOfRange(
            "Beam payload failed integrity/contract validation; no report was rendered.",
            clause="M1 REPORT INPUT CONTRACT (not an engineering code clause)",
            value=str(error),
            limit="unaltered, self-consistent section result with its matching hash",
        ) from error
    return render_beam_report(checked_run)


def validate_beam_checks(data: BaseModel | Mapping[str, Any]) -> BeamCheckInput:
    """
    Validate the explicitly selected M2 subcheck, including constructed models. Units:
    suffixes.
    """
    from struct_ai.design.beam_check_models import (
        BeamShearTorsionInput,
        CoverSpacingInput,
        DeflectionCheckInput,
        DevelopmentLengthInput,
    )

    models = {
        "SHEAR_TORSION": BeamShearTorsionInput,
        "DEVELOPMENT_LENGTH": DevelopmentLengthInput,
        "COVER_SPACING": CoverSpacingInput,
        "DEFLECTION_LIMITS": DeflectionCheckInput,
    }
    operation = (
        getattr(data, "operation", None)
        if isinstance(data, BaseModel)
        else (data.get("operation") if isinstance(data, Mapping) else None)
    )
    if not isinstance(operation, str) or operation not in models:
        raise InputOutOfRange(
            "An explicit supported beam-component operation is required.",
            clause="M2 INPUT CONTRACT (not a code allowance)",
            value=operation,
            limit=tuple(models),
        )
    return _validate_section_input(data, models[operation], milestone="M2")


def assess_beam_checks(
    data: BaseModel | Mapping[str, Any],
    *,
    data_root: Path | None = None,
) -> BeamCheckRun:
    """Run only requested draft subchecks; no building/member approval. Units: field suffixes."""
    from struct_ai.design.beam_checks import calculate_beam_checks

    request = validate_beam_checks(data)
    registry = CodeRegistry.load(resource_path("codes") if data_root is None else data_root)
    try:
        return calculate_beam_checks(request, registry)
    except (ArithmeticError, ValidationError) as error:
        raise SolverFailure(
            "Beam component arithmetic/result-contract failure; no result was published.",
            clause="M2 NUMERICAL RESULT DOMAIN (not a code allowance)",
            value=str(error),
            limit="finite self-consistent subcheck result",
        ) from error


def run_beam_checks_json(text: str) -> BeamCheckRun:
    """Strict bounded JSON ingress shared with flexure. Units: explicit field suffixes."""
    return assess_beam_checks(
        _parse_section_json(
            text, ("SHEAR_TORSION", "DEVELOPMENT_LENGTH", "COVER_SPACING", "DEFLECTION_LIMITS")
        )
    )


def beam_checks_report(run: BeamCheckRun) -> str:
    """Render revalidated values/checks, never perform report-side engineering. Units: payload."""
    from struct_ai.design.beam_check_models import BeamCheckRun
    from struct_ai.reporting.beam_checks import render_component_report

    if not isinstance(run, BeamCheckRun):
        raise InputOutOfRange(
            "A component report requires a completed hashed run.",
            clause="M2 REPORT CONTRACT",
            value=type(run).__name__,
            limit="BeamCheckRun from engine_service",
        )
    try:
        checked = BeamCheckRun.model_validate(run.model_dump(warnings="error"))
    except (ValidationError, PydanticSerializationError) as error:
        raise InputOutOfRange(
            "Component report integrity/contract validation failed.",
            clause="M2 REPORT CONTRACT",
            value=str(error),
            limit="unaltered result and matching hash",
        ) from error
    return render_component_report(checked)


def validate_column_assessment(
    data: ColumnAssessmentInput | Mapping[str, Any],
) -> ColumnAssessmentInput:
    """Validate explicit column data; infer no lengths/actions/cage. Units: suffixes."""
    from struct_ai.design.column_models import ColumnAssessmentInput

    return _validate_section_input(data, ColumnAssessmentInput, milestone="M3")


def assess_column(
    data: ColumnAssessmentInput | Mapping[str, Any], *, data_root: Path | None = None
) -> ColumnAssessmentRun:
    """Run deterministic short-column section checks, not a building. Units: suffixes."""
    from struct_ai.design.column_interaction import calculate_column_assessment

    request = validate_column_assessment(data)
    registry = CodeRegistry.load(resource_path("codes") if data_root is None else data_root)
    try:
        return calculate_column_assessment(request, registry)
    except (ArithmeticError, ValidationError) as error:
        raise SolverFailure(
            "Column arithmetic/result-contract failure; no result was published.",
            clause="M3 NUMERICAL RESULT DOMAIN (not a code allowance)",
            value=str(error),
            limit="finite self-consistent column assessment and equilibrium",
        ) from error


def run_column_json(text: str) -> ColumnAssessmentRun:
    """Bounded strict JSON through the same column service. Units: explicit suffixes."""
    return assess_column(_parse_section_json(text, ("COLUMN_INTERACTION",)))


def column_report(run: ColumnAssessmentRun) -> str:
    """Revalidate hash/contracts before showing a calculation trace. Units: returned payload."""
    from struct_ai.design.column_models import ColumnAssessmentRun
    from struct_ai.reporting.columns import render_column_report

    checked = validate_section_run(run)
    if not isinstance(checked, ColumnAssessmentRun):
        raise InputOutOfRange(
            "A column report requires a completed column run.",
            clause="M3 REPORT CONTRACT",
            value=type(checked).__name__,
            limit="ColumnAssessmentRun",
        )
    return render_column_report(checked)


def validate_ductile_checks(data: BaseModel | Mapping[str, Any]) -> DuctileInput:
    """Require an explicit M4 subcheck and revalidate constructed models. Units: suffixes."""
    from struct_ai.design.ductile_models import (
        DuctileBeamInput,
        DuctileColumnInput,
        DuctileJointInput,
    )

    models = {
        "DUCTILE_BEAM": DuctileBeamInput,
        "DUCTILE_COLUMN": DuctileColumnInput,
        "DUCTILE_JOINT": DuctileJointInput,
    }
    operation = (
        getattr(data, "operation", None)
        if isinstance(data, BaseModel)
        else (data.get("operation") if isinstance(data, Mapping) else None)
    )
    if not isinstance(operation, str) or operation not in models:
        raise InputOutOfRange(
            "An explicit supported ductile component operation is required.",
            clause="M4 COMPONENT INPUT CONTRACT (not code compliance)",
            value=operation,
            limit=tuple(models),
        )
    return _validate_section_input(data, models[operation], milestone="M4 SUBCHECKS")


def assess_ductile_checks(
    data: BaseModel | Mapping[str, Any], *, data_root: Path | None = None
) -> DuctileRun:
    """Deterministic supplied-component subchecks, not complete ductile design. Units: suffixes."""
    from struct_ai.design.ductile_detailing import calculate_ductile_checks

    request = validate_ductile_checks(data)
    registry = CodeRegistry.load(resource_path("codes") if data_root is None else data_root)
    try:
        return calculate_ductile_checks(request, registry)
    except (ArithmeticError, ValidationError) as error:
        raise SolverFailure(
            "Ductile component arithmetic/result-contract failure; no result was published.",
            clause="M4 NUMERICAL RESULT DOMAIN (not a code allowance)",
            value=str(error),
            limit="finite self-consistent subchecks, explicit strictness and complete trace",
        ) from error


def run_ductile_checks_json(text: str) -> DuctileRun:
    """Strict bounded ingress through the same service, never UI/LLM engineering."""
    return assess_ductile_checks(
        _parse_section_json(text, ("DUCTILE_BEAM", "DUCTILE_COLUMN", "DUCTILE_JOINT"))
    )


def ductile_checks_report(run: DuctileRun) -> str:
    """Revalidate result/hash then render exact returned quantities, comparisons and scope."""
    from struct_ai.design.ductile_models import DuctileRun
    from struct_ai.reporting.ductile import render_ductile_report

    checked = validate_section_run(run)
    if not isinstance(checked, DuctileRun):
        raise InputOutOfRange(
            "A ductile report requires a completed ductile component run.",
            clause="M4 COMPONENT REPORT CONTRACT",
            value=type(checked).__name__,
            limit="DuctileRun",
        )
    return render_ductile_report(checked)


def validate_footing_input(
    data: SquareFootingInput | Mapping[str, Any],
) -> SquareFootingInput:
    """External project facts only; no derived actions/SBC or guessed scope. Units: suffixes."""
    from struct_ai.design.footing_models import SquareFootingInput

    return _validate_section_input(data, SquareFootingInput, milestone="SQUARE FOOTING SUBCHECKS")


def calculate_footing(
    data: SquareFootingInput | Mapping[str, Any], *, data_root: Path | None = None
) -> FootingRun:
    """Size/check one bounded axial square pad, NOT complete foundation design. Units: suffixes."""
    from struct_ai.design.footing_checks import calculate_square_footing

    request = validate_footing_input(data)
    registry = CodeRegistry.load(resource_path("codes") if data_root is None else data_root)
    try:
        return calculate_square_footing(request, registry)
    except (ArithmeticError, ValidationError) as error:
        raise SolverFailure(
            "Footing arithmetic/result-contract failure; no result was published.",
            clause="SQUARE FOOTING NUMERICAL RESULT DOMAIN (not a code allowance)",
            value=str(error),
            limit="finite self-consistent footing subchecks and explicit limitations",
        ) from error


def run_footing_json(text: str) -> FootingRun:
    """Use the same strict bounded ingress/service as native forms. Units: suffixes."""
    return calculate_footing(_parse_section_json(text, ("SQUARE_FOOTING",)))


def footing_report(run: FootingRun) -> str:
    """Revalidate hash/contracts and display returned facts only. Units: returned payload."""
    from struct_ai.design.footing_models import FootingRun
    from struct_ai.reporting.footing import render_footing_report

    checked = validate_section_run(run)
    if not isinstance(checked, FootingRun):
        raise InputOutOfRange(
            "A footing report requires a completed footing subcheck run.",
            clause="SQUARE FOOTING REPORT CONTRACT",
            value=type(checked).__name__,
            limit="FootingRun from the deterministic service",
        )
    return render_footing_report(checked)


def validate_footing_transfer_input(
    data: FootingTransferInput | Mapping[str, Any],
) -> FootingTransferInput:
    """Explicit continued-bar facts; no dowel/lap/scope inference. Units: suffixes."""
    from struct_ai.design.footing_transfer_models import FootingTransferInput

    return _validate_section_input(data, FootingTransferInput, milestone="FOOTING TRANSFER")


def assess_footing_transfer(
    data: FootingTransferInput | Mapping[str, Any], *, data_root: Path | None = None
) -> FootingTransferRun:
    """Bearing and full-stress continued-bar checks, not complete connection design."""
    from struct_ai.design.footing_transfer import assess_transfer

    request = validate_footing_transfer_input(data)
    registry = CodeRegistry.load(resource_path("codes") if data_root is None else data_root)
    try:
        return assess_transfer(request, registry)
    except (ArithmeticError, ValidationError) as error:
        raise SolverFailure(
            "Transfer arithmetic/result-contract failure; no result was published.",
            clause="FOOTING TRANSFER NUMERICAL DOMAIN (not a code allowance)",
            value=str(error),
            limit="finite self-consistent transfer checks and explicit limitations",
        ) from error


def run_footing_transfer_json(text: str) -> FootingTransferRun:
    """Same strict transport as native forms. Units: suffixes."""
    return assess_footing_transfer(_parse_section_json(text, ("FOOTING_TRANSFER",)))


def footing_transfer_report(run: FootingTransferRun) -> str:
    """Display returned facts only; no engineering in presentation. Units: payload."""
    from struct_ai.design.footing_transfer_models import FootingTransferRun
    from struct_ai.reporting.footing_transfer import render_transfer_report

    checked = validate_section_run(run)
    if not isinstance(checked, FootingTransferRun):
        raise InputOutOfRange(
            "A transfer report requires a completed transfer subcheck run.",
            clause="FOOTING TRANSFER REPORT CONTRACT",
            value=type(checked).__name__,
            limit="FootingTransferRun from the deterministic service",
        )
    return render_transfer_report(checked)


def list_section_tools() -> tuple[SectionTool, ...]:
    """List only implemented desktop operations; no building capability inference. Units: none."""
    from struct_ai.services.section_forms import TOOLS

    return TOOLS


def section_form_definition(tool_id: str) -> FormNode:
    """Return service-owned immutable field metadata for the actual input schema. Units: labels."""
    from struct_ai.services.section_forms import definition

    return definition(tool_id)


def section_choice_label(
    value: str, *, tool_id: str | None = None, field_path: str | None = None
) -> str:
    """Return readable fixed/enum conventions for display, not a code default. Units: none."""
    from struct_ai.services.section_forms import choice_label

    return choice_label(value, tool_id=tool_id, field_path=field_path)


def blank_section_form(tool_id: str) -> dict[str, str]:
    """Start empty, with no engineering values or implied null/boolean choices. Units: labels."""
    from struct_ai.services.section_forms import blank_fields

    return blank_fields(tool_id)


def validate_section_form(tool_id: str, fields: Mapping[str, str]) -> BaseModel:
    """
    Parse form text behind the sole service boundary; reuse strict domain models. Units: labels.
    """
    from struct_ai.services.section_forms import parse_fields, tool_model

    return _validate_section_input(
        parse_fields(tool_id, fields), tool_model(tool_id), milestone="DESKTOP SECTION"
    )


def _validate_legacy_shear_history_fields(fields: Mapping[str, str]) -> BaseModel:
    """Read-only saved v1 shear validation; never a fresh calculation route."""
    from struct_ai.design.beam_check_models import LegacyBeamShearTorsionInput
    from struct_ai.services.section_forms import parse_legacy_shear_history_fields

    return _validate_section_input(
        parse_legacy_shear_history_fields(fields),
        LegacyBeamShearTorsionInput,
        milestone="HISTORICAL SHEAR INPUT (unclassified member/actions)",
    )


def _validate_legacy_development_history_fields(fields: Mapping[str, str]) -> BaseModel:
    """Read-only saved-result validation; never assign the newly required bar surface."""
    from struct_ai.design.beam_check_models import DevelopmentLengthInput
    from struct_ai.services.section_forms import parse_legacy_development_history_fields

    return _validate_section_input(
        parse_legacy_development_history_fields(fields),
        DevelopmentLengthInput,
        milestone="HISTORICAL DEVELOPMENT INPUT (bar surface not recorded)",
    )


def _validate_legacy_beam_history_fields(fields: Mapping[str, str]) -> BaseModel:
    """Read-only saved-result validation, not a fresh engineering route. Units: field labels."""
    from struct_ai.design.ductile_models import LegacyDuctileBeamInput
    from struct_ai.services.section_forms import parse_legacy_ductile_beam_fields

    return _validate_section_input(
        parse_legacy_ductile_beam_fields(fields),
        LegacyDuctileBeamInput,
        milestone="HISTORICAL BEAM INPUT (no confinement)",
    )


def section_form_from_json(tool_id: str, text: str) -> dict[str, str]:
    """
    Import explicit JSON without running a calculation or silently changing types. Units:
    labels.
    """
    from struct_ai.services.section_forms import SHEAR_SCOPE_FIELDS, fields_from_input, tool_model

    payload = _parse_section_json(
        text,
        (
            "DESIGN",
            "ASSESS",
            "SHEAR_TORSION",
            "DEVELOPMENT_LENGTH",
            "COVER_SPACING",
            "DEFLECTION_LIMITS",
            "COLUMN_INTERACTION",
            "DUCTILE_BEAM",
            "DUCTILE_COLUMN",
            "DUCTILE_JOINT",
            "SQUARE_FOOTING",
            "FOOTING_TRANSFER",
        ),
    )
    if (
        tool_id == "shear_torsion"
        and payload["operation"] == "SHEAR_TORSION"
        and not SHEAR_SCOPE_FIELDS.intersection(payload)
    ):
        # Import old input as an incomplete editable draft; never infer role/action scope.
        from struct_ai.design.beam_check_models import LegacyBeamShearTorsionInput

        legacy = _validate_section_input(
            payload, LegacyBeamShearTorsionInput, milestone="HISTORICAL SHEAR IMPORT"
        )
        return fields_from_input(
            tool_id, legacy.model_dump() | {key: "" for key in SHEAR_SCOPE_FIELDS}
        )
    checked = _validate_section_input(payload, tool_model(tool_id), milestone="DESKTOP SECTION")
    return fields_from_input(tool_id, checked.model_dump())


def run_section_form(
    tool_id: str, fields: Mapping[str, str], *, progress: Callable[[str], None] | None = None
) -> (
    BeamFlexureRun
    | BeamCheckRun
    | ColumnAssessmentRun
    | DuctileRun
    | FootingRun
    | FootingTransferRun
):
    """
    Use existing section functions without UI-side mathematics. Units: explicit input suffixes.
    """
    if progress:
        progress("1 / 3 · Validating explicit form inputs")
    request = validate_section_form(tool_id, fields)
    if progress:
        progress("2 / 3 · Running deterministic section calculations and checks")
    if tool_id == "flexure_design":
        run = design_beam_flexure(request)
    elif tool_id == "flexure_assessment":
        run = assess_beam_flexure(request)
    elif tool_id == "column_interaction":
        run = assess_column(request)
    elif tool_id == "square_footing":
        run = calculate_footing(request)
    elif tool_id == "footing_transfer":
        run = assess_footing_transfer(request)
    elif tool_id in ("ductile_beam", "ductile_column", "ductile_joint"):
        run = assess_ductile_checks(request)
    else:
        run = assess_beam_checks(request)
    if progress:
        progress("3 / 3 · Returning checked payload, provenance and integrity hash")
    return run


def start_section_job(tool_id: str, fields: dict[str, str]) -> SectionJob:
    """Start a real, isolated, cancellable section job; no GUI or LLM imported. Units: labels."""
    from struct_ai.services.section_jobs import SectionJob

    return SectionJob(tool_id, fields)


def validate_section_run(
    payload: BaseModel | Mapping[str, Any],
) -> (
    BeamFlexureRun
    | BeamCheckRun
    | ColumnAssessmentRun
    | DuctileRun
    | FootingRun
    | FootingTransferRun
):
    """
    Revalidate a returned/saved payload and hash, never certify it as an engineering design.
    Units: source.
    """
    from struct_ai.design.beam_check_models import BeamCheckRun
    from struct_ai.design.beam_models import BeamFlexureRun
    from struct_ai.design.column_models import ColumnAssessmentRun
    from struct_ai.design.ductile_models import DuctileRun
    from struct_ai.design.footing_models import FootingRun
    from struct_ai.design.footing_transfer_models import FootingTransferRun

    try:
        data = (
            payload.model_dump(mode="json", warnings="error")
            if isinstance(payload, BaseModel)
            else dict(payload)
        )
        kind = data.get("result", {}).get("kind")
        model = {
            "DRAFT_BEAM_FLEXURE": BeamFlexureRun,
            "DRAFT_BEAM_COMPONENT_CHECKS": BeamCheckRun,
            "DRAFT_COLUMN_INTERACTION": ColumnAssessmentRun,
            "DRAFT_DUCTILE_COMPONENT_CHECKS": DuctileRun,
            "DRAFT_SQUARE_FOOTING_CHECKS": FootingRun,
            "DRAFT_COLUMN_FOOTING_TRANSFER": FootingTransferRun,
        }.get(kind)
        if model is None:
            raise ValueError("Unsupported section-result kind")
        # JSON mode handles the explicitly serialized tuples without coercing input values.
        return model.model_validate_json(json.dumps(data, allow_nan=False))
    except (
        ValidationError,
        PydanticSerializationError,
        ValueError,
        TypeError,
        AttributeError,
    ) as error:
        raise InputOutOfRange(
            "Section result failed its strict contract or integrity hash.",
            clause="SECTION RESULT INTEGRITY (not engineering verification)",
            value=str(error),
            limit="an unchanged supported service result with a matching hash",
        ) from error


def transfer_draft_from_footing(run: BaseModel | Mapping[str, Any]) -> dict[str, str]:
    """Copy a passing pad's returned candidate facts only; no acknowledgements or run.

    The width is a calculated draft candidate, not evidence of an as-built pad. Column grade,
    column bars, embedment, source choice and all declarations remain blank for the user.
    Units: unchanged explicit form labels.
    """
    checked = validate_section_run(run)
    if (
        checked.result.kind != "DRAFT_SQUARE_FOOTING_CHECKS"
        or checked.result.status != "DRAFT_FOOTING_SUBCHECKS_PASS"
        or checked.result.layout is None
    ):
        raise ScopeRefusal(
            "Only a completed passing pad candidate can supply draft transfer facts.",
            clause="DESKTOP PAD-TO-TRANSFER COPY (not an engineering approval)",
            value=checked.result.kind,
            limit="current passing square-pad result with returned candidate layout",
        )
    c, p, layout = (
        checked.result.inputs.column,
        checked.result.inputs.provision,
        checked.result.layout,
    )
    fields = blank_section_form("footing_transfer")
    fields.update(
        {
            "column.width_x_mm": str(c.width_x_mm),
            "column.depth_y_mm": str(c.depth_y_mm),
            "column.factored_compression_kn": str(c.factored_compression_kn),
            "column.reaction_reference": c.reaction_reference,
            "pad.concrete_grade": p.concrete_grade,
            "pad.square_width_mm": str(layout.square_width_mm),
            "pad.thickness_mm": str(p.thickness_mm),
            "pad.bottom_cover_mm": str(p.cover_mm),
        }
    )
    return fields


def section_report(run: BaseModel | Mapping[str, Any]) -> str:
    """Render the same existing report used by file commands; no recalculation. Units: source."""
    checked = validate_section_run(run)
    if checked.result.kind == "DRAFT_BEAM_FLEXURE":
        return beam_flexure_report(checked)
    if checked.result.kind == "DRAFT_COLUMN_INTERACTION":
        return column_report(checked)
    if checked.result.kind == "DRAFT_DUCTILE_COMPONENT_CHECKS":
        return ductile_checks_report(checked)
    if checked.result.kind == "DRAFT_SQUARE_FOOTING_CHECKS":
        return footing_report(checked)
    if checked.result.kind == "DRAFT_COLUMN_FOOTING_TRANSFER":
        return footing_transfer_report(checked)
    return beam_checks_report(checked)


def list_section_samples(tool_id: str) -> tuple[SectionSample, ...]:
    """Offer explicit labelled samples; never load one automatically. Units: input-specific."""
    from struct_ai.services.section_forms import tool_model
    from struct_ai.services.section_samples import listed_samples

    tool_model(tool_id)
    return tuple(sample for sample in listed_samples() if sample.tool_id == tool_id)


def load_section_sample(tool_id: str, sample_id: str) -> dict[str, str]:
    """
    Read only an explicitly requested sample; data is not a design recommendation. Units:
    labels.
    """
    from struct_ai.services.section_samples import sample_json

    return section_form_from_json(tool_id, sample_json(tool_id, sample_id))


def eq26_reference_catalogue() -> dict[str, Any]:
    """Copy source-labelled historical numeric inputs, not results or a new building API."""
    from struct_ai.services.section_references import catalogue

    return catalogue().model_dump(mode="json")


def eq26_reference_report() -> str:
    """Return recorded source comparison and limitations, not current-workspace approval."""
    from struct_ai.services.section_references import recorded_report

    return recorded_report()


def read_section_input_file(path: Path, tool_id: str) -> dict[str, str]:
    """Load explicit section input into a form without calculating. Units: input suffixes."""
    from struct_ai.services.section_workspace import read_text

    return section_form_from_json(tool_id, read_text(path))


def save_section_workspace(
    path: Path,
    tool_id: str,
    fields: Mapping[str, str],
    run: BaseModel | None,
    *,
    expected_file_digest: str | None = None,
) -> str:
    """
    Persist a section draft, not BuildingInput; overwrite requires the unchanged file hash.
    Units: text.
    """
    from struct_ai.services.section_workspace import make_workspace, save_workspace

    return save_workspace(path, make_workspace(tool_id, fields, run), expected_file_digest)


def load_section_workspace(path: Path) -> tuple[WorkspaceFile, str]:
    """
    Load validated draft/history; clients must rerun before publishing current results. Units:
    source.
    """
    from struct_ai.services.section_workspace import load_workspace

    return load_workspace(path)


def section_workspace_fields(document: WorkspaceFile) -> dict[str, str]:
    """Restore current form controls without modifying old document/result hashes. Units: text."""
    from struct_ai.services.section_workspace import editable_workspace_fields

    return editable_workspace_fields(document)


def export_section_file(
    path: Path, kind: str, tool_id: str, fields: Mapping[str, str], run: BaseModel | None
) -> None:
    """Export input, current result or exact trace to a new path only. Units: source payload."""
    from struct_ai.services.section_workspace import export_new

    export_new(path, kind, tool_id, fields, run)


def assistant_defaults() -> dict[str, str]:
    """Visible operational preferences, never engineering/model-selection defaults. Units: none."""
    from struct_ai.services.assistant_models import (
        DEFAULT_ENDPOINT,
        RECOMMENDED_MODEL,
        VISION_CANDIDATE_MODEL,
    )

    return {
        "endpoint": DEFAULT_ENDPOINT,
        "recommended_model": RECOMMENDED_MODEL,
        "vision_candidate_model": VISION_CANDIDATE_MODEL,
    }


def assistant_field_guide(tool_id: str) -> str:
    """List exact editable identifiers and units without calling a model. Units: form labels."""
    from struct_ai.services.section_assistant import field_guide

    return field_guide(tool_id)


def make_assistant_request(action: str, endpoint: str, **context: Any) -> AssistantRequest:
    """Validate an explicit one-shot context without network I/O. Units: input-defined."""
    from struct_ai.services.section_assistant import make_request

    return make_request(action, endpoint, **context)


def start_assistant_job(request: AssistantRequest | Mapping[str, Any]) -> AssistantJob:
    """
    Isolate real local HTTP; deterministic calculation services never call this. Units: source.
    """
    from struct_ai.services.assistant_jobs import AssistantJob

    return AssistantJob(request)


def run_assistant_request(
    request: AssistantRequest | Mapping[str, Any], *, progress: Callable[[str], None] | None = None
) -> AssistantPacket:
    """
    Extract reviewable fields/select existing references; never calculate or run tools. Units:
    source.
    """
    from struct_ai.services.section_assistant import run_request

    return run_request(request, progress=progress)


def validate_assistant_reply(
    payload: Any, request: AssistantRequest | Mapping[str, Any]
) -> AssistantPacket:
    """Recheck request binding, exact quotes, integrity and service rendering. Units: source."""
    from struct_ai.services.section_assistant import validate_reply

    return validate_reply(payload, request)


def export_assistant_test_report(path: Path, payload: Any, request: Any) -> str:
    """Save one intact fixed-suite receipt to a new file only; no project data. Units: UTF-8."""
    from struct_ai.services.assistant_models import refusal
    from struct_ai.services.section_assistant import checked_request, validate_reply
    from struct_ai.services.section_workspace import _write_new

    checked = checked_request(request)
    if checked.action != "test":
        raise refusal("Only a completed fixed-prompt test can be saved here.", "action", "test")
    packet = validate_reply(payload, checked)
    document = {
        "kind": "LOCAL_OLLAMA_FIXED_TEST_REPORT_V1",
        "request": checked.model_dump(mode="json"),
        "packet": packet.model_dump(mode="json"),
    }
    try:
        return _write_new(path, json.dumps(document, ensure_ascii=False, indent=2) + "\n")
    except OSError as error:
        raise refusal(
            "Could not save the test report. Choose a NEW writable file; no existing file "
            "is overwritten.",
            type(error).__name__,
            "new writable regular file",
        ) from error


def apply_assistant_proposal(
    payload: Any,
    request: Any,
    *,
    tool_id: str,
    current_fields: Mapping[str, str],
    selected_paths: list[str],
) -> dict[str, str]:
    """Only an explicit human review may change draft fields; never calculate. Units: source."""
    from struct_ai.services.section_assistant import apply_proposal

    return apply_proposal(
        payload,
        request,
        tool_id=tool_id,
        current_fields=current_fields,
        selected_paths=selected_paths,
    )


def release_assistant_model(endpoint: str, model: str) -> None:
    """
    Best-effort cancellation cleanup with an explicit failure if release is unconfirmed. Units:
    s.
    """
    from struct_ai.services.assistant_jobs import release_model

    release_model(endpoint, model)


def pdf_intake_fields() -> tuple[tuple[str, str], ...]:
    """Human questions, never inferred engineering data."""
    from struct_ai.services.building_intake import FIELDS

    return FIELDS


def blank_building_facts() -> dict[str, str]:
    from struct_ai.services.building_intake import blank_facts

    return blank_facts()


def inspect_layout_pdf(path: Path, page_number: int) -> Any:
    """Render a selected bounded PDF locally; GUI calls the spawned job instead."""
    from struct_ai.services.pdf_layout import inspect_pdf

    return inspect_pdf(path, page_number)


def validate_layout_page(payload: Any) -> Any:
    from struct_ai.services.pdf_layout import validate_page

    return validate_page(payload)


def layout_pdf_reference(payload: Any) -> Any:
    from struct_ai.services.pdf_layout import pdf_reference

    return pdf_reference(payload)


def make_layout_vision_request(
    endpoint: str, model: str, digest: str, page: Any, consent: bool
) -> Any:
    from struct_ai.services.pdf_layout import make_vision_request

    return make_vision_request(endpoint, model, digest, page, consent)


def review_layout_pdf(request: Any, *, progress: Callable[[str], None] | None = None) -> Any:
    from struct_ai.services.pdf_layout import run_vision

    return run_vision(request, progress=progress)


def validate_layout_review(payload: Any, request: Any) -> Any:
    from struct_ai.services.pdf_layout import validate_vision

    return validate_vision(payload, request)


def start_pdf_intake_job(action: str, **context: Any) -> Any:
    from struct_ai.services.pdf_intake_jobs import PDFIntakeJob

    return PDFIntakeJob(action, **context)


def make_building_intake(fields: Mapping[str, str], reference: Any) -> Any:
    from struct_ai.services.building_intake import make_intake

    return make_intake(fields, reference)


def building_intake_blockers(fields: Mapping[str, str], reference: Any) -> tuple[str, ...]:
    from struct_ai.services.building_intake import blockers

    return blockers(fields, reference)


def save_building_intake(path: Path, document: Any) -> Any:
    from struct_ai.services.building_intake import save_intake

    return save_intake(path, document)


def open_building_intake(path: Path) -> Any:
    from struct_ai.services.building_intake import open_intake

    return open_intake(path)


# Explicit surface-load arithmetic is separate from frame, seismic and building design.
def validate_multicase_frame_input(payload: Any) -> Any:
    """Validate explicit compatible source snapshots and signed factor rows."""
    from struct_ai.services.frame_multicase import validate_input

    return validate_input(payload)


def parse_multicase_frame_fields(
    basis_reference: str, sources: list[dict[str, Any]], rows: list[list[str]], confirmed: bool
) -> Any:
    from struct_ai.services.frame_multicase import parse_fields

    return parse_fields(basis_reference, sources, rows, confirmed)


def run_multicase_frame(inputs: Any, *, progress: Callable[[str], None] | None = None) -> Any:
    """Replay single-case sources then superpose, without a building-design claim."""
    from struct_ai.services.frame_multicase import run

    return run(inputs, progress=progress)


def start_multicase_frame_job(inputs: Any) -> Any:
    from struct_ai.services.frame_multicase_jobs import MultiFrameJob

    return MultiFrameJob(inputs)


def validate_multicase_frame_run(payload: Any) -> Any:
    from struct_ai.services.frame_multicase import validate_run

    return validate_run(payload)


def open_multicase_source(path: Path) -> Any:
    from struct_ai.services.frame_multicase import open_source

    return open_source(path)


def illustrative_multicase_iitgn(names: list[str] | tuple[str, ...]) -> list[dict[str, Any]]:
    from struct_ai.services.frame_multicase import illustrative_iitgn_table_12

    return illustrative_iitgn_table_12(names)


def save_multicase_frame_result(path: Path, run: Any) -> str:
    from struct_ai.services.frame_multicase import save_result

    return save_result(path, run)


def open_multicase_frame_inputs(path: Path) -> Any:
    from struct_ai.services.frame_multicase import open_inputs

    return open_inputs(path)


def multicase_frame_report(run: Any) -> str:
    from struct_ai.services.frame_multicase import report

    return report(run)


def multicase_relative_translations(run: Any) -> Any:
    """Unamplified concurrent joint differences; not a code drift check."""
    from struct_ai.services.frame_multicase import relative_translations

    return relative_translations(run)


def multicase_translation_report(run: Any) -> str:
    from struct_ai.services.frame_multicase import translation_report

    return translation_report(run)


def multicase_member_report(run: Any, member_tag: int, x_m: float) -> str:
    from struct_ai.services.frame_multicase import selected_member_report

    return selected_member_report(run, member_tag, x_m)


def prepare_multicase_section_action_draft(
    run: Any, combination_name: str, member_tag: int, x_m: float
) -> dict[str, Any]:
    from struct_ai.services.frame_multicase import prepare_section_action_draft

    return prepare_section_action_draft(run, combination_name, member_tag, x_m)


def save_multicase_frame_report(path: Path, run: Any) -> str:
    from struct_ai.services.frame_multicase import save_report

    return save_report(path, run)


def save_multicase_translation_report(path: Path, run: Any) -> str:
    from struct_ai.services.frame_multicase import save_translation_report

    return save_translation_report(path, run)


def save_multicase_member_report(path: Path, run: Any, member_tag: int, x_m: float) -> str:
    from struct_ai.services.frame_multicase import save_member_report

    return save_member_report(path, run, member_tag, x_m)


def parse_seismic_arithmetic_fields(fields: dict[str, str], confirmed: bool) -> Any:
    """Parse explicit coefficient/weight arithmetic inputs, without a seismic analysis."""
    from struct_ai.services.seismic_arithmetic import parse_fields

    return parse_fields(fields, confirmed)


def seismic_arithmetic_fields_from_input(inputs: Any) -> dict[str, str]:
    from struct_ai.services.seismic_arithmetic import format_fields

    return format_fields(inputs)


def run_seismic_arithmetic(inputs: Any) -> Any:
    from struct_ai.services.seismic_arithmetic import run

    return run(inputs)


def validate_seismic_arithmetic_run(payload: Any) -> Any:
    from struct_ai.services.seismic_arithmetic import validate_run

    return validate_run(payload)


def seismic_arithmetic_report(run: Any) -> str:
    from struct_ai.services.seismic_arithmetic import report

    return report(run)


def save_seismic_arithmetic_result(path: Path, run: Any) -> str:
    from struct_ai.services.seismic_arithmetic import save_result

    return save_result(path, run)


def open_seismic_arithmetic_inputs(path: Path) -> dict[str, str]:
    from struct_ai.services.seismic_arithmetic import open_inputs

    return open_inputs(path)


def save_seismic_arithmetic_report(path: Path, run: Any) -> str:
    from struct_ai.services.seismic_arithmetic import save_report

    return save_report(path, run)


def validate_surface_load_input(payload: Any) -> Any:
    from struct_ai.services.surface_loads import validate_input

    return validate_input(payload)


def parse_surface_load_fields(fields: dict[str, str], confirmed: bool) -> Any:
    from struct_ai.services.surface_loads import parse_fields

    return parse_fields(fields, confirmed)


def surface_load_fields_from_input(inputs: Any) -> dict[str, str]:
    from struct_ai.services.surface_loads import format_fields

    return format_fields(inputs)


def run_surface_load_takedown(inputs: Any) -> Any:
    from struct_ai.services.surface_loads import run

    return run(inputs)


def validate_surface_load_run(payload: Any) -> Any:
    from struct_ai.services.surface_loads import validate_run

    return validate_run(payload)


def save_surface_load_result(path: Path, run: Any) -> str:
    from struct_ai.services.surface_loads import save_result

    return save_result(path, run)


def open_surface_load_inputs(path: Path) -> dict[str, str]:
    from struct_ai.services.surface_loads import open_inputs

    return open_inputs(path)


def surface_load_report(run: Any) -> str:
    from struct_ai.services.surface_loads import report

    return report(run)


def save_surface_load_report(path: Path, run: Any) -> str:
    from struct_ai.services.surface_loads import save_report

    return save_report(path, run)


# Experimental 3D frame: explicitly separate from design_building and BuildingInput.
def validate_grid_frame_input(payload: Any) -> Any:
    from pydantic import ValidationError

    from struct_ai.arms.frame_models import GridFrameInput
    from struct_ai.exceptions import InputOutOfRange

    try:
        if isinstance(payload, GridFrameInput):
            payload = payload.model_dump(mode="json", warnings="error")
        return GridFrameInput.model_validate(payload)
    except (ValidationError, ValueError, TypeError) as error:
        raise InputOutOfRange(
            "Experimental frame inputs are incomplete or outside software limits.",
            clause="EXPERIMENTAL GRID FRAME INPUT (software bounds, not code limits)",
            value=str(error),
            limit="all explicit finite fields and confirmed restricted scope",
        ) from error


def run_grid_frame(inputs: Any, *, progress: Callable[[str], None] | None = None) -> Any:
    from struct_ai.arms.grid_frame import solve_grid_frame

    return solve_grid_frame(validate_grid_frame_input(inputs), progress or (lambda _message: None))


def validate_grid_frame_pair_input(payload: Any) -> Any:
    from pydantic import ValidationError

    from struct_ai.arms.frame_pair_models import GridFramePairInput
    from struct_ai.exceptions import InputOutOfRange

    try:
        if isinstance(payload, GridFramePairInput):
            payload = payload.model_dump(mode="json", warnings="error")
        return GridFramePairInput.model_validate(payload)
    except (ValidationError, ValueError, TypeError) as error:
        raise InputOutOfRange(
            "Both frame cases must be explicit, finite and within software limits.",
            clause="EXPERIMENTAL TWO-CASE FRAME INPUT (software bounds, not code limits)",
            value=str(error),
            limit="one confirmed grid and five explicit loads for each of two cases",
        ) from error


def run_grid_frame_pair(inputs: Any, *, progress: Callable[[str], None] | None = None) -> Any:
    from struct_ai.arms.frame_pair import solve_grid_frame_pair

    return solve_grid_frame_pair(
        validate_grid_frame_pair_input(inputs), progress or (lambda _message: None)
    )


def validate_grid_frame_combination_input(payload: Any) -> Any:
    from struct_ai.arms.frame_combination_models import GridFrameCombinationInput

    try:
        if isinstance(payload, GridFrameCombinationInput):
            payload = payload.model_dump(mode="json", warnings="error")
        return GridFrameCombinationInput.model_validate(payload)
    except (ValidationError, ValueError, TypeError) as error:
        raise InputOutOfRange(
            "The two cases, both manual factors and their combined loads must be explicit "
            "and within software limits.",
            clause="EXPERIMENTAL FRAME COMBINATION INPUT (not a code provision)",
            value=str(error),
            limit="two finite factors from -10 to 10 and combined loads within frame bounds",
        ) from error


def run_grid_frame_combination(
    inputs: Any, *, progress: Callable[[str], None] | None = None
) -> Any:
    from struct_ai.arms.frame_combination import solve_grid_frame_combination

    return solve_grid_frame_combination(
        validate_grid_frame_combination_input(inputs), progress or (lambda _message: None)
    )


def validate_modal_frame_input(payload: Any) -> Any:
    from struct_ai.services.frame_modal import validate_input

    return validate_input(payload)


def run_modal_frame(inputs: Any, *, progress: Callable[[str], None] | None = None) -> Any:
    from struct_ai.arms.frame_modal import solve_modal_frame

    return solve_modal_frame(
        validate_modal_frame_input(inputs), progress or (lambda _message: None)
    )


def parse_modal_frame_fields(
    grid_fields: dict[str, str], fields: dict[str, str], confirmed: bool
) -> Any:
    from struct_ai.services.frame_modal import parse_fields

    return parse_fields(grid_fields, fields, confirmed)


def grid_frame_modal_fields_for_open(inputs: Any) -> dict[str, str] | None:
    from struct_ai.services.frame_modal import fields_for_open

    return fields_for_open(inputs)


def validate_rigid_frame_input(payload: Any) -> Any:
    from struct_ai.services.frame_rigid import validate_input

    return validate_input(payload)


def run_rigid_frame(inputs: Any, *, progress: Callable[[str], None] | None = None) -> Any:
    from struct_ai.arms.frame_rigid import solve_rigid_frame

    return solve_rigid_frame(
        validate_rigid_frame_input(inputs), progress or (lambda _message: None)
    )


def parse_rigid_frame_fields(
    grid_fields: dict[str, str], arithmetic: Any, fields: dict[str, str], confirmed: bool
) -> Any:
    from struct_ai.services.frame_rigid import parse_fields

    return parse_fields(grid_fields, arithmetic, fields, confirmed)


def grid_frame_rigid_fields_for_open(inputs: Any) -> Any:
    from struct_ai.services.frame_rigid import fields_for_open

    return fields_for_open(inputs)


def validate_prescribed_lateral_input(payload: Any) -> Any:
    from struct_ai.arms.frame_lateral_models import PrescribedLateralInput

    try:
        if isinstance(payload, PrescribedLateralInput):
            payload = payload.model_dump(mode="json", warnings="error")
        return PrescribedLateralInput.model_validate_json(json.dumps(payload, allow_nan=False))
    except (ValidationError, ValueError, TypeError) as error:
        raise InputOutOfRange(
            "Prescribed lateral input is incomplete or outside software limits.",
            clause="PRESCRIBED LATERAL INPUT (not a seismic-code provision)",
            value=str(error),
            limit="explicit grid, direction, total force, offset, exponent and storey weights",
        ) from error


def run_prescribed_lateral(inputs: Any, *, progress: Callable[[str], None] | None = None) -> Any:
    from struct_ai.arms.frame_lateral import solve_prescribed_lateral

    return solve_prescribed_lateral(
        validate_prescribed_lateral_input(inputs), progress or (lambda _message: None)
    )


def validate_surface_frame_input(payload: Any) -> Any:
    from struct_ai.arms.frame_surface_models import SurfaceFrameInput

    try:
        if isinstance(payload, SurfaceFrameInput):
            payload = payload.model_dump(mode="json", warnings="error")
        return SurfaceFrameInput.model_validate_json(json.dumps(payload, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise InputOutOfRange(
            "Surface-frame inputs are incompatible or outside software limits.",
            clause="SURFACE-FRAME PATTERN (software bounds, not code limits)",
            value=str(error),
            limit="matching grids, explicit zero original loads, selected component and "
            "each beam at most 1000 kN/m",
        ) from error


def parse_surface_frame_fields(
    fields: dict[str, str], surface_run: Any, component: str, confirmed: bool
) -> Any:
    """Bind an intact source snapshot to explicit frame text and a fresh confirmation."""
    grid = parse_grid_frame_fields(fields, confirmed)
    surface = validate_surface_load_run(surface_run)
    return validate_surface_frame_input(
        {
            "grid": grid.model_dump(mode="json"),
            "surface_run": surface.model_dump(mode="json"),
            "component": component,
        }
    )


def run_surface_frame(inputs: Any, *, progress: Callable[[str], None] | None = None) -> Any:
    from struct_ai.arms.frame_surface import solve_surface_frame

    return solve_surface_frame(
        validate_surface_frame_input(inputs), progress or (lambda _message: None)
    )


def start_grid_frame_job(inputs: Any) -> Any:
    from struct_ai.services.frame_jobs import GridFrameJob

    return GridFrameJob(inputs)


def validate_grid_frame_run(payload: Any) -> Any:
    from struct_ai.services.frame_files import validate_run

    return validate_run(payload)


def save_grid_frame_result(path: Path, run: Any) -> str:
    from struct_ai.services.frame_files import save_result

    return save_result(path, run)


def open_grid_frame_inputs(path: Path) -> Any:
    from struct_ai.services.frame_files import open_inputs

    return open_inputs(path)


def grid_frame_fields() -> Any:
    from struct_ai.services.frame_forms import FIELDS

    return FIELDS


def parse_grid_frame_fields(fields: dict[str, str], confirmed: bool) -> Any:
    from struct_ai.services.frame_forms import parse_fields

    return parse_fields(fields, confirmed)


def grid_frame_case_b_fields() -> Any:
    from struct_ai.services.frame_forms import CASE_B_FIELDS

    return CASE_B_FIELDS


def parse_grid_frame_pair_fields(
    fields: dict[str, str], case_b_fields: dict[str, str], confirmed: bool
) -> Any:
    from struct_ai.services.frame_forms import parse_pair_fields

    return parse_pair_fields(fields, case_b_fields, confirmed)


def parse_grid_frame_combination_fields(
    fields: dict[str, str],
    case_b_fields: dict[str, str],
    factor_fields: dict[str, str],
    confirmed: bool,
) -> Any:
    from struct_ai.services.frame_forms import parse_combination_fields

    return parse_combination_fields(fields, case_b_fields, factor_fields, confirmed)


def parse_prescribed_lateral_fields(
    fields: dict[str, str], lateral_fields: dict[str, str], confirmed: bool
) -> Any:
    from struct_ai.services.frame_forms import parse_lateral_fields

    return parse_lateral_fields(fields, lateral_fields, confirmed)


def grid_frame_fields_from_input(inputs: Any) -> dict[str, str]:
    from struct_ai.services.frame_forms import format_fields

    return format_fields(validate_grid_frame_input(inputs))


def grid_frame_fields_for_open(inputs: Any) -> tuple[dict[str, str], dict[str, str] | None]:
    """Return editable case text for any saved frame result; UI never imports models."""
    from struct_ai.arms.frame_combination_models import GridFrameCombinationInput
    from struct_ai.arms.frame_lateral_models import PrescribedLateralInput
    from struct_ai.arms.frame_modal_models import ModalFrameInput
    from struct_ai.arms.frame_pair_models import GridFramePairInput
    from struct_ai.arms.frame_rigid_models import RigidFrameInput
    from struct_ai.arms.frame_surface_models import SurfaceFrameInput

    if isinstance(inputs, ModalFrameInput) or (
        isinstance(inputs, dict) and "modal_floors" in inputs and "grid" in inputs
    ):
        return grid_frame_fields_from_input(validate_modal_frame_input(inputs).grid), None
    if isinstance(inputs, RigidFrameInput) or (
        isinstance(inputs, dict) and "arithmetic" in inputs and "grid" in inputs
    ):
        return grid_frame_fields_from_input(validate_rigid_frame_input(inputs).grid), None
    if isinstance(inputs, SurfaceFrameInput) or (
        isinstance(inputs, dict) and "surface_run" in inputs
    ):
        return grid_frame_fields_from_input(validate_surface_frame_input(inputs).grid), None
    if isinstance(inputs, PrescribedLateralInput) or (
        isinstance(inputs, dict) and "grid" in inputs
    ):
        return grid_frame_fields_from_input(validate_prescribed_lateral_input(inputs).grid), None
    if isinstance(inputs, GridFrameCombinationInput) or (
        isinstance(inputs, dict) and "pair" in inputs
    ):
        inputs = validate_grid_frame_combination_input(inputs).pair
    if isinstance(inputs, GridFramePairInput) or (isinstance(inputs, dict) and "case_a" in inputs):
        pair = validate_grid_frame_pair_input(inputs)
        return grid_frame_fields_from_input(pair.case_a), {
            key: str(value) for key, value in pair.case_b.model_dump().items()
        }
    return grid_frame_fields_from_input(inputs), None


def grid_frame_factors_for_open(inputs: Any) -> dict[str, str] | None:
    """Return only explicit saved factors; old result formats have no combination."""
    from struct_ai.arms.frame_combination_models import GridFrameCombinationInput

    if isinstance(inputs, GridFrameCombinationInput) or (
        isinstance(inputs, dict) and "pair" in inputs
    ):
        checked = validate_grid_frame_combination_input(inputs)
        return {"factor_a": str(checked.factor_a), "factor_b": str(checked.factor_b)}
    return None


def grid_frame_surface_attachment_for_open(inputs: Any) -> tuple[Any, str] | None:
    """Restore only the checked source snapshot and component, never a frame result."""
    from struct_ai.arms.frame_surface_models import SurfaceFrameInput

    if isinstance(inputs, SurfaceFrameInput) or (
        isinstance(inputs, dict) and "surface_run" in inputs
    ):
        checked = validate_surface_frame_input(inputs)
        return checked.surface_run, checked.component
    return None


def grid_frame_lateral_fields_for_open(inputs: Any) -> dict[str, str] | None:
    """Restore only the explicit manual lateral-pattern fields, never a solved result."""
    from struct_ai.arms.frame_lateral_models import PrescribedLateralInput

    if grid_frame_modal_fields_for_open(inputs) is not None:
        return None
    if grid_frame_rigid_fields_for_open(inputs) is not None:
        return None
    if isinstance(inputs, dict) and "surface_run" in inputs:
        return None
    if isinstance(inputs, PrescribedLateralInput) or (
        isinstance(inputs, dict) and "grid" in inputs
    ):
        checked = validate_prescribed_lateral_input(inputs)
        return {
            "direction": checked.direction,
            "signed_total_force_kn": str(checked.signed_total_force_kn),
            "eccentricity_m": str(checked.eccentricity_m),
            "height_exponent": str(checked.height_exponent),
            "storey_weights_kn": ", ".join(str(value) for value in checked.storey_weights_kn),
        }
    return None


def grid_frame_report(run: Any) -> str:
    from struct_ai.services.frame_report import frame_report

    return frame_report(run)


def save_grid_frame_report(path: Path, run: Any) -> str:
    from struct_ai.services.frame_files import FRAME_FILE_BYTES
    from struct_ai.services.section_workspace import _write_new

    return _write_new(path, grid_frame_report(run), max_bytes=FRAME_FILE_BYTES)


def parse_seismic_weight_fields(reference: str, rows: list[list[str]], confirmed: bool) -> Any:
    from struct_ai.services.seismic_weight import parse_fields

    return parse_fields(reference, rows, confirmed)


def run_seismic_weight(inputs: Any) -> Any:
    from struct_ai.services.seismic_weight import run

    return run(inputs)


def validate_seismic_weight_run(payload: Any) -> Any:
    from struct_ai.services.seismic_weight import validate_run

    return validate_run(payload)


def seismic_weight_report(run: Any) -> str:
    from struct_ai.services.seismic_weight import report

    return report(run)


def seismic_weight_fields_from_input(inputs: Any) -> Any:
    from struct_ai.services.seismic_weight import format_fields

    return format_fields(inputs)


def save_seismic_weight_result(path: Path, run: Any) -> str:
    from struct_ai.services.seismic_weight import save_result

    return save_result(path, run)


def open_seismic_weight_inputs(path: Path) -> Any:
    from struct_ai.services.seismic_weight import open_inputs

    return open_inputs(path)


def save_seismic_weight_report(path: Path, run: Any) -> str:
    from struct_ai.services.seismic_weight import save_report

    return save_report(path, run)


def generate_seismic_combination_template(
    mode: str, source_names: list[str] | tuple[str, ...], confirmed: bool
) -> Any:
    from struct_ai.services.seismic_combinations import generate

    return generate(mode, source_names, confirmed)


def validate_seismic_combination_template(payload: Any) -> Any:
    from struct_ai.services.seismic_combinations import validate_run

    return validate_run(payload)


def seismic_combination_template_rows(run: Any) -> list[list[str]]:
    from struct_ai.services.seismic_combinations import visible_rows

    return visible_rows(run)


def seismic_combination_template_report(run: Any) -> str:
    from struct_ai.services.seismic_combinations import report

    return report(run)


def save_seismic_combination_template(path: Path, run: Any) -> str:
    from struct_ai.services.seismic_combinations import save_result

    return save_result(path, run)


def save_seismic_combination_template_report(path: Path, run: Any) -> str:
    from struct_ai.services.seismic_combinations import save_report

    return save_report(path, run)


def max_multicase_frame_rows() -> int:
    """Software/transport bound, not a code completeness limit."""
    from struct_ai.arms.frame_multicase_models import MAX_MULTICASE_ROWS

    return MAX_MULTICASE_ROWS


def parse_horizontal_spectrum_fields(fields: dict[str, str], confirmed: bool) -> Any:
    from struct_ai.services.seismic_spectrum import parse_fields

    return parse_fields(fields, confirmed)


def run_horizontal_spectrum(inputs: Any) -> Any:
    from struct_ai.services.seismic_spectrum import run

    return run(inputs)


def validate_horizontal_spectrum_run(payload: Any) -> Any:
    from struct_ai.services.seismic_spectrum import validate_run

    return validate_run(payload)


def horizontal_spectrum_report(run: Any) -> str:
    from struct_ai.services.seismic_spectrum import report

    return report(run)


def horizontal_spectrum_fields_from_input(inputs: Any) -> dict[str, str]:
    from struct_ai.services.seismic_spectrum import format_fields

    return format_fields(inputs)


def save_horizontal_spectrum_result(path: Path, run: Any) -> str:
    from struct_ai.services.seismic_spectrum import save_result

    return save_result(path, run)


def open_horizontal_spectrum_inputs(path: Path) -> dict[str, str]:
    from struct_ai.services.seismic_spectrum import open_inputs

    return open_inputs(path)


def save_horizontal_spectrum_report(path: Path, run: Any) -> str:
    from struct_ai.services.seismic_spectrum import save_report

    return save_report(path, run)
