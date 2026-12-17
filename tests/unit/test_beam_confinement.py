"""Beam 7.6: independent arithmetic, applicability, history and fail-closed contracts."""

import copy
import json
import math
import random
import shutil
from pathlib import Path

import pytest

from struct_ai.exceptions import CodeDataError, InputOutOfRange, MissingCodeValue, ScopeRefusal
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.ductile_reference import beam_confinement_reference, beam_input, steel
from tests.unit.test_ductile_detailing import checks, mutate_data, quantities, set_path

ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT / "tests/fixtures/ductile-v1"
REVISION = "ductile-beam-confinement-amendments-1-2-draft-v2"
CONFINEMENT_KEYS = (
    "column.confinement_length_divisor",
    "column.confinement_length_min",
    "column.confinement_spacing_bar_factor",
    "column.confinement_area_coefficient",
    "column.confinement_area_floor_coefficient",
    "column.confinement_effective_link_max",
)


def test_beam_confinement_uses_one_bar_and_both_independent_branches():
    p = beam_input()
    r = service.assess_ductile_checks(p)
    q, cs = quantities(r), checks(r)
    assert r.result.analysis_revision == REVISION
    assert r.result.status == "DRAFT_DUCTILE_SUBCHECKS_PASS"
    assert q["beam_provided_single_link_bar_area"] == 25 * math.pi
    assert q["link_effective_area"] == 50 * math.pi  # Shear only: NOT confinement Ash.
    assert q["end_a_confinement_area_minimum_branch"] == pytest.approx(6500 / 83)
    assert q["end_a_confinement_area_core_ratio_branch"] == pytest.approx(1778400 / 24817)
    assert q["beam_required_special_end_length"] == 1000
    assert q["required_close_length_each_end"] == 920
    assert q["beam_required_combined_end_length"] == 1000
    for end in ("A", "B"):
        for branch in ("core-ratio", "minimum"):
            c = cs[f"End {end} confinement area / {branch} branch"]
            assert c.capacity == 25 * math.pi and c.comparison == "LE"
    for key, value in beam_confinement_reference(p).items():
        assert q[key] == pytest.approx(value, rel=2e-14, abs=1e-12)
    used = {c.identifier for c in r.result.code_usage.constants}
    assert {"is13920_2016.ductile." + key for key in CONFINEMENT_KEYS} <= used
    assert r.result.code_usage.unverified_count == 44
    assert r.result.code_usage.warning == "UNVERIFIED CODE CONSTANTS USED: 44"
    assert not r.result.complete_member_design_available


def test_passing_shear_cannot_mask_failed_confinement_or_gain_summed_leg_credit():
    p = beam_input()
    p["confinement"]["effective_link_dimension_mm"] = 300.0
    for legs in (2, 4, 8):
        p["links"]["effective_legs"] = legs
        r = service.assess_ductile_checks(p)
        cs = checks(r)
        for end in ("A", "B"):
            c = cs[f"End {end} confinement area / minimum branch"]
            assert c.demand == pytest.approx(7500 / 83)
            assert c.capacity == 25 * math.pi and not c.ok
        assert all(cs[region + " link-only shear"].ok for region in ("end_a", "end_b", "remaining"))
        assert r.result.status == "REVISE_SECTION"
        assert "End A confinement area / minimum branch" in service.section_report(r)


def test_long_span_needs_more_than_two_effective_depths_without_waiving_either_rule():
    p = beam_input()
    p["geometry"]["clear_span_mm"] = 9000.0
    r = service.assess_ductile_checks(p)
    q, cs = quantities(r), checks(r)
    assert q["beam_required_special_end_length"] == 1500
    assert q["beam_required_combined_end_length"] == 1500
    for end in ("A", "B"):
        assert cs[f"End {end} close-link length"].ok
        c = cs[f"End {end} special confinement length"]
        assert c.demand == 1500 and c.capacity == 1000 and not c.ok
    p["links"].update(provided_close_length_a_mm=1500.0, provided_close_length_b_mm=1500.0)
    assert service.assess_ductile_checks(p).result.status == "DRAFT_DUCTILE_SUBCHECKS_PASS"


