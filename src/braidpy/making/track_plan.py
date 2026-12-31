# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A sinnet's bobbins going round its shape's track plan, as Braid Studio's
drawing of the shape shows them: a port, step for step, of ``web/bobbins.js``,
checked against it (``tests/test_bobbins_js.py``), for the braid to be made
by its bobbins (:func:`bobbin_trajectories`), as a machine's is by its
carriers (:mod:`braidpy.making.carried`).

The shape is as :func:`braidpy.making.ashley.shape_diagram` draws it and
Braid Studio hands it to the page: its spaces' middles, its lines, each a move
from its ``source`` space to its ``target`` (numbered from 1), from its
``start`` to its ``end``, and the strands each space starts with.  Each bobbin
waits on its space's turn — round the space's middle on its outer side, from
where the line coming in ends to where the line going out starts — the
earliest at the end the strands leave by; a move takes one on round that turn,
along its line and round the next space's turn to its place there, the others
sliding along their turns to theirs.  Points are in the drawing's units, y
down as the page draws them (:func:`flip`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Any

import numpy as np

#: Straight steps round a turn, a whole turn's worth, for a bobbin going
#: round it (``TURN_STEPS`` in ``web/bobbins.js``).
TURN_STEPS = 16

#: The stand to scale, in yarn diameters: a line of the track plan from the
#: next, 4 cm of yarn some 0.4 mm thick (:data:`braidpy.making.carried.YARN_MM`).
LINE_SPACING = 100.0

Point = tuple[float, float]


def track_color(k: int, n: int) -> str:
    """The colour of a shape's track ``k`` (from 0) of ``n``, as its track
    plan draws it: hues evenly round the wheel."""
    return f"hsl({360 * k / max(n, 1):g}, 100%, 50%)"


def flip(point: Sequence[float]) -> Point:
    """A point of the shape as the page draws it: y down, the book's y up."""
    return (float(point[0]), -float(point[1]))


def sinnet_moved(
    counts: Sequence[int], moves: Sequence[tuple[int, int]]
) -> list[list[int]]:
    """Who is in each space once these moves are made, as
    :mod:`braidpy.making.ashley_solid_sinnet` moves them: each space's strands,
    numbered from 0 in the order the spaces start with them; a move takes an
    odd space's last strand or an even one's first, and puts it first in an
    odd space or last in an even one."""
    groups: list[list[int]] = []
    following = 0
    for count in counts:
        groups.append(list(range(following, following + count)))
        following += count
    for source, target in moves:
        if not (1 <= source <= len(groups) and 1 <= target <= len(groups)):
            continue
        leaving, joining = groups[source - 1], groups[target - 1]
        if not leaving or source == target:
            continue
        mover = leaving.pop() if source % 2 else leaving.pop(0)
        if target % 2:
            joining.insert(0, mover)
        else:
            joining.append(mover)
    return groups


@dataclass(frozen=True)
class Turn:
    """How a shape's track turns at a space, on the page's drawing: round
    the space's middle ``(cx, cy)`` from the line coming in to the line going
    out, ``sweep`` the way round (1 anticlockwise in the drawing's angles, -1
    the other), ``away`` the way out of the turn."""

    cx: float
    cy: float
    away: float
    sweep: int
    start: float
    span: float
    r0: float
    r1: float

    def at(self, share: float) -> Point:
        """The point a share of the way along the turn."""
        t = self.start + self.sweep * self.span * share
        r = self.r0 + (self.r1 - self.r0) * share
        return (self.cx + r * math.cos(t), self.cy + r * math.sin(t))


def turn_of(shape: Mapping[str, Any], k: int) -> Turn | None:
    """How the shape's track turns at its space ``k`` (from 0); None if no
    line leaves it or none comes in."""
    cx, cy = flip(shape["spaces"][k])
    out = next((line for line in shape["lines"] if line["source"] == k + 1), None)
    into = next((line for line in shape["lines"] if line["target"] == k + 1), None)
    if out is None or into is None:
        return None

    def polar(point: Point) -> tuple[float, float]:
        x, y = point
        return math.hypot(x - cx, y - cy), math.atan2(y - cy, x - cx)

    r0, start = polar(flip(into["end"]))
    r1, to = polar(flip(out["start"]))
    _, far0 = polar(flip(into["start"]))
    _, far1 = polar(flip(out["end"]))
    away = math.atan2(
        -(math.sin(far0) + math.sin(far1)), -(math.cos(far0) + math.cos(far1))
    )

    def turned(x: float) -> float:
        return ((x % (2 * math.pi)) + 2 * math.pi) % (2 * math.pi)

    # Round the outside: the way from the line in to the line out that
    # passes the way out of the turn.
    sweep = 1 if turned(away - start) < turned(to - start) else -1
    span = turned(to - start) if sweep > 0 else turned(start - to)
    return Turn(cx, cy, away, sweep, start, span, r0, r1)


def _along(path: Sequence[Point], part: float) -> Point:
    """A point a share of the way along a path of points."""
    lengths = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in pairwise(path)]
    left = part * sum(lengths)
    for i, length in enumerate(lengths):
        if left <= length and length > 0:
            t = left / length
            p, q = path[i], path[i + 1]
            return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        left -= length
    return path[-1]


