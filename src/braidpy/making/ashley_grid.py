# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.


"""A sinnet's shape, found again from its moves, and shapes on grids.

:func:`~braidpy.making.ashley.sinnet_from_shape` makes a sinnet from the shape
it takes (:mod:`braidpy.making.ashley`); this is the other way and what it
needs: a sinnet's moves grouped by the direction of their lines
(:func:`move_groups`), the shapes they could draw (:func:`shapes_from_moves`),
and shapes as cells on a square, diagonal or triangular grid
(:func:`grid_shape`, :func:`grid_outline`)."""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from braidpy.making.ashley import (
    FIRST_LINE,
    SAME_POINT,
    _cross2,
    _point,
    _sides,
    regular_polygon,
    shape_lines,
    sinnet_from_shape,
)
from braidpy.making.ashley_solid_sinnet import AshleySolidSinnet

__all__ = [
    "CELL_PARTS",
    "GRIDS",
    "GRID_SYMMETRIES",
    "SAME_CENTER",
    "TRIANGLE_SIDE",
    "Cell",
    "FoundShape",
    "MoveGroups",
    "cell_images",
    "cell_outline",
    "grid_across",
    "grid_halfway",
    "grid_lines",
    "grid_outline",
    "grid_shape",
    "move_groups",
    "shape_center",
    "shapes_from_moves",
]


@dataclass(frozen=True)
class MoveGroups:
    """A sinnet's moves grouped by the direction of their lines: what stays
    the same, whatever the size, for shapes drawn on the same principle
    (:func:`move_groups`).

    Args:
        n_spaces: The spaces round the stand.
        groups: For each direction, its angle from the first, as a share of
            a half turn, and the moves made along it.
    """

    n_spaces: int
    groups: tuple[tuple[Fraction, int], ...]

    @property
    def angles(self) -> list[float]:
        """Each direction's angle from the first."""
        return [math.pi * float(turn) for turn, _ in self.groups]

    @property
    def lines(self) -> list[int]:
        """The moves made along each direction."""
        return [count for _, count in self.groups]

    @property
    def family(self) -> tuple[tuple[Fraction, Fraction], ...]:
        """Each direction's angle, and its moves as a share of the spaces:
        the same for a shape drawn on the same principle at any size, as
        every triangle of :func:`triangle` is, its three directions a third
        of a half turn apart, each with a third of the moves."""
        return tuple(
            (turn, Fraction(count, self.n_spaces)) for turn, count in self.groups
        )


def _cross(first: tuple[int, int], second: tuple[int, int]) -> bool | None:
    """Whether two moves' lines cross; None if they share a space, which
    says nothing, every space being the end of two lines."""
    a, b = sorted(first)
    if {a, b} & set(second):
        return None
    return (a < second[0] < b) != (a < second[1] < b)


def _apart(moves: Sequence[tuple[int, int]]) -> list[list[int]] | None:
    """The moves in sets none of whose lines cross, joining any two that do
    not, or that join the same two spaces, and then any two sets with no
    line of one crossing a line of the other; None unless that leaves two sets
    or more, in each of which no two lines cross."""
    sets = [{k} for k in range(len(moves))]
    for i, j in itertools.combinations(range(len(moves)), 2):
        same = sorted(moves[i]) == sorted(moves[j])
        if same or _cross(moves[i], moves[j]) is False:
            joined = next(s for s in sets if i in s) | next(s for s in sets if j in s)
            sets = [s for s in sets if i not in s and j not in s] + [joined]
    # Two lines meeting in a bight say nothing: sets none of whose lines
    # cross are one direction too, as the two lines of a loop.
    while pair := next(
        (
            (p, q)
            for p, q in itertools.combinations(sets, 2)
            if not any(_cross(moves[i], moves[j]) for i in p for j in q)
        ),
        None,
    ):
        sets = [s for s in sets if s not in pair] + [pair[0] | pair[1]]
    if len(sets) < 2 or any(
        _cross(moves[i], moves[j])
        for s in sets
        for i, j in itertools.combinations(s, 2)
    ):
        return None
    return [sorted(s) for s in sets]


