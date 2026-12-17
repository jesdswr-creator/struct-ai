"""Run literal EQ26 section inputs through the UI service; preserve model/source differences.

This developer evidence tool does not implement a building/seismic/footing engine.
Every supported input is also available through the native SAMPLE/reference chooser.
Units are explicit in fixture/result field suffixes. No PDF prose or scans are redistributed.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.exceptions import InputOutOfRange  # noqa: E402
from struct_ai.serialization import content_hash  # noqa: E402
from struct_ai.services import engine_service as service  # noqa: E402
from tests.column_reference import independent_capacity  # noqa: E402
from tests.eq26_reference import beam_capacity_reference  # noqa: E402

DIRECT = "STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR"
CONSERVATIVE = "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"


def compare_case(case: dict[str, Any], method: str | None = None):
    """Same form boundary as the UI; no adjusted actions/areas to obtain agreement. Units: keys."""
    payload = copy.deepcopy(case["input"])
    if method is not None:
        if case["tool_id"] != "column_interaction" or method not in (DIRECT, CONSERVATIVE):
            raise ValueError("Only an explicitly named column-method comparison is supported")
        payload["method"] = method
    base = {
        "case_id": case["id"],
        "source_pages": case["source_pages"],
        "source_table": case["source_table"],
        "source_row": case["source_row"],
        "interpretation": case["interpretation"],
        "printed": case["printed"],
        "input_hash": content_hash(payload),
        "explicit_method_override": method,
    }
    try:
        fields = service.section_form_from_json(case["tool_id"], json.dumps(payload))
        run = service.run_section_form(case["tool_id"], fields)
    except InputOutOfRange as error:
        if case["ui_available"] or payload.get("factored_moment_kn_m") != 0:
            raise  # An unexpected input error is not a successful comparison.
        return base | {"status": "UNSUPPORTED_ZERO_MOMENT", "error": error.as_dict()}, None
    result = run.result
    if result.inputs.model_dump(mode="json") != payload:
        raise AssertionError("Service changed a reference input")
    if result.building_design_available or result.verified_code_compliance:
        raise AssertionError("A reference section cannot verify a building or current code")
    record = base | {
        "status": result.status,
        "result_hash": run.result_hash,
        "analysis_revision": result.analysis_revision,
        "returned_inputs": result.inputs.model_dump(mode="json"),
        "code_data_hash": result.code_usage.data_digest,
        "unverified_constants_used": result.code_usage.unverified_count,
        "warning": result.code_usage.warning,
        "checks": [check.model_dump(mode="json") for check in result.checks],
    }
    if case["tool_id"] == "column_interaction":
        comparisons = {}
        for axis, capacity in (("X", result.x_capacity), ("Y", result.y_capacity)):
            x, moment = independent_capacity(
                payload, axis, payload["factored_compression_kn"] * 1000
            )
            if not math.isclose(capacity.state.moment_kn_m * 1e6, moment, rel_tol=1e-9):
                raise AssertionError(
                    f"Independent column hand/root disagreement: {case['id']}/{axis}"
                )
            comparisons[axis] = {
                "independent_neutral_axis_mm": x,
                "independent_raw_capacity_kn_m": moment / 1e6,
                "raw_capacity_error_kn_m": capacity.state.moment_kn_m - moment / 1e6,
            }
        record |= {
            "parameters": result.parameters.model_dump(mode="json"),
            "raw_capacity_x_kn_m": result.x_capacity.state.moment_kn_m,
            "raw_capacity_y_kn_m": result.y_capacity.state.moment_kn_m,
            "used_capacity_x_kn_m": result.x_capacity.used_moment_capacity_kn_m,
            "used_capacity_y_kn_m": result.y_capacity.used_moment_capacity_kn_m,
            "raw_sampled_convex": [curve.sampled_convex for curve in result.curves],
            "actual_utilisation": result.load_cases[0].utilisation,
            "maximum_utilisation": max(item.utilisation for item in result.load_cases),
            "load_cases": [item.model_dump(mode="json") for item in result.load_cases],
            "independent": comparisons,
            "capacity_delta_from_printed_kn_m": (
                result.x_capacity.state.moment_kn_m - case["printed"]["moment_capacity_kn_m"]
            ),
        }
    else:
        reinforcement = result.reinforcement.model_dump(mode="json")
        x, moment = beam_capacity_reference(payload, reinforcement)
        if not math.isclose(result.section.moment_capacity_kn_m * 1e6, moment, rel_tol=1e-9):
            raise AssertionError(f"Independent beam hand/root disagreement: {case['id']}")
        record |= {
            "reinforcement": reinforcement,
            "section": result.section.model_dump(mode="json"),
            "minimum_tension_steel_mm2": result.limits.minimum_tension_steel_mm2,
            "independent_neutral_axis_mm": x,
            "independent_capacity_kn_m": moment / 1e6,
            "capacity_error_kn_m": result.section.moment_capacity_kn_m - moment / 1e6,
        }
        if result.sizing is not None:
            record["sizing"] = result.sizing.model_dump(mode="json")
    return record, run


def independent_printed_arithmetic(catalogue: dict[str, Any]) -> dict[str, Any]:
    """Check only the printed example's arithmetic, NOT code compliance or app building stages."""
    source = catalogue["arithmetic_only"]
    s = source["seismic"]
    weights, heights = s["weights_kn"], s["heights_m"]
    weighted = [w * h**2 for w, h in zip(weights, heights, strict=True)]
    total_weight, total_weighted = math.fsum(weights), math.fsum(weighted)
    period = s["period_coefficient"] * s["period_height_m"] ** s["period_exponent"]
    ah = s["zone_factor"] / 2 * s["importance_factor"] / s["response_reduction_factor"]
    shear = source["shear"]
    stirrup_area = shear["effective_legs"] * math.pi * shear["bar_diameter_mm"] ** 2 / 4
    shear_rows = []
    for row in shear["rows"]:
        per_depth = (
            shear["printed_steel_factor"] * shear["fy_n_mm2"] * stirrup_area / row["spacing_mm"]
        )
        shear_rows.append(
            row
            | {
                "arithmetic_vus_over_d_n_mm": per_depth,
                "arithmetic_capacity_kn": per_depth * row["depth_mm"] / 1000,
            }
        )
    footing = source["footing"]
    load = footing["characteristic_compression_kn"] + footing["assumed_self_weight_kn"]
    mx = footing["moment_x_kn_m"] + footing["horizontal_z_kn"] * footing["thickness_m"]
    mz = footing["moment_z_kn_m"] + footing["horizontal_x_kn"] * footing["thickness_m"]
    area, modulus = footing["square_side_m"] ** 2, footing["square_side_m"] ** 3 / 6
    # Percentage arithmetic is based on the exact printed row, not the engine output.
    row = next(case for case in catalogue["cases"] if case["id"] == "EQ26_T14_B2002_0250_NEG")
    pc = row["printed"]
    return {
        "scope": source["notice"],
        "seismic": {
            "pages": s["pages"],
            "total_weight_kn": total_weight,
            "period_without_intermediate_rounding_s": period,
            "ah_from_printed_sa_over_g": ah * s["printed_sa_over_g"],
            "base_shear_from_printed_rounded_ah_kn": s["printed_ah"] * total_weight,
            "base_shear_without_intermediate_rounding_kn": ah
            * s["spectrum_numerator"]
            / period
            * total_weight,
            "floor_forces_from_printed_vb_kn": [
                s["printed_base_shear_kn"] * v / total_weighted for v in weighted
            ],
            "sum_weight_height_squared_kn_m2": total_weighted,
            "eccentricity_m": s["plan_dimension_m"] * s["accidental_eccentricity_fraction"],
        },
        "table14_compression_area": {
            "page": 25,
            "printed_area_mm2": pc["compression_area_mm2"],
            "area_from_printed_percentage_mm2": pc["compression_percent"]
            * pc["width_mm"]
            * pc["effective_depth_mm"]
            / 100,
        },
        "stirrup_only_arithmetic": shear_rows,
        "footing_arithmetic_only": {
            "page": 48,
            "total_compression_kn": load,
            "transferred_moment_x_kn_m": mx,
            "transferred_moment_z_kn_m": mz,
            "maximum_corner_pressure_kn_m2": load / area + (mx + mz) / modulus,
            "minimum_corner_pressure_kn_m2": load / area - (mx + mz) / modulus,
        },
    }


