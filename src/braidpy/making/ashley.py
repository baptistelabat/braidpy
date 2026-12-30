# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid as a sinnet on Ashley's stand, found by searching.

On Ashley's stand (:mod:`braidpy.making.ashley_solid_sinnet`) the strands lie in
spaces round the rim, and a move carries a strand from one space to
another, over every strand it passes.  A move is not a swap of neighbours,
so a braid cannot be turned into moves crossing by crossing as for a disk
or a lace machine: a sinnet that makes it is searched for instead.

The sinnets searched are made as the book's are: every space gives a strand
and receives one in each cycle, so a cycle's moves follow a derangement of
the spaces — no space to itself — and every space has its strands back
after a cycle.  Each candidate is the strands shared out among the spaces,
the derangement, and the order of its moves.  A cycle read from another
move is the same braid, so the first move is taken from space 1.

A sinnet is found when its braid is the braid wanted, compared as every
way of making a braid compares them: by their topology
(:func:`~braidpy.braid_pattern.alike`) — the braid repeated, read from
any strand, however written.  Fewer spaces are tried first, so the simplest
sinnet is found first; the search stops at a time limit, and says whether
it tried everything it could.  Not every braid is a sinnet: when none is
found, the nearest is given, and how far it is
(:func:`~braidpy.similarity.distance`).

Every braid can be made on the stand, though, once its moves need not be a
sinnet's (:func:`ashley_moves`): one strand per space, with an empty space
after each, and each crossing made in three or four moves through the
empty spaces, every space holding what it held before.  It is the braid
itself, exactly, but no longer a sinnet of the book's kind: spaces give and
take strands unevenly, and a space can sit empty.

