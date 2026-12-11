"""Independent hand-transcribed M5 checkpoints, not current-code verification."""

from tests.source_review_oracle import Reference


def load_combination_reference() -> dict[str, Reference]:
    """Return the nine Table 18 draft factors used by the bounded combiner."""
    prefix = "is456_2000.loads.uls."
    values = {
        "gravity.dead_factor": 1.5,
        "gravity.imposed_factor": 1.5,
        "with_lateral.dead_factor": 1.2,
        "with_lateral.imposed_factor": 1.2,
        "with_lateral.lateral_factor": 1.2,
        "lateral_dominant.dead_factor": 1.5,
        "lateral_dominant.lateral_factor": 1.5,
        "stability.dead_factor": 0.9,
        "stability.lateral_factor": 1.5,
    }
    return {
        prefix + key: Reference(value, "1", "36.4.2", "I07/Table18 parsed OCR; unverified")
        for key, value in values.items()
    }
