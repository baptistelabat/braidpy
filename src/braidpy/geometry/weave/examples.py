# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Meshes to weave over, oriented so that "over" is outside: the solids
whose weaves are known, cubes stacked into any shape, surfaces laid out in a
grid — a mat, a tube, a torus, a basket — and spheres, of squares or of
triangles."""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable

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


def _outward(vertices: np.ndarray, faces) -> Mesh:
    """A mesh round the origin, every face turned to face away from it: for
    a solid seen from its middle, as a convex one is."""
    turned = []
    for loop in faces:
        corners = vertices[list(loop)]
        normal = np.cross(corners, np.roll(corners, -1, axis=0)).sum(axis=0)
        turned.append(
            tuple(loop) if normal @ corners.mean(axis=0) > 0 else tuple(loop[::-1])
        )
    return Mesh(vertices, tuple(turned))


def octahedron() -> Mesh:
    """The regular octahedron: it weaves four strands, each passing six
    edges."""
    vertices = np.array(
        [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float
    )
    faces = [(x, y, z) for x in (0, 1) for y in (2, 3) for z in (4, 5)]
    return _outward(vertices, faces)


#: The golden ratio, the icosahedron's and the dodecahedron's own.
_PHI = (1 + math.sqrt(5)) / 2


def icosahedron() -> Mesh:
    """The regular icosahedron, of twenty triangles: it weaves six strands,
    each passing ten edges."""
    vertices = np.array(
        [
            p
            for a in (-1, 1)
            for b in (-_PHI, _PHI)
            for p in ((0, a, b), (a, b, 0), (b, 0, a))
        ],
        float,
    )
    # Two vertices an edge apart are an edge's length, 2, apart; the faces
    # are the triples of such vertices.
    near = {
        (i, j)
        for i in range(12)
        for j in range(12)
        if i != j and math.isclose(np.linalg.norm(vertices[i] - vertices[j]), 2)
    }
    faces = [
        (i, j, k)
        for i in range(12)
        for j in range(i + 1, 12)
        for k in range(j + 1, 12)
        if (i, j) in near and (j, k) in near and (i, k) in near
    ]
    return _outward(vertices, faces)


def dodecahedron() -> Mesh:
    """The regular dodecahedron, of twelve pentagons, the icosahedron's
    dual: a vertex at each of its faces' middles, a face round each of its
    vertices."""
    ico = icosahedron()
    middles = np.array([ico.vertices[list(loop)].mean(axis=0) for loop in ico.faces])
    faces = []
    for v, at in enumerate(ico.vertices):
        around = [f for f, loop in enumerate(ico.faces) if v in loop]
        # Round the vertex, in order of angle about it.
        x = middles[around[0]] - at
        x -= (x @ at) / (at @ at) * at
        y = np.cross(at, x)
        around.sort(
            key=lambda f: math.atan2((middles[f] - at) @ y, (middles[f] - at) @ x)
        )
        faces.append(tuple(around))
    return _outward(middles, faces)


def _grid(
    point: Callable[[float, float], tuple[float, float, float]],
    n_u: int,
    n_v: int,
    wrap_u: bool = False,
    wrap_v: bool = False,
) -> Mesh:
    """A surface of quads, ``n_u`` by ``n_v``, its corners ``point(u, v)``
    for ``u`` and ``v`` from 0 to 1, joined round where it wraps; each
    face's normal points along ``du`` × ``dv``."""
    corners_u = n_u if wrap_u else n_u + 1
    corners_v = n_v if wrap_v else n_v + 1
    vertices = np.array(
        [point(i / n_u, j / n_v) for j in range(corners_v) for i in range(corners_u)],
        float,
    )

    def at(i: int, j: int) -> int:
        return (j % corners_v) * corners_u + i % corners_u

    faces = tuple(
        (at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1))
        for j in range(n_v)
        for i in range(n_u)
    )
    return Mesh(vertices, faces)


def mat(n: int) -> Mesh:
    """A flat square of ``n`` by ``n`` quads, facing up: it weaves a mat,
    ``2 n`` strands each way across it, over one and under one."""
    return _grid(lambda u, v: (n * u, n * v, 0.0), n, n)


def torus(
    n_around: int, n_tube: int, radius: float = 2.0, tube_radius: float = 1.0
) -> Mesh:
    """A torus of quads round the z axis: ``n_around`` round it, ``n_tube``
    round its tube.  Its strands wind round it as helices, closing after
    going round both ways.

    Args:
        n_around: Quads round the torus, three at least.
        n_tube: Quads round its tube, three at least.
        radius: From the axis to the tube's middle, in the drawing's units.
        tube_radius: The tube's, in the drawing's units.
    """
    if min(n_around, n_tube) < 3:
        raise ValueError("A torus is three quads round each way at least.")

    def point(u: float, v: float) -> tuple[float, float, float]:
        a, b = 2 * math.pi * u, 2 * math.pi * v
        reach = radius + tube_radius * math.cos(b)
        return reach * math.cos(a), reach * math.sin(a), tube_radius * math.sin(b)

    return _grid(point, n_around, n_tube, wrap_u=True, wrap_v=True)


