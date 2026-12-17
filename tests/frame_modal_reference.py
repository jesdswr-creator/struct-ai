"""Test-only modal oracle from independent static stiffness assembly.

No OpenSees or production modal helpers are imported. Each column of flexibility is
obtained from the separate classical 3D element/matrix reference, using a unit action
at the specified mass centre. A small Jacobi solver diagonalises the independently
mass-weighted flexibility. This shares the same idealised mechanics, not code approval.
"""

from __future__ import annotations

import math

from tests.frame_3d_reference import independent_grid


def flexibility(data):
    grid, floors = data["grid"], data["modal_floors"]
    count = 3 * len(floors)
    cols = []
    full_columns = []
    geometric_x = grid["x_bays"] * grid["bay_x_m"] / 2
    geometric_y = grid["y_bays"] * grid["bay_y_m"] / 2
    for column in range(count):
        level, component = divmod(column, 3)
        floor = floors[level]
        dx, dy = floor["centre_x_m"] - geometric_x, floor["centre_y_m"] - geometric_y
        load = (1, 0, -dy) if component == 0 else (0, 1, dx) if component == 1 else (0, 0, 1)
        applied = [(0, 0, 0) for _ in floors]
        applied[level] = load
        coords, displacement, _reactions, _actions = independent_grid(
            grid,
            rigid_floors=applied,
            beam_factors=[f["beam_inertia_factor"] for f in floors],
            column_factors=[f["column_inertia_factor"] for f in floors],
        )
        floor_column = []
        for index, mass in enumerate(floors, start=1):
            node_index = coords.index((0, 0, index * grid["storey_height_m"]))
            ux, uy, _uz, _rx, _ry, rz = displacement[6 * node_index : 6 * node_index + 6]
            # Convert the physical node shape at (0,0) to the mass-centre coordinates.
            floor_column.extend((ux - mass["centre_y_m"] * rz, uy + mass["centre_x_m"] * rz, rz))
        cols.append(floor_column)
        full_columns.append(displacement)
    matrix = [[cols[col][row] for col in range(count)] for row in range(count)]
    return matrix, coords, full_columns


def jacobi_eigenvalues(matrix):
    """Independent symmetric Jacobi iteration; only eigenvalues are needed."""
    a = [row[:] for row in matrix]
    n = len(a)
    for i in range(n):
        for j in range(n):
            assert math.isclose(a[i][j], a[j][i], rel_tol=1e-7, abs_tol=1e-12)
            a[i][j] = (matrix[i][j] + matrix[j][i]) / 2
    for _ in range(100 * n * n):
        p, q = max(
            ((i, j) for i in range(n) for j in range(i + 1, n)),
            key=lambda pair: abs(a[pair[0]][pair[1]]),
        )
        if abs(a[p][q]) <= 1e-14 * max(abs(a[i][i]) for i in range(n)):
            return sorted(a[i][i] for i in range(n))
        tau = (a[q][q] - a[p][p]) / (2 * a[p][q])
        t = math.copysign(1, tau) / (abs(tau) + math.sqrt(1 + tau * tau))
        c = 1 / math.sqrt(1 + t * t)
        s = t * c
        apq = a[p][q]
        a[p][p] -= t * apq
        a[q][q] += t * apq
        a[p][q] = a[q][p] = 0.0
        for k in range(n):
            if k != p and k != q:
                akp, akq = a[k][p], a[k][q]
                a[k][p] = a[p][k] = c * akp - s * akq
                a[k][q] = a[q][k] = s * akp + c * akq
    raise AssertionError("Jacobi iteration did not converge")


def eigenvalues(data, matrix):
    masses = [
        value
        for floor in data["modal_floors"]
        for value in (
            floor["mass_kn_s2_per_m"],
            floor["mass_kn_s2_per_m"],
            floor["polar_mass_kn_m_s2"],
        )
    ]
    weighted = [
        [math.sqrt(masses[i]) * matrix[i][j] * math.sqrt(masses[j]) for j in range(len(masses))]
        for i in range(len(masses))
    ]
    return sorted(1 / value for value in jacobi_eigenvalues(weighted)), masses
