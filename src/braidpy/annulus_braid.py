# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braids on a ring of slots, and the shape a laid rope takes.

References on the annular braid group:

- https://people.math.wisc.edu/~aekent2/annular.pdf
- https://www.researchgate.net/publication/228456153_Cohomology_of_Artin_groups_of_type_zAn_Bn_and_applications
- https://math.stackexchange.com/questions/4504420/braid-groups-for-ropes

A flat braid lays its slots out on a line, so a strand that wants to get from
one end to the other has to climb over everyone in between.  An annulus lays
them round a circle, and that changes what a word can ask for:

**A crossing** puts two neighbouring strands past each other.  On a line one
of them goes over; on a ring the depth direction is radial, so one of them
goes *outside* — further from the axis — and the other inside.  A positive
move sends the strand in the lower-numbered slot of the pair outside, which
is the same rule as the flat braid's positive generator sending the lower
strand over.

Slot numbers run ``0`` to ``N-1``, so the pairs run ``(0,1)`` up to
``(N-2,N-1)`` — indices 1 to ``N-1`` — and then ``(N-1,0)``, index ``N``,
which is the pair a flat braid has no room for.  Nothing distinguishes that
pair on the ring: it is the pair whose slot numbers *wrap*, and the wrap
exists only because the numbering has to start somewhere.  Rotate the labels
and a different pair becomes index ``N``.  The annular braid literature
writes this generator as :math:`\\sigma_0` or :math:`\\sigma_N` and says the
indices are read modulo ``N``; :func:`wrap_crossing` is just a name for
``crossing(N)`` so a word reads without the reader counting slots.

**A turn** carries every strand round one slot together.  Nobody passes
anybody and nobody goes outside anybody; the cross-section simply rotates.
On a line there is no such move.  On a ring it is what a rope is.  Index
``N + 1`` names it.

All of it is bookkeeping — which strand is where, and which passed outside
which — and is exact combinatorics, checkable against a drawing of the
braid.  The shape a laid rope and a braided tube take, in closed form, is
:mod:`braidpy.geometry.tubes`'.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


def crossing(index: int) -> int:
    """The move that puts slots ``index - 1`` and ``index`` past each other.

    Used positive, the strand in slot ``index - 1`` passes **outside** — at
    the greater radius — and ends up in slot ``index``; the other passes
    inside.  Negate the move to swap who goes outside.

    Args:
        index: Which neighbouring pair, from 1 to ``n_strands``.  The last
            value names the pair ``(n_strands - 1, 0)``, whose slot numbers
            wrap; :func:`wrap_crossing` names it without counting.

    Returns:
        The move, which is the index itself.
    """
    return index


def wrap_crossing(n_strands: int) -> int:
    """The move that crosses the pair whose slot numbers wrap round to zero.

    This is ``crossing(n_strands)``: the pair made of the last slot and slot
    zero.  It is a crossing like any other — the ring has no privileged
    place, and which pair wraps depends only on where the numbering starts.
    What makes it worth a name is that a *flat* braid has no such pair, so
    this is the one crossing that needs the ring.

    Used positive, the strand in the last slot passes outside, and carries on
    round rather than turning back: its winding goes up by one while the
    other strand's goes down.

    Args:
        n_strands: How many slots the ring has.

    Returns:
        The move, which is ``n_strands``.
    """
    return n_strands


def turn(n_strands: int) -> int:
    """The move that carries every strand round one slot, passing nobody.

    Nobody is outside or inside anybody — the whole cross-section rotates.
    Used positive it turns towards increasing slot numbers.

    Args:
        n_strands: How many slots the ring has.

    Returns:
        The move, which is ``n_strands + 1``.
    """
    return n_strands + 1


def rope(n_strands: int) -> list[int]:
    """The word for a rope: every strand round together, once round the tube.

    Laying up a rope is not a sequence of crossings — no strand climbs over
    another — it is the cross-section turning.

    Args:
        n_strands: How many strands are laid up.

    Returns:
        The word, one turn per slot, which brings every strand home.
    """
    return [turn(n_strands)] * n_strands


