# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Loop braids' track plans: a row of turned and straight transfers, as the
sinnet it makes on Ashley's stand.

Noémi Speiser draws a two-layer loop braid in cross-section
(https://loopbraider.com/track-plans/): ``N`` columns, each an upper and a
lower bump (the braid's lengthwise ridges), and between each pair of bumps a
loop transfer that is *turned* (``X``, the two lines crossing) or *straight*
(``O``).  The strands follow the closed curves the lines make, one track if an
odd number of the transfers are turned, two if an even number are.

Here the picture is the diamond lattice of Ashley's shapes — lines at 45°
bouncing off the ends, a crossing in the middle of each column and between
neighbouring columns — in which each column's middle crossing is kept
(``X``) or opened into two arcs (``O``).  Ashley's oblong on the diamond grid
(:func:`braidpy.making.ashley.sinnet_from_shape`) is the case of every transfer
turned: ``XXXX`` has the same 8 spaces and two tracks of 4.

The bumps are the spaces of the sinnet, numbered anticlockwise: the lower row
from the left, then the upper row from the right.  Each track is a cycle of
moves through its bumps, so each space gives one strand and receives one in
a cycle (:func:`braidpy.making.ashley.shape_tracks`).  A plan does not say
how many strands there are, only how they follow each other: a sinnet adds
the strands (:func:`loop_sinnet`).

With ``ring``, the columns close up (the last beside the first, with no ends
to turn at), as in a braid made all round a core: every transfer straight
(``OOOO``) is the book's double-tubular braid, of four tracks.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Optional

if TYPE_CHECKING:
    from braidpy.braid import Braid
    from braidpy.making.ashley_solid_sinnet import AshleySolidSinnet

__all__ = [
    "MOST_COLUMNS",
    "LoopPlan",
    "loop_braid",
    "loop_plan",
    "loop_sections_sinnet",
    "loop_sinnet",
    "parse_flags",
]

#: The most columns of transfers a plan has: wider than the page can show.
MOST_COLUMNS = 12

#: A bump: the row it is in (``"B"`` lower, ``"T"`` upper) and its column.
Bump = tuple[Literal["B", "T"], int]

# The lines meet at crossings; a crossing's four arms, from above left,
# clockwise from the upper left: UL, UR, LR, LL.
_ARMS = ("UL", "UR", "LR", "LL")

#: Each of a crossing's arms is joined to one other as the lines go on (turned,
#: ``X``: straight through) or turn back (straight, ``O``: the two above
#: together, the two below together).
_TURNED = (("UL", "LR"), ("UR", "LL"))
_STRAIGHT = (("UL", "UR"), ("LL", "LR"))


def parse_flags(text: str) -> str:
    """The transfers of a plan, from text: ``X`` for turned, ``O`` (or ``0``)
    for straight, spaces and commas as you like, in any case.

    Raises:
        ValueError: If there is no transfer, too many, or another letter.
    """
    flags = re.sub(r"[\s,]+", "", text).upper().replace("0", "O")
    if not flags:
        raise ValueError("Give the transfers, X for turned and O for straight.")
    if set(flags) - {"X", "O"}:
        raise ValueError("A transfer is X (turned) or O (straight).")
    if len(flags) > MOST_COLUMNS:
        raise ValueError(f"A plan has {MOST_COLUMNS} transfers or fewer.")
    return flags


@dataclass(frozen=True)
class LoopPlan:
    """A track plan.

    Attributes:
        flags: ``X`` or ``O`` for each column's transfer, left to right.
        ring: Whether the columns close up round, with no ends.
        tracks: The closed curves, each the bumps along it, in the order
            a strand passes them.
    """

    flags: str
    ring: bool
    tracks: tuple[tuple[Bump, ...], ...]

    @property
    def n_columns(self) -> int:
        return len(self.flags)

    @property
    def n_spaces(self) -> int:
        """Spaces of the sinnet: two bumps to each column."""
        return 2 * len(self.flags)

    def space(self, bump: Bump) -> int:
        """The space of a bump: the lower row's, left to right, are
        ``1`` to ``N``, the upper row's, right to left, ``N + 1`` to ``2N``,
        so they go round anticlockwise."""
        row, column = bump
        n = self.n_columns
        return column + 1 if row == "B" else 2 * n - column

    def bump(self, space: int) -> Bump:
        """The bump of a space."""
        n = self.n_columns
        return ("B", space - 1) if space <= n else ("T", 2 * n - space)

    def space_tracks(self) -> list[list[int]]:
        """Each track's spaces in the order a strand passes them, each track
        from its lowest space, towards the lower of its two neighbours on the
        track: the way the moves run unless turned."""
        tracks = []
        for track in self.tracks:
            spaces = [self.space(b) for b in track]
            k = spaces.index(min(spaces))
            spaces = spaces[k:] + spaces[:k]
            if len(spaces) > 2 and spaces[-1] < spaces[1]:
                spaces = [spaces[0], *spaces[:0:-1]]
            tracks.append(spaces)
        return sorted(tracks, key=lambda t: t[0])

    def moves(self, turned: Sequence[int] = ()) -> list[tuple[int, int]]:
        """The moves of a cycle, a track after a track, each space giving a
        strand to the next on its track; ``turned``, tracks (from 1) made
        the other way round.

        Raises:
            ValueError: If a track asked for is not there.
        """
        tracks = self.space_tracks()
        for number in turned:
            if not 1 <= number <= len(tracks):
                raise ValueError(f"No track {number}: the plan has {len(tracks)}.")
            tracks[number - 1] = [tracks[number - 1][0], *tracks[number - 1][:0:-1]]
        return [
            (track[k], track[(k + 1) % len(track)])
            for track in tracks
            for k in range(len(track))
        ]


def _crossing_wires(columns: int, ring: bool) -> dict[tuple, tuple]:
    """How the arms of the crossings and the feet of the bumps are wired by
    the lines running between them: an arm or foot is a node
    ``(kind, column, name)``, each wired to one other."""
    wire: dict[tuple, tuple] = {}

    def join(a: tuple, b: tuple) -> None:
        wire[a] = b
        wire[b] = a

    # Upper crossings ``u`` between a pair of columns, the middle ones ``m``
    # at each column, the lower ``l`` between a pair: each line goes on
    # down a step of half a column.
    for j in range(columns if ring else columns - 1):
        k = (j + 1) % columns
        join(("T", j, "R"), ("u", j, "UL"))
        join(("T", k, "L"), ("u", j, "UR"))
        join(("u", j, "LL"), ("m", j, "UR"))
        join(("u", j, "LR"), ("m", k, "UL"))
        join(("m", j, "LR"), ("l", j, "UL"))
        join(("m", k, "LL"), ("l", j, "UR"))
        join(("l", j, "LL"), ("B", j, "R"))
        join(("l", j, "LR"), ("B", k, "L"))
    if not ring:
        # At the ends each line turns back round the end.
        join(("T", 0, "L"), ("m", 0, "UL"))
        join(("m", 0, "LL"), ("B", 0, "L"))
        join(("T", columns - 1, "R"), ("m", columns - 1, "UR"))
        join(("m", columns - 1, "LR"), ("B", columns - 1, "R"))
    return wire


def _crossing_links(flags: str, ring: bool) -> dict[tuple, tuple]:
    """How a line goes on inside a crossing or a bump: from one arm, or foot,
    to the arm or foot it leaves by."""
    link: dict[tuple, tuple] = {}

    def join(a: tuple, b: tuple) -> None:
        link[a] = b
        link[b] = a

    columns = len(flags)
    for j in range(columns if ring else columns - 1):
        for kind in "ul":
            for a, b in _TURNED:
                join((kind, j, a), (kind, j, b))
    for row in "TB":
        for j in range(columns):
            join((row, j, "L"), (row, j, "R"))
    for j, flag in enumerate(flags):
        for a, b in _TURNED if flag == "X" else _STRAIGHT:
            join(("m", j, a), ("m", j, b))
    return link


def loop_plan(flags: str, ring: bool = False) -> LoopPlan:
    """The track plan of a row of transfers.

    Args:
        flags: Each column's transfer, ``X`` turned or ``O`` straight, left to
            right (:func:`parse_flags`).
        ring: Whether the columns close up round (an even number of columns
            makes a braid round a core with two tubes of tracks each).

    Returns:
        The plan: its tracks, each a closed curve through bumps.
    """
    flags = parse_flags(flags)
    columns = len(flags)
    if ring and columns < 3:
        raise ValueError("A ring has three columns or more.")
    wire = _crossing_wires(columns, ring)
    link = _crossing_links(flags, ring)
    seen: set[tuple] = set()
    tracks: list[tuple[Bump, ...]] = []
    for start in link:
        if start in seen or start[0] not in "TB":
            continue
        node, along = start, []
        while node not in seen:
            seen.add(node)
            leaves = link[node]
            seen.add(leaves)
            if node[0] in "TB":
                along.append((node[0], node[1]))
            node = wire[leaves]
        tracks.append(tuple(along))
    return LoopPlan(flags, ring, tuple(tracks))


def loop_sinnet(
    plan: LoopPlan,
    extra: Optional[Sequence[int]] = None,
    turned: Sequence[int] = (),
    all_right: bool = False,
) -> AshleySolidSinnet:
    """The sinnet a plan makes: its moves, each space starting with the
    fewest strands the order lets it (:func:`braidpy.making.ashley.least_counts`),
    and any ``extra``.

    Args:
        plan: The track plan.
        extra: Strands to add to each space, space 1 first; none if None.
        turned: The tracks made the other way round, from 1
            (:meth:`LoopPlan.moves`).
        all_right: Whether every strand goes anticlockwise, as the sinnet's
            ``all_right``.
    """
    from braidpy.making.ashley import least_counts
    from braidpy.making.ashley_solid_sinnet import AshleySolidSinnet

    moves = plan.moves(turned)
    counts = least_counts(moves, plan.n_spaces)
    if extra is not None:
        counts = [c + e for c, e in zip(counts, extra)]
    return AshleySolidSinnet(counts, moves, all_right=all_right)


def loop_sections_sinnet(
    sections: Sequence[tuple[str, int]],
    ring: bool = False,
    extra: Optional[Sequence[int]] = None,
    turned: Sequence[int] = (),
) -> AshleySolidSinnet:
    """One sinnet that goes from one plan to another, each for some cycles:
    a solid braid that parts into two flat ones for a stretch (a slit, or the
    eyelet the page speaks of) and closes again, or a hollow braid that
    fills.  Its moves are each section's cycles, one after the other.

    A cycle gives every space a strand and receives one, so after it the
    spaces hold as many strands as before: any plan of the same columns goes
    on from where another stopped, once every space starts with as many
    strands as any of them needs.

    Args:
        sections: Each section's transfers (:func:`parse_flags`) and the
            cycles made of them, in the order they are braided; all with the
            same number of columns.
        ring: Whether the columns close up round.
        extra: Strands to add to each space, space 1 first; none if None.
        turned: The tracks made the other way round, from 1.

    Raises:
        ValueError: If there is no section, or the columns differ.
    """
    from braidpy.making.ashley import least_counts
    from braidpy.making.ashley_solid_sinnet import AshleySolidSinnet

    if not sections:
        raise ValueError("Give a section of the braid.")
    plans = [(loop_plan(flags, ring), cycles) for flags, cycles in sections]
    if len({plan.n_columns for plan, _ in plans}) > 1:
        raise ValueError("Every section has as many columns of transfers.")
    n = plans[0][0].n_spaces
    counts = [
        max(least_counts(plan.moves(turned), n)[k] for plan, _ in plans)
        for k in range(n)
    ]
    if extra is not None:
        counts = [c + e for c, e in zip(counts, extra)]
    moves = [
        m for plan, cycles in plans for _ in range(cycles) for m in plan.moves(turned)
    ]
    return AshleySolidSinnet(counts, moves)


def loop_braid(
    sections: Sequence[tuple[str, int]],
    ring: bool = False,
    extra: Optional[Sequence[int]] = None,
) -> Braid:
    """The braid of :func:`loop_sections_sinnet`, made once through."""
    return loop_sections_sinnet(sections, ring, extra).braid(1)
