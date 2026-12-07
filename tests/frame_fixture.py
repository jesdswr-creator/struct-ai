"""Explicit synthetic model fixture; not an approved structure or building design."""


def frame_input(**overrides):
    data = {
        "x_bays": 1,
        "y_bays": 1,
        "storeys": 1,
        "bay_x_m": 4.0,
        "bay_y_m": 5.0,
        "storey_height_m": 3.0,
        "beam_width_mm": 300.0,
        "beam_depth_mm": 500.0,
        "column_x_mm": 400.0,
        "column_y_mm": 500.0,
        "elastic_modulus_mpa": 25000.0,
        "poisson_ratio": 0.2,
        "x_beam_down_kn_m": 0.0,
        "y_beam_down_kn_m": 0.0,
        "joint_fx_kn": 0.0,
        "joint_fy_kn": 0.0,
        "joint_fz_kn": 0.0,
        "scope_confirmed": True,
    }
    return data | overrides
