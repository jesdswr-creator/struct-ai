"""Exact-consumption access to recorded, unverified draft code values."""

from __future__ import annotations

import math
from collections.abc import Callable

from struct_ai.codes.registry import CodeRegistry, CodeUsageSnapshot

CodeLookup = Callable[[str, str], float]


def tracking_lookup(registry: CodeRegistry) -> tuple[CodeLookup, Callable[[], CodeUsageSnapshot]]:
    """Create an isolated registry tracker for one calculation."""
    tracker = registry.new_tracker()

    def lookup(identifier: str, units: str) -> float:
        return registry.require(identifier, tracker, expected_units=units)

    return lookup, tracker.snapshot


def snapshot_lookup(usage: CodeUsageSnapshot) -> tuple[CodeLookup, Callable[[], None]]:
    """Replay using recorded values, not the installation's potentially newer catalogue.

    A snapshot and its hash are change detectors, not signatures or proof of source validity.
    Require exactly the actual records, so extra or silently missing records are not accepted.
    """
    records = {entry.identifier: entry.data for entry in usage.constants}
    used: set[str] = set()

    def lookup(identifier: str, units: str) -> float:
        entry = records.get(identifier)
        if (
            entry is None
            or entry.value is None
            or entry.units != units
            or not math.isfinite(entry.value)
            or any(
                "TODO_VERIFY" in text for text in (entry.units, entry.clause, entry.code_edition)
            )
        ):
            raise ValueError(f"Missing or incompatible consumed draft code value: {identifier}")
        used.add(identifier)
        return entry.value

    def assert_exact_use() -> None:
        if used != set(records):
            raise ValueError("Recorded code usage must contain exactly the values actually used")

    return lookup, assert_exact_use
