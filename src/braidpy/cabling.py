# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Cabling: a braid whose strands are each a bundle, a braid inside each.

A plait of three made with every strand doubled is a plait of six: each
strand of the plait has become a pair, carried along flat as a ribbon.  The
pairs may lie side by side, laid, or twist round each other, or each be a
braid of its own; and a strand may become three, or more, or stay one.
Braid theory calls this **cabling**: the braid of the bundles is the
*outer* braid (the *tubular braid*), what runs inside each bundle its
*inner* braid (an *interior braid*), and the braid they make, of all the
strands, is written as one braid plugged into the strands of another::

    β ∘ (β₁, …, βₙ)

β, of n strands, the outer braid; βᵢ, of kᵢ strands, what runs in the
bundle that starts as β's i-th strand; k₁ + … + kₙ strands in all
(:func:`cable`).  Laid, every βᵢ is the trivial braid: the plain cable.
Each crossing σⱼ of β becomes its two bundles crossing, flat: every strand
of one passing every strand of the other, the same way over, kᵢ·kᵢ₊₁
crossings.  Two pairs crossing are four: σ₂σ₁σ₃σ₂.

An inner braid slides along its bundle, through every crossing of the
bundles, to the braid's start or to its end, so the two parts come apart:
here the inner braids are all at the start, then the plain cable.  Slid to
the end, each lands on the bundle its strand reaches, β's permutation
relabelling them.

A braid so made keeps the round curves about its bundles: it is
*reducible* (:meth:`braidpy.braid.Braid.is_reducible`), and the bundles are
those curves (Birman, Lubotzky and McCarthy's canonical reduction system;
González-Meneses and Wiest, *Reducible braids and Garside theory*, for the
outer and inner braids).  :func:`find_cabling` finds them when the bundles
are round where the braid's word starts, as a word made as a cable is.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from itertools import permutations
from typing import Optional

from braidpy.braid import Braid


@dataclass(frozen=True)
class Cabling:
    """A braid as β ∘ (β₁, …, βₙ): ``outer``, of n strands, its bundles'
    braid, and ``inner``, what runs in each bundle, by the strand of
    ``outer`` it starts as.  Found in the braid read from another starting
    point, ``start``: the braid is ``start · β ∘ (β₁, …, βₙ) · start⁻¹``;
    None where it is so as written."""

    outer: Braid
    inner: tuple[Braid, ...]
    start: Braid | None = None

    @property
    def sizes(self) -> tuple[int, ...]:
        """How many strands each bundle has, by the strand it starts as."""
        return tuple(braid.n_strands for braid in self.inner)

    @property
    def laid(self) -> bool:
        """Whether every bundle's strands lie side by side, untwisted."""
        return all(braid.is_trivial() for braid in self.inner)

    @property
    def inside(self) -> str:
        """What runs in the bundles: ``"laid"``, side by side, nothing in
        any; ``"twisted"``, nothing but each bundle turned whole, so many
        half turns (:func:`half_twist_power`); ``"braided"``, anything else."""
        if self.laid:
            return "laid"
        if all(half_twist_power(braid) is not None for braid in self.inner):
            return "twisted"
        return "braided"

    def braid(self) -> Braid:
        """The braid of every strand: :func:`cable` of the two."""
        return cable(self.outer, self.inner)

    def whole(self) -> Braid:
        """The braid it was found in: :meth:`braid`, read from ``start``."""
        made = self.braid()
        return made if self.start is None else self.start * made * self.start.inverse()


def half_twist_power(braid: Braid) -> int | None:
    """The braid as a power of Garside's half twist Δ of all its strands:
    the m with braid = Δᵐ (the other way for m below 0), a pair's σ₁ᵐ, a
    bundle twisted whole; 0 for the trivial braid.  None for any braid that
    is no such power — one with crossings of its own besides its twists, as
    a twist and a plait, is not one.

    Δ crosses every pair of the k strands once, k(k−1)/2 crossings, all one
    way, and crossings' signs add up the same however a braid is written:
    a braid whose signs add up to no whole number of half twists is none;
    one whose do is Δᵐ if it is that braid.
    """
    from braidpy.braid_catalog import garside_half_twist_braid

    k = braid.n_strands
    if k < 2:
        return 0
    crossings_per_half_twist = k * (k - 1) // 2
    exponent_sum = sum(1 if g > 0 else -1 for g in braid.generators if g)
    if exponent_sum % crossings_per_half_twist:
        return None
    m = exponent_sum // crossings_per_half_twist
    half = garside_half_twist_braid(k)
    power = half**m if m >= 0 else half.inverse() ** -m
    return m if braid == power else None


