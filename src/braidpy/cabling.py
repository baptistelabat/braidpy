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
from dataclasses import dataclass
from typing import Optional

from braidpy.braid import Braid


@dataclass(frozen=True)
class Cabling:
    """A braid as β ∘ (β₁, …, βₙ): ``outer``, of n strands, its bundles'
    braid, and ``inner``, what runs in each bundle, by the strand of
    ``outer`` it starts as."""

    outer: Braid
    inner: tuple[Braid, ...]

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


def find_cabling(braid: Braid, sizes: Optional[Sequence[int]] = None) -> Cabling | None:
    """The braid as β ∘ (β₁, …, βₙ), its bundles of strands neighbours
    where its word starts.

    Every bundle's first strand alone makes the outer braid; the braid with
    that cabled out of it must then leave each bundle to itself, its inner
    braids side by side.

    A braid cabled so is also cabled more finely, a bundle's neighbours
    taken as bundles of one: the fewest bundles are given, alike if they
    can be.

    Args:
        braid: The braid.
        sizes: How many strands each bundle has, left to right; if not
            given, every way of grouping its strands is tried, the fewest
            bundles first — up to :data:`MOST_STRANDS_GROUPED` strands; past
            them, only bundles all alike.

    Returns:
        Its cabling; None if it is none with bundles of more than one strand
        and more than one bundle.
    """
    if sizes is not None:
        return _cabled_as(braid, list(sizes))
    ends = braid.perm()
    for grouping in _groupings(braid.n_strands):
        if _ends_together(ends, grouping):
            found = _cabled_as(braid, grouping)
            if found is not None:
                return found
    return None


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
    if rest != side_by_side(inner):
        return None
    # As short as they go: a pair turned over and back is no twist at all.
    return Cabling(outer, tuple(_short(braid) for braid in inner))


def _short(braid: Braid) -> Braid:
    """The braid in as few crossings as found
    (:func:`braidpy.shortening.shortened`), none if it is trivial."""
    from braidpy.shortening import shortened

    return Braid([], braid.n_strands) if braid.is_trivial() else shortened(braid)
