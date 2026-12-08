"""Independent hand statics: no production design, registry or unit helpers are imported."""

from __future__ import annotations

import math
from fractions import Fraction as Q


def continued_bars() -> dict:
    """Explicit SAMPLE: NPTEL force/bar facts, separately supplied deeper-pad geometry."""
    return {
        "calculation_label": (
            "SAMPLE — continued-bar axial transfer; full-stress straight anchorage"
        ),
        "source_basis": "PUBLIC_TEACHING_DRAFT",
        "acknowledge_unverified": True,
        "operation": "FOOTING_TRANSFER",
        "column": {
            "width_x_mm": 400.0,
            "depth_y_mm": 400.0,
            "concrete_grade": "M20",
            "factored_compression_kn": 2250.0,
            "reaction_reference": "SAMPLE — NPTEL L29 P2 explicit factored reaction",
        },
        "pad": {
            "concrete_grade": "M20",
            "square_width_mm": 2600.0,
            "thickness_mm": 850.0,
            "bottom_cover_mm": 50.0,
        },
        "bars": {
            "steel_grade": "Fe415",
            "diameter_mm": 20.0,
            "count": 12,
            "straight_embedment_mm": 760.0,
        },
        "straight_continuous_axial_scope_confirmed": True,
        "external_drawing_reference": "SAMPLE — synthetic straight continuation; NOT a drawing",
        "scope": "AXIAL_COMPRESSION_STRAIGHT_UNIFORM_CONTINUED_BARS_NO_LAPS_BENDS_OR_SEISMIC",
    }


def hand_reference(payload: dict) -> dict[str, float]:
    """Rational pressure/material arithmetic plus an independent circular-bar area. Units: keys."""
    c, p, bars = payload["column"], payload["pad"], payload["bars"]
    area = Q(str(c["width_x_mm"])) * Q(str(c["depth_y_mm"]))
    column_fck, pad_fck = Q(c["concrete_grade"][1:]), Q(p["concrete_grade"][1:])
    fy = Q(bars["steel_grade"][2:])
    column_bearing = Q(45, 100) * column_fck * area / 1000
    pad_bearing = Q(45, 100) * pad_fck * area / 1000
    controlling = min(column_bearing, pad_bearing)
    excess = max(Q(str(c["factored_compression_kn"])) - controlling, Q(0))
    steel_stress = Q(67, 100) * fy
    minimum = area / 200
    radius = Q(str(bars["diameter_mm"])) / 2
    supplied = bars["count"] * math.pi * float(radius**2)
    nominal_design_stress = fy / Q(115, 100)
    bond = (
        {20: Q(12, 10), 25: Q(14, 10), 30: Q(15, 10), 35: Q(17, 10), 40: Q(19, 10)}[int(pad_fck)]
        * Q(16, 10)
        * Q(125, 100)
    )
    # Perimeter-bond versus circular-bar axial-force equilibrium, independently derived.
    length = nominal_design_stress * radius / (2 * bond)
    return {
        "loaded_area_mm2": float(area),
        "column_bearing_capacity_kn": float(column_bearing),
        "pad_bearing_capacity_kn": float(pad_bearing),
        "controlling_bearing_capacity_kn": float(controlling),
        "excess_force_kn": float(excess),
        "compression_steel_stress_n_mm2": float(steel_stress),
        "force_required_steel_mm2": float(excess * 1000 / steel_stress),
        "minimum_steel_mm2": float(minimum),
        "required_steel_mm2": float(max(minimum, excess * 1000 / steel_stress)),
        "provided_steel_mm2": supplied,
        "provided_steel_capacity_kn": supplied * float(steel_stress) / 1000,
        "full_design_bar_stress_n_mm2": float(nominal_design_stress),
        "compression_bond_stress_n_mm2": float(bond),
        "required_straight_development_length_mm": float(length),
        "maximum_straight_embedment_mm": p["thickness_mm"] - p["bottom_cover_mm"],
    }