@pytest.mark.parametrize("seed", range(16))
def test_independent_unequal_end_spacings_and_both_area_branches(seed):
    rng = random.Random(seed)
    p = beam_input()
    p["confinement"].update(
        core_outer_width_mm=rng.uniform(180, 285),
        core_outer_depth_mm=rng.uniform(320, 480),
        effective_link_dimension_mm=rng.uniform(160, 310),
    )
    p["links"].update(end_a_spacing_mm=rng.uniform(40, 130), end_b_spacing_mm=rng.uniform(35, 140))
    p["concrete_grade"] = rng.choice(["M25", "M30", "M35", "M40"])
    p["transverse_steel"] = steel(rng.choice(["Fe415", "Fe500", "Fe550"]))
    p["geometry"]["clear_span_mm"] = rng.uniform(4000, 10000)
    before = copy.deepcopy(p)
    run = service.assess_ductile_checks(p)
    assert p == before and run == service.assess_ductile_checks(p)
    q, cs = quantities(run), checks(run)
    for key, value in beam_confinement_reference(p).items():
        assert q[key] == pytest.approx(value, rel=2e-14, abs=1e-12), key
    for end in ("A", "B"):
        assert cs[f"End {end} confinement area / core-ratio branch"].ok == (
            q[f"end_{end.lower()}_confinement_area_core_ratio_branch"] <= 25 * math.pi
        )


@pytest.mark.parametrize(
    "path,bound,name,minimum",
    [
        (
            "confinement.effective_link_dimension_mm",
            300.0,
            "Beam effective confinement-link dimension h",
            False,
        ),
        ("links.provided_close_length_a_mm", 1000.0, "End A special confinement length", True),
        ("links.provided_close_length_b_mm", 1000.0, "End B special confinement length", True),
        ("links.end_a_spacing_mm", 120.0, "End A special confinement spacing", False),
    ],
)
def test_exact_inclusive_geometric_boundaries_and_next_float_failure(path, bound, name, minimum):
    p = beam_input()
    set_path(p, path, bound)
    c = checks(service.assess_ductile_checks(p))[name]
    assert c.ok and c.ratio == 1
    set_path(p, path, math.nextafter(bound, -math.inf if minimum else math.inf))
    assert not checks(service.assess_ductile_checks(p))[name].ok


def test_amended_six_db_does_not_erase_the_separate_beam_end_spacing_cap():
    p = beam_input()
    p["links"]["end_a_spacing_mm"] = 110.0
    cs = checks(service.assess_ductile_checks(p))
    assert cs["End A special confinement spacing"].capacity == 120.0
    assert cs["End A special confinement spacing"].ok
    assert cs["End A close-link spacing"].capacity == 100.0
    assert not cs["End A close-link spacing"].ok


@pytest.mark.parametrize("grade,fy", [("Fe415", 415), ("Fe500", 500), ("Fe550", 550)])
def test_nominal_steel_for_confinement_not_measured_overstrength_or_shear_ceiling(grade, fy):
    p = beam_input()
    p["transverse_steel"] = steel(grade)
    r = service.assess_ductile_checks(p)
    q = quantities(r)
    assert q["end_a_confinement_area_minimum_branch"] == pytest.approx(32500 / fy)
    assert q["link_credited_yield"] == 415
    old = {key: value for key, value in q.items() if "confinement_area" in key}
    p["transverse_steel"].update(
        actual_proof_stress_n_mm2=fy * 1.1, actual_ultimate_stress_n_mm2=fy * 1.32
    )
    assert {
        key: value
        for key, value in quantities(service.assess_ductile_checks(p)).items()
        if "confinement_area" in key
    } == old


