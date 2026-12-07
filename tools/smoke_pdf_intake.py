"""Source/frozen synthetic PDF + loopback fixture smoke; never live-model evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.gui.pdf_intake_smoke import CASES, SYNTHETIC_PDF_SHA256  # noqa: E402
from struct_ai.services import engine_service  # noqa: E402
from struct_ai.services.assistant_models import VISION_CANDIDATE_MODEL  # noqa: E402
from tests.pdf_layout_fixtures import sample_pdf  # noqa: E402
from tools.assistant_fixture import MODEL_DIGEST, OllamaProtocolFixture  # noqa: E402
from tools.smoke_frozen import file_sha256, isolated_environment  # noqa: E402

PDF_NOTICE_FILES = (
    "pypdfium2-5.15.2.dist-info/licenses/LICENSES/BSD-3-Clause.txt",
    "pypdfium2-5.15.2.dist-info/licenses/LICENSES/Apache-2.0.txt",
    "pypdfium2-5.15.2.dist-info/licenses/BUILD_LICENSES/pdfium.txt",
    "pypdfium2-5.15.2.dist-info/licenses/BUILD_LICENSES/pdfium-binaries.txt",
    "pillow-11.3.0.dist-info/licenses/LICENSE",
)


def validate_frozen_notices(executable: Path) -> None:
    """Keep the PDF dependencies' actual licence notices beside the frozen executable."""
    runtime = executable.resolve(strict=True).parent / "_internal"
    for name in PDF_NOTICE_FILES:
        notice = runtime / name
        if not notice.is_file() or notice.stat().st_size == 0:
            raise RuntimeError(f"Missing or empty PDF dependency licence notice: {name}")


def validate_evidence(folder: Path, *, frozen: bool, source_evidence: Path | None = None) -> dict:
    """Check actual data, binding and HTTP traffic, not only the child exit code."""
    evidence = folder / "evidence"
    report = json.loads((evidence / "pdf.json").read_text(encoding="utf-8"))
    expected_platform = "windows" if os.name == "nt" else "offscreen"
    if (
        report.get("kind") != "SYNTHETIC_PDF_INTAKE_SELFTEST"
        or report.get("status") != "PASS"
        or report.get("frozen") is not frozen
        or report.get("qt_platform") != expected_platform
        or tuple(report.get("cases", ())) != CASES
        or report.get("protocol_fixture_only") is not True
        or any(
            report.get(key) is not False
            for key in (
                "live_model_evidence",
                "building_design_available",
                "real_project_pdf_evidence",
                "clean_windows_no_python_accepted",
            )
        )
        or report.get("code_data_digest") != engine_service.list_code_constants().data_digest
    ):
        raise RuntimeError("Incomplete or mislabelled synthetic PDF source/frozen selftest")
    page_data = json.loads((evidence / "page.json").read_text(encoding="utf-8"))
    page = engine_service.validate_layout_page(page_data)
    request = json.loads((evidence / "vision-request.json").read_text(encoding="utf-8"))
    review_data = json.loads((evidence / "vision-review.json").read_text(encoding="utf-8"))
    review = engine_service.validate_layout_review(review_data, request)
    if (
        page.page.document_sha256 != SYNTHETIC_PDF_SHA256
        or page.page.page_number != 1
        or page.page.page_count != 2
        or "C1 400 x 400 mm" not in page.page.extracted_text
        or request["source"] != page_data
        or request["model_name"] != VISION_CANDIDATE_MODEL
        or request["model_digest"] != MODEL_DIGEST
        or request["consent"] is not True
        or len(review.review.observations) != 1
        or review.review.observations[0].text != "C1"
        or not review.review.observations[0].exact_text_layer_match
        or review.review.model_assertions_verified is not False
        or review.review.building_design_available is not False
    ):
        raise RuntimeError("PDF page or untrusted observation binding failed")
    intake_path = evidence / "project.intake.json"
    intake = engine_service.open_building_intake(intake_path)
    if (
        intake.intake.pdf_reference != engine_service.layout_pdf_reference(page)
        or intake.intake.fields["project_name"] != "SYNTHETIC PDF SELFTEST"
        or intake.intake.fields["location"] != "SYNTHETIC FIXTURE ONLY"
        or any(
            value
            for key, value in intake.intake.fields.items()
            if key not in {"project_name", "location"}
        )
        or intake.intake.building_design_available is not False
        or "C1 400 x 400 mm" in intake_path.read_text(encoding="utf-8")
    ):
        raise RuntimeError("Saved intake is not the exact synthetic human-fact draft")
    traffic = json.loads((folder / "http.json").read_text(encoding="utf-8"))
    requests = traffic["requests"]
    chats = [body for _, route, body in requests if route == "/api/chat"]
    pulls = [body for _, route, body in requests if route == "/api/pull"]
    routes = [route for _, route, _ in requests]
    if (
        traffic.get("protocol_fixture_only") is not True
        or pulls != [{"model": VISION_CANDIDATE_MODEL, "stream": True}]
        or routes[:3] != ["/api/version", "/api/tags", "/api/pull"]
        or len(chats) != 1
        or routes.index("/api/pull") > routes.index("/api/chat")
        or routes[-2:] != ["/api/generate", "/api/ps"]
        or chats[0].get("stream") is not False
        or "tools" in chats[0]
        or chats[0]["messages"][1]["images"] != [page.page.image_jpeg_b64]
        or json.loads(chats[0]["messages"][1]["content"])["page"] != 1
    ):
        raise RuntimeError("Actual synthetic PDF protocol traffic was not consent-bound and local")
    if source_evidence is not None:
        source = source_evidence / "evidence"
        for name in ("page.json", "project.intake.json"):
            if json.loads((evidence / name).read_text(encoding="utf-8")) != json.loads(
                (source / name).read_text(encoding="utf-8")
            ):
                raise RuntimeError(f"Source/frozen PDF semantic evidence differs: {name}")
        source_review = json.loads((source / "vision-review.json").read_text(encoding="utf-8"))
        a, b = dict(review_data["review"]), dict(source_review["review"])
        # The ephemeral loopback port changes the bound request hash across runs.
        a.pop("request_hash")
        b.pop("request_hash")
        if a != b:
            raise RuntimeError("Source/frozen fixture observations differ")
    return {
        "status": "PASS",
        "mode": "FROZEN" if frozen else "SOURCE_PYTHON",
        "case_count": len(CASES),
        "protocol_fixture_only": True,
        "live_model_evidence": False,
        "building_design_available": False,
        "real_project_pdf_evidence": False,
        "pdf_sha256": page.page.document_sha256,
        "page_sha256": page.page_hash,
        "intake_sha256": intake.document_hash,
        "source_frozen_compared": source_evidence is not None,
    }


