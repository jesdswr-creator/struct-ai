"""Explicit synthetic mass and stiffness inputs for modal mechanics tests only."""

from tests.frame_fixture import frame_input


def modal_input(storeys=2, *, grid=None, **changes):
    grid = grid or frame_input(storeys=storeys)
    floors = [
        {
            "mass_kn_s2_per_m": 80.0 + level * 25,
            "polar_mass_kn_m_s2": 550.0 + level * 90,
            "centre_x_m": grid["x_bays"] * grid["bay_x_m"] / 2 + 0.2 * level,
            "centre_y_m": grid["y_bays"] * grid["bay_y_m"] / 2 - 0.1 * level,
            "beam_inertia_factor": 0.35 + 0.1 * level,
            "column_inertia_factor": 0.7 - 0.05 * level,
        }
        for level in range(storeys)
    ]
    return {"grid": grid, "modal_floors": floors, "scope_confirmed": True} | changes