def side_by_side(braids: Sequence[Braid]) -> Braid:
    """Braids next to each other, none crossing another: β₁ ⊗ … ⊗ βₙ, the
    first on the strands at the left."""
    word: list[int] = []
    offset = 0
    for braid in braids:
        word += [g + offset if g > 0 else g - offset for g in braid.generators if g]
        offset += braid.n_strands
    return Braid(word, offset)


def _bundles_crossing(sign: int, at: int, left: int, right: int) -> list[int]:
    """Two neighbouring bundles crossing, flat: ``left`` strands starting
    at slot ``at`` (from 0), and the ``right`` strands after them, every one
    of the left passing every one of the right, over as σ's ``sign`` says.
    The left bundle's last strand goes across first."""
    if sign < 0:
        # The way back of the crossing the other way: its bundles swapped.
        return [-g for g in reversed(_bundles_crossing(1, at, right, left))]
    return [at + left - r + j for r in range(left) for j in range(right)]


def cable(outer: Braid, inner: Sequence[Braid] | Braid | int) -> Braid:
    """β ∘ (β₁, …, βₙ): every strand of ``outer`` made a bundle, with a
    braid inside it.

    Args:
        outer: β, the bundles' braid.
        inner: What runs in each bundle, by the strand of ``outer`` it
            starts as: a braid for each; one braid, alike in all; or a
            number of strands, laid side by side in all.

    Returns:
        The braid of every strand: the inner braids at its start, then each
        crossing of ``outer`` as its two bundles crossing.

    Raises:
        ValueError: If there is not one inner braid for each strand.
    """
    n = outer.n_strands
    if isinstance(inner, int):
        inner = Braid([], inner)
    if isinstance(inner, Braid):
        inner = [inner] * n
    if len(inner) != n:
        raise ValueError(f"{len(inner)} inner braids for {n} strands: give one each.")
    sizes = [braid.n_strands for braid in inner]
    word = list(side_by_side(inner).generators)
    for g in outer.generators:
        if not g:
            continue
        slot = abs(g) - 1
        word += _bundles_crossing(
            1 if g > 0 else -1, sum(sizes[:slot]), *sizes[slot : slot + 2]
        )
        sizes[slot], sizes[slot + 1] = sizes[slot + 1], sizes[slot]
    return Braid(word, sum(sizes))


def cable_each(outer: Braid, inner: Sequence[Braid], times: int) -> Braid:
    """``outer`` cabled and made ``times`` times over, each bundle's inner
    braid made once each time, at the start of it: a twisted pair twisting
    as the braid goes, rather than all at one end
    (``cable(outer ** times, ...)``, the same braid, its inner braids slid).

    Bundles unlike change places as ``outer`` takes their strands round, so
    each time the inner braids go where their bundles have gone.

    Args:
        outer: β, the bundles' braid, made once.
        inner: What runs in each bundle, by the strand of ``outer`` it
            starts as: one braid each.
        times: How many times over.

    Returns:
        The braid of every strand.
    """
    if len(inner) != outer.n_strands:
        raise ValueError(
            f"{len(inner)} inner braids for {outer.n_strands} strands: give one each."
        )
    now = list(inner)  # by position, as each time begins
    word: list[int] = []
    for _ in range(times):
        word += cable(outer, now).generators
        now = slid_to_end(outer, now)
    return Braid(word, sum(b.n_strands for b in inner))


def slid_to_end(outer: Braid, inner: Sequence[Braid]) -> list[Braid]:
    """Inner braids, by the strand of ``outer`` each bundle starts as, slid
    along their bundles to its end: by the place each bundle ends at.

    ``β ∘ (β₁, …, βₙ) = β ∘ (1, …, 1) · (γ₁ ⊗ … ⊗ γₙ)``, the γ these.
    """
    order = outer.perm()  # order[p]: the strand that ends at place p, from 1
    return [inner[order[place] - 1] for place in range(outer.n_strands)]


def _only(braid: Braid, kept: Sequence[int]) -> Braid:
    """The braid of the strands ``kept`` alone (numbered from 1 by where
    they start), the others taken out."""
    for strand in range(braid.n_strands, 0, -1):
        if strand not in kept:
            braid = braid.without_strand(strand)
    return braid