@pytest.mark.parametrize("key", CONFINEMENT_KEYS)
@pytest.mark.parametrize(
    "changes,error",
    [
        ({"value": None}, MissingCodeValue),
        ({"value": -1.0}, CodeDataError),
        ({"units": "wrong"}, CodeDataError),
    ],
)
def test_every_required_confinement_value_is_consumed_from_sourced_registry(
    tmp_path, key, changes, error
):
    root = mutate_data(tmp_path, key, changes)
    with pytest.raises(error):
        service.assess_ductile_checks(beam_input(), data_root=root)


@pytest.mark.parametrize(
    "path,value",
    [
        ("confinement.core_outer_width_mm", 300.0),
        ("confinement.core_outer_depth_mm", 500.0),
        ("confinement.core_outer_width_mm", 20.0),
        ("confinement.effective_link_dimension_mm", 461.0),
        ("confinement.effective_link_dimension_mm", 20.0),
        ("confinement.crossties_or_overlapping_links_present", False),
        ("confinement.external_link_layout_reference", ""),
    ],
)
def test_contradictory_core_and_unprovided_cross_ties_cannot_be_invented(path, value):
    p = beam_input()
    set_path(p, path, value)
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(p)


def test_single_closed_hoop_cannot_shorten_h_but_can_return_an_h_limit_failure():
    p = beam_input()
    p["confinement"].update(
        crossties_or_overlapping_links_present=False, effective_link_dimension_mm=460.0
    )
    r = service.assess_ductile_checks(p)
    c = checks(r)["Beam effective confinement-link dimension h"]
    assert c.demand == 460 and c.capacity == 300 and not c.ok


@pytest.mark.parametrize(
    "key",
    [
        "all_longitudinal_bars_restrained_and_hooks_anchored_declared",
        "uniform_link_bar_diameter_matches_links_declared",
    ],
)
def test_external_layout_confirmations_are_required_not_software_inferences(key):
    p = beam_input()
    p["confinement"][key] = False
    with pytest.raises(ScopeRefusal) as caught:
        service.assess_ductile_checks(p)
    assert "7.6" in caught.value.clause and caught.value.limit


def test_automatic_beam_h_is_missing_not_an_averaged_or_recalled_dimension():
    p = beam_input()
    p["confinement"]["request_effective_link_h_derivation"] = True
    with pytest.raises(MissingCodeValue, match="derived_effective_link_h"):
        service.assess_ductile_checks(p)


def test_fresh_request_requires_confinement_but_unchanged_old_result_remains_readable():
    document = json.loads((LEGACY / "beam.section.json").read_text(encoding="utf-8"))
    raw = document["workspace"]["last_run"]
    run = service.validate_section_run(raw)
    assert run.model_dump(mode="json") == raw
    assert run.result_hash == "6ffa0127bdc6730cad94cc054f69230addc6689f711e8d78923bafc9227322fa"
    assert "No complete beam, IS 13920 chapter 7.6 confinement" in service.section_report(run)
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(run.result.inputs)
    with pytest.raises(InputOutOfRange):
        service.section_form_from_json("ductile_beam", json.dumps(raw["result"]["inputs"]))
    raw["result"]["analysis_revision"] = REVISION
    raw["result_hash"] = content_hash(raw["result"])
    with pytest.raises(InputOutOfRange):
        service.validate_section_run(raw)  # Relabelling old subchecks must not claim the new scope.


