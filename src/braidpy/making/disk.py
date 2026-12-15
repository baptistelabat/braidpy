# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid as moves on a kumihimo disk (a mobidai).

A mobidai's move takes one strand from a slot to another, the short way
round, lifted over every strand it passes (:mod:`braidpy.making.mobidai`).  The
strands are kept two slots apart — strand ``k`` from slot ``2k + 3`` — so
that every strand has an empty slot either side of it, and each crossing
is three moves:

- one of the two strands crossing is lifted over the other, and over every
  strand between them, into the empty slot beyond it;
- the other moves into the place it left;
- the lifted strand settles into the other's old place.

Every strand is then back two slots from the next, and the disk ready for
the next crossing.  The two strands need not be neighbours: a band letter
``a_ts`` (:mod:`braidpy.band_canonical_form`), strands ``t`` and ``s``
crossing in front of those between, is three moves however far apart they
are, where in crossings of neighbours it is ``2(t - s) - 1`` of them.  The
braid is made in band letters where that takes fewer — a disk braid, its
strands carried across the disk: Kongo gumi's 81 crossings, 243 moves so,
are 43 letters, 129 moves — and as its ring program's crossings of
neighbours (:mod:`braidpy.making.ring_program`) where not, as a machine's braid.
A 32-slot disk takes up to 15 strands this way, a 64-slot one 31.

Kept apart, a crossing of neighbours is three moves, of which only the
first crosses: the others are for keeping the strands two slots apart.
Left where the moves leave them, a crossing of neighbours is one move, a band
letter two moves, as long as there is an empty slot beyond the strand passed;
where there is none, strands are slid along, crossing nothing, to make
room, and all are slid back where they started at the end, so that the
moves can be made again.  The fewer moves of the two are kept: Kongo gumi's
43 letters, 129 moves a repeat kept apart, are 83 left so.  A move lifted over the
strands it passes, the short way round, can pass the seam between the last
slot and the first: lifted over all, a strand gone the other way round
would make the same braid, and the braid read back is the word's exactly.