def find_cabling(
    braid: Braid,
    sizes: Optional[Sequence[int]] = None,
    conjugates: bool = False,
    limit: int | None = 200,
) -> Cabling | None:
    """The braid as β ∘ (β₁, …, βₙ), its bundles of strands neighbours
    where its word starts, or, asked, where it starts elsewhere.

    Every bundle's first strand alone makes the outer braid; the braid with
    that cabled out of it must then leave each bundle to itself, its inner
    braids side by side.

    A braid cabled so is also cabled more finely, a bundle's neighbours
    taken as bundles of one: the fewest bundles are given, alike if they
    can be.

    Its bundles' strands may be apart where the word starts, and come
    together read from another point: a conjugate of the braid, the same
    braid made from elsewhere.  A braid repeated is tried from each point of
    its repeat, cheaply.  With ``conjugates``, every braid of its super
    summit set is tried, from the round curves each keeps (Benardete,
    Gutiérrez and Nitecki: a reducible braid has such a conjugate there,
    :meth:`braidpy.braid.Braid.is_reducible`) — exponential at worst, and so
    up to ``limit`` braids.  The cabling found elsewhere says where it
    starts (:attr:`Cabling.start`).

    Args:
        braid: The braid.
        sizes: How many strands each bundle has, left to right, as the word
            starts; if not given, every way of grouping its strands is
            tried, the fewest bundles first — up to
            :data:`MOST_STRANDS_GROUPED` strands; past them, only bundles
            all alike.
        conjugates: Whether to look in the braid's super summit set too.
        limit: The most braids of the super summit set to look through;
            None for no limit.

    Returns:
        Its cabling, with the fewest bundles found; None if it is none with
        bundles of more than one strand and more than one bundle.

    Raises:
        braidpy.conjugacy.SuperSummitSetTooLarge: With ``conjugates``, if
            the super summit set has more than ``limit`` braids.
    """
    if sizes is not None:
        return _cabled_as(braid, list(sizes))
    best = _as_written(braid)
    for start, read, grouping in _lined_up(braid):
        if best is None or len(grouping) < len(best.inner):
            best = _fewer(best, _cabled_as(read, grouping), start)
    if conjugates and (best is None or len(best.inner) > 2):
        found = _in_summit(braid, best, limit)
        if found is not best and found is not None:
            best = _tidied(braid, found)
    return best


#: The most crossings of a start :func:`_tidied` tries in place of the
#: long one the super summit set gives.
MOST_START_CROSSINGS = 2


def _tidied(braid: Braid, found: Cabling) -> Cabling:
    """The cabling found among the conjugates, read instead from a start of
    a crossing or two if one shows as many bundles side by side
    (:data:`MOST_START_CROSSINGS`): the super summit set's own conjugator
    is long, crossings that only go round the braid and back."""
    n = braid.n_strands
    # Its bundles' sizes in any order: read from elsewhere, they may stand
    # in another.
    sizes = [list(p) for p in sorted(set(permutations(found.sizes)))]
    letters = [g for i in range(1, n) for g in (i, -i)]
    words: list[list[int]] = [[]]
    for _ in range(MOST_START_CROSSINGS):
        words = [w + [g] for w in words for g in letters if not w or w[-1] != -g]
        for word in words:
            start = Braid(word, n)
            read = start.inverse() * braid * start
            ends = read.perm()
            crossed = _pair_crossings(read)
            for grouping in sizes:
                if not (
                    _ends_together(ends, grouping) and _crossed_alike(crossed, grouping)
                ):
                    continue
                again = _cabled_as(read, grouping)
                if again is not None:
                    return replace(again, start=start)
    return found


def _as_written(braid: Braid) -> Cabling | None:
    """The cabling with the fewest bundles, neighbours where the word
    starts."""
    ends = braid.perm()
    crossed = _pair_crossings(braid)
    for grouping in _groupings(braid.n_strands):
        if _ends_together(ends, grouping) and _crossed_alike(crossed, grouping):
            found = _cabled_as(braid, grouping)
            if found is not None:
                return found
    return None


def _pair_crossings(braid: Braid) -> list[list[int]]:
    """How many times each two strands cross, signs added, the strands by
    where they start: one pass over the word."""
    n = braid.n_strands
    crossed = [[0] * n for _ in range(n)]
    at = list(range(n))  # at[slot]: the strand there
    for g in braid.generators:
        if not g:
            continue
        slot = abs(g) - 1
        a, b = at[slot], at[slot + 1]
        sign = 1 if g > 0 else -1
        crossed[a][b] += sign
        crossed[b][a] += sign
        at[slot], at[slot + 1] = b, a
    return crossed