A sinnet can also be made from the shape it is to take, as the book draws it
(:func:`sinnet_from_shape`): straight lines across the shape, parallel to
its sides, each turning at the outline in a bight into the next.  The
bights are the spaces, the lines the moves, made in the book's order.
And the other way: a sinnet's moves, grouped by the direction of their
lines (:func:`~braidpy.making.ashley_grid.move_groups`), are the same at any size for shapes drawn on
one principle, and make its shape (:func:`~braidpy.making.ashley_grid.shapes_from_moves`).
"""

from __future__ import annotations

import itertools
import math
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Optional

import numpy as np

from braidpy.braid import Braid
from braidpy.making.ashley_solid_sinnet import AshleySolidSinnet

__all__ = [
    "AshleySearch",
    "ShapeLine",
    "ashley_moves",
    "ashley_sinnet",
    "corner_spaces",
    "least_counts",
    "oblong",
    "regular_polygon",
    "shape_diagram",
    "shape_lines",
    "shape_tracks",
    "sinnet_from_shape",
    "sinnet_spec",
    "symmetric_counts",
    "triangle",
]


@dataclass(frozen=True)
class AshleySearch:
    """What a search for a sinnet found.

    Args:
        sinnet: A sinnet making the braid; None if none was found.
        nearest: The sinnet whose braid was nearest, found or not.
        distance: How far its braid is from the one wanted: 0 if found.
        tried: How many sinnets were tried.
        complete: Whether every sinnet of up to the spaces allowed was
            tried, rather than the time running out.
    """

    sinnet: AshleySolidSinnet | None
    nearest: AshleySolidSinnet | None
    distance: float
    tried: int
    complete: bool


def _compositions(total: int, parts: int) -> Iterator[tuple[int, ...]]:
    """Every way of sharing ``total`` strands among ``parts`` spaces, each
    holding at least one."""
    for cuts in itertools.combinations(range(1, total), parts - 1):
        bounds = (0,) + cuts + (total,)
        yield tuple(b - a for a, b in itertools.pairwise(bounds))


def _derangements(n: int) -> Iterator[tuple[int, ...]]:
    """Every permutation of ``range(n)`` moving every element."""
    for permutation in itertools.permutations(range(n)):
        if all(i != p for i, p in enumerate(permutation)):
            yield permutation


def _cycles(spaces: int) -> Iterator[list[tuple[int, int]]]:
    """Every cycle of moves, each space moved from once and to once, its
    first move from space 1; spaces numbered from 1, as the book does."""
    for target in _derangements(spaces):
        for rest in itertools.permutations(range(1, spaces)):
            yield [(s + 1, target[s] + 1) for s in (0,) + rest]


def ashley_sinnet(
    braid: Braid,
    max_spaces: int = 6,
    time_limit_s: float = 20.0,
    spaces: Optional[Sequence[int]] = None,
) -> AshleySearch:
    """A sinnet on Ashley's stand that makes a braid; see the module.

    Args:
        braid: The braid wanted.
        max_spaces: The most spaces round the rim to try.
        time_limit_s: Seconds to search for, at most.
        spaces: The numbers of spaces to try, in order; 2 to
            ``max_spaces`` if None.

    Returns:
        The search: the sinnet found, or the nearest.
    """
    from braidpy.similarity import distance

    wanted = braid.pattern()
    n = braid.n_strands
    started = time.monotonic()
    tried = 0
    nearest: AshleySolidSinnet | None = None
    nearest_distance = float("inf")
    counts_of = range(2, min(max_spaces, n) + 1) if spaces is None else spaces
    for count in counts_of:
        for counts in _compositions(n, count):
            for moves in _cycles(count):
                if time.monotonic() - started > time_limit_s:
                    return AshleySearch(None, nearest, nearest_distance, tried, False)
                sinnet = AshleySolidSinnet(list(counts), moves)
                tried += 1
                try:
                    made = sinnet.braid(1)
                except ValueError:
                    continue
                if not made.generators:
                    continue
                pattern = made.pattern()
                if pattern.alike(wanted):
                    return AshleySearch(sinnet, sinnet, 0.0, tried, True)
                apart = distance(pattern.fingerprint, wanted.fingerprint)
                if apart < nearest_distance:
                    nearest, nearest_distance = sinnet, apart
    return AshleySearch(None, nearest, nearest_distance, tried, True)


def ashley_moves(braid: Braid) -> AshleySolidSinnet:
    """Any braid on Ashley's stand, crossing by crossing; see the module.

    The strands lie one per odd space, from space 1, each followed by an
    empty even space: ``2n`` spaces for ``n`` strands.  A strand moved from
    an odd space goes anticlockwise, from an even one clockwise, over every
    strand it passes.  The two strands of ``σᵢ`` are in spaces ``a = 2(n -
    i) - 1`` and ``b = a + 2``, as the stand reads its strands the other way
    round, and the crossing is made through the empty spaces after them:

    - ``σᵢ``: ``b`` to ``b + 1``, ``b + 1`` to ``a + 1``, over the strand in
      ``a``; then ``a`` to ``b`` and ``a + 1`` back to ``a``;
    - ``σᵢ⁻¹``: ``a`` to ``b``, over the strand there; then ``b`` (its
      earlier strand) to ``b + 1``, and on to ``a``.

    Args:
        braid: The braid.

    Returns:
        The strands and moves, as a sinnet whose one cycle is the braid,
        exactly.
    """
    n = braid.n_strands
    moves: list[tuple[int, int]] = []
    for g in braid.generators:
        a = 2 * (n - abs(int(g))) - 1
        b = a + 2
        if g > 0:
            moves += [(b, b + 1), (b + 1, a + 1), (a, b), (a + 1, a)]
        elif g < 0:
            moves += [(a, b), (b, b + 1), (b + 1, a)]
    return AshleySolidSinnet([1, 0] * n, moves)


def sinnet_spec(sinnet: AshleySolidSinnet, cycles: int = 4):
    """A sinnet as Braid Studio makes your own (:func:`braidpy.apps.web.build`).

    Args:
        sinnet: The sinnet.
        cycles: How many cycles to make.

    Returns:
        The description.
    """
    return {
        "source": "sinnet",
        "name": "custom",
        "counts": " ".join(str(c) for c in sinnet.initial_counts_per_space),
        "moves": ", ".join(f"{a}>{b}" for a, b in sinnet.moves),
        "cycles": cycles,
    }


# ----------------------------------------------------------- from a shape

# Ashley's diagrams, measured in spacings between neighbouring lines: a line
# runs parallel to a side of the shape, the first half a spacing in from it.
FIRST_LINE = 0.5
# Two points this close, in spacings, are one: where two lines meet the
# outline at one bight, or a bight is as near the first corner as another.
SAME_POINT = 1e-6


@dataclass(frozen=True)
class ShapeLine:
    """A line of Ashley's diagram, across the shape.

    Args:
        ends: Where it meets the outline, its two ends.
        direction: Which way it runs: the index of the first side of the
            outline parallel to it.
    """

    ends: tuple[tuple[float, float], tuple[float, float]]
    direction: int


def shape_lines(
    outline: Sequence[tuple[float, float]],
    holes: Sequence[Sequence[tuple[float, float]]] = (),
    across: Optional[Sequence[float]] = None,
    halfway: Optional[float] = None,
) -> list[ShapeLine]:
    """The lines Ashley draws across a shape: parallel to each side, the
    first ``FIRST_LINE`` in from it, the others a spacing on, as many as fit
    strictly inside.  Parallel sides share their lines.  Where the outline
    turns back, as round the arms of an L or a U, or round a hole, a line
    is cut in pieces, each a line of its own.  With ``halfway``, a third
    way too, halfway between the crossings of the other two
    (:func:`_halfway_lines`), as in #3078.

    Args:
        outline: The shape's corners, anticlockwise, in spacings: any
            outline that does not cross itself.
        holes: The corners of each hole in it, clockwise.
        across: Directions, as angles, to draw the lines in instead, a
            spacing apart through the origin, as on a grid whose outline
            may run on a slant (:func:`grid_lines`); none if None.
        halfway: The direction, as an angle, of lines drawn halfway
            between the crossings of the others, which run two ways
            (:func:`grid_halfway`); none if None.

    Returns:
        The lines, by direction, then from the side inwards; those halfway
        last.
    """
    loops = _loops(outline, holes)
    lines = _lines(loops, across)
    if halfway is not None:
        lines += _halfway_lines(loops, lines, halfway)
    return lines


def _lines(loops, across) -> list[ShapeLine]:
    """The lines parallel to the sides, or in each direction ``across``
    (:func:`shape_lines`)."""
    corners = loops[0]
    sides = _sides(loops)
    if across is not None:
        return _lines_across(corners, sides, across)
    lines: dict[tuple[int, float, float], ShapeLine] = {}
    for a, b in sides:
        along = (b - a) / np.linalg.norm(b - a)
        inward = np.array([-along[1], along[0]])
        direction = next(
            j
            for j, (c, d) in enumerate(sides)
            if abs(abs(np.dot((d - c) / np.linalg.norm(d - c), along)) - 1) < SAME_POINT
        )
        width = float(np.max((corners - a) @ inward))
        reference, end = sides[direction]
        off = np.array([-(end - reference)[1], (end - reference)[0]])
        off /= np.linalg.norm(off)
        distance = FIRST_LINE
        while distance < width - SAME_POINT:
            for ends in _pieces(sides, a + inward * distance, along):
                # Measured from the first side of this direction, so that a
                # line drawn from the side opposite is the same line; and,
                # of the pieces of one line, by where along it each is.
                middle = (ends[0] + ends[1]) / 2 - reference
                key = (
                    direction,
                    abs(round(float(np.dot(middle, off)), 6)),
                    round(float(np.dot(middle, end - reference)), 3),
                )
                lines.setdefault(
                    key, ShapeLine((_point(ends[0]), _point(ends[1])), direction)
                )
            distance += 1
    return [lines[key] for key in sorted(lines)]


def _halfway_lines(loops, lines: list[ShapeLine], angle: float) -> list[ShapeLine]:
    """Lines in the direction ``angle``, each halfway between two crossings
    of the others, which run two ways, and its ends moved on round the
    outline half the way to the next line's end: Ashley's third way across
    #3078, a parallelogram of two triangles base to base, his lines
    parallel to its sides and between them along its short diagonal.  So
    moved, each meets the outline between two lines' ends, a bight with
    one, rather than at a line's end; those that would cross no line, at
    the corners, are left out.

    Args:
        loops: The shape's outline and its holes' (:func:`_loops`).
        lines: The lines, two ways.
        angle: Their direction.

    Returns:
        The lines halfway, their direction one more than the others'.

    Raises:
        ValueError: If the lines do not run two ways.
    """
    ways = sorted({line.direction for line in lines})
    if len(ways) != 2:
        raise ValueError("Lines halfway between crossings need lines two ways.")
    first, second = (next(ln for ln in lines if ln.direction == w) for w in ways)
    p, u = _start_along(first)
    q, v = _start_along(second)
    t, _ = np.linalg.solve(np.array([u, -v]).T, q - p)
    crossing = p + t * u
    # From a crossing to the next along a line, and so between two lines'
    # ends on a side parallel to either.
    step = 1 / abs(_cross2(u, v))
    along = np.array([math.cos(angle), math.sin(angle)])
    normal = np.array([-along[1], along[0]])
    gap = abs(float(np.dot(u * step, normal)))
    middle = float(np.dot(crossing, normal)) + gap / 2
    reach = np.concatenate(loops) @ normal
    sides = _sides(loops)
    direction = ways[-1] + 1
    halfway = []
    for k in range(
        math.floor((reach.min() - middle) / gap),
        math.ceil((reach.max() - middle) / gap) + 1,
    ):
        for ends in _pieces(sides, normal * (middle + k * gap), along):
            moved = tuple(_point(_moved_on(loops, end, step / 2)) for end in ends)
            line = ShapeLine((moved[0], moved[1]), direction)
            if any(_crossing(line, other) for other in lines):
                halfway.append(line)
    return halfway


def _start_along(line: ShapeLine) -> tuple[np.ndarray, np.ndarray]:
    """A line's first end, and the way along it, a unit vector."""
    start, end = (np.asarray(e, dtype=float) for e in line.ends)
    return start, (end - start) / np.linalg.norm(end - start)


