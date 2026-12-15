# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Whether two braids are the same braid however written: a proof, not a
fingerprint.

Two words make the same braid, read from any starting point, when one is a
conjugate of the other: ``b = c⁻¹ a c`` for some braid ``c``.  Fingerprints
(:mod:`braidpy.similarity`) prove braids different but never the same.
This decides it, by Garside's method as Elrifai–Morton and Franco–González-
Meneses made it practical:

- every braid is written once in left normal form, ``Δ^p · A_1 ⋯ A_r``
  (:func:`braidpy.garside_canonical_form.artin_left_normal_form`);
- *cycling* and *decycling* — taking ``A_1`` round to the end, or ``A_r``
  round to the front — are conjugations, and repeated they raise ``p`` and
  lower ``p + r`` as far as any conjugate allows: to the braid's *super
  summit set*, the conjugates with ``p`` greatest and ``p + r`` least;
- that set is finite, and each of its braids leads to the others by
  conjugating with the least permutation braids that keep it there, one for
  each crossing ``σ_i`` (*minimal simple elements*); so it is found whole by
  following them;
- two braids are conjugate exactly when their super summit sets are the
  same, and so when one holds a braid of the other's.

:func:`same_pattern` asks this of two braids' patterns, their
:func:`~braidpy.similarity.home` braids.  Strands numbered from the other
side, ``σ_i`` read as ``σ_{n-i}``, need no asking: that is conjugation by
``Δ``.
The set can be large — exponential in the number of strands at worst —
so the search stops at ``limit`` braids and says it could not tell.

A braid's *roots* are found the same way (:func:`braid_root`,
:func:`largest_root`): ``c`` with ``cᵏ = b``, the unit ``b`` repeats
however ``b`` is written.  A braid's roots of one ``k`` are all conjugate
(González-Meneses, *The nth root of a braid is unique up to conjugacy*,
2003), so one is looked for in its own super summit set; there its half
twists in front and its length are ``b``'s summit ones divided by ``k``,
rounded down and up (Lee–Lee: a braid's summit inf and sup are its stable
ones rounded so), and its crossings ``b``'s divided by ``k``.  That leaves
finitely many left normal forms, each tried: a root is found if there is
one, and none said to be only once all have been.

A permutation braid is kept as in
:mod:`braidpy.garside_canonical_form`: a tuple ``p``, ``p[j]`` the place
strand ``j`` ends at; a product is read left to right.
"""

from __future__ import annotations

from collections import Counter, deque
from itertools import permutations
from math import gcd

from braidpy.braid import Braid
from braidpy.garside_canonical_form import (
    Permutation,
    _compose,
    _delta,
    _flip,
    _inverse,
    _swap,
    _weighted,
    artin_left_normal_form,
    left_weighted,
    normal_form_word,
    permutation_word,
)

__all__ = [
    "NormalForm",
    "SuperSummitSetTooLarge",
    "are_conjugate",
    "braid_root",
    "largest_root",
    "same_braid",
    "same_pattern",
    "summit_conjugators",
    "super_summit_set",
]

# A braid in left normal form: half twists in front, then the factors.
NormalForm = tuple[int, tuple[Permutation, ...]]


class SuperSummitSetTooLarge(Exception):
    """The super summit set has more braids than the search was let find."""


def _normal_form(braid: Braid) -> NormalForm:
    """The braid's left normal form, ``Δ^p A_1 … A_r``."""
    return artin_left_normal_form(braid.generators, braid.n_strands)


def _turned(a: Permutation, p: int) -> Permutation:
    """Conjugated by Δ^p: Δ^p a = τ^p(a) Δ^p."""
    return _flip(a) if p % 2 else a


def _word(x: NormalForm, n: int) -> list[int]:
    """A normal form written out as a braid word on ``n`` strands."""
    return normal_form_word(x, n)


def _inverse_form(x: NormalForm, n: int) -> NormalForm:
    """The normal form of the inverse: the word read backwards, each
    crossing the other way."""
    return artin_left_normal_form([-g for g in reversed(_word(x, n))], n)


def _conjugated(x: NormalForm, u: Permutation) -> NormalForm:
    """``u⁻¹ x u`` for a permutation braid ``u``.

    ``u⁻¹ = Δ⁻¹ (Δ u⁻¹)``, and the Δ⁻¹ goes to the front through Δ^p.
    """
    p, factors = x
    first = _turned(_compose(_delta(len(u)), _inverse(u)), p)
    return left_weighted(p - 1, (first, *factors, u))