def _turn_word(n_strands: int, sign: int = 1) -> list[int]:
    """A turn of the ring as a solid braid makes it: ``σₙ₋₁…σ₂σ₁``, or
    undone, ``σ₁⁻¹σ₂⁻¹…σₙ₋₁⁻¹``."""
    turning = list(range(n_strands - 1, 0, -1))
    return turning if sign > 0 else [-g for g in reversed(turning)]


def solid_word(moves: Sequence[int], n_strands: int) -> list[int]:
    """The flat braid word of a ring braid with nothing in the middle.

    A solid braid — a kumihimo cord, a solid sinnet — has no core for its
    strands to go round: they meet in the middle.  Filling the hole of the
    annulus that way sends each crossing to the flat braid's generator of
    the same index, and the two moves a flat braid has no room for to what
    they become once the middle is solid:

    - the turn, every strand carried round one slot towards increasing
      numbers, is ``σₙ₋₁…σ₂σ₁``: the last strand passes outside every other
      to the front, a ``1/n`` turn of the whole braid; ``n`` of them are a
      full twist.  A strand that goes once round inside all the others,
      crossing them and then the seam, so comes back unlinked;
    - the crossing whose slots wrap is what the first crossing becomes once
      the numbering is turned back by one: the turn, ``σ₁``, the turn
      undone.

    This respects every relation of the ring's moves, so the flat word does
    not depend on where the ring's numbering starts, up to conjugation.

    Args:
        moves: Crossings ``±1`` to ``±n_strands``, turns ``±(n_strands + 1)``.
        n_strands: How many slots the ring has.

    Returns:
        The word, as signed generator indices from 1 to ``n_strands - 1``,
        with any generator next to its own inverse cancelled.

    Raises:
        ValueError: If a move is not one of the ring's.
    """
    n = n_strands
    turning, back = _turn_word(n), _turn_word(n, -1)
    word: list[int] = []
    for move in moves:
        index, sign = abs(move), (1 if move > 0 else -1)
        if not 1 <= index <= n + 1:
            raise ValueError(f"No move {move} on a ring of {n} strands.")
        if n < 2:
            continue  # one strand: nothing to cross, nothing to turn
        if index < n:
            word.append(move)
        elif index == n:
            word += turning + [sign] + back
        else:
            word += turning if sign > 0 else back
    reduced: list[int] = []
    for g in word:
        if reduced and reduced[-1] == -g:
            reduced.pop()
        else:
            reduced.append(g)
    return reduced


def ring_moves(word: Sequence[int], n_strands: int) -> tuple[list[int], bool]:
    """A flat braid word as moves on a ring: what :func:`solid_word` undoes.

    A full run of crossings round the ring — ``σₙ₋₁…σ₁``, or its inverse
    ``σ₁⁻¹…σₙ₋₁⁻¹`` — is the bobbins all turning one place round
    (:func:`turn`), as a braider lays up a rope; carried out as crossings,
    one strand would go all the way round under the others.  Every other
    crossing stays a crossing of neighbours.  The ring is numbered whichever
    way round finds the more turns: the other way is a half turn of the
    whole braid about its axis, ``σᵢ`` read as ``σₙ₋ᵢ``.

    Args:
        word: Signed generator indices, from 1 to ``n_strands - 1``.
        n_strands: How many slots the ring has.

    Returns:
        The moves — crossings ``±1`` to ``±(n_strands - 1)``, turns
        ``±(n_strands + 1)`` — and whether the ring is numbered the other
        way round.  :func:`solid_word` of the moves is the word, or read
        the other way round if so, with any generator next to its own
        inverse cancelled.
    """
    n = n_strands
    word = [int(g) for g in word]
    up, down = _turn_word(n), _turn_word(n, -1)

    def rolled(letters: list[int]) -> list[int]:
        moves: list[int] = []
        k = 0
        while k < len(letters):
            if letters[k : k + n - 1] == up:
                moves.append(turn(n))
                k += n - 1
            elif letters[k : k + n - 1] == down:
                moves.append(-turn(n))
                k += n - 1
            else:
                moves.append(letters[k])
                k += 1
        return moves

    straight = rolled(word)
    mirrored = rolled([(n - abs(g)) * (1 if g > 0 else -1) for g in word])
    if len(mirrored) < len(straight):
        return mirrored, True
    return straight, False