def _meeting(first: ShapeLine, second: ShapeLine) -> tuple[float, float] | None:
    """Where two lines, drawn on as far as need be, meet: how far along
    each from its first end to its second, 0 to 1 within it; None if they
    are parallel."""
    p, q = (np.asarray(e, dtype=float) for e in first.ends)
    r, t = (np.asarray(e, dtype=float) for e in second.ends)
    matrix = np.array([q - p, r - t]).T
    if abs(np.linalg.det(matrix)) < SAME_POINT:
        return None
    a, b = np.linalg.solve(matrix, r - p)
    return float(a), float(b)


def _crossing(first: ShapeLine, second: ShapeLine) -> bool:
    """Whether two lines cross, inside the shape, not at an end."""
    met = _meeting(first, second)
    return met is not None and all(SAME_POINT < x < 1 - SAME_POINT for x in met)


def _moved_on(loops, point, distance: float) -> np.ndarray:
    """A point on a shape's outline, or a hole's, moved so far on round it,
    the way it runs."""
    loop, traveled, _ = _round_the_outline(loops, np.asarray(point, dtype=float))
    corners = loops[loop]
    edges = list(zip(corners, np.roll(corners, -1, axis=0)))
    left = (traveled + distance) % sum(float(np.linalg.norm(b - a)) for a, b in edges)
    for a, b in edges:
        length = float(np.linalg.norm(b - a))
        if left <= length:
            return a + (b - a) * left / length
        left -= length
    return corners[0]