def _crossed_alike(crossed: list[list[int]], sizes: Sequence[int]) -> bool:
    """Whether every strand of each bundle crosses every strand of each
    other bundle as often, as a cable's do: each crossing of two bundles
    crosses every pair of their strands once, the same way, and nothing
    inside a bundle crosses another's.  Cheap, and needed: a grouping
    failing it is no cabling, and is not asked further."""
    starts = [sum(sizes[:t]) for t in range(len(sizes))]
    bundles = [range(s, s + k) for s, k in zip(starts, sizes, strict=True)]
    for i, one in enumerate(bundles):
        for other in bundles[i + 1 :]:
            if len({crossed[a][b] for a in one for b in other}) > 1:
                return False
    return True


def _fewer(best: Cabling | None, found: Cabling | None, start: Braid) -> Cabling | None:
    """``found``, read from ``start``, if it has fewer bundles than
    ``best``."""
    if found is None or (best is not None and len(found.inner) >= len(best.inner)):
        return best
    return replace(found, start=start)


def _alike(crossed: list[list[int]]) -> list[set[int]]:
    """The strands that may be one bundle: each with those that cross every
    other strand as often as it does (:func:`_crossed_alike`), strands by
    where they start."""
    n = len(crossed)
    classes: list[set[int]] = []
    for a in range(n):
        for found in classes:
            b = next(iter(found))
            if all(crossed[a][x] == crossed[b][x] for x in range(n) if x not in (a, b)):
                found.add(a)
                break
        else:
            classes.append({a})
    return classes


def _lined_up(braid: Braid) -> list[tuple[Braid, Braid, list[int]]]:
    """Where in its word the braid could start for its bundles to be
    neighbours: the strands that may be one bundle (:func:`_alike`) side by
    side there, each such point once, but the word's own start.  For each,
    ``(p, q p, sizes)``, the word ``p q`` read from after ``p`` — the braid
    is ``p · q p · p⁻¹`` — and its bundles' sizes as they then stand.

    One pass over the word, rather than a cabling sought from every point.
    """
    n = braid.n_strands
    classes = [c for c in _alike(_pair_crossings(braid)) if len(c) > 1]
    if not classes:
        return []
    word = [g for g in braid.generators if g]
    at = list(range(n))  # at[slot]: the strand there
    found = []
    seen: set[tuple[int, ...]] = set()
    for k, g in enumerate(word):
        slot = abs(g) - 1
        at[slot], at[slot + 1] = at[slot + 1], at[slot]
        place = {strand: s for s, strand in enumerate(at)}
        if not all(
            max(place[x] for x in c) - min(place[x] for x in c) == len(c) - 1
            for c in classes
        ):
            continue
        sizes: list[int] = []
        s = 0
        while s < n:
            mine = next((c for c in classes if at[s] in c), {at[s]})
            sizes.append(len(mine))
            s += len(mine)
        key = tuple(sizes)
        if k + 1 == len(word) or key in seen:
            continue
        seen.add(key)
        done = word[: k + 1]
        found.append((Braid(done, n), Braid(word[k + 1 :] + done, n), sizes))
    return found


def _in_summit(braid: Braid, best: Cabling | None, limit: int | None) -> Cabling | None:
    """The cabling with the fewest bundles among the braid's conjugates in
    its super summit set, from the round curves each keeps: bundles of
    neighbours that stay side by side through ``Δ^p`` and every factor and
    come back as the same bundles, each where it began or where another
    did (:func:`_kept_round`), as an outer braid that is not pure moves
    them."""
    from braidpy.conjugacy import _word, summit_conjugators

    n = braid.n_strands
    for (twists, factors), start in summit_conjugators(braid, limit).items():
        blocks = [
            (first, last)
            for first in range(n - 1)
            for last in range(first + 1, n)
            if not (first == 0 and last == n - 1)
            and _kept_round([last - first + 1], twists, factors, n, first)
        ]
        read: Braid | None = None
        for grouping in _block_groupings(blocks, n):
            if best is not None and len(grouping) >= len(best.inner):
                break
            if not _kept_round(grouping, twists, factors, n):
                continue
            if read is None:
                read = Braid(_word((twists, factors), n), n)
                crossed = _pair_crossings(read)
            if not _crossed_alike(crossed, grouping):
                continue
            best = _fewer(best, _cabled_as(read, grouping), start)
        if best is not None and len(best.inner) == 2:
            break
    return best


