"""Independent 3D stiffness reference for small regular-grid test cases.

Uses plain lists and the test-only Gaussian eliminator; it does not import the
production frame generator, section helper, transformations or OpenSees. Both
implementations use classical Euler-Bernoulli theory and a rectangular torsion
series, so this is a numerical cross-check, not an independent design approval.
"""

from __future__ import annotations

import math
from typing import Any

from tests.frame_reference import _matmul, _solve, _transpose


def _torsion_j(side_a: float, side_b: float) -> float:
    """Rectangle series evaluated independently with 1,000 odd terms. Units: m⁴."""
    long_side, short_side = max(side_a, side_b), min(side_a, side_b)
    odd_sum = sum(
        math.tanh(n * math.pi * long_side / (2 * short_side)) / n**5 for n in range(1, 2001, 2)
    )
    return (
        long_side * short_side**3 / 3 * (1 - 192 * short_side * odd_sum / (math.pi**5 * long_side))
    )


def _local_stiffness(length: float, e: float, g: float, section: tuple[float, ...]):
    """Independent local 12-DOF Euler-Bernoulli element matrix. Units: kN, m, rad."""
    area, iy, iz, torsion_j = section
    k = [[0.0] * 12 for _ in range(12)]

    def pair(first: int, second: int, stiffness: float) -> None:
        k[first][first] += stiffness
        k[first][second] -= stiffness
        k[second][first] -= stiffness
        k[second][second] += stiffness

    def flexure(indices: tuple[int, ...], inertia: float, rotation_sign: int) -> None:
        a = 12 * e * inertia / length**3
        b = rotation_sign * 6 * e * inertia / length**2
        c = 4 * e * inertia / length
        d = 2 * e * inertia / length
        block = ((a, b, -a, b), (b, c, -b, d), (-a, -b, a, -b), (b, d, -b, c))
        for local_row, row in enumerate(indices):
            for local_col, col in enumerate(indices):
                k[row][col] += block[local_row][local_col]

    pair(0, 6, e * area / length)
    pair(3, 9, g * torsion_j / length)
    flexure((1, 5, 7, 11), iz, 1)
    flexure((2, 4, 8, 10), iy, -1)
    return k