def _point(xy) -> tuple[float, float]:
    """A point as two floats."""
    return float(xy[0]), float(xy[1])


def _lines_across(corners, sides, across) -> list[ShapeLine]:
    """The lines in each direction ``across``, a spacing apart through the
    origin, as far as they cross the shape (:func:`shape_lines`)."""
    lines = []
    for direction, angle in enumerate(across):
        along = np.array([math.cos(angle), math.sin(angle)])
        normal = np.array([-along[1], along[0]])
        reach = corners @ normal
        for offset in range(math.floor(reach.min()), math.ceil(reach.max()) + 1):
            for ends in _pieces(sides, normal * offset, along):
                lines.append(ShapeLine((_point(ends[0]), _point(ends[1])), direction))
    return lines


def _pieces(sides, point, along) -> list[tuple[np.ndarray, np.ndarray]]:
    """The pieces of the line through ``point`` along ``along`` inside the
    outline, each by its two ends, in order along it: one across a convex
    shape, more where the outline turns back, as across the arms of a U."""
    normal = np.array([-along[1], along[0]])
    hits = []
    for c, d in sides:
        # Each side the line crosses, a corner on it counted once: with the
        # side it starts, not the one it ends.
        above_c = float(np.dot(c - point, normal)) > 0
        above_d = float(np.dot(d - point, normal)) > 0
        if above_c == above_d:
            continue
        matrix = np.array([along, c - d]).T
        t, _ = np.linalg.solve(matrix, c - point)
        hits.append(float(t))
    hits.sort()
    return [
        (point + hits[k] * along, point + hits[k + 1] * along)
        for k in range(0, len(hits) - 1, 2)
        if hits[k + 1] - hits[k] > SAME_POINT
    ]


def _loops(outline, holes=()) -> list[np.ndarray]:
    """A shape's outline and the outlines of its holes, as arrays."""
    return [np.asarray(loop, dtype=float) for loop in [outline, *holes]]


def _sides(loops) -> list[tuple[np.ndarray, np.ndarray]]:
    """Every side of a shape, round its outline, then round each hole."""
    return [
        (a, b)
        for corners in loops
        for a, b in zip(corners, np.roll(corners, -1, axis=0))
    ]


def _round_the_outline(loops, point) -> tuple[int, float, int]:
    """On which of a shape's outlines a point on one is (0 its own, then its
    holes'), how far round it, from its first corner, and on which side, the
    sides numbered round every outline in turn."""
    index = 0
    for loop, corners in enumerate(loops):
        traveled = 0.0
        for a, b in zip(corners, np.roll(corners, -1, axis=0)):
            side = b - a
            length = float(np.linalg.norm(side))
            t = float(np.dot(point - a, side)) / length**2
            off = abs(side[0] * (point - a)[1] - side[1] * (point - a)[0]) / length
            if -SAME_POINT <= t <= 1 + SAME_POINT and off < SAME_POINT:
                return loop, traveled + t * length, index
            traveled += length
            index += 1
    raise ValueError(f"{tuple(point)} is not on the outline.")


