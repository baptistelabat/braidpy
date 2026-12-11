# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Pure braids: the ones that leave every strand where it started.

A braid is *pure* when its word returns every strand to the slot it set out
from — when the permutation it performs is the identity.  The pure braids
form a subgroup, the kernel of the map from the braid group to the symmetric
group, and are sometimes called the coloured braid group, since each strand
can then be given a colour that survives composition.

Purity is also what decides whether a braid has a shape that repeats.  A
strand of a pure braid comes back to where it began, so its path closes and
can be described periodically; a strand of an impure one ends somewhere else
and has no period of its own until the word is repeated enough times to
bring it home.  :func:`closing_repeats` says how many, from the strands'
:func:`cycles`.
"""

from collections.abc import Sequence
from functools import reduce
from math import lcm
from typing import TypeVar

from braidpy.braid import Braid

# Whatever a sequence repeats (repeating_unit).
T = TypeVar("T")


def permutation(braid: Braid) -> list[int]:
    """Where each strand ends up, as a slot per strand.

    Args:
        braid: The braid.

    Returns:
        ``slot[s]`` — the slot strand ``s`` finishes in, having started in
        slot ``s``.
    """
    return braid.slot_history()[-1]


def is_pure(braid: Braid) -> bool:
    """Whether the braid returns every strand to the slot it started in.

    Args:
        braid: The braid.

    Returns:
        True if its permutation is the identity.
    """
    n_strands = braid.n_strands or max(abs(g) for g in braid.generators) + 1
    return permutation(braid) == list(range(n_strands))


def cycles(braid: Braid) -> list[list[int]]:
    """The strands' cycles: the slots a strand passes through, braid after
    braid, until it is back where it started.

    Args:
        braid: The braid.

    Returns:
        Each cycle, as the slots in the order the strand visits them.  The
        braid's closure makes one separate piece per cycle.
    """
    slot = permutation(braid)
    seen: set = set()
    found: list[list[int]] = []
    for start in range(len(slot)):
        if start in seen:
            continue
        cycle: list[int] = []
        here = start
        while here not in seen:
            seen.add(here)
            cycle.append(here)
            here = slot[here]
        found.append(cycle)
    return found


def components(braid: Braid) -> int:
    """How many separate pieces the braid's closure makes: its cycles.

    Args:
        braid: The braid.

    Returns:
        1 if every strand passes through every slot before coming home.
    """
    return len(cycles(braid))


def strand_groups(braid: Braid) -> list[list[int]]:
    """The strands in groups that never cross each other: two strands are
    in one group if they cross, or each crosses a third of it, and so on.
    More than one group, the braid is **split**: braids side by side, on
    strands apart, its closure a split link.  A strand that crosses none is
    a group of its own.

    Read off the word, its crossings followed at once by their inverse taken
    out first, ``σ₁σ₁⁻¹σ₃`` being ``σ₃``; a word whose groups meet only
    through crossings some longer rewriting would take out is not seen
    split.

    Args:
        braid: The braid.

    Returns:
        Each group, its strands by the place they start in, from 0, in
        order; the groups by their first strand.
    """
    from braidpy.shortening import free_reduced

    n = braid.n_strands
    group = list(range(n))  # each strand's group, by a strand of it

    def root(strand: int) -> int:
        while group[strand] != strand:
            group[strand] = group[group[strand]]
            strand = group[strand]
        return strand

    at = list(range(n))  # the strand in each place
    for g in free_reduced(braid.generators):
        i = abs(g)
        group[root(at[i - 1])] = root(at[i])
        at[i - 1], at[i] = at[i], at[i - 1]
    found: dict[int, list[int]] = {}
    for strand in range(n):
        found.setdefault(root(strand), []).append(strand)
    return sorted(found.values())


def closing_repeats(braid: Braid, limit: int | None = 1000) -> int | None:
    """How many times a braid must be repeated before it is pure.

    Repeating a braid repeats its permutation, so a strand is home after a
    whole number of turns of its cycle: every strand, after the least common
    multiple of the cycles' lengths.  That is the permutation's order, so a
    closing repeat always exists; the limit is there for a caller who would
    not repeat the braid that often.

    Args:
        braid: The braid.
        limit: The most repeats worth having, or None for no limit.

    Returns:
        The smallest number of repeats that closes it — 1 if it is already
        pure — or None if that is over the limit.
    """
    repeats = reduce(lcm, (len(cycle) for cycle in cycles(braid)), 1)
    return repeats if limit is None or repeats <= limit else None


def repeating_unit(word: Sequence[T]) -> list[T]:
    """The shortest word that, repeated, makes ``word``.

    Args:
        word: Signed Artin generators, or any sequence: the gears a carrier
            track runs round, say.

    Returns:
        The unit: ``word`` itself if it repeats nothing shorter.
    """
    word = list(word)
    for length in range(1, len(word) + 1):
        if len(word) % length == 0 and word[:length] * (len(word) // length) == word:
            return word[:length]
    return word