# A conjugating braid, as a word: ``y = c⁻¹ x c`` with ``c`` this.
Conjugator = list[int]


def _cycled(x: NormalForm) -> tuple[NormalForm, Conjugator]:
    """``A_1`` taken round to the end: conjugated by ``τ^p(A_1)``."""
    p, factors = x
    if not factors:
        return x, []
    first = _turned(factors[0], p)
    return left_weighted(p, (*factors[1:], first)), permutation_word(first)


def _decycled(x: NormalForm) -> tuple[NormalForm, Conjugator]:
    """``A_r`` taken round to the front: conjugated by ``A_r⁻¹``."""
    p, factors = x
    if not factors:
        return x, []
    last = factors[-1]
    word = [-g for g in reversed(permutation_word(last))]
    return left_weighted(p, (_turned(last, p), *factors[:-1])), word


def _summit(x: NormalForm, step, better) -> tuple[NormalForm, Conjugator]:
    """Step on until no step makes it better: once a step has come back to a
    braid already seen, none will (Elrifai–Morton).  With what conjugates
    ``x`` to where it stopped."""
    seen = {x}
    taken: Conjugator = []
    while True:
        y, by = step(x)
        if better(y, x):
            seen = {y}
        elif y in seen:
            return x, taken
        seen.add(y)
        x, taken = y, taken + by


def _inf(x: NormalForm) -> int:
    """The infimum: the power of Δ the normal form starts with."""
    return x[0]


def _sup(x: NormalForm) -> int:
    """The supremum: the infimum and the number of factors after it."""
    return x[0] + len(x[1])


def _in_summit(x: NormalForm) -> tuple[NormalForm, Conjugator]:
    """A conjugate in the super summit set, and what conjugates ``x`` to it."""
    x, first = _summit(x, _cycled, lambda y, z: _inf(y) > _inf(z))
    x, then = _summit(x, _decycled, lambda y, z: _sup(y) < _sup(z))
    return x, first + then


def _inversions(a: Permutation) -> set[tuple[int, int]]:
    """The strands, by where they start, that a permutation braid crosses."""
    n = len(a)
    return {(i, j) for i in range(n) for j in range(i + 1, n) if a[i] > a[j]}


def _from_inversions(n: int, crossed: set[tuple[int, int]]) -> Permutation:
    """The permutation braid crossing just these strands, by where they
    start (:func:`_inversions` back): each strand ends where it starts, less
    the strands before it that cross it, more those after it it crosses."""
    return tuple(
        i
        - sum((j, i) in crossed for j in range(i))
        + sum((i, j) in crossed for j in range(i + 1, n))
        for i in range(n)
    )


def _join(a: Permutation, b: Permutation) -> Permutation:
    """The least permutation braid starting with both ``a`` and ``b``: its
    crossings are theirs, and whatever crossings those force."""
    n = len(a)
    crossed = _inversions(a) | _inversions(b)
    # Strands i < j < k with i crossing j and j crossing k: i crosses k.
    for j in range(n):
        for i in range(j):
            if (i, j) in crossed:
                crossed |= {(i, k) for k in range(j + 1, n) if (j, k) in crossed}
    return _from_inversions(n, crossed)


def _after(a: Permutation, b: Permutation) -> Permutation:
    """``a⁻¹ b``, for ``a`` a start of ``b``."""
    return _compose(_inverse(a), b)


def _forced(x: NormalForm, c: Permutation) -> Permutation:
    """What ``u`` starting with ``c`` must also start with for ``u⁻¹ x u``
    to keep ``x``'s half twists in front.

    That is ``τ^p(u) ≼ A_1 ⋯ A_r u``; so ``u`` starts with
    ``(A_1⋯A_r)⁻¹ (A_1⋯A_r ∨ τ^p(c))``, worked out a factor at a time.
    """
    p, factors = x
    forced = _turned(c, p)
    for f in factors:
        forced = _after(f, _join(f, forced))
    return forced


def _minimal(x: NormalForm, inverse: NormalForm, atom: Permutation) -> Permutation:
    """The least permutation braid ``u`` starting with ``atom`` with
    ``u⁻¹ x u`` in the super summit set (Franco–González-Meneses): keeping
    the half twists of ``x`` in front, and those of ``x⁻¹``."""
    u = atom
    while True:
        grown = _join(_join(u, _forced(x, u)), _forced(inverse, u))
        if grown == u:
            return u
        u = grown


