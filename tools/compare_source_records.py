"""Reproduce the historical-reference comparison; this does not verify code compliance."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.codes.registry import CodeRegistry  # noqa: E402
from tests.source_review_oracle import public_reference  # noqa: E402


def compare_records() -> dict[str, Any]:
    registry = CodeRegistry.load()
    expected = public_reference()
    actual = {record.identifier: record.data for record in registry.records}
    missing = set(expected) - set(actual)
    if missing:
        raise ValueError(
            "The shipped catalogue is missing historical reference identifiers: "
            + ", ".join(sorted(missing))
        )
    additional = set(actual) - set(expected)
    # This is deliberately the original 257-record oracle, not a review of later additions.
    # The returned digest and inventory fields identify the complete *current* catalogue.
    records = []
    for identifier in sorted(expected):
        entry, reference = actual[identifier], expected[identifier]
        checks = {
            "value": entry.value == reference.value,
            "units": entry.units == reference.units,
            "clause_anchor": reference.clause_anchor in entry.clause,
            "edition_anchor": (
                "IS 13920:2016" if identifier.startswith("is13920") else "IS 456:2000"
            )
            in entry.code_edition,
            "still_unverified": not entry.verified and entry.verified_by is None,
        }
        records.append(
            {
                "identifier": identifier,
                "catalogue_value": entry.value,
                "reference_value": reference.value,
                "catalogue_units": entry.units,
                "reference_units": reference.units,
                "clause": entry.clause,
                "reference_clause_anchor": reference.clause_anchor,
                "reference_source_group": reference.evidence,
                "catalogue_source": entry.source,
                "checks": checks,
                "matched": all(checks.values()),
                "professionally_verified": False,
            }
        )
    return {
        "kind": "HISTORICAL_PUBLIC_TRANSCRIPTION_COMPARISON",
        "scope": (
            "Historical reference identifiers only; new catalogue records are listed separately. "
            "Not controlled-current-code or professional verification"
        ),
        "data_digest": registry.data_digest,
        "catalogue_record_count": len(actual),
        "additional_catalogue_records": sorted(additional),
        "record_count": len(records),
        "numeric_count": sum(record["catalogue_value"] is not None for record in records),
        "null_count": sum(record["catalogue_value"] is None for record in records),
        "match_count": sum(record["matched"] for record in records),
        "records": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="NEW UTF-8 JSON file")
    args = parser.parse_args()
    result = compare_records()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(
        f"{result['match_count']}/{result['record_count']} comparison matches; no records verified"
    )
    return 0 if result["match_count"] == result["record_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