def catalogue_notice(evidence: dict[str, Any]) -> str:
    """Describe the recorded catalogue, not the viewer's current installation. Units: counts."""
    digests = {
        record["code_data_hash"]
        for record in evidence["section_comparisons"]
        if "result_hash" in record
    }
    if "code_audit" in evidence:
        audit = service.CodeAudit.model_validate_json(json.dumps(evidence["code_audit"]))
        if digests != {audit.data_digest}:
            raise ValueError("Recorded catalogue does not match the actual result fingerprints")
        numeric = sum(record.data.value is not None for record in audit.records)
        notice = (
            "- This EQ26 comparison introduces no normative records. The recorded catalogue has "
            f"**{len(audit.records)} records: {numeric} numeric + "
            f"{len(audit.records) - numeric} missing; {len(audit.unverified)} unverified**. "
        )
    elif digests == {"182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2"}:
        # Exact legacy archive only: retain its original report bytes and historical count.
        # This is NOT a fallback for new results or a reason to rewrite old evidence.
        notice = (
            "- No new normative code record was introduced. The catalogue remains **181 records, "
            "all unverified**. "
        )
    else:
        raise ValueError("A fresh comparison must record its actual catalogue audit")
    return (
        notice + "Column runs prominently report **UNVERIFIED CODE CONSTANTS USED: 38**; "
        "beam counts are actual-use counts in their returned payloads. Missing/current-amendment "
        "routes remain blocked."
    )