def _spaces(
    loops, lines: list[ShapeLine]
) -> tuple[list[tuple[float, float]], list[tuple[int, int]]]:
    """The bights, numbered as the book numbers the spaces: where each is, in
    their order, and the two each line joins.

    Two lines meeting the outline at one point turn into each other there:
    a bight.  The ends left over pair with their neighbours on the same side
    where they can, round a corner where they cannot.  The bights are
    numbered anticlockwise from the one nearest the first corner; of two as
    near, from the one before it.  Round a shape with a hole, its bights
    and the hole's are numbered together, by the way they lie from the
    middle, an inner one between two outer ones: a move across the wall
    joins two spaces side by side, as round a tube.
    """
    perimeters = [
        float(sum(np.linalg.norm(b - a) for a, b in _sides([corners])))
        for corners in loops
    ]
    ends = sorted(
        (*_round_the_outline(loops, np.asarray(end)), line, which)
        for line, shape_line in enumerate(lines)
        for which, end in enumerate(shape_line.ends)
    )
    pairs = []
    for loop in range(len(loops)):
        pairs += _paired(
            loops, lines, [end[1:] for end in ends if end[0] == loop], loop
        )

    def place(pair) -> float:
        # The middle of a bight's two ends, the short way round its outline.
        perimeter = perimeters[pair[0][4]]
        a, b = sorted((pair[0][0], pair[1][0]))
        if b - a > perimeter / 2:
            a += perimeter
        return ((a + b) / 2) % perimeter

    def middle(pair) -> np.ndarray:
        return (
            np.asarray(lines[pair[0][2]].ends[pair[0][3]])
            + np.asarray(lines[pair[1][2]].ends[pair[1][3]])
        ) / 2

    if len(loops) == 1:
        perimeter = perimeters[0]
        placed = sorted(pairs, key=place)
        first = min(
            range(len(placed)),
            key=lambda i: (
                round(min(place(placed[i]), perimeter - place(placed[i])), 6),
                place(placed[i]) < perimeter / 2,
            ),
        )
        placed = placed[first:] + placed[:first]
    else:
        center = loops[0].mean(axis=0)
        start = math.atan2(*(loops[0][0] - center)[::-1])

        def bearing(pair) -> float:
            y, x = (middle(pair) - center)[::-1]
            return round((math.atan2(y, x) - start) % (2 * math.pi), 9)

        placed = sorted(pairs, key=bearing)
    space: dict[tuple[int, int], int] = {}
    for number, (a, b) in enumerate(placed, start=1):
        space[(a[2], a[3])] = space[(b[2], b[3])] = number
    where = [_point(middle(pair)) for pair in placed]
    return where, [(space[(i, 0)], space[(i, 1)]) for i in range(len(lines))]


