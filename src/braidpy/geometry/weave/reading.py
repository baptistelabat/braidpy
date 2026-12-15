# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A weave read as a braid word, where it is a braid: every strand running
from the shape's top rim down to a rim at its bottom.

The strands are laid as :func:`~braidpy.geometry.weave.geometry.weave` lays them,
then read as any braid in space is, with
:func:`~braidpy.geometry.symmetric_braid.braid_word`'s convention: seen from the side,
their order across, and which passes in front where two cross — each
crossing found exactly, not sampled, as strands crowd together where a tube
forks.  Over a straight
tube that is only the diamond braid; over a tube that forks
(:func:`~braidpy.geometry.weave.examples.forked_tube`), it says which strands go
into which leg, and how the legs' strands are interlaced above the fork.
"""

from __future__ import annotations

import math
from typing import Optional

import numpy as np

from .geometry import LIFT, smoothed, strand_points
from .mesh import Mesh
from .strands import trace

#: The way the weave is seen from, turned this far about the z axis from the
#: y axis, in radians: a little off any symmetry of the shape, so that no two
#: strands pass at once in front of one another.
VIEW_TURN = 0.1234
#: Heights the strands are known at, straight between, as many as this per
#: strand's point: their crossings are found exactly between them.
HEIGHTS_PER_POINT = 2
#: Heights this close are one, in the mesh's mean edge lengths.
RIM_TOLERANCE = 1e-6
#: How far in from the rims the word is read, in the mesh's mean edge
#: lengths: two strands leave each rim edge from its middle, side by side,
#: and their order there is a tie; just in, they are apart, and well short
#: of the first crossing, half a row in.
RIM_MARGIN = 0.01


def woven_word(mesh: Mesh, lift: Optional[float] = None) -> tuple[list[int], int]:
    """The braid word a weave makes, read up the z axis, seen from the side.

    Args:
        mesh: A shape whose rims are level: one on top, the others below.
        lift: How far off the surface strands pass when crossing, in the
            mesh's units; :data:`~braidpy.geometry.weave.geometry.LIFT` of the mean
            edge length if None.

    Returns:
        The word, as :mod:`braidpy.braid` writes it, read from the bottom
        rims up to the top one, and the number of strands.

    Raises:
        ValueError: If the weave is not a braid up z: a strand closes, or
            does not run from the top rim to a bottom one, or turns back.
    """
    scale = mesh.mean_edge_length()
    if lift is None:
        lift = LIFT * scale
    heights = [float(mesh.midpoint(e)[2]) for e in mesh.edges]
    top, bottom = max(heights), min(heights)
    turn = np.array(
        [
            [math.cos(VIEW_TURN), -math.sin(VIEW_TURN), 0.0],
            [math.sin(VIEW_TURN), math.cos(VIEW_TURN), 0.0],
            [0.0, 0.0, 1.0],
        ]
    )
    rising: list[np.ndarray] = []
    for strand in trace(mesh):
        if strand.closed:
            raise ValueError("A strand closes: the weave is not a braid.")
        ends = sorted(
            float(mesh.midpoint(e)[2]) for e in strand.edges[:: len(strand.edges) - 1]
        )
        if not (
            abs(ends[0] - bottom) < RIM_TOLERANCE * scale
            and abs(ends[1] - top) < RIM_TOLERANCE * scale
        ):
            raise ValueError("A strand does not run from the top rim to a bottom one.")
        points = smoothed(strand_points(mesh, strand, lift), closed=False) @ turn.T
        if points[0, 2] > points[-1, 2]:
            points = points[::-1]
        if np.any(np.diff(points[:, 2]) <= 0):
            raise ValueError("A strand turns back: the weave is not a braid up z.")
        rising.append(points)
    # Every strand at the same heights, a margin in from the rims.
    margin = RIM_MARGIN * scale
    heights_read = np.linspace(
        bottom + margin,
        top - margin,
        HEIGHTS_PER_POINT * max(len(points) for points in rising),
    )
    across = np.array([np.interp(heights_read, p[:, 2], p[:, 0]) for p in rising])
    depth = np.array([np.interp(heights_read, p[:, 2], p[:, 1]) for p in rising])
    return _word(across, depth), len(rising)


def _word(across: np.ndarray, depth: np.ndarray) -> list[int]:
    """The word of strands known at the same heights, straight between them:
    every crossing found, however close to the next, by where two strands'
    straight pieces cross, and taken in order up — read as
    :func:`~braidpy.geometry.symmetric_braid.braid_word` reads one, the crossing
    numbered by the slots it swaps, positive where the strand from the
    left passes the higher (in ``depth``)."""
    slot = np.argsort(np.argsort(across[:, 0]))
    word: list[int] = []
    for k in range(across.shape[1] - 1):
        before = across[:, k][:, None] - across[:, k][None, :]
        after = across[:, k + 1][:, None] - across[:, k + 1][None, :]
        first, second = np.nonzero(np.triu(before * after < 0, 1))
        if not len(first):
            continue
        when = before[first, second] / (before[first, second] - after[first, second])
        for f in np.argsort(when, kind="stable"):
            a, b, s = int(first[f]), int(second[f]), float(when[f])
            if abs(int(slot[a]) - int(slot[b])) != 1:
                raise ValueError(
                    "Three strands cross at once, seen from the side: "
                    "the word cannot be read."
                )
            left, right = (a, b) if slot[a] < slot[b] else (b, a)
            high = (1 - s) * depth[:, k] + s * depth[:, k + 1]
            g = int(min(slot[a], slot[b])) + 1
            word.append(g if high[left] > high[right] else -g)
            slot[a], slot[b] = slot[b], slot[a]
    return word
