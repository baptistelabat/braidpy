# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid read from any starting point: a conjugacy class.

``σ₁σ₂`` and ``σ₂σ₁`` are two braids and one class, the one read from the
other's second crossing; ``w`` and ``w w`` are two classes, which a pattern
(:class:`~braidpy.braid_pattern.BraidPattern`) takes for one.  So a pattern is
the class of the braid brought home (:func:`~braidpy.similarity.home`), and a
class is the finer thing: nothing is ignored but where the braid is read from.

Classes do not multiply — ``[a][b]`` depends on which braids stand for them —
but some of what braids do goes through to them, and is given here: the
inverse, the mirror image, powers (:meth:`ConjugacyClass.__pow__`) and roots
(:meth:`ConjugacyClass.root`, unique up to conjugacy: González-Meneses 2003).
What is the same through a class is what a braid's conjugates share: the
permutation's cycle type, the writhe, the infimum and supremum of the summit
set, the closure, the Nielsen–Thurston type.  :meth:`ConjugacyClass.circuit`
gives the class's sliding circuit set, a canonical piece of it.
"""

from __future__ import annotations

import sys
import types
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from braidpy.braid import Braid
    from braidpy.braid_pattern import BraidPattern
    from braidpy.closed_braid import ClosedBraid

__all__ = ["ConjugacyClass"]


def _cycle_type(permutation: list[int]) -> tuple[int, ...]:
    """The lengths of a permutation's cycles, longest first; the permutation
    as :meth:`~braidpy.braid.Braid.perm` gives it, its places from 1."""
    seen: set[int] = set()
    lengths = []
    for start in range(len(permutation)):
        length = 0
        at = start
        while at not in seen:
            seen.add(at)
            at = permutation[at] - 1
            length += 1
        if length:
            lengths.append(length)
    return tuple(sorted(lengths, reverse=True))


@dataclass(frozen=True, eq=False)
class ConjugacyClass:
    """A braid and all its conjugates ``c⁻¹ b c``: the same braid read from
    another starting point, on as many strands.

    Two classes are equal when their braids are conjugate
    (:func:`~braidpy.conjugacy.are_conjugate`): proven so, or proven not.
    Where the search would be too long
    (:class:`~braidpy.conjugacy.SuperSummitSetTooLarge`) they are equal when
    :meth:`key` is, which proves only that they differ; :meth:`proven` says
    which.  A class hashes by its :meth:`key`, which two equal classes share.

    Args:
        braid: Any braid of the class.
    """

    braid: Braid
    _key: tuple[Any, ...] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        from braidpy.conjugacy import summit_values

        braid = self.braid
        infimum, supremum = summit_values(braid)
        object.__setattr__(
            self,
            "_key",
            (
                braid.n_strands,
                braid.writhe(),
                _cycle_type(list(braid.perm())),
                infimum,
                supremum,
            ),
        )

    def key(self) -> tuple[Any, ...]:
        """What two equal classes share, exactly and cheaply: the strands,
        the writhe, the cycle type of the permutation, and the summit set's
        infimum and supremum (:func:`~braidpy.conjugacy.summit_values`)."""
        return self._key

    def proven(self, other: ConjugacyClass) -> bool | None:
        """Whether two classes are the same, proven; None if the search for it
        would be too long."""
        from braidpy.conjugacy import SuperSummitSetTooLarge, are_conjugate

        if self._key != other._key:
            return False
        try:
            return are_conjugate(self.braid, other.braid)
        except SuperSummitSetTooLarge:
            return None

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ConjugacyClass):
            return NotImplemented
        proven = self.proven(other)
        return self._key == other._key if proven is None else proven

    def __hash__(self) -> int:
        return hash(self._key)

    @property
    def n_strands(self) -> int:
        """The strands of every braid of the class."""
        return self.braid.n_strands

    def inverse(self) -> ConjugacyClass:
        """The class of the inverses: the mirror image across the braid's
        length."""
        return ConjugacyClass(self.braid.inverse())

    def mirror(self) -> ConjugacyClass:
        """The class of the mirror images across the braid's width
        (:meth:`~braidpy.braid.Braid.flip`): strands taken right to left,
        each crossing the other way round."""
        return ConjugacyClass(self.braid.flip())

    def __pow__(self, k: int) -> ConjugacyClass:
        """The class of the ``k``-th powers: ``[b]ᵏ = [bᵏ]``, whichever braid
        stands for the class."""
        return ConjugacyClass(self.braid**k)

    def root(self, k: int, limit: int | None = 10000) -> ConjugacyClass | None:
        """The class of a ``k``-th root, or None if the braid has none.  The
        class is the same whichever root is found: roots of one ``k`` are all
        conjugate (González-Meneses).

        Raises:
            braidpy.conjugacy.SuperSummitSetTooLarge: if it cannot tell within
                ``limit`` braids.
        """
        from braidpy.conjugacy import braid_root

        root = braid_root(self.braid, k, limit)
        return None if root is None else ConjugacyClass(root)

    def circuit(self, limit: int | None = 10000) -> list[Braid]:
        """The class's sliding circuit set: braids of it, each in the form of
        its left normal form, the same whichever braid stands for the class
        (:func:`~braidpy.conjugacy.sliding_circuit_set`).

        Raises:
            braidpy.conjugacy.SuperSummitSetTooLarge: if it has more than
                ``limit`` braids.
        """
        from braidpy.braid import Braid
        from braidpy.conjugacy import _word, sliding_circuit_set

        n = self.n_strands
        forms = sorted(sliding_circuit_set(self.braid, limit))
        return [Braid(tuple(_word(form, n)), n) for form in forms]

    def pattern(self) -> BraidPattern:
        """The pattern of the braid: the class where repeats are ignored."""
        return self.braid.pattern()

    def closed(self) -> ClosedBraid:
        """The class closed, each strand's end tied to its start: every braid
        of it closes into the same link (Markov)."""
        return self.braid.closed()


class _CallableModule(types.ModuleType):
    """This module answering as the function it displaced: ``conjugacy_class``
    listed a few conjugates, and is :func:`braidpy.properties.conjugates`
    now.  Once this module is imported it is what ``braidpy.conjugacy_class``
    names, so calling it must still work, warning, for the release that
    renames the function and one more (:mod:`braidpy._renamed`)."""

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        from braidpy._renamed import _warn
        from braidpy.properties import conjugates

        _warn("braidpy.conjugacy_class()", "braidpy.conjugates()")
        return conjugates(*args, **kwargs)


sys.modules[__name__].__class__ = _CallableModule