def _paired(loops, lines, ends, loop):
    """The ends round one outline paired into bights: each ``(position,
    side, line, which)``, in order round it; each bight two of them, with
    the outline's number after each."""
    ends = [(*end, loop) for end in ends]
    pairs, lone = [], []
    k = 0
    while k < len(ends):
        if k + 1 < len(ends) and ends[k + 1][0] - ends[k][0] < SAME_POINT:
            pairs.append((ends[k], ends[k + 1]))
            k += 2
        else:
            lone.append(ends[k])
            k += 1
    if lone:
        # Two neighbours on one side make a bight if their lines are
        # parallel, as in a loop, or would meet beyond the outline, the
        # bight rounding off the point; not if they cross inside.  A bight
        # round a corner takes the two ends left there.  Of the two ways to
        # pair neighbours that do, the one turning fewer corners.
        options = [
            [
                (
                    lone[(2 * j + phase) % len(lone)],
                    lone[(2 * j + 1 + phase) % len(lone)],
                )
                for j in range(len(lone) // 2)
            ]
            for phase in (0, 1)
        ]
        options = [
            option
            for option in options
            if all(
                _turn_into(loops, lines[a[2]], lines[b[2]])
                for a, b in option
                if a[1] == b[1]
            )
        ] or options
        pairs += min(options, key=lambda option: sum(a[1] != b[1] for a, b in option))
    return pairs


def shape_diagram(
    outline: Sequence[tuple[float, float]],
    holes: Sequence[Sequence[tuple[float, float]]] = (),
    across: Optional[Sequence[float]] = None,
    halfway: Optional[float] = None,
) -> tuple[list[ShapeLine], list[tuple[int, int]], list[tuple[float, float]]]:
    """Ashley's diagram of a shape: its lines (:func:`shape_lines`), the two
    spaces each joins, and where each bight is, space 1 first
    (:func:`sinnet_from_shape`).

    Args:
        outline: The shape's corners, anticlockwise, in spacings.
        holes: The corners of each hole in it, clockwise.
        across: The lines' directions, if not the sides' (:func:`shape_lines`).
        halfway: The direction of lines halfway between the others'
            crossings, if any (:func:`shape_lines`).

    Returns:
        The lines, the spaces each joins, and the bights.
    """
    lines = shape_lines(outline, holes, across, halfway)
    bights, joins = _spaces(_loops(outline, holes), lines)
    return lines, joins, bights


def _turn_into(loops, first: ShapeLine, second: ShapeLine) -> bool:
    """Whether two lines can turn into each other at the outline: they are
    parallel, or would meet beyond the outline, or on it."""
    met = _meeting(first, second)
    if met is None:
        return True
    p, q = (np.asarray(end, dtype=float) for end in first.ends)
    return not _inside(loops, p + met[0] * (q - p))


def _inside(loops, point) -> bool:
    """Whether a point is strictly inside a shape, not on its outline nor in
    a hole: the sides a ray from it crosses are odd in number."""
    inside = False
    for a, b in _sides(loops):
        side = b - a
        if abs(
            side[0] * (point - a)[1] - side[1] * (point - a)[0]
        ) < SAME_POINT * float(np.linalg.norm(side)) and -SAME_POINT <= float(
            np.dot(point - a, side)
        ) <= float(np.dot(side, side)):
            return False
        if (a[1] > point[1]) != (b[1] > point[1]):
            x = a[0] + (point[1] - a[1]) * side[0] / side[1]
            inside ^= x > point[0]
    return inside


def _in_order(
    n, joins, directions, first_side_direction, order: str = "book"
) -> list[tuple[int, int]]:
    """The lines as moves, in the book's order (:func:`sinnet_from_shape`):
    alternating, or space by space where that cannot be followed, or if
    ``order`` asks for it."""
    if order not in ORDERS:
        raise ValueError(f"No order {order!r}: one of {ORDERS}.")
    if order == "spaces":
        return _space_by_space(n, joins, directions, first_side_direction)
    try:
        moves = _alternating(n, joins, directions, first_side_direction)
    except ValueError:
        return _space_by_space(n, joins, directions, first_side_direction)
    every = list(range(1, n + 1))
    if sorted(a for a, _ in moves) != every or sorted(b for _, b in moves) != every:
        return _space_by_space(n, joins, directions, first_side_direction)
    return moves


# The orders the moves can be made in: the book's, alternating where it can;
# space by space, 1, 2, 3 and on; or opposite strands together, as the book
# makes a square or an oblong on a corner (:func:`_opposite`).
ORDERS = ("book", "spaces", "opposite")


def _opposite(moves: Sequence[tuple[int, int]], n: int) -> list[tuple[int, int]]:
    """The moves of a shape with a centre, in the book's alternating order,
    made with the strands opposite each other together.

    The book's order goes along the shape and round: its second half is the
    first's moves across the centre, each the move ``n / 2`` spaces on.
    Cut in four, the first quarter is followed by the third, its opposites,
    then the second by the fourth: every strand with its opposite, which is
    what the book does with a square on a corner (#3070, #3073, #3074), and
    what the sinnet's counts need to be as symmetric as the shape
    (:func:`symmetric_counts`).

    Raises:
        ValueError: If the shape has no centre of this kind: moves are not
            ``n``, a multiple of four, or are not opposite in this order.
    """
    half = n // 2
    quarter = n // 4

    def across(move: tuple[int, int]) -> tuple[int, int]:
        return ((move[0] - 1 + half) % n + 1, (move[1] - 1 + half) % n + 1)

    parts = [list(moves[k * quarter : (k + 1) * quarter]) for k in range(4)]
    if (
        n % 4
        or len(moves) != n
        or parts[2] != [across(m) for m in parts[0]]
        or parts[3] != [across(m) for m in parts[1]]
    ):
        raise ValueError("The moves of this shape do not come in opposite pairs.")
    return parts[0] + parts[2] + parts[1] + parts[3]


def symmetric_counts(counts: Sequence[int]) -> list[int]:
    """The fewest strands, no fewer than these in any space, that are the same
    across the centre: each space with as many as it or its opposite needs."""
    n = len(counts)
    return [max(counts[i], counts[(i + n // 2) % n]) for i in range(n)]


def _first_line(at, joins, directions, first_side_direction) -> int:
    """Space 1's line: the one across the first side, if one starts there."""
    return min(at[1], key=lambda line: directions[line] == first_side_direction)


def _lines_at(joins) -> dict[int, list[int]]:
    """Each space's two lines."""
    at: dict[int, list[int]] = {}
    for line, (a, b) in enumerate(joins):
        at.setdefault(a, []).append(line)
        at.setdefault(b, []).append(line)
    return at


def _space_by_space(n, joins, directions, first_side_direction):
    """The lines as moves, space 1 first, then 2, 3 and so on, each giving
    its strand: the book's order where the alternating one cannot be
    followed, as round a triangle of three lines a side (#3059).  Each
    curve of lines runs one way, the first space on it giving its strand
    along the way space 1's does, if it can."""
    at = _lines_at(joins)
    first = _first_line(at, joins, directions, first_side_direction)
    direction = directions[first]
    gives: dict[int, int] = {}
    for space in range(1, n + 1):
        if space in gives or any(
            gives.get(_other(joins[i], space)) == i for i in at[space]
        ):
            continue
        # The first space of a curve not yet run: run the curve from it.
        line = (
            first
            if space == 1
            else min(at[space], key=lambda i: directions[i] != direction)
        )
        here = space
        while here not in gives:
            gives[here] = line
            here = _other(joins[line], here)
            line = (
                next(i for i in at[here] if i != line)
                if len(set(at[here])) > 1
                else line
            )
    return [(space, _other(joins[gives[space]], space)) for space in range(1, n + 1)]


def _alternating(n, joins, directions, first_side_direction) -> list[tuple[int, int]]:
    """The lines as moves, each from the space beside where the last ended
    (:func:`sinnet_from_shape`)."""
    left = set(range(len(joins)))
    at = _lines_at(joins)
    # From space 1, along the line across the first side, if there is one.
    first = _first_line(at, joins, directions, first_side_direction)
    moves = [(1, _other(joins[first], 1))]
    left.discard(first)
    gave = {1}
    direction, step = directions[first], -1
    while left:
        start = (moves[-1][1] - 1 + step) % n + 1
        here = sorted(line for line in at[start] if line in left)
        if not here:
            raise ValueError(
                f"Space {start} has no line left: not one of Ashley's shapes."
            )
        line = ([i for i in here if directions[i] == direction] or here)[0]
        if start in gave:
            # The space has given its strand: take the line coming to it.
            moves.append((_other(joins[line], start), start))
        else:
            moves.append((start, _other(joins[line], start)))
        left.discard(line)
        gave.add(moves[-1][0])
        direction, step = directions[line], -step
    return moves


def _other(join: tuple[int, int], space: int) -> int:
    """The space at a line's other end."""
    return join[1] if join[0] == space else join[0]


def least_counts(moves: Sequence[tuple[int, int]], n_spaces: int) -> list[int]:
    """The fewest strands each space can start with so that none is ever left
    empty: two in a space that gives its strand before it is given one in
    the cycle, one in any other.

    Args:
        moves: The moves of a cycle, every space giving and receiving once.
        n_spaces: How many spaces.

    Returns:
        The strands of each space, space 1 first.
    """
    gives = {a: k for k, (a, _) in enumerate(moves)}
    receives = {b: k for k, (_, b) in enumerate(moves)}
    return [2 if gives[s] < receives[s] else 1 for s in range(1, n_spaces + 1)]


def corner_spaces(
    outline: Sequence[tuple[float, float]],
    holes: Sequence[Sequence[tuple[float, float]]] = (),
    across: Optional[Sequence[float]] = None,
    halfway: Optional[float] = None,
) -> list[int]:
    """The spaces at a shape's corners, where the book adds strands to
    sharpen its edges: each bight turning a corner, its two lines ending on
    two sides, and each bight alone on its side, as at the ends of a flat
    oblong.  Spaces 1, 5 and 9 of a triangle of four lines a side (#3049),
    1 and 7 of an oblong of 10 by 2 (#3072).

    Args:
        outline: The shape's corners, anticlockwise, in spacings.
        holes: The corners of each hole in it, clockwise.
        across: The lines' directions, if not the sides' (:func:`shape_lines`).
        halfway: The direction of lines halfway between the others'
            crossings, if any (:func:`shape_lines`).

    Returns:
        The spaces, numbered as :func:`sinnet_from_shape` numbers them.
    """
    lines, joins, _ = shape_diagram(outline, holes, across, halfway)
    loops = _loops(outline, holes)
    sides: dict[int, set[int]] = {}
    for line, spaces in enumerate(joins):
        for end, space in enumerate(spaces):
            point = np.asarray(lines[line].ends[end])
            sides.setdefault(space, set()).add(_round_the_outline(loops, point)[2])
    alone = [
        space
        for space, on in sides.items()
        if len(on) == 1 and sum(other == on for other in sides.values()) == 1
    ]
    return sorted({space for space, on in sides.items() if len(on) > 1} | set(alone))


def shape_tracks(moves: Sequence[tuple[int, int]]) -> list[list[int]]:
    """The tracks of a sinnet's moves: the curves the book draws, each line
    turning at a bight into the next, the way the moves run.  Every space
    giving once and receiving once, each move leads to the one from the
    space it ends in, and round to where it started.

    Args:
        moves: The moves of a cycle, every space giving and receiving once.

    Returns:
        Each track's moves, by index, in the order they follow each other,
        the track with the first move first.
    """
    gives = {a: k for k, (a, _) in enumerate(moves)}
    tracks: list[list[int]] = []
    seen: set[int] = set()
    for k in range(len(moves)):
        track = []
        while k not in seen:
            seen.add(k)
            track.append(k)
            k = gives[moves[k][1]]
        if track:
            tracks.append(track)
    return tracks


def sinnet_from_shape(
    outline: Sequence[tuple[float, float]],
    extra: Optional[Sequence[int]] = None,
    turned: Sequence[int] = (),
    order: str = "book",
    holes: Sequence[Sequence[tuple[float, float]]] = (),
    across: Optional[Sequence[float]] = None,
    halfway: Optional[float] = None,
    all_right: bool = False,
) -> AshleySolidSinnet:
    """The sinnet the book's method makes of a shape.

    Lines cross the shape parallel to its sides (:func:`shape_lines`), and at
    the outline each turns, in a bight, into the next: two lines meeting the
    outline at one point into each other, others into their neighbour on the
    same side.  The bights are the spaces, numbered anticlockwise from the
    one nearest the first corner, and each line is a move between the two
    it joins.

    The moves are made in the book's order: from space 1, along the line
    across the first side if one starts there; then each from the space
    beside where the last ended, one back, then one on, and so on, along the
    line parallel to the last while there is one there, across the shape
    and back; a space that has given its strand gives none again, and its
    line is taken towards it.  The moves of any track
    (:func:`shape_tracks`) may be made the other way round: every space
    still gives once and receives once.  Each space starts with the fewest
    strands the order lets it (:func:`least_counts`), and any ``extra``:
    the book adds strands at the corners of a shape to sharpen its edges.

    Args:
        outline: The shape's corners, anticlockwise, in spacings
            between lines; the first is where the numbering starts, the
            book's bottom left.
        extra: Strands to add to each space, space 1 first; none if None.
        turned: The tracks made the other way round, numbered from 1 as
            :func:`shape_tracks` lists them.
        order: "book", the book's order; "spaces", space by space, as
            the book makes the moves where it cannot alternate them; or
            "opposite", opposite strands together, as the book makes a
            square or an oblong on a corner, its counts as symmetric as the
            shape.
        holes: The corners of each hole in the shape, clockwise: its
            bights are numbered with the outline's, by the way they lie
            from the middle (:func:`shape_diagram`).
        across: The lines' directions, if not the sides', as on the
            diagonal grid (:func:`shape_lines`).
        halfway: The direction of lines halfway between the others'
            crossings, as on the skewed grid (:func:`shape_lines`).
        all_right: Every strand is led anticlockwise, as for the book's #3058
            and #3059, not only those from odd spaces
            (:attr:`AshleySolidSinnet.all_right`).

    Returns:
        The sinnet.

    Raises:
        ValueError: If the lines cannot be made into moves in that order.
    """
    lines, joins, bights = shape_diagram(outline, holes, across, halfway)
    n = len(bights)
    corners = np.asarray(outline, dtype=float)
    first_side = corners[1] - corners[0]
    first_side_direction = next(
        (
            line.direction
            for line in lines
            if abs(
                abs(np.dot(np.subtract(line.ends[1], line.ends[0]), first_side))
                - math.dist(*line.ends) * float(np.linalg.norm(first_side))
            )
            < SAME_POINT
        ),
        -1,
    )
    moves = _in_order(
        n,
        joins,
        [line.direction for line in lines],
        first_side_direction,
        "book" if order == "opposite" else order,
    )
    if order == "opposite":
        moves = _opposite(moves, n)
    tracks = shape_tracks(moves)
    for track in turned:
        if not 1 <= track <= len(tracks):
            raise ValueError(f"No track {track}: the shape has {len(tracks)}.")
        for k in tracks[track - 1]:
            moves[k] = (moves[k][1], moves[k][0])
    counts = least_counts(moves, n)
    if order == "opposite":
        counts = symmetric_counts(counts)
    if extra is not None:
        counts = [c + e for c, e in zip(counts, extra)]
    return AshleySolidSinnet(counts, moves, all_right=all_right)


# ------------------------------------------------------------- to a shape


def oblong(width: int, height: int) -> list[tuple[float, float]]:
    """An oblong (a square if ``width == height``), in spacings between
    lines, from its bottom left corner: ``height`` lines across it,
    ``width`` up it."""
    return [
        (0.0, 0.0),
        (float(width), 0.0),
        (float(width), float(height)),
        (0.0, float(height)),
    ]


def regular_polygon(sides: int, lines_per_side: int) -> list[tuple[float, float]]:
    """A regular polygon of an odd number of sides standing on one, with so
    many lines parallel to each side, the farthest a spacing from the
    corner opposite, from its bottom left corner.

    Args:
        sides: Its sides, odd: with an even number they are parallel in
            pairs, a shape of :func:`_parallel_sided`.
        lines_per_side: Lines parallel to each side.

    Returns:
        Its corners, anticlockwise, in spacings between lines.
    """
    if sides < 3 or sides % 2 == 0:
        raise ValueError(f"a regular polygon of {sides} sides has no corner opposite")
    height = lines_per_side + FIRST_LINE
    radius = height / (1 + math.cos(math.pi / sides))
    first = -math.pi / 2 - math.pi / sides
    corners = [
        (
            radius * math.cos(first + 2 * math.pi * k / sides),
            radius * math.sin(first + 2 * math.pi * k / sides),
        )
        for k in range(sides)
    ]
    x0, y0 = corners[0]
    return [(x - x0, y - y0) for x, y in corners]


def triangle(lines_per_side: int) -> list[tuple[float, float]]:
    """A triangle standing on its base, as the book draws #3045, #3047 and
    #3051 (2, 4 and 6 lines a side): see :func:`regular_polygon`."""
    return regular_polygon(3, lines_per_side)


# ------------------------------------------------------------- on a grid


def _cross2(u, v) -> float:
    """The cross product of two vectors in the plane."""
    return float(u[0] * v[1] - u[1] * v[0])


# What found a shape from a sinnet's moves, and the grids, moved to
# braidpy.making.ashley_grid: the old names keep answering, warning, for this
# release and the next (braidpy._renamed).
from braidpy._renamed import moved_globals

__getattr__ = moved_globals(
    __name__,
    "braidpy.making.ashley_grid",
    [
        "MoveGroups",
        "move_groups",
        "GRIDS",
        "TRIANGLE_SIDE",
        "Cell",
        "CELL_PARTS",
        "grid_across",
        "grid_halfway",
        "grid_lines",
        "cell_outline",
        "GRID_SYMMETRIES",
        "SAME_CENTER",
        "shape_center",
        "cell_images",
        "grid_outline",
        "grid_shape",
        "FoundShape",
        "shapes_from_moves",
    ],
)
