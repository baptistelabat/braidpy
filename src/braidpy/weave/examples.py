# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Meshes to weave over, oriented so that "over" is outside: the solids
whose weaves are known, and the tube that weaves a tubular braid."""

from __future__ import annotations

import math

import numpy as np

from .mesh import Mesh


def tetrahedron() -> Mesh:
    """The regular tetrahedron: it weaves three strands, each passing four
    edges."""
    vertices = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float)
    return Mesh(vertices, ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)))


def cube() -> Mesh:
    """The unit cube: it weaves four strands, each passing six edges."""
    vertices = np.array(
        [(x, y, z) for z in (0, 1) for y in (0, 1) for x in (0, 1)], float
    )
    faces = (
        (0, 2, 3, 1),  # bottom
        (4, 5, 7, 6),  # top
        (0, 1, 5, 4),  # front, y = 0
        (2, 6, 7, 3),  # back, y = 1
        (0, 4, 6, 2),  # left, x = 0
        (1, 3, 7, 5),  # right, x = 1
    )
    return Mesh(vertices, faces)


def quad_cylinder(
    n_around: int, n_rows: int, radius: float = 1.0, row_height: float = 1.0
) -> Mesh:
    """A tube of quads round the z axis, open at both ends, rising from
    z = 0.  Woven, it is a tubular braid of ``2 * n_around`` strands, half
    winding each way: a diamond braid, each strand over one, under one.

    Args:
        n_around: Quads round the tube, three at least.
        n_rows: Rows of quads up it.
        radius: The tube's radius, in the drawing's units.
        row_height: The height of a row, in the drawing's units.

    Returns:
        The mesh, its faces' normals pointing out.
    """
    if n_around < 3 or n_rows < 1:
        raise ValueError("A tube is three quads round at least, and one row up.")
    angles = [2 * math.pi * i / n_around for i in range(n_around)]
    vertices = np.array(
        [
            (radius * math.cos(a), radius * math.sin(a), j * row_height)
            for j in range(n_rows + 1)
            for a in angles
        ]
    )

    def at(i: int, j: int) -> int:
        return j * n_around + i % n_around

    faces = tuple(
        (at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1))
        for j in range(n_rows)
        for i in range(n_around)
    )
    return Mesh(vertices, faces)