def super_summit_set(braid: Braid, limit: int | None = 10000) -> set[NormalForm]:
    """Every conjugate of a braid in its super summit set; see the module.

    Args:
        braid: The braid.
        limit: The most braids to find; None for no limit.

    Returns:
        The super summit set, each braid in left normal form.

    Raises:
        SuperSummitSetTooLarge: if it has more than ``limit`` braids.
    """
    return set(summit_conjugators(braid, limit))


def summit_conjugators(
    braid: Braid, limit: int | None = 10000
) -> dict[NormalForm, Braid]:
    """Every conjugate of a braid in its super summit set, each with a braid
    ``c`` that conjugates the braid to it: the conjugate is ``c⁻¹ · braid ·
    c``, the braid read from another starting point.

    Args:
        braid: The braid.
        limit: The most braids to find; None for no limit.

    Returns:
        Each conjugate, in left normal form, and its conjugating braid.

    Raises:
        SuperSummitSetTooLarge: if it has more than ``limit`` braids.
    """
    n = braid.n_strands
    start, taken = _in_summit(_normal_form(braid))
    words = _search(start, n, limit)
    return {x: Braid(taken + word, n) for x, word in words.items()}


def _search(
    start: NormalForm, n: int, limit: int | None
) -> dict[NormalForm, Conjugator]:
    """The super summit set from ``start``, each braid with what conjugates
    ``start`` to it."""
    atoms = [_swap(n, i) for i in range(1, n)]
    found: dict[NormalForm, Conjugator] = {start: []}
    queue = deque([start])
    while queue:
        x = queue.popleft()
        inverse = _inverse_form(x, n)
        for u in {_minimal(x, inverse, a) for a in atoms}:
            y = _conjugated(x, u)
            if y not in found:
                found[y] = found[x] + permutation_word(u)
                if limit is not None and len(found) > limit:
                    raise SuperSummitSetTooLarge(
                        f"more than {limit} braids in the super summit set"
                    )
                queue.append(y)
    return found


def are_conjugate(a: Braid, b: Braid, limit: int | None = 10000) -> bool:
    """Whether ``b = c⁻¹ a c`` for some braid ``c``: the same braid read from
    another starting point.

    Args:
        a: A braid.
        b: Another, on as many strands.
        limit: The most braids of a super summit set to find.

    Returns:
        True if they are conjugate, False if not.

    Raises:
        SuperSummitSetTooLarge: if it cannot tell within ``limit`` braids.
    """
    if a.n_strands != b.n_strands:
        return False
    n = a.n_strands
    x, y = _in_summit(_normal_form(a))[0], _in_summit(_normal_form(b))[0]
    if (_inf(x), _sup(x)) != (_inf(y), _sup(y)):
        return False
    return y in _search(x, n, limit)


def same_pattern(a: Braid, b: Braid, limit: int | None = 10000) -> bool:
    """Whether two braids are the same pattern, made over and over, however
    written: their patterns (:func:`~braidpy.similarity.home`) conjugate.
    Not whether they are the same braid, which :meth:`Braid.__eq__
    <braidpy.braid.Braid.__eq__>` tells: ``σ₁σ₂`` and ``σ₂σ₁`` are one
    pattern and two braids (:mod:`braidpy.braid_pattern`).

    Home braids repeated as often are conjugate exactly when their units
    are, a braid's roots being unique up to conjugacy (González-Meneses):
    so then the units are compared, far shorter.  And braids whose
    fingerprints differ (:func:`~braidpy.similarity.same_fingerprint`) are
    different already: no search is made.

    Args:
        a: A braid.
        b: Another.
        limit: The most braids of a super summit set to find.

    Returns:
        True if they are proven the same, False if proven not.

    Raises:
        SuperSummitSetTooLarge: if it cannot tell within ``limit`` braids.
    """
    from braidpy.similarity import fingerprint, home, same_fingerprint

    if a.n_strands != b.n_strands:
        return False
    if not same_fingerprint(fingerprint(a), fingerprint(b)):
        return False
    (unit, whole), (other_unit, other) = home(a), home(b)
    if len(whole.generators) * len(other_unit.generators) == len(
        other.generators
    ) * len(unit.generators):
        return are_conjugate(unit, other_unit, limit)
    return are_conjugate(whole, other, limit)


# The name it had: what it tells is the pattern (braidpy.braid_pattern).
same_braid = same_pattern


def _has_root_permutation(braid: Braid, k: int) -> bool:
    """Whether the strands' permutation is a k-th power: a cycle of length
    ``m`` taken to the k-th power splits into ``gcd(m, k)`` cycles, so the
    cycles of each length ``L`` must come in groups of the part of ``k``
    made of ``L``'s prime factors."""
    from braidpy.pure_braid import cycles

    counts = Counter(len(cycle) for cycle in cycles(braid))
    for length, count in counts.items():
        part, rest = 1, k
        while (g := gcd(rest, length)) > 1:
            part *= g
            rest //= g
        if count % part:
            return False
    return True


