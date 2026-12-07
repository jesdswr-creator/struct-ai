"""Independent 2D stiffness-method verification for a symmetric one-storey portal.

This test-only reference uses plain lists, an independent Gaussian solver and standard
Euler-Bernoulli matrix, never imports any production frame/solver/unit helper. The 3D
fixture consists of two identical independent parallel planes; orthogonal beams only
follow identical displacements/rotations and therefore carry zero action.
"""

from math import hypot


def _matmul(a, b):
    return [
        [sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def _transpose(a):
    return [list(column) for column in zip(*a, strict=True)]


def _solve(matrix, values):
    """Partial-pivot Gaussian elimination, independent of OpenSees."""
    a = [[*row[:], value] for row, value in zip(matrix, values, strict=True)]
    n = len(a)
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(a[row][col]))
        assert abs(a[pivot][col]) > 1e-15
        a[col], a[pivot] = a[pivot], a[col]
        for row in range(col + 1, n):
            factor = a[row][col] / a[col][col]
            for j in range(col, n + 1):
                a[row][j] -= factor * a[col][j]
    result = [0.0] * n
    for row in reversed(range(n)):
        result[row] = (a[row][n] - sum(a[row][j] * result[j] for j in range(row + 1, n))) / a[row][
            row
        ]
    return result


def portal(length, height, e, beam_a, beam_i, col_a, col_i, p_horizontal, p_vertical, downward):
    """Return 2D global node displacements/reactions and local beam actions; kN, m."""
    coords = ((0, 0), (length, 0), (0, height), (length, height))
    elements = ((0, 2, col_a, col_i, 0), (1, 3, col_a, col_i, 0), (2, 3, beam_a, beam_i, -downward))
    global_k = [[0.0] * 12 for _ in range(12)]
    force = [0.0] * 12
    for node in (2, 3):
        force[3 * node] = p_horizontal
        force[3 * node + 1] = p_vertical
    cached = []
    for i, j, area, inertia, q in elements:
        x1, y1 = coords[i]
        x2, y2 = coords[j]
        length_e = hypot(x2 - x1, y2 - y1)
        c, s = (x2 - x1) / length_e, (y2 - y1) / length_e
        axial = e * area / length_e
        a = 12 * e * inertia / length_e**3
        b = 6 * e * inertia / length_e**2
        cc = 4 * e * inertia / length_e
        d = 2 * e * inertia / length_e
        local = [
            [axial, 0, 0, -axial, 0, 0],
            [0, a, b, 0, -a, b],
            [0, b, cc, 0, -b, d],
            [-axial, 0, 0, axial, 0, 0],
            [0, -a, -b, 0, a, -b],
            [0, b, d, 0, -b, cc],
        ]
        transform = [
            [c, s, 0, 0, 0, 0],
            [-s, c, 0, 0, 0, 0],
            [0, 0, 1, 0, 0, 0],
            [0, 0, 0, c, s, 0],
            [0, 0, 0, -s, c, 0],
            [0, 0, 0, 0, 0, 1],
        ]
        stiffness = _matmul(_matmul(_transpose(transform), local), transform)
        consistent = [
            0,
            q * length_e / 2,
            q * length_e**2 / 12,
            0,
            q * length_e / 2,
            -q * length_e**2 / 12,
        ]
        global_consistent = _matmul(_transpose(transform), [[v] for v in consistent])
        dofs = [3 * i, 3 * i + 1, 3 * i + 2, 3 * j, 3 * j + 1, 3 * j + 2]
        for row in range(6):
            force[dofs[row]] += global_consistent[row][0]
            for col in range(6):
                global_k[dofs[row]][dofs[col]] += stiffness[row][col]
        cached.append((dofs, local, transform, consistent))
    free = list(range(6, 12))
    solution = _solve([[global_k[i][j] for j in free] for i in free], [force[i] for i in free])
    disp = [0.0] * 6 + solution
    reactions = [sum(global_k[i][j] * disp[j] for j in range(12)) - force[i] for i in range(6)]
    dofs, local, transform, consistent = cached[-1]
    local_disp = _matmul(transform, [[disp[i]] for i in dofs])
    local_force = [
        row[0] - load for row, load in zip(_matmul(local, local_disp), consistent, strict=True)
    ]
    return disp, reactions, local_force
