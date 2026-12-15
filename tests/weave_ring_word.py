# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A woven tube read as a braid: its ring word, round the z axis — for the
check that braidpy.geometry.weave's rule weaves the diamond braid over a tube
(tests/test_weave.py), the strongest of the specification's checks.  It
reads tubes round z only, which always weave the diamond braid, so it is
kept here rather than offered by braidpy.

A weave over a tube whose strands all run from its top rim to its bottom
one is a tubular braid, and is read as a machine's braid is
(:class:`~braidpy.making.horn_gear.word.RingWord`): the strands in slots round the
axis, numbered clockwise seen from above from where they start at the top,
the crossings taken level by level down the tube, each the two strands in
neighbouring slots passing, the one in the lower-numbered slot outside —
"over", on the side the faces' normals point to — for a positive move
(:mod:`braidpy.annulus_braid`).
"""

from __future__ import annotations

import math

from braidpy.geometry.weave import Edge, Mesh, Strand, trace

#: Heights this close are one level of crossings, in the drawing's units.
LEVEL_TOLERANCE = 1e-9


def tube_ring_word(mesh: Mesh) -> tuple[list[int], int]:
    """A woven tube's ring word, read round the z axis, down it.

    Args:
        mesh: A tube round the z axis, as
            :func:`~braidpy.geometry.weave.examples.quad_cylinder` makes, its
            normals pointing out.

    Returns:
        The moves, as :mod:`braidpy.annulus_braid` writes them, and the
        number of strands.

    Raises:
        ValueError: If a strand is closed or does not run from the top rim
            to the bottom one, or two strands crossing are not neighbours
            round the axis: the weave is not a tubular braid round z.
    """
    strands = trace(mesh)

    def height(e: Edge) -> float:
        return float(mesh.midpoint(e)[2])

    def clockwise(e: Edge) -> float:
        """How far round from the x axis, clockwise seen from above."""
        x, y, _ = mesh.midpoint(e)
        return (-math.atan2(y, x)) % (2 * math.pi)

    top = max(height(e) for e in mesh.edges)
    bottom = min(height(e) for e in mesh.edges)
    down: list[Strand] = []
    for s in strands:
        if s.closed:
            raise ValueError("A closed strand: the weave is not a tubular braid.")
        if height(s.edges[0]) < height(s.edges[-1]):
            s = Strand(s.edges[::-1], s.over[::-1], s.faces[::-1], False)
        if not (
            math.isclose(height(s.edges[0]), top)
            and math.isclose(height(s.edges[-1]), bottom)
        ):
            raise ValueError(
                f"A strand from {s.edges[0]} to {s.edges[-1]}, not rim to rim."
            )
        down.append(s)

    def start(k: int) -> tuple[float, float]:
        # Two strands leave each edge of the rim: the one heading the lower
        # way round first.
        first, then = down[k].edges[:2]
        turn = (clockwise(then) - clockwise(first) + math.pi) % (2 * math.pi)
        return clockwise(first), turn

    order = sorted(range(len(down)), key=start)
    n = len(order)
    passes: dict[Edge, list[tuple[int, bool]]] = {}
    for k, s in enumerate(down):
        for e, over in zip(s.edges[1:-1], s.over[1:-1]):
            passes.setdefault(e, []).append((k, bool(over)))
    levels = sorted({round(height(e) / LEVEL_TOLERANCE) for e in passes}, reverse=True)
    moves: list[int] = []
    for level in levels:
        here = []
        for e, ((a, a_over), (b, b_over)) in passes.items():
            if round(height(e) / LEVEL_TOLERANCE) != level:
                continue
            low, high = sorted((order.index(a), order.index(b)))
            if high - low == 1:
                index = high
            elif (low, high) == (0, n - 1):
                index, low, high = n, n - 1, 0
            else:
                raise ValueError(f"At edge {e}, strands not neighbours round the axis.")
            outside = a_over if order[low] == a else b_over
            here.append((index, 1 if outside else -1, low, high))
        for index, sign, low, high in sorted(here):
            moves.append(sign * index)
            order[low], order[high] = order[high], order[low]
    return moves, n