def run_smoke(output: Path, executable: Path | None, source_evidence: Path | None) -> dict:
    """Run in a separate process with a private synthetic fixture and isolated preferences."""
    output = output.resolve()
    if executable is not None and output.is_relative_to(executable.resolve().parent):
        raise ValueError("Evidence must be outside the frozen runtime bundle")
    output.mkdir(parents=True, exist_ok=False)
    synthetic = sample_pdf(pages=2)
    if hashlib.sha256(synthetic).hexdigest() != SYNTHETIC_PDF_SHA256:
        raise RuntimeError("Synthetic fixture changed; deliberately update its fixed selftest hash")
    prefix = (
        [str(executable.resolve(strict=True))]
        if executable
        else [sys.executable, "-m", "struct_ai"]
    )
    environment = isolated_environment(os.environ, windows=os.name == "nt")
    if executable is None and os.name != "nt" and "LD_LIBRARY_PATH" in os.environ:
        # Some minimal CI containers need system Qt libraries in a developer-supplied location.
        # Frozen smoke never inherits that path.
        environment["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    with (
        OllamaProtocolFixture() as fixture,
        tempfile.TemporaryDirectory(prefix="struct ai synthetic pdf ") as temporary,
    ):
        fixture.models[0]["name"] = VISION_CANDIDATE_MODEL
        fixture.models[0]["model"] = VISION_CANDIDATE_MODEL
        fixture.show["capabilities"] = ["completion", "vision"]
        fixture.reply = {
            "observations": [{"category": "column_label", "text": "C1", "location": "upper left"}],
            "uncertainties": ["The drawing scale is not known."],
        }
        synthetic_path = Path(temporary) / "synthetic-layout.pdf"
        synthetic_path.write_bytes(synthetic)
        profile = str(Path(temporary) / "profile")
        environment.update(APPDATA=profile, XDG_STATE_HOME=profile, XDG_CONFIG_HOME=profile)
        command = [
            *prefix,
            "--pdf-intake-selftest",
            "--pdf-test-pdf",
            str(synthetic_path),
            "--pdf-test-endpoint",
            fixture.endpoint,
            "--output",
            str(output / "evidence/pdf.json"),
        ]
        try:
            completed = subprocess.run(
                command,
                cwd=temporary,
                env=environment,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(
                "Synthetic PDF UI/process smoke timed out after 90 seconds"
            ) from error
        finally:
            for app_log in Path(profile).rglob("*.log"):
                shutil.copyfile(app_log, output / ("app-" + app_log.name))
        (output / "console.log").write_text(
            completed.stdout + "\n" + completed.stderr, encoding="utf-8"
        )
        (output / "http.json").write_text(
            json.dumps({"protocol_fixture_only": True, "requests": fixture.requests}, indent=2)
            + "\n",
            encoding="utf-8",
        )
        if completed.returncode:
            print((output / "console.log").read_text(encoding="utf-8")[-12000:])
            raise RuntimeError(f"Actual PDF intake smoke exited {completed.returncode}: {output}")
    summary = validate_evidence(
        output, frozen=executable is not None, source_evidence=source_evidence
    )
    if executable is not None:
        validate_frozen_notices(executable)
    summary["pdf_dependency_notices_present"] = True if executable is not None else None
    summary["executable_sha256"] = file_sha256(executable) if executable else None
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--executable", type=Path)
    parser.add_argument("--source-evidence", type=Path)
    args = parser.parse_args()
    if args.source_evidence is not None and args.executable is None:
        parser.error("--source-evidence requires an actual frozen executable")
    result = run_smoke(args.output, args.executable, args.source_evidence)
    print(json.dumps(result, sort_keys=True))
    print("Synthetic PDF and prescribed fixture only: NOT live-model or building acceptance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