def move_groups(moves: Sequence[tuple[int, int]]) -> MoveGroups:
    """A sinnet's moves grouped by the direction of their lines (see
    :class:`MoveGroups`).

    Lines of one direction never cross.  Where joining every two moves whose
    lines do not cross leaves sets in which none do, as across an oblong,
    those sets are the directions, taken as evenly spread (at right angles
    for two).  Otherwise, as across a triangle, whose lines of different
    directions miss each other near its corners, the directions are found
    from the spaces' numbers: round a stand of ``n`` spaces evenly spaced,
    the line from space ``a`` to space ``b`` runs at ``(a + b) π / n`` and
    a half turn, so moves whose spaces add up to the same number, modulo
    ``n``, are parallel.  Wherever the numbering starts, or whichever way it
    runs, the directions only turn together, and are kept turned as little
    as can be.

    Args:
        moves: The moves, each space giving and receiving once.

    Returns:
        The groups.
    """
    n = len(moves)
    apart = _apart(moves)
    if apart is not None:
        counts = sorted(len(s) for s in apart)
        return MoveGroups(
            n, tuple((Fraction(k, len(counts)), c) for k, c in enumerate(counts))
        )
    sums: dict[int, int] = {}
    for a, b in moves:
        sums[(a + b) % n] = sums.get((a + b) % n, 0) + 1
    # Starting the numbering a space on adds two to every sum; numbering
    # the other way round sends a sum s to 2 - s.
    turned = min(
        tuple(sorted(((sense * s + 2 * shift) % n, c) for s, c in sums.items()))
        for shift in range(n)
        for sense in (1, -1)
    )
    return MoveGroups(n, tuple((Fraction(s, n), c) for s, c in turned))


# The grids a shape is drawn on, its cells: squares, Ashley's lines running
# across and up; squares cut on their diagonals, his lines across and up
# but the outline free to run on a slant, as round a square standing on a
# corner (#3073); triangles, his lines in three directions a third of a
# half turn apart; or squares skewed into rhombs of two triangles base to
# base, his lines along their sides and, a third way, halfway between their
# crossings (#3078).  Each way the lines run a spacing apart, through the
# grid's points, and the outline half a spacing beyond the cells.
GRIDS = ("square", "diagonal", "triangle", "skew")


# The height of a row of triangles, a spacing, and so the side of one.
TRIANGLE_SIDE = 2 / math.sqrt(3)


# A cell: on the square and skewed grids, its bottom left point (i, j); on
# the diagonal one, the same square's quarter cut off by its diagonals, 0
# below, then 1, 2, 3 anticlockwise; on the triangular one, the point (i, j)
# and 0 for the triangle pointing up from it, 1 for the one pointing down
# beside it.
Cell = tuple[int, ...]


# Each grid's parts of the square or rhomb at a point, a cell each: its
# quarters, its two triangles; none where the cell is the square itself,
# skewed or not.
CELL_PARTS: dict[str, tuple[int, ...]] = {
    "square": (),
    "skew": (),
    "diagonal": (0, 1, 2, 3),
    "triangle": (0, 1),
}


def _grid_point(grid: str, node: tuple[int, int]) -> np.ndarray:
    """Where a grid's point is, in spacings; on the diagonal grid, points
    are counted in half spacings, to reach the middles of its squares."""
    i, j = node
    if grid == "square":
        return np.array([float(i), float(j)])
    if grid == "diagonal":
        return np.array([i / 2, j / 2])
    if grid == "skew":
        return np.array([(i - j / 2) * TRIANGLE_SIDE, float(j)])
    return np.array([(i + j / 2) * TRIANGLE_SIDE, float(j)])


def grid_across(grid: str) -> tuple[float, ...]:
    """The directions of Ashley's lines on a grid, as angles: across and up,
    a third of a half turn apart on the triangular grid, and across and
    two thirds of a half turn on the skewed grid, along its rhombs' sides
    (and halfway between, :func:`grid_halfway`)."""
    if grid == "triangle":
        return (0.0, math.pi / 3, 2 * math.pi / 3)
    if grid == "skew":
        return (0.0, 2 * math.pi / 3)
    return (0.0, math.pi / 2)


