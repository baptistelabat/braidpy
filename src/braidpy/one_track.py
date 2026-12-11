# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braids whose strands all follow one track: what they are as braid words,
and the shortest period they can have.  See *Braids of one track* in the
documentation, which says what this is for and where it comes from.

- A braid is **uniform** when every strand does what its neighbour did a
  fraction of a period before: one curve, the strands at ``n`` even phases
  along it, as a machine's carriers going round one track evenly spaced.  As
  a word, over a period it is ``αⁿ`` for a braid ``α`` that takes the
  strands round all ``n`` slots in one cycle
  (:func:`~braidpy.pure_braid.cycles`).  The laid rope,
  ``(σ₁σ₂…σₙ₋₁)ⁿ``, and the plait, ``(σ₁σ₂⁻¹)³``, are uniform.
- A braid is **of one track** when its strands follow one closed path but
  not evenly spaced: on a grid of ``N`` even phases (a machine moves in
  steps), ``n`` of the ``N`` strands of a uniform braid ``αᴺ``, the others
  taken out (:meth:`~braidpy.braid.Braid.without_strand`).  Uniform is one
  track with every phase taken.  :class:`Track` holds ``α``, ``N`` and the
  phases taken.

Two strands following one curve pass the same point of it, the second later
by the phases between them.  So the nearest two, ``g`` phases of ``N``
apart, need ``g·P/N`` of height there to keep a diameter ``d`` apart, and
the period is at least ``P ≥ N·d/g``, whatever the width
(:meth:`Track.minimum_period`); for a uniform braid, ``P ≥ n·d``, as
:func:`braidpy.symmetric_braid.minimum_period` says for the plait.

A braid is uniform, as braidpy compares braids, exactly when its repeating
unit takes the strands round one cycle (:func:`uniform_root`): a pattern
(:class:`~braidpy.braid_pattern.BraidPattern`) keeps the cycles of its unit,
and a power of a permutation is one cycle only if the permutation is.  So it
is told from the word, with no search.  Its crossings that cancel are taken
out first, round the word too (:func:`_cancelled`): ``σ₁⁻¹σ₁σ₁σ₁`` is
``σ₁σ₁``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from braidpy.braid import Braid
from braidpy.pure_braid import cycles, repeating_unit
from braidpy.shortening import free_reduced

__all__ = ["Track", "is_uniform", "uniform_root"]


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
    taken = set(phases)
    gone = sorted((slots[k] for k in range(n) if k not in taken), reverse=True)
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