@pytest.mark.parametrize("tool", ["ductile_column", "ductile_joint"])
def test_column_joint_original_hashes_replay_and_only_global_catalogue_metadata_changes(
    tool, tmp_path
):
    reference = json.loads((LEGACY / "identities.json").read_text(encoding="utf-8"))["cases"][tool]
    current = service.assess_ductile_checks(reference["input"])
    original_data = tmp_path / "original-codes"
    shutil.copytree(ROOT / "struct_ai/codes", original_data)
    (original_data / "is456_2000/data/footing_draft.json").unlink()
    (original_data / "is456_2000/data/footing_transfer_draft.json").unlink()
    (original_data / "is456_2000/data/load_combinations_draft.json").unlink()
    # Reconstruct the historical inventory, excluding later unrelated seismic additions.
    (original_data / "is456_2000/data/seismic_combination_draft.json").unlink()
    (original_data / "is1893_2016/data/seismic_weight_combination_draft.json").unlink()
    (original_data / "is1893_2016/data/horizontal_spectrum_draft.json").unlink()
    assert (
        service.list_code_constants(data_root=original_data).data_digest
        == reference["code_data_digest"]
    )
    # Keep the genuine historical expectations: replay the unchanged engine against the
    # exact catalogue that produced them. Never regenerate fixtures or replace old hashes.
    replay = service.assess_ductile_checks(reference["input"], data_root=original_data)
    assert replay.result_hash == reference["result_hash"]
    assert replay.result.code_usage.data_digest == reference["code_data_digest"]
    now, before = current.result.model_dump(), replay.result.model_dump()
    assert now["code_usage"].pop("data_digest") == service.list_code_constants().data_digest
    assert before["code_usage"].pop("data_digest") == reference["code_data_digest"]
    assert (
        now == before
    )  # ALL fields, checks, used records, inputs and limitations, not just numbers.
    assert current.result_hash != replay.result_hash
    assert current.result.analysis_revision == "ductile-amendments-1-2-draft-v1"


@pytest.mark.parametrize(
    "width,depth,span,core_width,core_depth,dmin,dmax,lo,combined",
    [
        (300, 350, 1600, 260, 300, 290, 310, 450, 620),
        (300, 1000, 4000, 260, 900, 900, 950, 1000, 1900),
        (600, 500, 3000, 560, 460, 450, 460, 600, 920),
    ],
)
def test_all_special_length_branches_and_independent_two_d_requirement(
    width, depth, span, core_width, core_depth, dmin, dmax, lo, combined
):
    p = beam_input()
    p["geometry"].update(
        web_width_mm=float(width),
        overall_depth_mm=float(depth),
        clear_span_mm=float(span),
        support_width_a_mm=700.0,
        support_width_b_mm=700.0,
        minimum_effective_depth_mm=float(dmin),
        maximum_effective_depth_mm=float(dmax),
    )
    p["confinement"].update(
        core_outer_width_mm=float(core_width), core_outer_depth_mm=float(core_depth)
    )
    p["links"].update(
        provided_close_length_a_mm=float(span),
        provided_close_length_b_mm=float(span),
        remaining_spacing_mm=None,
    )
    q = quantities(service.assess_ductile_checks(p))
    assert q["beam_required_special_end_length"] == lo
    assert q["beam_required_combined_end_length"] == combined


def test_every_preexisting_beam_quantity_and_check_is_preserved_not_tuned_for_confinement():
    old = json.loads((LEGACY / "beam.section.json").read_text(encoding="utf-8"))["workspace"][
        "last_run"
    ]
    r = service.assess_ductile_checks(beam_input())
    q, cs = (
        {item.name: item.model_dump(mode="json") for item in entries}
        for entries in (r.result.quantities, r.result.checks)
    )
    for item in old["result"]["quantities"]:
        assert q[item["name"]] == item
    for item in old["result"]["checks"]:
        assert cs[item["name"]] == item
    assert r.result.code_usage.data_digest == service.list_code_constants().data_digest
    assert old["result"]["code_usage"]["data_digest"] == (
        "7bc6000ab67ed2f597d1044608937d7d719b058e9537069c6b105b67d996c859"
    )
    actual_records = {
        record.identifier: record.model_dump(mode="json")
        for record in r.result.code_usage.constants
    }
    for record in old["result"]["code_usage"]["constants"]:
        assert actual_records[record["identifier"]] == record
    assert not any(".footing." in key for key in actual_records)
    assert r.result_hash != old["result_hash"]
    assert {
        k: v for k, v in r.result.inputs.model_dump(mode="json").items() if k != "confinement"
    } == old["result"]["inputs"]
