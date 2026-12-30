# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Round curves: which strands of a reducible braid run together as a tube.

The strands of a braid are punctures of a disk, in a row.  A *round curve* is
a circle about some of them in a row, two at least and all but one at most,
leaving the rest outside.  A braid is *reducible* when some such curve is
brought back to itself, up to stretching: the strands inside it run as a
tube, which the braid may twist and take about the others.  A braid that is
neither periodic nor reducible is pseudo-Anosov (Nielsen–Thurston).

Whether a braid keeps *some* curve is not always one of the round ones, but
it is for a conjugate in the sliding circuit set, or the super summit set,
where Benardete, Gutiérrez and Nitecki (1993) and González-Meneses and Wiest
(2011) look for it.  A braid of that set, ``Δ^p · A_1 ⋯ A_r``, keeps the
round curve about strands ``i…j`` when, followed through its half twists and
each factor (:func:`round_curve_path`), the strands stay side by side, and end
where they began (Calvez; Bernadete, Gutiérrez and Nitecki, theorem 5.7).
Caruso's figure 3 (*Une famille de tresses pseudo-anosoviennes…*, 2013)
lists the nine round curves of five strands and follows each so.

:func:`kept_round_curve` finds one, and says which braid it is a round curve
of: the braid read from another starting point, the conjugate.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from braidpy.braid import Braid

__all__ = [
    "RoundCurve",
    "kept_round_curve",
    "round_curve_path",
    "round_curves",
    "round_tubes",
]


def round_curves(n_strands: int) -> list[tuple[int, int]]:
    """Every round curve of a disk with ``n_strands`` punctures, as the
    places of its first and last puncture, counted from 0: two punctures at
    least, and one outside at least.  Caruso's figure 3 is the nine of five.

    Args:
        n_strands: The punctures.

    Returns:
        ``(first, last)`` pairs, the shortest curves first.
    """
    return sorted(
        (
            (first, last)
            for first in range(n_strands - 1)
            for last in range(first + 1, n_strands)
            if not (first == 0 and last == n_strands - 1)
        ),
        key=lambda curve: (curve[1] - curve[0], curve[0]),
    )


def round_curve_path(
    inside: set[int], twists: int, factors: Sequence[Sequence[int]], n_strands: int
) -> list[set[int]]:
    """Where the strands inside a round curve are, before and after each
    part of ``Δ^twists · A_1 ⋯ A_r``: the places they stand at start, after
    the half twists (an odd number turns the places end for end), and after
    each factor (``A_k[j]``, where position j ends).  The curve stays round
    for as long as they are side by side.

    Args:
        inside: The places, from 0, of the strands in the curve.
        twists: The half twists the normal form starts with.
        factors: The permutation braids, each as where every place ends.
        n_strands: The strands.

    Returns:
        The places before the first part, and after each: factors + 2 sets.
    """
    now = {n_strands - 1 - s for s in inside} if twists % 2 else set(inside)
    path = [set(inside), set(now)]
    for factor in factors:
        now = {factor[s] for s in now}
        path.append(set(now))
    return path


def _stays_round(path: list[set[int]], inside: set[int]) -> bool:
    """Whether the strands stay side by side along ``path`` and end where
    they began."""
    return (
        all(max(places) - min(places) == len(places) - 1 for places in path[1:])
        and path[-1] == inside
    )


@dataclass(frozen=True)
class RoundCurve:
    """A round curve a braid keeps, once the braid is read from the right place.

    The curve is about places ``first`` to ``last``, counted from 0, of
    ``conjugate``, which is the braid ``c⁻¹ · braid · c``, ``c`` being
    ``conjugator``: the same braid read from another starting point.  The
    strands in the curve run together as a tube there.

    Attributes:
        first: The place of the first strand in the curve, from 0.
        last: The place of the last strand in it.
        n_strands: The strands of the braid.
        conjugate: The braid, read from where the curve is round.
        conjugator: A braid ``c`` with ``conjugate = c⁻¹ · braid · c``.
    """

    first: int
    last: int
    n_strands: int
    conjugate: Braid
    conjugator: Braid

    @property
    def strands(self) -> list[int]:
        """The places inside the curve, from 0."""
        return list(range(self.first, self.last + 1))

    def tube_form(self) -> tuple[list[int], tuple[int, int]]:
        """The braid written ``c · y · c⁻¹``, ``y`` the conjugate and ``c`` the
        conjugator: the same braid as given, only written otherwise, with a
        stretch in the middle, ``y``, where the curve is round, the strands of
        the tube side by side at places ``first`` to ``last``.

        Returns:
            The word, and the crossings (counted from 0) it has before ``y``
            begins and before ``y`` ends.
        """
        c = [int(g) for g in self.conjugator.generators]
        y = [int(g) for g in self.conjugate.generators]
        back = [int(g) for g in self.conjugator.inverse().generators]
        return c + y + back, (len(c), len(c) + len(y))

    def tube(self) -> list[int]:
        """The strands of the braid as given that run together as the tube,
        by the place each starts at, from 0.

        The curve is round in the conjugate, ``c⁻¹ · braid · c``, whose
        strands are the braid's after ``c⁻¹`` has moved them: the strand that
        stands at place ``q`` where the braid starts is the one that started
        the conjugate at place ``p``, found by following ``c⁻¹``'s crossings.
        The strands in the curve there are those of the braid as given."""
        order = list(range(self.n_strands))
        for generator in self.conjugator.inverse().generators:
            i = abs(generator) - 1
            order[i], order[i + 1] = order[i + 1], order[i]
        return sorted(q for q, p in enumerate(order) if self.first <= p <= self.last)