def bobbins_at(shape: Mapping[str, Any], shown: float) -> list[Point | None]:
    """Where each strand's bobbin is on the drawing after ``shown`` moves, a
    share of the next one made, the moves going round and round; None for a
    strand in no space."""
    moves = [(line["source"], line["target"]) for line in shape["lines"]]
    n = len(moves)
    counts = shape["counts"]
    total = sum(counts)
    turns = [turn_of(shape, k) for k in range(len(shape["spaces"]))]
    if not n:
        return [None] * total

    def after(k: int) -> list[list[int]]:
        return sinnet_moved(counts, [moves[i % n] for i in range(k)])

    def share(k: int, i: int, many: int) -> float:
        start = (i + 0.5) / many
        return start if (k + 1) % 2 else 1 - start

    def places(groups: list[list[int]]) -> dict[int, tuple[int, float]]:
        return {
            strand: (k, share(k, i, len(group)))
            for k, group in enumerate(groups)
            for i, strand in enumerate(group)
        }

    def point(k: int, t: float) -> Point:
        turn = turns[k]
        return turn.at(t) if turn else flip(shape["spaces"][k])

    def round_turn(k: int, t0: float, t1: float) -> list[Point]:
        turn = turns[k]
        if turn is None:
            return [flip(shape["spaces"][k])]
        steps = max(1, math.ceil(abs(t1 - t0) * TURN_STEPS))
        return [turn.at(t0 + (t1 - t0) * i / steps) for i in range(steps + 1)]

    # Never before the first move, however the drawing got there.
    k = max(0, math.floor(shown))
    part = max(0.0, shown - k)
    now = after(k)
    start = places(now)
    end = places(after(k + 1)) if part > 0 else start
    source = moves[k % n][0]
    leaving = now[source - 1]
    mover = None
    if part > 0 and leaving:
        mover = leaving[-1] if source % 2 else leaving[0]
    line = shape["lines"][k % n]
    at: list[Point | None] = []
    for strand in range(total):
        p, q = start.get(strand), end.get(strand)
        if p is None or q is None:
            at.append(None)
        elif strand == mover:
            # On round its turn, along its line, round the next turn to its place.
            path = [
                *round_turn(p[0], p[1], 1),
                flip(line["start"]),
                flip(line["end"]),
                *round_turn(q[0], 0, q[1]),
            ]
            at.append(_along(path, part))
        else:
            # Along its own turn, to where it now waits.
            at.append(point(p[0], p[1] + (q[1] - p[1]) * part))
    return at


