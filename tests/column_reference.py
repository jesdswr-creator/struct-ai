"""Independent numerical/hand references. Never imports production column/material code.

These verify the declared draft model, NOT current Indian Standard compliance.
Units here are exclusively N, mm, N/mm² and dimensionless strain.
"""

import copy
import math
from fractions import Fraction as F
from itertools import pairwise

BASE = {
    "operation": "COLUMN_INTERACTION",
    "calculation_label": "Independent verification column — not a building",
    "source_basis": "PUBLIC_TEACHING_DRAFT",
    "acknowledge_unverified": True,
    "method": "STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR",
    "action_basis": "FACTORED_ULS",
    "geometry": {"width_x_mm": 300.0, "depth_y_mm": 500.0},
    "materials": {
        "fck_n_mm2": 25.0,
        "steel_grade": "Fe415",
        "steel_curve": "REPRESENTATIVE_COLD_WORKED",
    },
    "cage": {
        "arrangement": "SYMMETRIC_RECTANGULAR_PERIMETER",
        "bar_diameter_mm": 20.0,
        "bars_per_width_face": 2,
        "bars_per_depth_face": 3,
        "centroid_from_x_face_mm": 50.0,
        "centroid_from_y_face_mm": 50.0,
        "section_location": "OUTSIDE_LAP_ZONE",
    },
    "lengths": {
        "end_restraint": "LATERALLY_RESTRAINED_BOTH_ENDS",
        "unsupported_length_mm": 3000.0,
        "effective_length_for_x_bending_mm": 3000.0,
        "effective_length_for_y_bending_mm": 3000.0,
        "effective_length_reference": "Independent test geometry; both lengths explicitly 3000 mm",
    },
    "factored_compression_kn": 500.0,
    "factored_moment_x_kn_m": 25.0,
    "factored_moment_y_kn_m": 15.0,
}


def column_request():
    return copy.deepcopy(BASE)


def reference_bars(request):
    """Walk perimeter clockwise, deliberately different from production pair generation."""
    b, d = request["geometry"]["width_x_mm"], request["geometry"]["depth_y_mm"]
    cage = request["cage"]
    cx, cy = cage["centroid_from_x_face_mm"], cage["centroid_from_y_face_mm"]
    nx, ny = cage["bars_per_width_face"], cage["bars_per_depth_face"]
    area = math.pi * (cage["bar_diameter_mm"] / 2) ** 2
    result = []
    # Own coordinates measured from left/bottom; no production bars are read.
    for i in range(nx):
        result.append((cx + i * (b - 2 * cx) / (nx - 1), cy, area))
    for j in range(1, ny):
        result.append((b - cx, cy + j * (d - 2 * cy) / (ny - 1), area))
    for i in range(nx - 2, -1, -1):
        result.append((cx + i * (b - 2 * cx) / (nx - 1), d - cy, area))
    for j in range(ny - 2, 0, -1):
        result.append((cx, cy + j * (d - 2 * cy) / (ny - 1), area))
    if cage["arrangement"] == "SYMMETRIC_ALTERNATING_PERIMETER":
        # With odd face counts the clockwise walk alternates continuously through
        # every corner. This is independent of production's opposite-face pairing.
        other_area = math.pi * (cage["alternate_bar_diameter_mm"] / 2) ** 2
        result = [(x, y, area if i % 2 == 0 else other_area) for i, (x, y, _) in enumerate(result)]
    return [(x - b / 2, y - d / 2, a) for x, y, a in result]


def steel_reference(strain, fy):
    """Independent stress-point interpolation with rational total-strain endpoints."""
    ratios = (F(0), F(4, 5), F(17, 20), F(9, 10), F(19, 20), F(39, 40), F(1))
    plastic = (F(0), F(0), F(1, 10000), F(3, 10000), F(7, 10000), F(1, 1000), F(1, 500))
    stresses = [float(r * fy / F(23, 20)) for r in ratios]
    strains = [float(r * fy / F(23, 20) / 200000 + p) for r, p in zip(ratios, plastic, strict=True)]
    e = abs(strain)
    if e >= strains[-1]:
        return math.copysign(stresses[-1], strain)
    i = next(i for i in range(1, len(strains)) if strains[i] >= e)
    weight = (e - strains[i - 1]) / (strains[i] - strains[i - 1])
    return math.copysign((1 - weight) * stresses[i - 1] + weight * stresses[i], strain)


def concrete_reference(strain, fck):
    if strain <= 0:
        return 0.0
    return fck * (67 / 150) * (1.0 if strain >= 0.002 else 1 - (1 - strain / 0.002) ** 2)