def render_report(evidence: dict[str, Any]) -> str:
    """Author a comparison, never a same-value agreement certificate. Units: tables."""
    records = evidence["section_comparisons"]
    by_id = {r["case_id"]: r for r in records if r["explicit_method_override"] is None}
    conservative = {
        r["case_id"]: r for r in records if r["explicit_method_override"] == CONSERVATIVE
    }
    a = by_id["EQ26_T27_C12_A"]
    b = by_id["EQ26_T27_C12_B"]
    ca, cb = conservative[a["case_id"]], conservative[b["case_id"]]
    beam = by_id["EQ26_T13_B2001_0250_NEG"]
    t14 = by_id["EQ26_T14_B2002_0250_NEG"]
    sag, hog = by_id["EQ26_T18_SAGGING"], by_id["EQ26_T18_HOGGING"]
    arithmetic = evidence["independent_printed_arithmetic"]
    lines = [
        "# EQ26 reference comparison — actual section runs and remaining gaps",
        "",
        "**DRAFT: must be reviewed and sealed by a licensed structural engineer.**",
        "",
        "**Answer: the current system does not reproduce the entire example, and not all "
        "of its section results agree. Do not use this exercise as a construction/design "
        "approval.**",
        "",
        "This is recorded verification, not the current workspace result. All supported inputs "
        "can be loaded inside the app and rerun. No analysis forces were fabricated, no "
        "reinforcement was changed to make a check pass, and the original PDF is not bundled.",
        "",
        "## Main findings",
        "",
        "- B2001, -477 kN·m: continuous tension steel "
        f"**{beam['sizing']['tension_area_from_flexure_mm2']:.2f} mm²** "
        "versus the printed **2969 mm²**; compression steel "
        f"**{beam['sizing']['compression_area_from_flexure_mm2']:.2f} mm²** versus **1133 mm²**. "
        "These small differences reflect distinct continuous/SP16 and rounded material/block "
        "bases.",
        f"- Table 18: app sagging capacity **{sag['section']['moment_capacity_kn_m']:.3f} kN·m** "
        "versus "
        f"**321**; hogging **{hog['section']['moment_capacity_kn_m']:.3f} kN·m** versus **568**. "
        "At the printed 568 kN·m demand the app retains **REVISE SECTION**.",
        "- **Critical column comparison: Table 27, combination 12, Pu=2547 kN, Mx=64 kN·m, "
        "Mz=393 kN·m.** The PDF prints capacity **438 kN·m** and utilisation **0.901**. "
        "The two explicitly declared layouts return raw capacities "
        f"**{a['raw_capacity_x_kn_m']:.3f} / "
        f"{b['raw_capacity_x_kn_m']:.3f} kN·m** and maximum direct diagnostic utilisations "
        f"**{a['maximum_utilisation']:.6f} / {b['maximum_utilisation']:.6f}**. "
        "The manually selected inner-domain method also fails: "
        f"**{ca['maximum_utilisation']:.6f} / "
        f"{cb['maximum_utilisation']:.6f}**. Both are **above 1**. This discrepancy needs "
        "resolution, "
        "not a success label. The layouts/restraints are conditional interpretations, so this is "
        "not proof of the exact published cage's capacity or of the whole building's safety.",
        "- Table 14 contains a printed inconsistency: pc=0.84%, b=300 mm, d=532 mm gives "
        "**1340.64 mm²**, not **744 mm²**. The app's continuous sizing gives "
        f"**{t14['sizing']['compression_area_from_flexure_mm2']:.2f} mm²**. The literal 744 is "
        "retained "
        "in the fixture/report; it is not silently corrected.",
        "- Table 25 row 1 prints alpha=**2.03**; the app's sourced endpoint-limited 39.6 "
        "interpolation returns **2.0**. Page 48 also prints `6 + 12 x 0.9 = 18.8` (arithmetic: "
        "**16.8**) and uses **3344** after stating **3334 kN**. The reference is useful but is "
        "not an error-free numerical oracle.",
        "",
        "## How to use these values inside the app",
        "",
        "1. Open **Calculate** and select a beam or column tool in the unified selector.",
        "2. Choose **Load SAMPLE…**, then a **SAMPLE · EQ26** entry. Read its page/row, geometry "
        "and interpretation notes before loading. Nothing runs automatically.",
        "3. For a reference column, choose the capacity method yourself; the UI deliberately "
        "clears that choice. A conservative method is not an automatic repair or a code factor.",
        "4. Review the actual fields, acknowledge unverified code data and select **Run "
        "calculation**.",
        "5. Inspect **Checks, Quantities, Trace, JSON and P-M curves**. Trace lists every discrete "
        "column bar's coordinates and area. **Outputs** exports the current input/result/trace.",
        "6. **Outputs → EQ26 reference comparison & limits…** opens this recorded comparison. "
        "It does not change or replace a current calculation. A reopened saved result is "
        "historical "
        "until rerun; editing clears all current checks/exports.",
        "",
        "## Scope and exact-input qualifications",
        "",
        "Source: **IITK-GSDMA-EQ26-V3.0**, H. J. Shah / Sudhir K. Jain, 51 pages. "
        "Attachment SHA-256: `" + evidence["source"]["attachment_sha256"] + "`.",
        "",
        "- The example uses **IS 1893:2002 and IS 13920:1993**. This is not verification of the "
        "intended 2016 seismic/ductile editions or current amendments. Its ~30.5 m building also "
        "exceeds the proposed 15 m product scope. The current building service refuses **all** "
        "building requests because it is unimplemented; the height screen is not being claimed "
        "as an implemented whole-building run.",
        "- Beam Tables 13/14 use their printed signed moments and effective depths. For doubly "
        "reinforced rows the source explicitly assumes d'/d=0.1, hence d'=53.2 mm. This is not "
        "silently replaced with the later 60 mm value. Single-row opposite centroids use the "
        "paired direction and have no opposite steel in that sizing exercise.",
        "- Table 18 prints d=532 mm and d'=60 mm for both directions. Each capacity case preserves "
        "that separate active-face idealisation. They are **not the same physical layer geometry "
        "simply reversed**. Supplied areas stay at the printed 3437/1884 mm²; they are not "
        "replaced "
        "with recalculated circular areas.",
        "- Column inputs preserve **500x500 mm, M25/Fe415, 8x25+8x22 mm bars, 50 mm analytical "
        "offsets, and the checking tables' already adjusted design-moment magnitudes**. They "
        "are not centreline moments or solver outputs. PDF Mx maps to app Mx; PDF Mz maps to app "
        "My.",
        "- The supplied figure does not unambiguously assign each diameter to a location. "
        "**A** assigns 25 mm at corners/face centres and 22 mm between; **B** reverses these. "
        "Both use the explicit equally spaced perimeter idealisation. They are sensitivity "
        "interpretations, **not universal bounds or a traced as-detailed cage**.",
        "- Below/above joint C: printed unsupported lengths 3500/4400 mm, effective X lengths "
        "4270/5632 mm and PDF-Z/app-Y lengths 4200/5324 mm are retained. Table 23 marks a **sway "
        "frame**. The current tool's required both-end-restraint declaration is a **conditional "
        "section-model assumption**, not a validation of that sway frame, its end restraints, "
        "effective-length derivation or stability. No k factor has been recalculated.",
        "- The app's representative cold-worked steel and integrated concrete models, displaced "
        "concrete subtraction and exact alpha endpoints are not the PDF's SP16/chart rounding "
        "or its Table 18 fixed-fsc shortcut. Normative coefficients were not tuned to the PDF.",
        "- Actual minimum eccentricity is still checked: 23.666667 mm below and 25.466667 mm "
        "above C. The checking tables contain design moments rounded using about 25 mm. These "
        "inputs remain unchanged; additional returned minimum-eccentricity cases are visible.",
        "",
        "## Executed comparisons and independent verification",
        "",
        f"- **{evidence['counts']['beam_sizing_results']}** nonzero flexure-sizing rows, **2** "
        "supplied-area "
        "capacity cases, and **2** zero-moment refusals retained without inventing a tiny moment.",
        "- **50** column load combinations x **2** explicit layout interpretations, each run "
        "in direct and separately selected conservative modes: **200** column runs.",
        "- Every actual run uses `engine_service.section_form_from_json` then "
        "`engine_service.run_section_form`, the same boundary as the desktop. Returned inputs "
        "are checked for exact equality. Source/file fingerprints and result hashes are retained "
        "in the machine-readable evidence.",
        "- Independently walked cages, hand concrete integration and a different Illinois "
        "root solver check the raw column capacities; a separate hand concrete/steel equilibrium "
        "and root solver checks all returned beam areas/capacities. Numerical agreement with "
        "those references verifies the **declared model**, not the source chart assumptions or "
        "current-code compliance.",
        "- All 100 direct column cases retain the raw-curve nonconvexity failure. Their raw "
        "capacities/utilisations are **diagnostic**, not an approval. Of the 100 explicitly "
        f"conservative runs, **{evidence['counts']['column_conservative_revise']}** retain "
        "REVISE SECTION "
        "and the others pass only their limited section subchecks. A conservative result cannot "
        "exceed the actual-Pu raw-root capacity.",
        catalogue_notice(evidence),
        "",
        "## Beam sizing: all printed rows",
        "",
        "Areas in mm². `App flexure Ast` is the continuous flexure demand before minimum steel; "
        "`App supplied Ast` includes the app's minimum provision. PDF summary tables additionally "
        "impose legacy ductile minima (often 486 mm²), which are not implemented by this section "
        "tool.",
        "",
        "| Table / member / position / sign | PDF Ast | App flexure Ast | App supplied Ast | PDF "
        "Asc | App Asc | Result |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in records:
        if r["source_table"] not in (13, 14):
            continue
        label = r["case_id"].removeprefix("EQ26_")
        p = r["printed"]
        if r["status"] == "UNSUPPORTED_ZERO_MOMENT":
            lines.append(f"| {label} | 0 | — | — | — | — | Refused: zero direction |")
            continue
        face = "top_mm2" if p["moment_kn_m"] < 0 else "bottom_mm2"
        asc = "—" if p["compression_area_mm2"] is None else f"{p['compression_area_mm2']:g}"
        lines.append(
            f"| {label} | {p['tension_area_mm2']:g} | "
            f"{r['sizing']['tension_area_from_flexure_mm2']:.3f} | "
            f"{r['reinforcement'][face]:.3f} | {asc} | "
            f"{r['sizing']['compression_area_from_flexure_mm2']:.3f} | {r['status']} |"
        )
    lines.extend(
        (
            "",
            "## Supplied-area capacity checks — Table 18",
            "",
            "| Direction | PDF capacity (kN·m) | App capacity (kN·m) | App neutral axis (mm) | "
            "App opposite-steel stress (N/mm²) | Result at PDF demand |",
            "|---|---:|---:|---:|---:|---|",
        )
    )
    for r in (sag, hog):
        s = r["section"]
        lines.append(
            f"| {r['source_row']} | {r['printed']['moment_capacity_kn_m']:g} | "
            f"{s['moment_capacity_kn_m']:.6f} | {s['neutral_axis_mm']:.6f} | "
            f"{s['opposite_steel_stress_n_mm2']:.6f} | {r['status']} |"
        )
    lines.extend(
        (
            "",
            "## Columns: every printed checking-table combination",
            "",
            "Capacities in kN·m. Mx/My raw capacities are equal for these square, rotationally "
            "symmetric interpretations. `uA/uB` include the separate minimum-eccentricity cases. "
            "All direct statuses are REVISE SECTION due to nonconvexity; the final column shows "
            "the "
            "statuses of the separately selected conservative runs. These are conditional section "
            "comparisons, **not sway-frame acceptance**.",
            "",
            "| Table / case | Pu (kN) | Mx / Mz (kN·m) | PDF Mu1 | Raw A / B | PDF u | Direct "
            "diagnostic uA / uB | Conservative uA / uB | Conservative status A / B |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        )
    )
    for table in (25, 27):
        for i in range(1, 26):
            ra, rb = (by_id[f"EQ26_T{table}_C{i:02}_{k}"] for k in ("A", "B"))
            sa, sb = conservative[ra["case_id"]], conservative[rb["case_id"]]
            p = ra["printed"]
            statuses = " / ".join(
                "REVISE" if r["status"] == "REVISE_SECTION" else "draft subchecks pass"
                for r in (sa, sb)
            )
            lines.append(
                f"| {table} / {i} | {p['compression_kn']:g} | {p['moment_x_kn_m']:g} / "
                f"{p['moment_z_kn_m']:g} | "
                f"{p['moment_capacity_kn_m']:g} | {ra['raw_capacity_x_kn_m']:.3f} / "
                f"{rb['raw_capacity_x_kn_m']:.3f} | "
                f"{p['utilisation']:.3f} | {ra['maximum_utilisation']:.6f} / "
                f"{rb['maximum_utilisation']:.6f} | "
                f"{sa['maximum_utilisation']:.6f} / {sb['maximum_utilisation']:.6f} | {statuses} |"
            )
    seismic = arithmetic["seismic"]
    footing = arithmetic["footing_arithmetic_only"]
    lines.extend(
        (
            "",
            "## Earlier/later workflow — arithmetic checks are NOT implemented engine stages",
            "",
            "| PDF step | Review performed | Application status |",
            "|---|---|---|",
            "| Geometry / gravity load modelling | Reviewed p.3-6; 22.5x22.5 m, 3x7.5 m bays, 16 "
            "columns, main and secondary beam conventions | No BuildingInput/plan/gravity-load "
            "generator |",
            f"| Seismic weights (p.13) | Printed weights sum to **{seismic['total_weight_kn']:g} "
            "kN** | Independent arithmetic only; not generated by the app |",
            "| Legacy period / base shear (p.13-14) | Unrounded period "
            f"**{seismic['period_without_intermediate_rounding_s']:.6f} s**; printed AhxW = "
            f"**{seismic['base_shear_from_printed_rounded_ah_kn']:.4f} kN**, near printed 1320 | "
            "IS 1893:2002 reference arithmetic only; no current seismic engine |",
            "| Vertical force distribution / eccentricity | Using printed VB and Wi hi² gives "
            f"lowest-level force **{seismic['floor_forces_from_printed_vb_kn'][0]:.6f} kN**, not "
            f"exact zero; eccentricity **{seismic['eccentricity_m']:.3f} m** | Rounding is "
            "preserved, not treated as exact action generation |",
            "| Space frame, combinations, centreline/face extraction, drift / P-delta | No frame "
            "result generated; supplied section actions are clearly labelled | Unimplemented / "
            "no approval |",
            "| Beam flexure | Same supported section inputs through UI service; all rows above | "
            "Scoped draft only |",
            "| Capacity shear / ductile hoops, Table 20 | Eight stirrup-only arithmetic checks "
            "below; PDF explicitly neglects concrete shear | Current M2 shear includes concrete "
            "and is NOT this ductile capacity-design route; no fake match |",
            "| Column P-M / biaxial | 50 printed load cases x two declared layouts x two methods "
            "| Conditional supplied short-section checks; no automatic cage design, sway "
            "validation, ties, shear, confinement or joints |",
            "| Footing p.48 | Arithmetic correction gives Mz = "
            f"**{footing['transferred_moment_z_kn_m']:.1f} kN·m** and P' = "
            f"**{footing['total_compression_kn']:g} kN** | Footing/soil design remains "
            "unimplemented; these are not design outputs |",
            "| Slabs, stairs, bar schedules, BBS / construction drawings | No substituted or "
            "placeholder outputs | Unimplemented |",
            "",
            "### Table 20: isolated arithmetic of the printed hoop provision",
            "",
            "The following uses only the PDF's stated two Ø12 legs, Fe415, 0.87 factor, depth and "
            "spacing. It is **not an app shear/ductile-design pass**. Capacity-design action "
            "generation, "
            "concrete-neglect rules, hoop detailing and amendments are not validated here.",
            "",
            "| Member / interval (m) | d / spacing (mm) | PDF capacity (kN) | Unrounded "
            "printed-formula arithmetic (kN) |",
            "|---|---:|---:|---:|",
        )
    )
    for row in arithmetic["stirrup_only_arithmetic"]:
        lines.append(
            f"| {row['member']} / {row['interval_m'][0]:g}-{row['interval_m'][1]:g} | "
            f"{row['depth_mm']:g} / {row['spacing_mm']:g} | {row['printed_capacity_kn']:g} | "
            f"{row['arithmetic_capacity_kn']:.6f} |"
        )
    lines.extend(
        (
            "",
            "Table 20's B2002 middle interval prints d=540 mm, spacing=130 mm and capacity "
            "334.4 kN. The stated inputs give 339.234588 kN with its own printed formula. "
            "That is another source-table arithmetic/geometry mismatch, not an implemented "
            "ductile-shear verification.",
            "",
            "## Traceability and acceptance",
            "",
            f"- Numeric input-resource SHA-256: `{evidence['input_resource_sha256']}`.",
            f"- Code-data SHA-256: `{beam['code_data_hash']}`.",
            f"- B2001 comparison result SHA-256: `{beam['result_hash']}`.",
            f"- Table 18 hogging result SHA-256: `{hog['result_hash']}`.",
            f"- Table 27/12 layout A conservative result SHA-256: `{ca['result_hash']}`.",
            "- The machine-readable comparison retains every printed value, actual input, result "
            "hash, CheckResult, raw/used capacity, usage warning and independent reference "
            "comparison. "
            "Unsupported zero-moment errors and the full-building refusal are retained too.",
            "- This report does not itself establish a frozen Windows/clean-machine or live-model "
            "acceptance gate. Those are separate build/publication records. Optional Ollama "
            "remains "
            "review-only; no model performed these engineering calculations.",
            "- The 2016 normative-data / full-building decisions, exact column diameter placement, "
            "sway/restraint modelling and SP16/material assumptions remain unresolved. The "
            "critical "
            "column mismatch must not be waived because other rows have margin.",
            "",
            "**Do not treat “close to the example” or a passing section subcheck as permission "
            "to construct. Full building analysis/design and independent licensed-engineer review "
            "are still required.**",
            "",
        )
    )
    return "\n".join(lines)


def verify_all(output: Path, *, full_runs: bool = False) -> dict[str, Any]:
    """New-only evidence, no expected-value adjustment or undocumented tolerances. Units: fields."""
    output.mkdir(parents=True, exist_ok=False)
    catalogue = service.eq26_reference_catalogue()
    records = []
    for case in catalogue["cases"]:
        methods = (None, CONSERVATIVE) if case["tool_id"] == "column_interaction" else (None,)
        for method in methods:
            record, run = compare_case(case, method)
            records.append(record)
            if full_runs and run is not None:
                name = case["id"] + ("_CONSERVATIVE" if method else "")
                folder = output / "runs"
                folder.mkdir(exist_ok=True)
                (folder / (name + ".json")).write_text(
                    run.model_dump_json(indent=2) + "\n", encoding="utf-8"
                )
    direct = [
        r
        for r in records
        if r["source_table"] in (25, 27) and r["explicit_method_override"] is None
    ]
    conservative = [r for r in records if r["explicit_method_override"] == CONSERVATIVE]
    try:
        service.design_building({"reference": catalogue["source"]["document_id"], "height_m": 30.5})
    except NotImplementedError as error:
        building = {"type": type(error).__name__, "message": str(error)}
    else:
        raise AssertionError("Unimplemented building service returned a reference design")
    resource = ROOT / "struct_ai/gui/resources/references/eq26_inputs.json"
    evidence = {
        "kind": "EQ26_SECTION_REFERENCE_COMPARISON",
        "source": catalogue["source"],
        "input_resource_sha256": hashlib.sha256(resource.read_bytes()).hexdigest(),
        "code_audit": service.list_code_constants().model_dump(mode="json"),
        "same_ui_service_boundary": True,
        "building_design_available": False,
        "verified_code_compliance": False,
        "column_layouts_and_restraints_conditional": True,
        "scope_notice": catalogue["scope_notice"],
        "counts": {
            "reference_input_cases": len(catalogue["cases"]),
            "ui_available_cases": sum(c["ui_available"] for c in catalogue["cases"]),
            "section_results": sum("result_hash" in r for r in records),
            "beam_sizing_results": sum(
                r["source_table"] in (13, 14) and "result_hash" in r for r in records
            ),
            "beam_capacity_results": sum(r["source_table"] == 18 for r in records),
            "zero_moment_refusals": sum(r["status"] == "UNSUPPORTED_ZERO_MOMENT" for r in records),
            "column_direct_results": len(direct),
            "column_direct_revise": sum(r["status"] == "REVISE_SECTION" for r in direct),
            "column_conservative_results": len(conservative),
            "column_conservative_revise": sum(
                r["status"] == "REVISE_SECTION" for r in conservative
            ),
        },
        "section_comparisons": records,
        "independent_printed_arithmetic": independent_printed_arithmetic(catalogue),
        "building_service_refusal": building,
        "independent_check_status": "PASS — declared section model only; not PDF agreement or "
        "code compliance",
    }
    (output / "comparison.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    (output / "comparison.md").write_text(render_report(evidence), encoding="utf-8")
    print(json.dumps(evidence["counts"], indent=2))
    print("Actual outcomes:", dict(Counter(r["status"] for r in records)))
    print(evidence["independent_check_status"])
    return evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="NEW evidence directory")
    parser.add_argument(
        "--full-runs", action="store_true", help="Also retain complete diagnostic curves/results"
    )
    args = parser.parse_args()
    verify_all(args.output, full_runs=args.full_runs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
