"""Independent rectangular-beam equilibrium for the EQ26 exercise. Units: N, mm, N/mm².

No production design, material, registry or unit implementation is imported.
The source helper uses a hand area/centroid formula and separately tabulated steel
curve. This proves the declared numerical model, not historical/current-code compliance.
"""

from tests.beam_reference import compression_reference, rectangular_reference


def beam_capacity_reference(inputs, reinforcement):
    """Illinois inversion of explicit bar/concrete equilibrium, not production bisection."""
    g = inputs["geometry"]
    positive = inputs["factored_moment_kn_m"] > 0
    tension = reinforcement["bottom_mm2" if positive else "top_mm2"]
    opposite = reinforcement["top_mm2" if positive else "bottom_mm2"]
    d = (
        g["overall_depth_mm"]
        - g["bottom_centroid_from_bottom_mm" if positive else "top_centroid_from_top_mm"]
    )
    dp = g["top_centroid_from_top_mm" if positive else "bottom_centroid_from_bottom_mm"]
    fck = inputs["materials"]["fck_n_mm2"]
    fy = int(inputs["materials"]["steel_grade"][2:])

    def state(x):
        concrete, concrete_moment = rectangular_reference(x, g["web_width_mm"], fck, d)
        strain = 0.0035 * (1 - dp / x)
        displaced = (
            0.0
            if strain <= 0
            else 0.446 * fck * (1.0 if strain >= 0.002 else 1 - (1 - strain / 0.002) ** 2)
        )
        opposite_force = opposite * (compression_reference(strain, fy) - displaced)
        tension_force = tension * compression_reference(0.0035 * (d / x - 1), fy)
        return concrete + opposite_force - tension_force, concrete_moment + opposite_force * (
            d - dp
        )

    a, b = d * 1e-6, d * (1 - 1e-9)
    fa, fb = state(a)[0], state(b)[0]
    assert fa < 0 < fb
    side = 0
    for _ in range(500):
        x = (a * fb - b * fa) / (fb - fa)
        fx, moment = state(x)
        if abs(fx) < 1e-7:
            return x, moment
        if fx < 0:
            a, fa = x, fx
            if side == -1:
                fb /= 2
            side = -1
        else:
            b, fb = x, fx
            if side == 1:
                fa /= 2
            side = 1
    raise AssertionError("Independent beam root did not converge")