def _kept_round(
    sizes: Sequence[int],
    twists: int,
    factors: Sequence[Sequence[int]],
    n: int,
    first: int | None = None,
) -> bool:
    """Whether ``Δ^twists · A_1 ⋯ A_r`` keeps the round curves round the
    bundles of these sizes (neighbours, from the left, or from strand
    ``first`` for one bundle alone) round: followed through ``Δ`` and each
    factor ``A_k`` (``A_k[j]``, where position j ends), each bundle's
    strands stay side by side, and, for a whole grouping, the bundles end
    where the bundles began, in whatever order."""
    at = 0 if first is None else first
    starts = [at + sum(sizes[:t]) for t in range(len(sizes))]
    bundles = [frozenset(range(s, s + k)) for s, k in zip(starts, sizes, strict=True)]
    now = [frozenset(n - 1 - s for s in b) for b in bundles] if twists % 2 else bundles
    for a in factors:
        now = [frozenset(a[s] for s in b) for b in now]
        if any(max(b) - min(b) != len(b) - 1 for b in now):
            return False
    return first is not None or set(now) == set(bundles)


def _block_groupings(blocks: list[tuple[int, int]], n: int) -> list[list[int]]:
    """Ways of grouping n strands into bundles each one of ``blocks``
    (first and last strand, from 0) or a strand alone, the bundles apart:
    the fewest bundles first."""
    found: set[tuple[int, ...]] = set()

    def grow(at: int, sizes: tuple[int, ...]) -> None:
        if at == n:
            found.add(sizes)
            return
        grow(at + 1, sizes + (1,))
        for first, last in blocks:
            if first == at:
                grow(last + 1, sizes + (last - first + 1,))

    grow(0, ())
    return sorted(
        (list(s) for s in found if 1 < len(s) < n),
        key=lambda s: (len(s), s),
    )


#: The most strands whose every grouping into bundles :func:`find_cabling`
#: tries, 2ⁿ⁻¹ of them: past it, only bundles all alike.
MOST_STRANDS_GROUPED = 8


def _groupings(n: int) -> list[list[int]]:
    """Ways of grouping n strands into neighbouring bundles, of two at
    least and none of all: the fewest bundles first, and of as many, those
    all alike first."""
    alike = [[k] * (n // k) for k in range(n - 1, 1, -1) if n % k == 0]
    if n > MOST_STRANDS_GROUPED:
        return alike
    every = []
    for cuts in range(1 << (n - 1)):
        sizes, size = [], 1
        for bit in range(n - 1):
            if cuts >> bit & 1:
                sizes.append(size)
                size = 1
            else:
                size += 1
        sizes.append(size)
        if 1 < len(sizes) < n:
            every.append(sizes)
    return sorted(every, key=lambda s: (len(s), s not in alike))


def _ends_together(ends: Sequence[int], sizes: Sequence[int]) -> bool:
    """Whether each bundle's strands end side by side, as a cable's do:
    ``ends[i]``, where strand i + 1 ends, from 1."""
    start = 0
    for size in sizes:
        landed = [ends[s] for s in range(start, start + size)]
        if max(landed) - min(landed) != size - 1:
            return False
        start += size
    return True


def _cabled_as(braid: Braid, sizes: list[int]) -> Cabling | None:
    """The braid's cabling with bundles of these sizes, or None."""
    if sum(sizes) != braid.n_strands:
        raise ValueError(
            f"Bundles of {sum(sizes)} strands in all for a braid of {braid.n_strands}."
        )
    if len(sizes) < 2 or max(sizes) < 2:
        return None
    starts = [sum(sizes[:t]) for t in range(len(sizes))]
    outer = _only(braid, [s + 1 for s in starts])
    laid = [Braid([], k) for k in sizes]
    rest = braid * cable(outer, laid).inverse()
    inner = tuple(
        _only(rest, list(range(start + 1, start + size + 1)))
        for start, size in zip(starts, sizes, strict=True)
    )
    laid_inner = side_by_side(inner)
    if _burau_differs(rest, laid_inner) or rest != laid_inner:
        return None
    # As short as they go: a pair turned over and back is no twist at all.
    return Cabling(outer, tuple(_short(braid) for braid in inner))


#: Where the Burau matrices :func:`_burau_differs` compares are taken: any
#: integer but 0, 1 and multiples of the prime.
BURAU_AT = 3


def _burau_differs(one: Braid, other: Braid) -> bool:
    """Whether the two braids' Burau matrices differ, so that they are
    surely different braids: cheap, before comparing them exactly."""
    import numpy as np

    from braidpy.properties import burau_matrix_mod

    return not np.array_equal(
        burau_matrix_mod(one, BURAU_AT), burau_matrix_mod(other, BURAU_AT)
    )


def _short(braid: Braid) -> Braid:
    """The braid in as few crossings as found
    (:func:`braidpy.shortening.shortened`), none if it is trivial."""
    from braidpy.shortening import shortened

    return Braid([], braid.n_strands) if braid.is_trivial() else shortened(braid)