def grid_halfway(grid: str) -> float | None:
    """The direction of the lines a grid draws halfway between the others'
    crossings (:func:`shape_lines`'s ``halfway``): along its rhombs' short
    diagonals on the skewed grid, a third of a half turn; None on the
    others."""
    return math.pi / 3 if grid == "skew" else None


def grid_lines(grid: str) -> tuple[float, ...] | None:
    """The directions to draw a grid's shapes' lines in
    (:func:`shape_lines`'s ``across``): None where every side of the
    outline is parallel to some, as on the square and triangular grids, and
    the lines are drawn parallel to the sides; the grid's own on the
    diagonal grid, whose outline may run on a slant."""
    return grid_across(grid) if grid == "diagonal" else None


def _cell_points(grid: str, cell: Cell) -> list[tuple[int, int]]:
    """A cell's corners, as grid points, anticlockwise."""
    if not CELL_PARTS[grid]:
        i, j = cell
        return [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
    if grid == "diagonal":
        i, j, quarter = cell
        square = [
            (2 * i, 2 * j),
            (2 * i + 2, 2 * j),
            (2 * i + 2, 2 * j + 2),
            (2 * i, 2 * j + 2),
        ]
        middle = (2 * i + 1, 2 * j + 1)
        return [square[quarter], square[(quarter + 1) % 4], middle]
    i, j, down = cell
    if down:
        return [(i + 1, j), (i + 1, j + 1), (i, j + 1)]
    return [(i, j), (i + 1, j), (i, j + 1)]


def cell_outline(grid: str, cell: Cell) -> list[tuple[float, float]]:
    """A cell's corners, anticlockwise, in spacings."""
    return [_point(_grid_point(grid, node)) for node in _cell_points(grid, cell)]


# The symmetries a grid allows: what takes its cells onto its cells, about
# a point of it: a turn by so many degrees, anticlockwise, or a mirror whose
# axis is at so many degrees from across.  The square grid's quarter turns
# and its mirrors across, up and on the diagonals, as the diagonal grid's;
# the triangular grid's sixths of a turn and mirrors every twelfth; and the
# skewed grid's half turn and the mirrors between its rhombs' sides.
GRID_SYMMETRIES: dict[str, tuple[str, ...]] = {
    "square": (
        "turn 90",
        "turn 180",
        "mirror 0",
        "mirror 45",
        "mirror 90",
        "mirror 135",
    ),
    "diagonal": (
        "turn 90",
        "turn 180",
        "mirror 0",
        "mirror 45",
        "mirror 90",
        "mirror 135",
    ),
    "triangle": (
        "turn 60",
        "turn 120",
        "turn 180",
        "mirror 0",
        "mirror 30",
        "mirror 60",
        "mirror 90",
        "mirror 120",
        "mirror 150",
    ),
    "skew": ("turn 180", "mirror 60", "mirror 150"),
}


# Two cell centres this close, in spacings, are one.
SAME_CENTER = 1e-6


def _symmetry(name: str) -> tuple[tuple[float, float], tuple[float, float]]:
    """A symmetry of ``GRID_SYMMETRIES``, as the matrix taking a point, from
    the centre, to its image."""
    kind, degrees = name.split()
    t = math.radians(float(degrees))
    if kind == "turn":
        return ((math.cos(t), -math.sin(t)), (math.sin(t), math.cos(t)))
    return ((math.cos(2 * t), math.sin(2 * t)), (math.sin(2 * t), -math.cos(2 * t)))


def _cell_center(grid: str, cell: Cell) -> tuple[float, float]:
    """A cell's centre, the mean of its corners, in spacings."""
    corners = cell_outline(grid, cell)
    return (
        sum(x for x, _ in corners) / len(corners),
        sum(y for _, y in corners) / len(corners),
    )


def shape_center(grid: str, cells: Sequence[Cell]) -> tuple[float, float]:
    """A shape's centre, the mean of its cells' centres, in spacings: what
    its symmetries turn about and mirror through (:func:`cell_images`)."""
    centers = [_cell_center(grid, cell) for cell in cells]
    return (
        sum(x for x, _ in centers) / len(centers),
        sum(y for _, y in centers) / len(centers),
    )


def cell_images(
    grid: str, cells: Sequence[Cell], among: Sequence[Cell]
) -> dict[Cell, dict[str, Cell]]:
    """Each cell's image under each symmetry the grid allows
    (``GRID_SYMMETRIES``), about a shape's centre: a turn round it, a mirror
    through it.  Symmetries chosen together take a cell onto its images
    under each, and theirs, again and again: a shape kept as symmetric as
    they make it.

    Args:
        grid: One of ``GRIDS``.
        cells: The shape's cells, whose centre the symmetries are about.
        among: The cells whose images are wanted, the shape's and those
            beside it; an image is one of them, or none.

    Returns:
        For each cell of ``among``, by symmetry, the other cell of ``among``
        it is taken onto; a symmetry taking it onto itself, or off them, is
        left out.
    """
    center_of = {cell: _cell_center(grid, cell) for cell in {*cells, *among}}
    center = shape_center(grid, cells)

    def key(point) -> tuple[int, int]:
        return tuple(round(c / SAME_CENTER) for c in point)

    def turned(transform, point):
        x, y = point[0] - center[0], point[1] - center[1]
        (a, b), (c, d) = transform
        return (center[0] + a * x + b * y, center[1] + c * x + d * y)

    by_key = {key(center_of[cell]): cell for cell in among}
    images: dict[Cell, dict[str, Cell]] = {cell: {} for cell in among}
    for name in GRID_SYMMETRIES[grid]:
        transform = _symmetry(name)
        for cell in among:
            image = by_key.get(key(turned(transform, center_of[cell])))
            if image is not None and image != cell:
                images[cell][name] = image
    return images


def grid_outline(grid: str, cells: Sequence[Cell]) -> list[list[tuple[float, float]]]:
    """The outline of a shape made of a grid's cells: round them, half a
    spacing beyond (``FIRST_LINE``), each side of it parallel to one of
    theirs; from its bottom left corner, as the book numbers the spaces.
    Three rows of triangles, three, two and one points across, are the
    book's triangle of three lines a side (:func:`triangle`).  Round a hole
    in them, half a spacing in from them, the outline of the hole: a hole
    as wide as a point of the grid left out, at least, or it closes up.

    Args:
        grid: One of ``GRIDS``.
        cells: The cells.

    Returns:
        The outline's corners, anticlockwise, in spacings; then each hole's,
        clockwise.

    Raises:
        ValueError: If the cells are not in one piece, or meet at a point
            only.
    """
    if grid not in GRIDS:
        raise ValueError(f"No grid {grid!r}: one of {GRIDS}.")
    if not cells:
        raise ValueError("Give a cell or more.")
    edges = {
        (a, b)
        for cell in set(cells)
        for points in [_cell_points(grid, cell)]
        for a, b in zip(points, points[1:] + points[:1])
    }
    after: dict[tuple[int, int], tuple[int, int]] = {}
    for a, b in edges:
        if (b, a) in edges:
            continue
        if a in after:
            raise ValueError("The cells meet at a point only: join them by a side.")
        after[a] = b
    loops = []
    left = dict(after)
    while left:
        # Each outline from its bottom left point.
        start = min(left, key=lambda node: tuple(_grid_point(grid, node)[::-1]))
        loop = [start]
        while after[loop[-1]] != start:
            loop.append(after[loop[-1]])
        for node in loop:
            del left[node]
        loops.append(_offset([_grid_point(grid, node) for node in loop], grid))
    # Cells anticlockwise: their outline goes round anticlockwise, a hole's
    # the other way.  A hole with every point of the grid round it, as one
    # cell left out, closes up half a spacing in: the lines pass by it.
    loops = [loop for loop in loops if len(loop) >= 3]
    outer = [loop for loop in loops if _area(loop) > SAME_POINT]
    if len(outer) != 1:
        raise ValueError("The cells are in more than one piece.")
    return outer + [loop for loop in loops if _area(loop) < -SAME_POINT]


def _offset(points: list[np.ndarray], grid: str) -> list[tuple[float, float]]:
    """An outline round cells, from the points round them in order: only
    where it turns, out to its right, half a spacing beyond the lines
    parallel to it; a side on a slant, as on the diagonal grid, so far out
    that the lines crossing it run on half a spacing past their last
    point."""
    across = [np.array([math.cos(a), math.sin(a)]) for a in grid_across(grid)]

    def out(along) -> float:
        if any(abs(_cross2(along, line)) < SAME_POINT for line in across):
            return FIRST_LINE
        return FIRST_LINE * min(abs(_cross2(along, line)) for line in across)

    turns = [
        k
        for k in range(len(points))
        if abs(
            _cross2(
                points[k] - points[k - 1], points[(k + 1) % len(points)] - points[k]
            )
        )
        > SAME_POINT
    ]
    points = [points[k] for k in turns]
    outward = []
    for here, there in zip(points, points[1:] + points[:1]):
        along = (there - here) / np.linalg.norm(there - here)
        outward.append((here + out(along) * np.array([along[1], -along[0]]), along))
    corners: list[tuple[float, float]] = []
    for (p, u), (q, v) in zip(outward[-1:] + outward[:-1], outward):
        t, _ = np.linalg.solve(np.array([u, -v]).T, q - p)
        corner = _point(p + t * u)
        # A side that the offset closes up, as a gap half a spacing wide,
        # is no side.
        if not corners or math.dist(corner, corners[-1]) > SAME_POINT:
            corners.append(corner)
    if len(corners) > 1 and math.dist(corners[0], corners[-1]) < SAME_POINT:
        corners.pop()
    return corners


def _area(corners) -> float:
    """An outline's area, positive going round anticlockwise."""
    return sum(_cross2(a, b) for a, b in _sides([np.asarray(corners)])) / 2


def grid_shape(grid: str, name: str, size: int, height: int) -> list[Cell]:
    """A shape to start from, as its cells on a grid.

    Args:
        grid: One of ``GRIDS``.
        name: On the square grid, "oblong", ``size`` lines across and
            ``height`` up; "L" and "U", ``size`` lines across and up, their
            arms ``height`` thick; "frame", a hollow square, ``size``
            lines across, its sides ``height`` thick.  The same on the
            skewed grid, skewed: #3078 is an oblong of 3 by 5, a
            parallelogram.  On the diagonal
            grid, a "square" or an "oblong" standing on a corner, ``size``
            lines along its sides, and an oblong's ``height`` across:
            #3073 is a square of 6, #3074 of 8, #3075 an oblong of 10 by 2.
            On the triangular grid, "triangle" or "hexagon", ``size`` lines
            along each side.
        size: Its size, in lines.
        height: Its height, or its arms' or sides', in lines.

    Returns:
        Its cells.
    """
    if size < 2 or height < 2:
        raise ValueError("A shape on a grid is two lines or more each way.")
    squares = {"oblong", "L", "U", "frame"}
    shapes = {
        "square": squares,
        # The square grid's shapes, skewed.
        "skew": squares,
        "diagonal": {"square", "oblong"},
        "triangle": {"triangle", "hexagon"},
    }
    if name not in shapes.get(grid, set()):
        raise ValueError(f"No shape {name!r} on the {grid} grid.")
    if grid == "triangle":
        return _triangle_cells(name, size)
    if grid == "diagonal":
        # Its points within a slanted oblong: lines along its sides on
        # either side of its middle, half a spacing from the points.
        across = size / 2 if name == "square" else height / 2
        along = size / 2

        def within(node) -> bool:
            x, y = _grid_point("diagonal", node) - 0.5
            return (
                abs(x + y) <= across + SAME_POINT and abs(x - y) <= along + SAME_POINT
            )

        span = range(-size - height, size + height + 1)
        return [
            (i, j, quarter)
            for i in span
            for j in span
            for quarter in range(4)
            if all(map(within, _cell_points("diagonal", (i, j, quarter))))
        ]
    if name == "oblong":
        return [(i, j) for j in range(height - 1) for i in range(size - 1)]
    last = size - 2

    def kept(i, j) -> bool:
        thick = height - 1
        if name == "frame":
            if 2 * height >= size:
                raise ValueError("A frame's sides are thinner than half across it.")
            return min(i, j, last - i, last - j) < thick
        if height >= size:
            raise ValueError(f"An {name}'s arms are thinner than it is wide.")
        if name == "L":
            return i < thick or j < thick
        return j < thick or i < thick or i > last - thick  # a U

    return [(i, j) for j in range(size - 1) for i in range(size - 1) if kept(i, j)]


def _triangle_cells(name: str, size: int) -> list[Cell]:
    """A triangle's or a hexagon's cells on the triangular grid."""
    if name == "triangle":
        return [
            (i, j, down)
            for j in range(size)
            for i in range(size)
            for down in (0, 1)
            if i + j + down <= size - 2
        ]
    r = size - 1

    def within(node):
        q, t = node
        return max(abs(q), abs(t), abs(q + t)) <= r

    return [
        (i, j, down)
        for j in range(-r, r + 1)
        for i in range(-2 * r, 2 * r + 1)
        for down in (0, 1)
        if all(map(within, _cell_points("triangle", (i, j, down))))
    ]


def _parallel_sided(groups: MoveGroups) -> list[tuple[float, float]] | None:
    """The shape whose sides are parallel in pairs, one pair to each
    direction of ``groups``, so wide across each that as many lines fit as
    the direction has moves: an oblong for two directions, a hexagon for
    three; None if there is none.

    Across a direction, each pair of sides adds its length times the sine
    of the angle between them: one equation a direction for the sides'
    lengths."""
    angles = np.array(groups.angles)
    if len(angles) < 2:
        return None
    across = np.abs(np.sin(angles[None, :] - angles[:, None]))
    lengths = np.linalg.lstsq(across, np.array(groups.lines, float), rcond=None)[0]
    if np.any(lengths < -SAME_POINT) or not np.allclose(across @ lengths, groups.lines):
        return None
    corners = [np.zeros(2)]
    for angle, length in [*zip(angles, lengths), *zip(angles + math.pi, lengths)]:
        if length > SAME_POINT:
            corners.append(
                corners[-1] + length * np.array([math.cos(angle), math.sin(angle)])
            )
    return [_point(corner) for corner in corners[:-1]]


def _regular(groups: MoveGroups) -> list[tuple[float, float]] | None:
    """The regular polygon of :func:`regular_polygon` with a side to each
    direction of ``groups``, if they are evenly spread and as many lines
    each; None otherwise."""
    sides = len(groups.groups)
    if sides < 3 or sides % 2 == 0 or len(set(groups.lines)) != 1:
        return None
    if any(turn != Fraction(k, sides) for k, (turn, _) in enumerate(groups.groups)):
        return None
    return regular_polygon(sides, groups.lines[0])


@dataclass(frozen=True)
class FoundShape:
    """A shape found for a sinnet's moves (:func:`shapes_from_moves`).

    Args:
        name: What it is: "L, 5 by 2 on the square grid", "regular",
            "parallel-sided".
        outline: Its corners, anticlockwise, in spacings between lines.
        sinnet: Its own sinnet (:func:`sinnet_from_shape`).
        same_lines: Whether its drawing joins the very spaces the moves
            join, not only lines grouped alike.
        grid: On a grid, which (``GRIDS``), and the shape, size and height
            :func:`grid_shape` makes it of; None, not on a grid.
        shape: See ``grid``.
        size: See ``grid``.
        height: See ``grid``.
        holes: The corners of each hole in it.
    """

    name: str
    outline: tuple[tuple[float, float], ...]
    sinnet: AshleySolidSinnet
    same_lines: bool
    grid: str | None = None
    shape: str | None = None
    size: int | None = None
    height: int | None = None
    holes: tuple[tuple[tuple[float, float], ...], ...] = ()


def _drawn(moves: Sequence[tuple[int, int]]) -> tuple[tuple[int, int], ...]:
    """The lines of a sinnet's moves, whichever way and order they are made,
    and wherever its numbering starts or whichever way it runs round the
    stand: the same for one drawing."""
    n = len(moves)

    def line(a: int, b: int, shift: int, sense: int) -> tuple[int, int]:
        x, y = (sense * (a - 1) + shift) % n + 1, (sense * (b - 1) + shift) % n + 1
        return (x, y) if x < y else (y, x)

    return min(
        tuple(sorted(line(a, b, shift, sense) for a, b in moves))
        for shift in range(n)
        for sense in (1, -1)
    )


def _grid_candidates(n: int, groups: MoveGroups):
    """The shapes on a grid that a sinnet of ``n`` moves can be drawn on:
    each ``(grid, shape, size, height)`` with ``n`` lines, as far as each
    shape's lines can be counted without drawing it.  Its moves in two
    groups at right angles are on the square or diagonal grid, in three a
    third of a half turn apart on the triangular one; grouped otherwise, as
    an L's or a hollow square's whose lines of different directions miss
    each other, on any."""
    turns = [turn for turn, _ in groups.groups]
    grids = (
        ["triangle"]
        if turns == [Fraction(0), Fraction(1, 3), Fraction(2, 3)]
        else ["square", "diagonal"]
        if turns == [Fraction(0), Fraction(1, 2)]
        else list(GRIDS)
    )
    half = n // 2
    for grid in grids:
        if grid == "triangle":
            # A triangle has its size of lines each way, a hexagon of r
            # lines a side 2r - 1.
            if n % 3 == 0:
                yield grid, "triangle", n // 3, 2
                if (n // 3) % 2:
                    yield grid, "hexagon", (n // 3 + 1) // 2, 2
        elif grid == "diagonal":
            # A square on a corner of size lines has as many each way, an
            # oblong on a corner (size + height) / 2.
            if n % 2 == 0:
                yield grid, "square", half, 2
            for size in range(2, n - 1):
                yield grid, "oblong", size, n - size
        else:
            # An oblong has its width of lines up and its height across; an
            # L, a U or a hollow square at least its size each way.
            for size in range(max(2, n - n // 2), n - 1):
                yield grid, "oblong", size, n - size
            for name in ("L", "U", "frame"):
                for size in range(3, half + 1):
                    for thick in range(2, size):
                        yield grid, name, size, thick


def shapes_from_moves(moves: Sequence[tuple[int, int]]) -> list[FoundShape]:
    """The shapes drawn on the principle of a sinnet's moves, at its size.

    On a grid (:func:`grid_shape`): the shapes with as many lines as there
    are moves, on the grids their groups (:func:`move_groups`) say, each
    kept if its own sinnet joins the same spaces.  Off a grid, made from
    the groups: each direction of lines is a side, or a pair of parallel
    sides, of the shape, as far across as its moves need, a regular
    polygon of an odd number of sides (:func:`regular_polygon`) where the
    directions are evenly spread with as many moves each, and the shape
    with sides parallel in pairs; each kept if its own sinnet's moves group
    alike.

    Args:
        moves: A sinnet's moves, each space giving and receiving once.

    Returns:
        The shapes, those whose drawing joins the same spaces first; none if
        the moves are not drawn so.
    """
    groups = move_groups(moves)
    wanted = _drawn(moves)
    found = []
    seen = set()
    for grid, name, size, height in _grid_candidates(len(moves), groups):
        try:
            outline, *holes = grid_outline(grid, grid_shape(grid, name, size, height))
            across = grid_lines(grid)
            # One shape under two names, as a U whose gap closes up, once.
            drawn = tuple(tuple(round(x, 6) for x in p) for p in outline)
            if drawn in seen or len(shape_lines(outline, holes, across)) != len(moves):
                continue
            seen.add(drawn)
            sinnet = sinnet_from_shape(outline, holes=holes, across=across)
        except ValueError:
            continue
        if _drawn(sinnet.moves) == wanted:
            found.append(
                FoundShape(
                    f"{name}, {size} by {height} on the {grid} grid",
                    tuple(outline),
                    sinnet,
                    True,
                    grid,
                    name,
                    size,
                    height,
                    tuple(tuple(hole) for hole in holes),
                )
            )
    for name, made in (
        ("regular", _regular(groups)),
        ("parallel-sided", _parallel_sided(groups)),
    ):
        if made is None:
            continue
        sinnet = sinnet_from_shape(made)
        if len(sinnet.moves) == len(moves) and move_groups(sinnet.moves) == groups:
            same = _drawn(sinnet.moves) == wanted
            found.append(FoundShape(name, tuple(made), sinnet, same))
    return sorted(found, key=lambda shape: not shape.same_lines)
