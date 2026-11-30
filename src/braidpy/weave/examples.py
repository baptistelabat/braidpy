# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Meshes to weave over, oriented so that "over" is outside: the solids
whose weaves are known, cubes stacked into any shape, and the tube that
weaves a tubular braid."""

from __future__ import annotations

import math

import numpy as np

from .mesh import Mesh


def tetrahedron() -> Mesh:
    """The regular tetrahedron: it weaves three strands, each passing four
    edges."""
    vertices = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float)
    return Mesh(vertices, ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)))


# A unit cube's faces, each its corners round it seen from outside, a corner
# numbered x + 2y + 4z; and the neighbour across each face.
_CUBE_FACES = (
    ((0, 2, 3, 1), (0, 0, -1)),
    ((4, 5, 7, 6), (0, 0, 1)),
    ((0, 1, 5, 4), (0, -1, 0)),
    ((2, 6, 7, 3), (0, 1, 0)),
    ((0, 4, 6, 2), (-1, 0, 0)),
    ((1, 3, 7, 5), (1, 0, 0)),
)


def cubes(cells) -> Mesh:
    """The surface of cubes stacked side by side: each face of a cube with
    no cube beyond it, seen from outside.

    Args:
        cells: The cubes, each ``(x, y, z)`` in whole numbers, a cube of side
            1 from that corner.

    Returns:
        The mesh, its normals pointing out.

    Raises:
        ValueError: If there are no cubes, or two cubes touch along an edge
            only, which leaves an edge with four faces: not a surface to
            weave over.  The message names them.
    """
    cells = sorted({tuple(int(c) for c in cell) for cell in cells})
    if not cells:
        raise ValueError("Cubes to weave over: at least one.")
    filled = set(cells)
    for x, y, z in cells:
        for dx, dy, dz in (
            (1, 1, 0),
            (1, -1, 0),
            (1, 0, 1),
            (1, 0, -1),
            (0, 1, 1),
            (0, 1, -1),
        ):
            other = (x + dx, y + dy, z + dz)
            beside = ((x + dx, y, z), (x, y + dy, z), (x, y, z + dz))
            if other in filled and not any(
                b in filled for b in beside if b != (x, y, z)
            ):
                raise ValueError(
                    f"Cubes {(x, y, z)} and {other} touch along an edge only: "
                    "add a cube beside both, or take one away."
                )
    index: dict[tuple[int, int, int], int] = {}
    faces = []
    for x, y, z in cells:
        for loop, (dx, dy, dz) in _CUBE_FACES:
            if (x + dx, y + dy, z + dz) in filled:
                continue
            face = []
            for corner in loop:
                at = (x + corner % 2, y + corner // 2 % 2, z + corner // 4)
                face.append(index.setdefault(at, len(index)))
            faces.append(tuple(face))
    vertices = np.array(sorted(index, key=index.__getitem__), float)
    return Mesh(vertices, tuple(faces))


def cube() -> Mesh:
    """The unit cube: it weaves four strands, each passing six edges."""
    return cubes([(0, 0, 0)])


#: Shapes of cubes worth weaving over, by name: a title, and the cubes.
CUBE_SHAPES: dict[str, tuple[str, tuple[tuple[int, int, int], ...]]] = {
    "cube": ("A cube", ((0, 0, 0),)),
    "domino": ("Two cubes", ((0, 0, 0), (1, 0, 0))),
    "ell": ("An L of three", ((0, 0, 0), (1, 0, 0), (0, 1, 0))),
    "plus": (
        "A cross of five",
        ((1, 1, 0), (0, 1, 0), (2, 1, 0), (1, 0, 0), (1, 2, 0)),
    ),
    "jack": (
        "A cross in three dimensions",
        ((1, 1, 1), (0, 1, 1), (2, 1, 1), (1, 0, 1), (1, 2, 1), (1, 1, 0), (1, 1, 2)),
    ),
    "steps": (
        "A staircase",
        ((0, 0, 0), (1, 0, 0), (2, 0, 0), (1, 0, 1), (2, 0, 1), (2, 0, 2)),
    ),
    "ring": (
        "A ring of eight: a torus",
        tuple((x, y, 0) for x in range(3) for y in range(3) if (x, y) != (1, 1)),
    ),
}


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