def cored_word(moves: Sequence[int], n_strands: int) -> list[int]:
    """The flat braid word of a ring braid round a core: the core kept, as
    a strand of its own that the others go round.

    :func:`solid_word` fills the middle, and a braid round a core and the
    same braid lifted off it are then one; a strand going once round the
    core comes back unlinked.  Kept as a strand, the core tells them apart:
    a tube is not a flat braid curled up.  The core is strand 1, standing
    still, and the ring's slots are strands 2 to ``n_strands + 1``:

    - a crossing of slots ``i - 1`` and ``i`` is ``σᵢ₊₁``, of the same sign;
    - the turn is ``σₙ₊₁…σ₃σ₂σ₁²``: the last strand passes outside every
      other to the front, as in :func:`solid_word`, and goes round the core;
    - the crossing whose slots wrap is the turn, ``σ₂``, the turn undone.

    Forgetting the core (strand 1) gives :func:`solid_word` back.

    Args:
        moves: Crossings ``±1`` to ``±n_strands``, turns ``±(n_strands + 1)``.
        n_strands: How many slots the ring has.

    Returns:
        The word on ``n_strands + 1`` strands.

    Raises:
        ValueError: If a move is not one of the ring's.
    """
    n = n_strands
    turning = list(range(n, 1, -1)) + [1, 1]
    back = [-g for g in reversed(turning)]
    word: list[int] = []
    for move in moves:
        index, sign = abs(move), (1 if move > 0 else -1)
        if not 1 <= index <= n + 1:
            raise ValueError(f"No move {move} on a ring of {n} strands.")
        if index < n:
            word.append(sign * (index + 1))
        elif index == n:
            word += turning + [sign * 2] + back
        else:
            word += turning if sign > 0 else back
    return word


def turns_last(moves: Sequence[int], n_strands: int) -> list[int]:
    """The same ring braid with its turns all at the end, as few as there are.

    A turn renumbers the slots by one, so a crossing made after it is the
    crossing of the pair one slot back before it: a turn followed by
    crossing ``i`` is crossing ``i - 1`` followed by the turn, indices read
    round the ring.  Moved to the end so, the turns one way and the other
    cancel, and what is left is the cross-section's net rotation.

    Args:
        moves: Crossings ``±1`` to ``±n_strands``, turns ``±(n_strands + 1)``.
        n_strands: How many slots the ring has.

    Returns:
        The crossings, then the turns, all one way.

    Raises:
        ValueError: If a move is not one of the ring's.
    """
    n = n_strands
    crossings: list[int] = []
    turned = 0
    for move in moves:
        index, sign = abs(move), (1 if move > 0 else -1)
        if not 1 <= index <= n + 1:
            raise ValueError(f"No move {move} on a ring of {n} strands.")
        if index == n + 1:
            turned += sign
        else:
            crossings.append(sign * ((index - turned - 1) % n + 1))
    return crossings + [turn(n) if turned > 0 else -turn(n)] * abs(turned)


@dataclass(frozen=True)
class TubularStrandPath:
    """Where one strand goes round a tubular braid, and what it passed.

    This records the braid's *combinatorics*, not a shape: which slot the
    strand occupies at each step and which side of each crossing it took.
    Turning that into a curve is the part that has no general answer.

    Args:
        slots: Its unwrapped slot number at each of ``len(signs) + 1``
            instants — it counts on past the last slot rather than resetting
            to zero, so that going round reads as carrying on.
        signs: Per move, +1 if it passed outside — further from the axis —
            -1 if inside, 0 if it passed nobody.  The two strands of a
            crossing always get +1 and -1; a turn gives everyone 0.
        n_slots: How many slots the ring has.
    """

    slots: tuple[int, ...]
    signs: tuple[int, ...]
    n_slots: int

    @property
    def length(self) -> int:
        """The braid's period along its axis, one unit per move."""
        return len(self.signs)

    @property
    def turns(self) -> float:
        """How many times round the tube the strand goes in one period."""
        return (self.slots[-1] - self.slots[0]) / self.n_slots


