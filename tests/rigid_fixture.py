"""Synthetic rigid-floor fixture, not an engineering project or a code selection."""

from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input


def arithmetic_input(storeys=3, **changes):
    return {
        "source_reference": "Synthetic manually reviewed inputs for a mechanics test",
        "zone_factor_z": 0.28,
        "importance_factor_i": 1.0,
        "response_factor_r": 1.0,
        "spectrum_x": 1.0,
        "spectrum_y": 2.0,
        "minimum_horizontal_coefficient": 0.0,
        "heights_m": [3.0 * level for level in range(1, storeys + 1)],
        "seismic_weights_kn": [1000.0] * storeys,
        "scope_confirmed": True,
    } | changes


def rigid_input(storeys=3, *, grid=None, arithmetic=None, **changes):
    source = service.run_seismic_arithmetic(arithmetic or arithmetic_input(storeys))
    return {
        "grid": grid or frame_input(storeys=storeys),
        "arithmetic": source.model_dump(mode="json"),
        "direction": "X",
        "sign": 1,
        "offset_m": 0.5,
        "beam_inertia_factor": 0.35,
        "column_inertia_factor": 0.7,
        "scope_confirmed": True,
    } | changes