def bobbin_trajectories(
    shape: Mapping[str, Any],
    n_moves: int,
    substeps: int,
) -> np.ndarray:
    """Every bobbin's place on the drawing as the moves are made, so many
    places a move: shape ``(n_moves * substeps + 1, strands, 2)``, y up as
    the book draws it.

    Args:
        shape: The shape's drawing.
        n_moves: Moves made, going round and round its moves.
        substeps: Places a move.
    """
    rows = []
    for i in range(n_moves * substeps + 1):
        at = bobbins_at(shape, i / substeps)
        rows.append([flip(p) if p is not None else (math.nan, math.nan) for p in at])
    return np.asarray(rows, dtype=float)


def track_paths(shape: Mapping[str, Any]) -> dict[int, np.ndarray]:
    """Each track of the shape as the bobbins on it go round it: its lines
    one after another, the way the moves go, each joined to the next round
    the turn at the space between them; closed, y up as the book draws it.

    Returns:
        Per track, by number, its points, shape ``(n, 2)``, the first
        repeated at the end.
    """
    lines = shape["lines"]
    leaving = {line["source"]: line for line in lines}
    found: dict[int, np.ndarray] = {}
    for first in lines:
        track = first["track"]
        if track in found:
            continue
        points: list[Point] = []
        line = first
        while True:
            points += [flip(line["start"]), flip(line["end"])]
            turn = turn_of(shape, line["target"] - 1)
            if turn is not None:
                points += [turn.at(i / TURN_STEPS) for i in range(TURN_STEPS + 1)]
            line = leaving.get(line["target"])
            if line is None or line is first:
                break
        points.append(points[0])
        found[track] = np.asarray([flip(p) for p in points], dtype=float)
    return found


def bobbins_job(
    shape: Mapping[str, Any],
    n_moves: int,
    colors: Sequence[str | None] = (),
    line_spacing: float = LINE_SPACING,
    **settings: Any,
) -> dict[str, Any]:
    """What :func:`braidpy.making.carried.make` (and ``web/carried.js``)
    makes a sinnet from: each bobbin's eye going round the shape's track plan
    (:func:`bobbin_trajectories`), a move a step, the stand at its real size,
    about the middle of the shape's spaces.

    Args:
        shape: The shape's drawing.
        n_moves: Moves made, going round and round its moves.
        colors: Each strand's colour; the palette's where missing.
        line_spacing: A line of the track plan from the next, in yarn
            diameters.
        settings: As :func:`~braidpy.making.carried.eyes_job` takes them.

    Returns:
        The job (:func:`~braidpy.making.carried.eyes_job`), its ``deck``
        the spaces, each as wide as its turn.
    """
    from braidpy.making.carried import SUBSTEPS, eyes_job

    substeps = settings.pop("substeps", SUBSTEPS)
    places = bobbin_trajectories(shape, n_moves, substeps)
    middle = np.mean(np.asarray(shape["spaces"], dtype=float), axis=0)
    eyes = (places - middle) * line_spacing
    deck: dict[str, dict[str, Any]] = {"centres": {}, "radii": {}}
    for k, space in enumerate(shape["spaces"]):
        turn = turn_of(shape, k)
        if turn is None:
            continue
        deck["centres"][str(k + 1)] = (
            (np.asarray(space) - middle) * line_spacing
        ).tolist()
        deck["radii"][str(k + 1)] = max(turn.r0, turn.r1) * line_spacing
    n = eyes.shape[1]
    each = [colors[k] if k < len(colors) else None for k in range(n)]
    return eyes_job(eyes, each, deck, substeps=substeps, **settings)


__all__ = [
    "LINE_SPACING",
    "TURN_STEPS",
    "Turn",
    "bobbin_trajectories",
    "bobbins_at",
    "bobbins_job",
    "flip",
    "sinnet_moved",
    "track_color",
    "track_paths",
    "turn_of",
]