def tubular_paths(moves: Sequence[int], n_strands: int) -> list[TubularStrandPath]:
    """Follow every strand round a tubular braid word.

    Args:
        moves: The word.  ``±i`` for ``i`` in 1..``n_strands - 1`` crosses
            slots ``i-1`` and ``i``; ``±n_strands`` crosses the wrapping pair
            ``(n_strands - 1, 0)``; ``±(n_strands + 1)`` turns the whole
            ring; ``0`` does nothing.  A positive crossing sends the strand
            in the lower-numbered slot outside, at the greater radius.
        n_strands: How many strands, which is how many slots the ring has.

    Returns:
        One path per strand, in strand order.

    Raises:
        ValueError: If a move names something the ring does not have.
    """
    n_slots = n_strands
    ring = list(range(n_strands))  # ring[slot] = strand standing there
    winding = [0] * n_strands  # how many times round each strand has gone
    slots: list[list[int]] = [[strand] for strand in range(n_strands)]
    signs: list[list[int]] = [[] for _ in range(n_strands)]

    def place(strand: int) -> int:
        return ring.index(strand) + n_slots * winding[strand]

    for move in moves:
        index = abs(move)
        step_signs = [0] * n_strands

        if index == 0:
            pass
        elif index == turn(n_strands):
            # Everyone round one slot together: nobody passes anybody, and
            # whoever leaves the last slot has been round once more.
            direction = 1 if move > 0 else -1
            for strand in range(n_strands):
                here = ring.index(strand)
                if direction > 0 and here == n_slots - 1:
                    winding[strand] += 1
                elif direction < 0 and here == 0:
                    winding[strand] -= 1
            ring = ring[-direction:] + ring[:-direction]
        elif 1 <= index <= n_strands:
            lower = index - 1
            upper = index % n_slots  # index == n_strands wraps round to zero
            low_strand, high_strand = ring[lower], ring[upper]
            if upper == 0:
                # The wrapping pair: the one in the last slot carries on
                # round, the one in slot zero steps back a lap.
                winding[low_strand] += 1
                winding[high_strand] -= 1
            ring[lower], ring[upper] = high_strand, low_strand
            outside, inside = (
                (low_strand, high_strand) if move > 0 else (high_strand, low_strand)
            )
            step_signs[outside] = 1
            step_signs[inside] = -1
        else:
            raise ValueError(
                f"Move {move} is not one of this ring's: crossings 1 to "
                f"{n_strands}, a turn at {turn(n_strands)}, or 0 for nothing."
            )

        for strand in range(n_strands):
            slots[strand].append(place(strand))
            signs[strand].append(step_signs[strand])

    return [
        TubularStrandPath(
            slots=tuple(slots[strand]),
            signs=tuple(signs[strand]),
            n_slots=n_slots,
        )
        for strand in range(n_strands)
    ]


# The shapes of laid ropes and braided tubes, geometry, moved to
# braidpy.geometry.tubes: answered there, warning.
from braidpy._renamed import moved_globals

__getattr__ = moved_globals(
    __name__,
    "braidpy.geometry.tubes",
    [
        "packing_radius",
        "minimum_lay",
        "helix_clearance",
        "lay_radius",
        "Helix",
        "rope_helices",
        "TubularBraidStrand",
        "tubular_braid",
        "tubular_braid_clearance",
        "crossing_binds_above",
        "tubular_braid_radius",
        "cover_factor",
        "radius_for_cover",
    ],
)