def hand_state(request, axis, neutral_axis):
    """Integrated wedge area/centroid hand formula, unrelated to production polynomial segments.

    Within section: I0=peak*b*x*17/21, I1=peak*b*x²*33/98.
    Outside: subtract a parabolic wedge from the full rectangle using similar triangles.
    Infinity is uniform compression. Steel independently interpolated and concrete displaced.
    """
    b, d = request["geometry"]["width_x_mm"], request["geometry"]["depth_y_mm"]
    width, depth = (b, d) if axis == "X" else (d, b)
    fck = request["materials"]["fck_n_mm2"]
    fy = int(request["materials"]["steel_grade"][2:])
    peak = fck * float(F(67, 150))
    x = neutral_axis
    if math.isinf(x):
        high, low = 0.002, 0.002
        force, first = peak * width * depth, peak * width * depth**2 / 2
    elif x <= depth:
        high, low = 0.0035, 0.0035 * (1 - depth / x)
        force = peak * width * x * float(F(17, 21))
        first = peak * width * x * x * float(F(33, 98))
    else:
        k = x / depth
        high = 0.0035 / (1.75 - 0.75 / k)
        low = high * (1 - 1 / k)
        wedge = (4 / (7 * k - 3)) ** 2
        force = peak * width * depth * (1 - float(F(4, 21)) * wedge)
        first = peak * width * depth**2 * (0.5 - float(F(8, 49)) * wedge)
    total_force, total_moment = force, force * depth / 2 - first
    for bx, by, area in reference_bars(request):
        coordinate = by if axis == "X" else bx
        z = depth / 2 - coordinate
        strain = low + (high - low) * (depth - z) / depth
        net = area * (steel_reference(strain, fy) - concrete_reference(strain, fck))
        total_force += net
        total_moment += net * coordinate
    return total_force, total_moment, force, first, high, low


def midpoint_state(request, axis, high, low, slices=20000):
    """Independent dense rectangular midpoint quadrature; no exact production integrals."""
    b, d = request["geometry"]["width_x_mm"], request["geometry"]["depth_y_mm"]
    width, depth = (b, d) if axis == "X" else (d, b)
    fck = request["materials"]["fck_n_mm2"]
    fy = int(request["materials"]["steel_grade"][2:])
    dz = depth / slices
    axial, moment = [], []
    for i in range(slices):
        z = (i + 0.5) * dz
        strain = low + (high - low) * (1 - z / depth)
        force = concrete_reference(strain, fck) * width * dz
        axial.append(force)
        moment.append(force * (depth / 2 - z))
    for bx, by, area in reference_bars(request):
        coordinate = by if axis == "X" else bx
        strain = (high + low) / 2 + (high - low) * coordinate / depth
        force = area * (steel_reference(strain, fy) - concrete_reference(strain, fck))
        axial.append(force)
        moment.append(force * coordinate)
    return math.fsum(axial), math.fsum(moment)


def independent_capacity(request, axis, target_n):
    """False-position inversion of HAND wedge formula in x, not production q-bisection."""
    depth = request["geometry"]["depth_y_mm" if axis == "X" else "width_x_mm"]
    a, b = depth / 1000, depth * 1e5
    fa, fb = hand_state(request, axis, a)[0] - target_n, hand_state(request, axis, b)[0] - target_n
    assert fa < 0 < fb
    # Illinois regula falsi maintains a bracket without the production bisection algorithm.
    side = 0
    for _ in range(500):
        x = (a * fb - b * fa) / (fb - fa)
        fx = hand_state(request, axis, x)[0] - target_n
        if abs(fx) < 1e-7:
            return x, hand_state(request, axis, x)[1]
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
    raise AssertionError("Independent reference inversion failed")


def clip_inner_polygon(positive_points):
    """Independent Sutherland-Hodgman clipping, not slope sorting/envelope intersections.

    Points are (P, M) pairs. Clip a bounding rectangle against each raw chord's
    two signed inward planes using cross products. This is a software-policy
    verification, not a new IS-code provision or a material-law oracle.
    """
    pmin, pmax = positive_points[0][0], positive_points[-1][0]
    mmax = 2 * max(point[1] for point in positive_points)
    polygon = [(pmin, -mmax), (pmax, -mmax), (pmax, mmax), (pmin, mmax)]
    for a, b in pairwise(positive_points):
        dp, dm = b[0] - a[0], b[1] - a[1]
        constant = dp * a[1] - dm * a[0]
        for sign in (-1, 1):
            clipped = []
            for previous, current in zip(polygon[-1:] + polygon[:-1], polygon, strict=True):
                fp = sign * dp * previous[1] - dm * previous[0] - constant
                fc = sign * dp * current[1] - dm * current[0] - constant
                if (fp <= 0) != (fc <= 0):
                    t = fp / (fp - fc)
                    clipped.append(
                        tuple(x + t * (y - x) for x, y in zip(previous, current, strict=True))
                    )
                if fc <= 0:
                    clipped.append(current)
            polygon = clipped
            if not polygon:
                raise AssertionError("Reference half-plane intersection is empty")
    return polygon


def polygon_capacity(polygon, axial):
    """Intersect a vertical P=constant line with clipped polygon edges; return largest M."""
    values = []
    for a, b in zip(polygon[-1:] + polygon[:-1], polygon, strict=True):
        if min(a[0], b[0]) <= axial <= max(a[0], b[0]):
            if b[0] == a[0]:
                values.extend((a[1], b[1]))
            else:
                values.append(a[1] + (axial - a[0]) / (b[0] - a[0]) * (b[1] - a[1]))
    if not values:
        raise AssertionError("Reference polygon does not bracket the target axial force")
    return max(values)
