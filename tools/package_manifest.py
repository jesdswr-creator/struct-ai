"""Inventory a complete draft distribution after adding launch documentation. Units: file bytes."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.smoke_frozen import bundle_inventory  # noqa: E402


def write_manifest(bundle: Path, source_commit: str) -> dict:
    """Hash every existing bundle file; manifest excludes only itself. Units: bytes."""
    if not re.fullmatch(r"[a-f0-9]{40}", source_commit):
        raise ValueError("An exact source commit SHA is required")
    bundle = bundle.resolve(strict=True)
    destination = bundle / "DRAFT-BUNDLE-MANIFEST.json"
    if destination.exists():
        raise FileExistsError("Do not silently replace a completed bundle manifest")
    entries = bundle_inventory(bundle)
    manifest = {
        "kind": "STRUCT_AI_DRAFT_DISTRIBUTION",
        "source_commit": source_commit,
        "scope": (
            "Native twelve-tool beam/column component, axial square-pad and straight "
            "continued-bar transfer desktop; explicit mixed cages, historical EQ26 inputs, "
            "optional review-only Ollama and fixed-prompt test, and solver diagnostic"
        ),
        "native_section_forms_available": True,
        "draft_column_interaction_available": True,
        "draft_ductile_component_checks_available": True,
        "draft_beam_confinement_checks_available": True,
        "draft_square_footing_checks_available": True,
        "draft_footing_transfer_checks_available": True,
        "complete_connection_design_available": False,
        "complete_foundation_design_available": False,
        "complete_ductile_design_available": False,
        "column_full_scope_acceptance_passed": False,
        "symmetric_mixed_diameter_cage_available": True,
        "eq26_reference_section_inputs_available": True,
        "eq26_reference_case_count": 128,
        "eq26_full_building_reproduction_available": False,
        "building_design_available": False,
        "ollama_integration_available": True,
        "ollama_fixed_prompt_test_available": True,
        "whole_building_assistant_available": False,
        "live_model_acceptance_passed": False,
        "model_weights_bundled": False,
        "verified_code_compliance": False,
        "installer": False,
        "digitally_signed": False,
        "excludes": [destination.name],
        "files": entries,
    }
    with destination.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return manifest


def main() -> int:
    """Require explicit folder/commit; never bundle source credentials or weights. Units: bytes."""
    parser = argparse.ArgumentParser()
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    manifest = write_manifest(args.bundle, args.commit)
    print(f"Draft distribution manifest: {len(manifest['files'])} files; source {args.commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