def braid_root(braid: Braid, k: int, limit: int | None = 10000) -> Braid | None:
    """A braid ``c`` with ``c^k`` the braid, or None if there is none; see
    the module.

    Every left normal form a root of the braid's conjugacy class could have
    in its super summit set is tried, a root of a conjugate brought back to
    the braid by the conjugation.  The root found is the braid's own:
    ``root ** k == braid``, however written.

    Args:
        braid: The braid.
        k: How many times the root repeats, 1 or more.
        limit: The most braids of the braid's super summit set, and the most
            normal forms, to try; None for no limit.

    Returns:
        A k-th root, or None if the braid has none.

    Raises:
        SuperSummitSetTooLarge: if it cannot tell within ``limit``.
        ValueError: if ``k`` is less than 1.
    """
    if k < 1:
        raise ValueError("A root is repeated once or more.")
    n = braid.n_strands
    total = braid.writhe()
    if k == 1:
        return braid
    if total % k or not _has_root_permutation(braid, k):
        return None
    conjugates = summit_conjugators(braid, limit)
    inf_b, sup_b = _inf(next(iter(conjugates))), _sup(next(iter(conjugates)))
    inf_c, sup_c = inf_b // k, -(-sup_b // k)
    half_twist = n * (n - 1) // 2
    # The crossings the factors hold together, each between one and a half
    # twist less one.
    length = total // k - inf_c * half_twist
    factors = [p for p in permutations(range(n)) if 0 < _crossings(p) < half_twist]
    size = {p: _crossings(p) for p in factors}
    tried = 0
    for form in _forms(inf_c, sup_c - inf_c, length, factors, size):
        tried += 1
        if limit is not None and tried > limit:
            raise SuperSummitSetTooLarge(f"more than {limit} roots to try")
        word = _word(form, n)
        power, taken = _in_summit(artin_left_normal_form(word * k, n))
        if power not in conjugates:
            continue
        # power = t⁻¹ (form^k) t and power = c⁻¹ braid c: the root is
        # (c t⁻¹) form (t c⁻¹).
        back = conjugates[power].generators + [-g for g in reversed(taken)]
        # Written as short as is found, the same braid (Braid.shortened).
        root = Braid(back + word + [-g for g in reversed(back)], n).shortened()
        if root**k == braid:
            return root
    return None


def _crossings(p: Permutation) -> int:
    """How many crossings a permutation braid has: its inversions."""
    return sum(1 for i in range(len(p)) for j in range(i + 1, len(p)) if p[i] > p[j])


def _forms(inf: int, count: int, length: int, factors, size):
    """Every left normal form ``Δ^inf · A_1 ⋯ A_count``, each ``A_i`` a
    proper permutation braid, with ``length`` crossings in the factors."""
    if count == 0:
        if length == 0:
            yield (inf, ())
        return
    biggest = max(size.values(), default=0)

    def grow(chosen: tuple, left: int):
        remaining = count - len(chosen)
        if remaining == 0:
            if left == 0:
                yield (inf, chosen)
            return
        if not remaining <= left <= remaining * biggest:
            return
        for f in factors:
            if chosen and _weighted(chosen[-1], f) is not None:
                continue
            yield from grow((*chosen, f), left - size[f])

    yield from grow((), length)


def largest_root(braid: Braid, limit: int | None = 10000) -> tuple[Braid, int]:
    """The braid's root repeated the most times: ``(c, k)`` with ``c^k`` the
    braid and ``k`` as large as can be, ``(braid, 1)`` if it is no power.

    ``k`` divides the braid's crossings counted with their signs, so each
    divisor is tried, the largest first (:func:`braid_root`).  A braid whose
    crossings cancel has its ``k`` tried up to the crossings its word has.

    Args:
        braid: The braid.
        limit: As for :func:`braid_root`.

    Returns:
        The root and how many times it repeats.

    Raises:
        SuperSummitSetTooLarge: if it cannot tell within ``limit``.
    """
    if braid.is_trivial():
        return braid, 1
    total = abs(braid.writhe())
    most = total if total else len(braid.generators)
    for k in range(most, 1, -1):
        if total and total % k:
            continue
        root = braid_root(braid, k, limit)
        if root is not None:
            return root, k
    return braid, 1