:func:`disk_braid` reads the braid back as braidpy reads any mobidai's
(:func:`~braidpy.geometry.take_off.mobidai_steps`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from braidpy.band_canonical_form import band_letters, band_word
from braidpy.braid import Braid
from braidpy.making.ring_program import from_braid

__all__ = ["DiskMoves", "disk_braid", "disk_moves"]


@dataclass(frozen=True)
class DiskMoves:
    """A braid as a kumihimo disk makes it.

    Args:
        n_slots: Slots round the disk.
        slots: The slot each strand starts in, 1-based.
        moves: The moves, each from a slot to another, the short way round.
    """

    n_slots: int
    slots: tuple[int, ...]
    moves: tuple[tuple[int, int], ...]

    def config(self):
        """The disk as braidpy's mobidai describes it.

        Returns:
            A :class:`~braidpy.making.mobidai.MobidaiConfig`, one cycle being the
            whole braid.
        """
        from braidpy.making.mobidai import MobidaiConfig, Move, Strand
        from braidpy.utils import PALETTE

        return MobidaiConfig(
            strands=[
                Strand(PALETTE[k % len(PALETTE)], slot, k)
                for k, slot in enumerate(self.slots)
            ],
            moves=[Move(a, b) for a, b in self.moves],
            n_shift_after_cycle=0,
            n_slots=self.n_slots,
        )

    def text(self) -> str:
        """The moves as a braider writes them: ``from>to``, in order."""
        return ", ".join(f"{a}>{b}" for a, b in self.moves)

    def spec(self) -> dict[str, Any]:
        """The disk as Braid Studio makes your own disk braid
        (:func:`braidpy.apps.web.build`), once through."""
        return {
            "source": "mobidai",
            "name": "custom",
            "n_slots": self.n_slots,
            "slots": " ".join(str(s) for s in self.slots),
            "moves": self.text(),
            "cycles": 1,
        }


def disk_moves(braid: Braid, n_slots: int = 32) -> DiskMoves:
    """A braid as moves on a kumihimo disk; see the module.

    Args:
        braid: The braid.
        n_slots: Slots round the disk.

    Returns:
        The moves.  :func:`disk_braid` reads back the same braid, exactly.

    Raises:
        ValueError: If the disk has too few slots for the strands, two apart
            with room either side.
    """
    n = braid.n_strands
    if 2 * n + 2 > n_slots:
        raise ValueError(
            f"{n} strands, two slots apart, need a disk of {2 * n + 2} slots "
            f"at least: this one has {n_slots}."
        )
    letters = _letters(braid)
    # The fewest moves of the ways of laying them out: three a letter, the
    # strands kept two apart; or a crossing a move, they drifting.
    made = [_kept_apart(letters, n, n_slots)]
    made += [_drifting(letters, n, n_slots, pick) for pick in ("near", "middle")]
    return min(made, key=lambda moves: len(moves.moves))


def _letters(braid: Braid) -> list[tuple[int, int]]:
    """The braid's band letters ``(t, s)``, strand ``t`` lifted over strand
    ``s`` and those between, 1-based: the fewer of the band normal form, far
    shorter for a braid of strands carried across the disk, and the word as
    it stands, each run spelling a band letter read as one; or, where
    neither is shorter, the ring program's crossings of neighbours."""
    n = braid.n_strands
    letters = min(
        band_word(braid.generators, n), band_letters(braid.generators), key=len
    )
    if len(letters) >= len(braid.generators):
        # No shorter: the ring program's crossings, each of neighbours,
        # a_{i+1,i}.
        letters = [
            (swap.place + 2, swap.place + 1)
            if swap.sign > 0
            else (swap.place + 1, swap.place + 2)
            for swap in from_braid(braid).swaps()
        ]
    return letters


def _kept_apart(letters: list[tuple[int, int]], n: int, n_slots: int) -> DiskMoves:
    """Three moves a letter, the strands kept two slots apart; see the
    module."""

    def slot(place: int) -> int:
        return 2 * place + 3

    moves: list[tuple[int, int]] = []
    for first, second in letters:
        low, high = slot(min(first, second) - 1), slot(max(first, second) - 1)
        if first > second:
            # The higher strand lifted over the rest, into the slot below
            # the lower.
            moves += [(high, low - 1), (low, high), (low - 1, low)]
        else:
            # The lower strand lifted over the rest, above the higher.
            moves += [(low, high + 1), (high, low), (high + 1, high)]
    return DiskMoves(n_slots, tuple(slot(k) for k in range(n)), tuple(moves))


def _drifting(
    letters: list[tuple[int, int]], n: int, n_slots: int, pick: str
) -> DiskMoves:
    """A crossing of neighbours a move, a band letter two, the strands left
    where the moves leave them.

    The strands start spread evenly round the disk.  Strand ``t`` lifted
    over ``s`` goes into an empty slot beyond ``s``: the nearest, ``pick``
    ``"near"``, or the middle of the empty ones, ``"middle"``.  Over the
    strands between too, a band letter, ``s`` then goes over them into the
    slot ``t`` left.  Where no slot beyond is empty, the strands that way
    are slid one slot further, as far as one has room; where none has, all
    are slid back to where they started, first.  Slid, a strand passes no
    other: it crosses nothing.  All are slid back to where they started at
    the end, so that the moves can be made again.
    """
    start = [1 + (2 * k + 1) * n_slots // (2 * n) for k in range(n)]
    at = list(start)
    moves: list[tuple[int, int]] = []

    def edge(place: int) -> int:
        """The slot of the strand in ``place``, or, past either end of the
        row, the slot just past the disk's: the next one not free."""
        if place < 0:
            return 0
        if place >= n:
            return n_slots + 1
        return at[place]

    def slide_back() -> None:
        """Every strand slid back to the slot it started in: those going
        down first, the lowest first, then those going up, the highest
        first, so that none passes another."""
        for k in range(n):
            if at[k] > start[k]:
                moves.append((at[k], start[k]))
                at[k] = start[k]
        for k in reversed(range(n)):
            if at[k] < start[k]:
                moves.append((at[k], start[k]))
                at[k] = start[k]

    def room(place: int, way: int, again: bool = True) -> None:
        """An empty slot made beside the strand in ``place``, on the side
        ``way`` (-1 below, 1 above), if there is none: the strands that way
        slid a slot further, as far as one has room; if none has, all slid
        back where they started first (``again``, once only).

        Raises:
            ValueError: If there is still no room.
        """
        k = place
        while abs(edge(k + way) - at[k]) <= 1:
            k += way
            if not 0 <= k < n:
                if not again:
                    raise ValueError(f"No room on a disk of {n_slots} slots.")
                slide_back()
                room(place, way, again=False)
                return
        # The strands from there back to this one slid a slot that way.
        while k != place:
            moves.append((at[k], at[k] + way))
            at[k] += way
            k -= way

    def beyond(place: int, way: int) -> int:
        """The empty slot beyond the strand in ``place``, on the side
        ``way``, that the strand lifted over it goes into: the nearest, or
        the middle of the empty ones (``pick``)."""
        if pick == "near":
            return at[place] + way
        return (at[place] + edge(place + way) + (way < 0)) // 2

    for first, second in letters:
        low, high = min(first, second) - 1, max(first, second) - 1
        lifted, other, way = (high, low, -1) if first > second else (low, high, 1)
        room(other, way)
        to = beyond(other, way)
        left = at[lifted]
        moves.append((left, to))
        del at[lifted]
        at.insert(other, to)
        if high - low > 1:
            # The other over those between, into the slot the lifted left.
            now = other + 1 if way < 0 else other - 1
            moves.append((at[now], left))
            del at[now]
            at.insert(lifted, left)
    slide_back()
    return DiskMoves(n_slots, tuple(start), tuple(moves))


def disk_braid(moves: DiskMoves) -> Braid:
    """The braid a disk's moves make, read as braidpy reads any mobidai.

    Args:
        moves: The moves.

    Returns:
        The braid.
    """
    from braidpy.annulus_braid import solid_word
    from braidpy.geometry.take_off import disk_annular_word, mobidai_steps

    start, steps = mobidai_steps(moves.config(), n_cycles=1, drift=0)
    annular, n = disk_annular_word(start, steps, moves.n_slots, clockwise=True)
    return Braid(tuple(solid_word(annular, n)), n)