def box(n: int, height: int, lid: bool = True) -> Mesh:
    """A box of ``n`` by ``n`` by ``height`` unit squares a face, standing
    on the plane z = 0; without its lid, a square basket, its strands ending
    at the rim."""
    surface = cubes(
        [(x, y, z) for x in range(n) for y in range(n) for z in range(height)]
    )
    if lid:
        return surface
    faces = [
        loop
        for loop in surface.faces
        if not np.all(surface.vertices[list(loop), 2] == height)
    ]
    return Mesh(surface.vertices, tuple(faces))


def cube_sphere(n: int) -> Mesh:
    """A ball of squares: a cube of ``n`` by ``n`` squares a face, blown out
    onto a sphere.  It weaves as the cube does, with ``n`` times the
    strands."""
    surface = box(n, n)
    middle = np.array([n / 2, n / 2, n / 2])
    out = surface.vertices - middle
    return Mesh(out / np.linalg.norm(out, axis=1, keepdims=True), surface.faces)


def geodesic_sphere(frequency: int) -> Mesh:
    """A ball of triangles: an icosahedron, each face cut into
    ``frequency ** 2`` triangles, blown out onto a sphere.  Its strands run three
    ways, crossing as a three-way weave does — the rattan ball's."""
    ico = icosahedron()
    index: dict[tuple[float, float, float], int] = {}
    points: list[np.ndarray] = []

    def vertex(p: np.ndarray) -> int:
        p = p / np.linalg.norm(p)
        key = tuple(np.round(p, 9))
        if key not in index:
            index[key] = len(points)
            points.append(p)
        return index[key]

    def grid(corners: np.ndarray, i: int, j: int) -> int:
        """On a face ``corners`` (A, B, C): ``i`` steps from A to B, ``j``
        from A to C."""
        a, b, c = corners
        return vertex(a + (b - a) * i / frequency + (c - a) * j / frequency)

    faces = []
    for loop in ico.faces:
        corners = ico.vertices[list(loop)]
        for i in range(frequency):
            for j in range(frequency - i):
                faces.append(
                    (
                        grid(corners, i, j),
                        grid(corners, i + 1, j),
                        grid(corners, i, j + 1),
                    )
                )
                if i + j < frequency - 1:
                    faces.append(
                        (
                            grid(corners, i + 1, j),
                            grid(corners, i + 1, j + 1),
                            grid(corners, i, j + 1),
                        )
                    )
    return _outward(np.array(points), faces)