def independent_grid(
    data: dict[str, Any],
    *,
    rigid_floors=None,
    beam_factor=1.0,
    column_factor=1.0,
    beam_factors=None,
    column_factors=None,
):
    """Assemble an independent frame, optionally reduced to rigid-floor generalized DOFs.

    ``rigid_floors`` supplies (Fx, Fy, Mz) at each geometric floor centre. The
    reduction is assembled here from explicit kinematic equations, independently
    of the OpenSees diaphragm implementation. No production helpers are imported.
    """
    nx, ny, nz = data["x_bays"], data["y_bays"], data["storeys"]
    lx, ly, height = data["bay_x_m"], data["bay_y_m"], data["storey_height_m"]
    keys = [
        (level, row, col)
        for level in range(nz + 1)
        for row in range(ny + 1)
        for col in range(nx + 1)
    ]
    ids = {key: index for index, key in enumerate(keys)}
    coords = [(col * lx, row * ly, level * height) for level, row, col in keys]
    members = []
    for level in range(1, nz + 1):
        for row in range(ny + 1):
            for col in range(nx + 1):
                members.append(
                    ("column", ids[level - 1, row, col], ids[level, row, col], height, 0.0)
                )
        for row in range(ny + 1):
            for col in range(nx):
                members.append(
                    (
                        "x_beam",
                        ids[level, row, col],
                        ids[level, row, col + 1],
                        lx,
                        data["x_beam_down_kn_m"],
                    )
                )
        for row in range(ny):
            for col in range(nx + 1):
                members.append(
                    (
                        "y_beam",
                        ids[level, row, col],
                        ids[level, row + 1, col],
                        ly,
                        data["y_beam_down_kn_m"],
                    )
                )

    e = data["elastic_modulus_mpa"] * 1000
    g = e / (2 * (1 + data["poisson_ratio"]))
    bw, bd = data["beam_width_mm"] / 1000, data["beam_depth_mm"] / 1000
    cx, cy = data["column_x_mm"] / 1000, data["column_y_mm"] / 1000
    beam = (bw * bd, bw * bd**3 / 12, bd * bw**3 / 12, _torsion_j(bw, bd))
    column = (cx * cy, cy * cx**3 / 12, cx * cy**3 / 12, _torsion_j(cx, cy))
    if beam_factors is None:
        beam_factors = [beam_factor] * nz
    if column_factors is None:
        column_factors = [column_factor] * nz
    assert len(beam_factors) == len(column_factors) == nz
    beams = [(beam[0], beam[1] * f, beam[2] * f, beam[3]) for f in beam_factors]
    columns = [(column[0], column[1] * f, column[2] * f, column[3]) for f in column_factors]
    axes = {
        "column": ((0, 0, 1), (0, -1, 0), (1, 0, 0)),
        "x_beam": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
        "y_beam": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    }
    count = len(coords) * 6
    stiffness = [[0.0] * count for _ in range(count)]
    force = [0.0] * count
    for index, (level, row, col) in enumerate(keys):
        if level:
            base = (data["joint_fx_kn"], data["joint_fy_kn"], data["joint_fz_kn"])
            additions = data.get("joint_extra_by_node_kn")
            extra_index = ((level - 1) * (ny + 1) + row) * (nx + 1) + col
            extra = additions[extra_index] if additions is not None else (0, 0, 0)
            force[6 * index : 6 * index + 3] = [
                original + addition for original, addition in zip(base, extra, strict=True)
            ]
    saved = []
    for kind, i, j, length, downward in members:
        level = keys[j][0]
        section = columns[level - 1] if kind == "column" else beams[level - 1]
        local_k = _local_stiffness(length, e, g, section)
        transform = [[0.0] * 12 for _ in range(12)]
        for block in (0, 3, 6, 9):
            for row in range(3):
                for col in range(3):
                    transform[block + row][block + col] = axes[kind][row][col]
        q = -downward
        local_load = [0.0] * 12
        local_load[2], local_load[4] = q * length / 2, -q * length**2 / 12
        local_load[8], local_load[10] = q * length / 2, q * length**2 / 12
        global_load = _matmul(_transpose(transform), [[value] for value in local_load])
        global_k = _matmul(_matmul(_transpose(transform), local_k), transform)
        dofs = [6 * i + index for index in range(6)] + [6 * j + index for index in range(6)]
        for row in range(12):
            force[dofs[row]] += global_load[row][0]
            for col in range(12):
                stiffness[dofs[row]][dofs[col]] += global_k[row][col]
        saved.append((kind, i, j, dofs, local_k, transform, local_load))

    fixed = 6 * (nx + 1) * (ny + 1)
    if rigid_floors is None:
        free = range(fixed, count)
        solution = _solve(
            [[stiffness[row][col] for col in free] for row in free],
            [force[row] for row in free],
        )
        displacement = [0.0] * fixed + solution
    else:
        assert len(rigid_floors) == nz
        # q = [floor Ux, Uy, Rz, followed by each joint's Uz, Rx, Ry].
        # Physical ux = Ux - (y-yc)Rz; uy = Uy + (x-xc)Rz.
        # This sparse transformation independently eliminates diaphragm constraints.
        per_floor = 3 + 3 * (nx + 1) * (ny + 1)
        reduced_count = nz * per_floor
        transform = [[] for _ in range(count)]
        center_x, center_y = nx * lx / 2, ny * ly / 2
        for index, (level, row, col) in enumerate(keys):
            if not level:
                continue
            master = (level - 1) * per_floor
            node = master + 3 + 3 * (row * (nx + 1) + col)
            transform[index * 6] = [(master, 1), (master + 2, -(row * ly - center_y))]
            transform[index * 6 + 1] = [(master + 1, 1), (master + 2, col * lx - center_x)]
            transform[index * 6 + 2] = [(node, 1)]
            transform[index * 6 + 3] = [(node + 1, 1)]
            transform[index * 6 + 4] = [(node + 2, 1)]
            transform[index * 6 + 5] = [(master + 2, 1)]
        reduced = [[0.0] * reduced_count for _ in range(reduced_count)]
        applied = [0.0] * reduced_count
        for i in range(fixed, count):
            for ri, ti in transform[i]:
                applied[ri] += ti * force[i]
                for j in range(fixed, count):
                    for rj, tj in transform[j]:
                        reduced[ri][rj] += ti * stiffness[i][j] * tj
        for level, load in enumerate(rigid_floors):
            for component, value in enumerate(load):
                applied[level * per_floor + component] += value
        solution = _solve(reduced, applied)
        displacement = [
            sum(coefficient * solution[dof] for dof, coefficient in row) for row in transform
        ]
    reactions = [
        sum(stiffness[row][col] * displacement[col] for col in range(count)) - force[row]
        for row in range(fixed)
    ]
    actions = {}
    for kind, i, j, dofs, local_k, transform, local_load in saved:
        local_displacement = _matmul(transform, [[displacement[dof]] for dof in dofs])
        local_actions = [
            value[0] - applied
            for value, applied in zip(_matmul(local_k, local_displacement), local_load, strict=True)
        ]
        actions[kind, coords[i], coords[j]] = local_actions
    return coords, displacement, reactions, actions
