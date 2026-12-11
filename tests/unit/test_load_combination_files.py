"""Strict, versioned, new-only save/open for explicit M5 input documents."""

from __future__ import annotations

import hashlib
import json

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service
from tests.unit.test_load_combination_forms import _request


def test_input_document_roundtrips_with_hash_and_requires_fresh_ui_confirmations(tmp_path):
    request = _request(
        lateral_cases=(
            {
                "case_id": "wind-y-minus",
                "action_kind": "WIND",
                "direction": "Y_NEGATIVE",
                "fx_kn": "-10",
                "fy_kn": "0",
                "fz_kn": "-5.5",
                "mx_kn_m": "0",
                "my_kn_m": "3.25",
                "mz_kn_m": "0",
            },
        )
    )
    path = tmp_path / "explicit-input.json"
    digest = engine_service.save_load_combination_input(path, request)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["kind"] == "DRAFT_LOAD_COMBINATION_INPUT"
    assert saved["schema_revision"] == "load-combination-input-v1"
    assert saved["document_hash"] == engine_service.content_hash(request)
    assert digest == hashlib.sha256(path.read_bytes()).hexdigest()
    restored = engine_service.open_load_combination_input(path)
    assert restored == request
    fields = engine_service.load_combination_form_values(restored)
    assert fields["location_id"] == "beam-12-midspan"
    assert fields["dead"]["fx_kn"] == "1"
    assert fields["lateral_cases"][0]["my_kn_m"] == "3.25"
    assert "acknowledge_unverified" not in fields
    assert "linear_superposition_confirmed" not in fields
    # Restored values deliberately exclude the persisted acknowledgements. The caller must
    # check both boxes again before the ordinary form can build a runnable request.
    rebuilt = engine_service.make_load_combination_input(
        calculation_label=fields["calculation_label"],
        location_id=fields["location_id"],
        dead=fields["dead"],
        imposed=fields["imposed"],
        lateral_cases=fields["lateral_cases"],
        acknowledge_unverified=True,
        linear_superposition_confirmed=True,
    )
    assert rebuilt == request


def test_input_documents_are_new_only_and_open_refuses_tampering(tmp_path):
    request = _request()
    path = tmp_path / "input.json"
    engine_service.save_load_combination_input(path, request)
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        engine_service.save_load_combination_input(path, request)
    assert path.read_bytes() == original

    document = json.loads(original)
    document["inputs"]["calculation_label"] = "tampered after save"
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(InputOutOfRange, match="Cannot open this load-combination input"):
        engine_service.open_load_combination_input(path)


def test_input_document_rejects_duplicate_json_fields(tmp_path):
    path = tmp_path / "ambiguous.json"
    document = _request()
    engine_service.save_load_combination_input(path, document)
    original = path.read_text(encoding="utf-8")
    path.write_text(
        original.replace("{\n", '{\n  "kind": "DRAFT_LOAD_COMBINATION_INPUT",\n', 1),
        encoding="utf-8",
    )
    with pytest.raises(InputOutOfRange, match="Cannot open this load-combination input"):
        engine_service.open_load_combination_input(path)
