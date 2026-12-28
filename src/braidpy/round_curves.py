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

__all__ = ["RoundCurve", "kept_round_curve", "round_curve_path", "round_curves"]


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
        conjugate: The braid, read from where the curve is round, written as
            its left normal form.
        conjugator: A braid ``c`` with ``conjugate = c⁻¹ · braid · c``.
        twists: The half twists the conjugate's normal form starts with.
        factors: Its permutation braids, each as where every place ends.
    """

    first: int
    last: int
    n_strands: int
    conjugate: Braid
    conjugator: Braid
    twists: int
    factors: tuple[tuple[int, ...], ...]

    @property
    def strands(self) -> list[int]:
        """The places inside the curve, from 0."""
        return list(range(self.first, self.last + 1))

    def rings(self) -> list[tuple[int, list[int]]]:
        """The curve followed through the conjugate's normal form, as it can
        be drawn: where it is round, the crossings (counted from 0) in the
        conjugate's word before which the curve stands, and the places it
        goes round there.  It is round before the half twists, after them,
        and after each permutation braid, where one part ends and the next
        begins (:func:`~braidpy.garside_canonical_form.normal_form_marks`).

        Returns:
            ``(crossings before, places)`` for each of these, in order; the
            last is the end of the word.
        """
        from braidpy.garside_canonical_form import normal_form_marks, normal_form_word

        n = self.n_strands
        form = (self.twists, self.factors)
        path = round_curve_path(set(self.strands), self.twists, self.factors, n)
        marks = normal_form_marks(form, n)
        end = len(normal_form_word(form, n))
        half = abs(self.twists)
        # Before the half twists; after them, where the factors begin; after
        # each factor, where the next begins, or the word ends.
        rows = [0, marks[half] if half < len(marks) else end]
        rows += [*marks[half + 1 :], end][: len(self.factors)]
        return [(row, sorted(places)) for row, places in zip(rows, path)]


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
    from braidpy.conjugacy import (
        SuperSummitSetTooLarge,
        sliding_circuit_conjugators,
        summit_conjugators,
    )

    n = braid.n_strands
    try:
        conjugates = summit_conjugators(braid, limit)
    except SuperSummitSetTooLarge:
        if braid.is_periodic():
            raise
        conjugates = sliding_circuit_conjugators(braid, limit)
    for (twists, factors), conjugator in conjugates.items():
        for first, last in round_curves(n):
            inside = set(range(first, last + 1))
            if _stays_round(round_curve_path(inside, twists, factors, n), inside):
                from braidpy.braid import Braid
                from braidpy.garside_canonical_form import normal_form_word

                # The conjugate as its left normal form writes it: c⁻¹ b c as
                # a product is far longer, the same braid.
                conjugate = Braid(tuple(normal_form_word((twists, factors), n)), n)
                return RoundCurve(
                    first, last, n, conjugate, conjugator, twists, tuple(factors)
                )
    return None