def kept_round_curve(braid: Braid, limit: int | None = 10000) -> RoundCurve | None:
    """A round curve the braid keeps, found among its conjugates: the super
    summit set while that is short, the sliding circuit set of a braid that
    is not periodic where it is not (:meth:`~braidpy.braid.Braid.is_reducible`).

    Args:
        braid: The braid.
        limit: The most braids of the set to find; None for no limit.

    Returns:
        The curve, the shortest of the first conjugate that keeps one, or
        None if the braid keeps no round curve (periodic braids may still be
        reducible, a full twist turning every curve and back, and are looked
        at the same way).

    Raises:
        braidpy.conjugacy.SuperSummitSetTooLarge: If it cannot tell within
            ``limit`` braids.
    """
    from braidpy.braid import Braid
    from braidpy.conjugacy import (
        SuperSummitSetTooLarge,
        sliding_circuit_conjugators,
        summit_conjugators,
    )
    from braidpy.garside_canonical_form import artin_left_normal_form, normal_form_word

    n = braid.n_strands
    # First the braid as it is and as read from each of its crossings, whose
    # conjugator is the word before them, the shortest there can be: a braid
    # often keeps a round curve as written, or after a few crossings.
    word = [int(g) for g in braid.generators]
    for start in range(len(word) or 1):
        read = word[start:] + word[:start]
        twists, factors = artin_left_normal_form(read, n)
        found = _round_curve_of(twists, factors, n)
        if found is not None:
            return RoundCurve(
                *found, n, Braid(tuple(read), n), Braid(tuple(word[:start]), n)
            )
    try:
        conjugates = summit_conjugators(braid, limit)
    except SuperSummitSetTooLarge:
        if braid.is_periodic():
            raise
        conjugates = sliding_circuit_conjugators(braid, limit)
    for (twists, factors), conjugator in conjugates.items():
        found = _round_curve_of(twists, factors, n)
        if found is not None:
            # The conjugate as its left normal form writes it: c⁻¹ b c as a
            # product is far longer, the same braid.
            conjugate = Braid(tuple(normal_form_word((twists, factors), n)), n)
            return RoundCurve(*found, n, conjugate, conjugator)
    return None


def round_tubes(braid: Braid, limit: int | None = 10000) -> list[RoundCurve]:
    """Every tube of a braid that can be found: each set of strands that runs
    together as a tube, with the way of reading the braid that makes the curve
    round round them: as it is, and from each conjugate of the super summit
    set (the sliding circuit set where that is too large, of a braid that is
    not periodic).

    A tube is told once, with the shortest conjugator found; and the result is
    of the braid, not of the word it is written in, but for a tube the braid
    keeps as it is written, whose conjugator is none and whose stretch is the
    whole word.  So a braid written to show one tube (:meth:`RoundCurve.tube_form`)
    has the same tubes, in the same order.

    Args:
        braid: The braid.
        limit: The most braids of the set to find; None for no limit.

    Returns:
        The tubes, the fewest strands first, then by which strands.

    Raises:
        braidpy.conjugacy.SuperSummitSetTooLarge: If it cannot tell within
            ``limit`` braids.
    """
    from braidpy.braid import Braid
    from braidpy.conjugacy import (
        SuperSummitSetTooLarge,
        sliding_circuit_conjugators,
        summit_conjugators,
    )
    from braidpy.garside_canonical_form import artin_left_normal_form, normal_form_word
    from braidpy.handles_reduction import HandleReductionMode, dehornoy_reduce_core

    n = braid.n_strands
    found: dict[tuple[int, ...], RoundCurve] = {}

    def offer(twists, factors, conjugate: Braid, conjugator: Braid) -> None:
        for first, last in _round_curves_of(twists, factors, n):
            curve = RoundCurve(first, last, n, conjugate, conjugator)
            key = tuple(curve.tube())
            best = found.get(key)
            if best is None or len(conjugator.generators) < len(
                best.conjugator.generators
            ):
                found[key] = curve

    twists, factors = artin_left_normal_form(braid.generators, n)
    offer(twists, factors, braid, Braid((), n))
    try:
        conjugates = summit_conjugators(braid, limit)
    except SuperSummitSetTooLarge:
        if braid.is_periodic():
            raise
        conjugates = sliding_circuit_conjugators(braid, limit)
    for (twists, factors), conjugator in conjugates.items():
        # The conjugator is a long word of cycling and decycling: the same
        # braid, with its handles taken away, is shorter.
        reduced = dehornoy_reduce_core(
            list(conjugator.generators), HandleReductionMode.FULL
        )
        shorter = Braid(tuple(int(g) for g in reduced.generators), n)
        conjugate = Braid(tuple(normal_form_word((twists, factors), n)), n)
        offer(twists, factors, conjugate, shorter)
    return sorted(found.values(), key=lambda curve: (len(curve.tube()), curve.tube()))


def _round_curves_of(
    twists: int, factors: Sequence[Sequence[int]], n_strands: int
) -> list[tuple[int, int]]:
    """Every round curve ``Δ^twists · A_1 ⋯ A_r`` keeps, shortest first."""
    kept = []
    for first, last in round_curves(n_strands):
        inside = set(range(first, last + 1))
        if _stays_round(round_curve_path(inside, twists, factors, n_strands), inside):
            kept.append((first, last))
    return kept


def _round_curve_of(
    twists: int, factors: Sequence[Sequence[int]], n_strands: int
) -> tuple[int, int] | None:
    """The first round curve, shortest first, that ``Δ^twists · A_1 ⋯ A_r``
    keeps, as its first and last place, or None."""
    for first, last in round_curves(n_strands):
        inside = set(range(first, last + 1))
        if _stays_round(round_curve_path(inside, twists, factors, n_strands), inside):
            return first, last
    return None
