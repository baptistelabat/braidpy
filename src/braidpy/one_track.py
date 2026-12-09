# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braids whose strands all follow one track, found as primes are.

Two families of ``docs/source/why_no_closed_form.md`` §3.0, as braid words:

- A braid is **uniform** when every strand does what its neighbour did a
  fraction of a period before: one curve at ``n`` even phases.  As a word,
  over a period it is ``αⁿ`` for a braid ``α`` that takes the strands round
  all ``n`` slots in one cycle (:func:`~braidpy.pure_braid.cycles`).  Each
  strand goes through the ``n`` pieces of ``α`` in turn, one piece behind
  the strand before it; and any such ``α`` can be laid as one closed curve,
  each strand drawing the piece of it ``α`` gives it.  The laid rope,
  ``(σ₁σ₂…σₙ₋₁)ⁿ``, and the plait, ``(σ₁σ₂⁻¹)³``, are uniform.
- A braid is **one track** when its strands all follow one closed path, as
  carriers do round a single track of a braiding machine, but not
  necessarily evenly spaced along it.  Spaced on a grid of ``N`` even phases
  (a machine's carriers always are: it moves in steps), its strands are
  ``n`` of the ``N`` strands of a uniform braid ``αᴺ``, the others taken out
  (:meth:`~braidpy.braid.Braid.without_strand`).  Uniform is one track with
  every phase taken.

Both bound the period from below, whatever the width (§3.0): two strands
following one curve pass the same point of it, the second later by the
phases between them, so the nearest two, ``g`` phases of ``N`` apart, need
``g·P/N`` of height there to keep a diameter ``d`` apart, and ``P ≥ N·d/g``
(:meth:`Track.minimum_period`).  Uniform, ``g = 1`` and ``N = n``: ``P ≥
n·d``, as :func:`braidpy.symmetric_braid.minimum_period` says for the plait.

A braid is uniform, as braidpy compares braids, exactly when its repeating
unit takes the strands round one cycle (:func:`uniform_root`): a pattern
(:class:`~braidpy.braid_pattern.BraidPattern`) keeps the cycles of its unit,
and a power of a permutation is one cycle only if the permutation is.  So
uniform braids are told from their word, with no search.  One-track braids
are not: taking strands out of ``αᴺ`` leaves a braid whose word shows
neither ``α`` nor the phases.  So, as primes are, they are searched for, the
shortest ``α`` first (:func:`one_track_braids`, from :func:`uniform_braids`),
and a braid is recognized by finding it among them (:func:`find_track`).
The search is complete up to the crossings and phases it is given: a braid
not found may still be one, with a longer ``α`` or more phases.

Words are compared once their crossings that cancel are taken out, round
the word too (:func:`_cancelled`): a pattern's unit is read off its word, so
``σ₁⁻¹σ₁σ₁σ₁`` and ``σ₁σ₁`` would otherwise be told apart.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cache
from typing import Optional

from braidpy.braid import Braid
from braidpy.braid_pattern import BraidPattern
from braidpy.pure_braid import cycles, repeating_unit
from braidpy.shortening import free_reduced

__all__ = [
    "Track",
    "find_track",
    "is_uniform",
    "one_track_braids",
    "uniform_braids",
    "uniform_root",
]


@dataclass(frozen=True)
class Track:
    """A braid as strands following one track: some of the even phases of a
    uniform braid.

    Args:
        root: ``α``, taking all ``n_phases`` strands round one cycle.
        n_phases: ``N``: how many even phases the track is divided into,
            the strands of the uniform braid ``αᴺ``.
        phases: The phases the braid's strands are at, from 0, in the order
            the strands follow each other round the track: all of them for a
            uniform braid.
    """

    root: Braid
    n_phases: int
    phases: tuple[int, ...]

    @property
    def uniform(self) -> bool:
        """Whether every phase is taken: the strands evenly spaced."""
        return len(self.phases) == self.n_phases

    @property
    def gaps(self) -> tuple[int, ...]:
        """How many phases each strand is behind the one before it."""
        n = len(self.phases)
        return tuple(
            (self.phases[(k + 1) % n] - self.phases[k]) % self.n_phases or self.n_phases
            for k in range(n)
        )

    def braid(self) -> Braid:
        """The braid over one period: ``αᴺ``, the strands at the phases not
        taken taken out."""
        return _kept(self.root, self.phases)

    def minimum_period(self, diameter: float) -> float:
        """The shortest period a braid of strands following one curve can
        have, ``N·d/g`` for the smallest gap ``g`` (see the module).  Not
        reached: at it the nearest two strands would have to be nowhere
        else near each other, which takes an infinite width.

        Args:
            diameter: How thick the strands are, in whatever unit: the
                period is in it too.

        Returns:
            The bound.
        """
        return self.n_phases * diameter / min(self.gaps)


def _phase_slots(root: Braid) -> list[int]:
    """The slot each phase starts in: phase ``k`` is where ``α`` takes the
    strand of phase 0 after ``k`` pieces."""
    return cycles(root)[0]


def _kept(root: Braid, phases: Sequence[int]) -> Braid:
    n = root.n_strands
    whole = Braid(tuple(root.generators) * n, n)
    slots = _phase_slots(root)
    gone = sorted((slots[k] for k in range(n) if k not in set(phases)), reverse=True)
    for slot in gone:
        whole = whole.without_strand(slot + 1)
    return whole


def _cancelled(braid: Braid) -> Braid:
    """The braid with every crossing followed at once by its inverse taken
    out, the word's last and first crossings too (a conjugate: the same
    pattern)."""
    word = list(free_reduced(braid.generators))
    while len(word) > 1 and word[0] == -word[-1]:
        word = word[1:-1]
    return Braid(tuple(word), braid.n_strands)


def uniform_root(braid: Braid) -> Braid | None:
    """``α`` such that the braid, made over and over, is ``αⁿ`` made over
    and over: its repeating unit, its cancelling crossings taken out, if
    that takes the strands round one cycle.

    Args:
        braid: The braid.

    Returns:
        ``α``, or None if the braid is not uniform.
    """
    unit = _cancelled(Braid(tuple(repeating_unit(braid.generators)), braid.n_strands))
    unit = Braid(tuple(repeating_unit(unit.generators)), braid.n_strands)
    if not unit.generators or len(cycles(unit)) != 1:
        return None
    return unit


def is_uniform(braid: Braid) -> bool:
    """Whether every strand does what its neighbour did a fraction of a
    period before (:func:`uniform_root`).

    Args:
        braid: The braid.

    Returns:
        True if it is uniform.
    """
    return uniform_root(braid) is not None


def _words(n_strands: int, length: int) -> Iterator[tuple[int, ...]]:
    """Every cyclically reduced word of that length, once per rotation and
    turn of the disk: the first of those, in order."""
    letters = [g for i in range(1, n_strands) for g in (i, -i)]

    def flipped(word: tuple[int, ...]) -> tuple[int, ...]:
        # Conjugating by the half twist Δ swaps σᵢ and σₙ₋ᵢ.
        return tuple((n_strands - abs(g)) * (1 if g > 0 else -1) for g in word)

    def grow(word: list[int]) -> Iterator[tuple[int, ...]]:
        if len(word) == length:
            if word[0] != -word[-1]:
                w = tuple(word)
                rotations = [w[k:] + w[:k] for k in range(length)]
                rotations += [flipped(r) for r in rotations]
                if w == min(rotations, key=_order):
                    yield w
            return
        for g in letters:
            if not word or g != -word[-1]:
                word.append(g)
                yield from grow(word)
                word.pop()

    yield from grow([])


def _order(word: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    """Words in the order to list them: σ₁ before σ₁⁻¹ before σ₂."""
    return tuple((abs(g), g < 0) for g in word)


@cache
def uniform_braids(n_strands: int, max_crossings: int) -> tuple[Braid, ...]:
    """Every uniform braid on ``n_strands`` whose ``α`` has at most
    ``max_crossings`` crossings, one per pattern, as its ``α``: the
    shortest found, the first in order.

    ``α`` takes the strands round one cycle, so it has at least
    ``n_strands − 1`` crossings.  The words grow as ``(2n − 3)`` to the
    power of the crossings: four strands and seven crossings is under a
    minute, five strands and six crossings some minutes.

    Args:
        n_strands: How many strands.
        max_crossings: The most crossings in ``α``.

    Returns:
        Each ``α``, by crossings, then in order.
    """
    found: dict[BraidPattern, Braid] = {}
    for length in range(max(1, n_strands - 1), max_crossings + 1):
        for word in _words(n_strands, length):
            alpha = Braid(word, n_strands)
            if len(cycles(alpha)) != 1:
                continue
            found.setdefault(alpha.pattern(), alpha)
    return tuple(found.values())


def _spacings(n_phases: int, n_strands: int) -> Iterator[tuple[int, ...]]:
    """The ways to take ``n_strands`` of ``n_phases`` even phases, once per
    turn round the track: phase 0 taken, the gaps the first of their
    rotations."""

    def grow(gaps: list[int], left: int) -> Iterator[tuple[int, ...]]:
        if len(gaps) == n_strands:
            if left == 0:
                g = tuple(gaps)
                if g == min(g[k:] + g[:k] for k in range(n_strands)):
                    yield g
            return
        for gap in range(1, left - (n_strands - len(gaps) - 1) + 1):
            gaps.append(gap)
            yield from grow(gaps, left - gap)
            gaps.pop()

    yield from grow([], n_phases)


@cache
def one_track_braids(
    n_strands: int, max_phases: int, max_crossings: int
) -> tuple[Track, ...]:
    """Every braid of ``n_strands`` following one track of at most
    ``max_phases`` even phases, whose uniform braid's ``α`` has at most
    ``max_crossings`` crossings, one per pattern, in the order found: by
    phases, then by crossings, so the uniform braids of up to
    ``max_crossings`` crossings first.

    Taking strands out can leave a braid of no crossings at all, left out,
    or one found already with fewer phases: each pattern is listed once, as
    first found, and one found uniform as uniform, by its own ``α``
    (:func:`uniform_root`), however many crossings that has.

    Args:
        n_strands: How many strands.
        max_phases: The most phases ``N``, at least ``n_strands``.
        max_crossings: The most crossings in ``α``.

    Returns:
        Each braid, as its :class:`Track`.
    """
    found: dict[BraidPattern, Track] = {}
    for n_phases in range(n_strands, max_phases + 1):
        spacings = list(_spacings(n_phases, n_strands))
        for root in uniform_braids(n_phases, max_crossings):
            for gaps in spacings:
                phases = tuple(sum(gaps[:k]) for k in range(n_strands))
                track = Track(root, n_phases, phases)
                braid = _cancelled(track.braid())
                if not braid.generators or braid.is_trivial():
                    continue
                alpha = uniform_root(braid)
                if alpha is not None:
                    track = Track(alpha, n_strands, tuple(range(n_strands)))
                found.setdefault(braid.pattern(), track)
    return tuple(found.values())


def find_track(
    braid: Braid, max_crossings: int, max_phases: Optional[int] = None
) -> Track | None:
    """The braid as strands following one track, if it is one of
    :func:`one_track_braids`: the same pattern
    (:class:`~braidpy.braid_pattern.BraidPattern`), proven, or, where the
    proof would be too long, nothing measured telling them apart.

    Args:
        braid: The braid.
        max_crossings: The most crossings in ``α`` to look among.
        max_phases: The most phases; by default as many as the strands,
            which finds only uniform braids, as :func:`uniform_root` does.

    Returns:
        Its track, or None if it is none of those searched.
    """
    n = braid.n_strands
    root = uniform_root(braid)
    if root is not None:
        return Track(root, n, tuple(range(n)))
    mine = _cancelled(braid).pattern()
    for track in one_track_braids(n, max_phases or n, max_crossings):
        theirs = _cancelled(track.braid()).pattern()
        if mine == theirs:  # fingerprints first, the search only if they agree
            return track
    return None