def forked_tube(
    n_legs: int = 2,
    n_around: int = 4,
    trunk_rows: int = 3,
    leg_rows: int = 4,
    rejoin: bool = False,
) -> Mesh:
    """A tube of quads round the z axis that forks: its trunk, from its top
    rim down, pinched into ``n_legs`` lobes that meet at the axis, each lobe
    going on down as a leg of its own.  Its strands run from the trunk's rim
    to the legs', each over one and under one, so it is a braid — one that
    shares its strands out between the legs, read with
    :func:`~braidpy.geometry.weave.reading.woven_word`.

    The legs meet at a single point, where the trunk is pinched: a corner of
    the mesh, no edge, so the weave goes on round it as anywhere.  Two or
    three legs lie apart along x, so that seen along y, as
    :func:`~braidpy.geometry.weave.reading.woven_word` reads it, each leg's strands
    end side by side.

    Args:
        n_legs: Legs it forks into, two at least.
        n_around: Quads round each leg, two at least; the trunk has
            ``n_legs * n_around``.
        trunk_rows: Rows of quads down the trunk, to where it is pinched.
        leg_rows: Rows of quads down each leg.
        rejoin: The legs join again into a trunk below, as the one above:
            a tube that splits round a hole and closes up.

    Returns:
        The mesh, its faces' normals pointing out, the trunk's rim on top.
    """
    if n_legs < 2 or n_around < 2 or trunk_rows < 1 or leg_rows < 1:
        raise ValueError(
            "A fork is two legs at least, two quads round each, a row of each."
        )
    n = n_legs * n_around
    vertices: list[tuple[float, float, float]] = []

    def new(x: float, y: float, z: float) -> int:
        vertices.append((x, y, z))
        return len(vertices) - 1

    # The legs' middles round the axis: two or three of them lie apart along
    # x, side by side seen along y, as woven_word sees them.
    turned = 0.0 if n_legs % 2 == 0 else math.pi / 2

    def middle_of(k: int) -> float:
        return turned + 2 * math.pi * k / n_legs

    # Round the trunk, anticlockwise from above, a leg's quads after another's:
    # vertex j of leg k at the angle where its lobe starts, j = 0 at the axis.
    def angle(k: int, j: int) -> float:
        return middle_of(k) - math.pi / n_legs + 2 * math.pi * j / n

    def lobe(k: int, j: int) -> float:
        """How far from the axis the lobe of leg k reaches at vertex j: a
        petal of a rose, nothing at the axis, the trunk's radius at its tip."""
        return _TRUNK_RADIUS * math.sin(math.pi * j / n_around)

    def trunk_ring(pinched: float, z: float, pinch: int | None) -> list[int]:
        ring = []
        for k in range(n_legs):
            for j in range(n_around):
                if j == 0 and pinch is not None:
                    ring.append(pinch)
                    continue
                a = angle(k, j)
                reach = (1 - pinched) * _TRUNK_RADIUS + pinched * lobe(k, j)
                ring.append(new(reach * math.cos(a), reach * math.sin(a), z))
        return ring

    def leg_ring(k: int, apart: float, round_: float, z: float) -> list[int]:
        """Leg k's ring, its lobe ``round_`` of the way to a circle round a
        middle ``apart`` from the axis."""
        middle = middle_of(k)
        ring = []
        for j in range(n_around):
            a = angle(k, j)
            petal = np.array([lobe(k, j) * math.cos(a), lobe(k, j) * math.sin(a)])
            b = middle + math.pi + 2 * math.pi * j / n_around
            circle = apart * np.array([math.cos(middle), math.sin(middle)]) + (
                _LEG_RADIUS * np.array([math.cos(b), math.sin(b)])
            )
            x, y = (1 - round_) * petal + round_ * circle
            ring.append(new(float(x), float(y), z))
        return ring

    faces: list[tuple[int, ...]] = []

    def join(upper: list[int], lower: list[int]) -> None:
        """Quads between two rings, as many round, upper above lower."""
        m = len(upper)
        for i in range(m):
            faces.append((upper[i], lower[i], lower[(i + 1) % m], upper[(i + 1) % m]))

    def legs_of(ring: list[int]) -> list[list[int]]:
        return [ring[k * n_around : (k + 1) * n_around] for k in range(n_legs)]

    def trunk(downward: bool, z_top: float) -> list[int]:
        """A trunk's rings, from round to pinched (or back), joined; the
        pinched ring returned."""
        rings = []
        pinch = None
        for r in range(trunk_rows + 1):
            pinched = r / trunk_rows if downward else 1 - r / trunk_rows
            if pinched == 1:
                pinch = new(0.0, 0.0, z_top - r)
            rings.append(
                trunk_ring(pinched, z_top - r, pinch if pinched == 1 else None)
            )
        for upper, lower in itertools.pairwise(rings):
            join(upper, lower)
        return rings[-1] if downward else rings[0]

    height = trunk_rows * (2 if rejoin else 1) + leg_rows
    top_pinch = trunk(True, height)
    legs = legs_of(top_pinch)
    z = height - trunk_rows
    for t in range(1, leg_rows + 1):
        if rejoin and t == leg_rows:
            bottom_pinch = trunk(False, z - leg_rows)
            lower = legs_of(bottom_pinch)
        else:
            along = t / leg_rows
            if rejoin:
                round_ = apart_by = math.sin(math.pi * along)
            else:
                round_, apart_by = min(1.0, 2 * along), along
            lower = [
                leg_ring(k, _LEG_APART * apart_by, round_, z - t) for k in range(n_legs)
            ]
        for upper, below in zip(legs, lower):
            join(upper, below)
        legs = lower
    return Mesh(np.array(vertices), tuple(faces))


#: A forked tube's trunk radius, its legs' radius, and how far apart its
#: legs' middles end up, in rows of quads.
_TRUNK_RADIUS = 1.6
_LEG_RADIUS = 0.8
_LEG_APART = 3.0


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


#: Surfaces other than cubes worth weaving over, by name: a title, and how
#: to make it.
SURFACES: dict[str, tuple[str, Callable[[], Mesh]]] = {
    "tetrahedron": ("A tetrahedron", tetrahedron),
    "octahedron": ("An octahedron", octahedron),
    "icosahedron": ("An icosahedron", icosahedron),
    "dodecahedron": ("A dodecahedron, of pentagons", dodecahedron),
    "cube_ball": ("A ball of squares", lambda: cube_sphere(3)),
    "rattan_ball": (
        "A ball of triangles: a three-way weave",
        lambda: geodesic_sphere(3),
    ),
    "torus": ("A torus", lambda: torus(16, 8)),
    "mat": ("A flat mat", lambda: mat(6)),
    "tube": ("A tube: the diamond braid", lambda: quad_cylinder(8, 6, radius=1.3)),
    "basket": ("A square basket, open", lambda: box(4, 3, lid=False)),
    "fork": ("A tube forking in two", forked_tube),
    "fork3": ("A tube forking in three", lambda: forked_tube(3)),
    "split": (
        "A tube that splits round a hole and closes",
        lambda: forked_tube(rejoin=True),
    ),
}
