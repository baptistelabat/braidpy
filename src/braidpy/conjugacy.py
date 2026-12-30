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
    _starts_with,
    _swap,
    _weighted,
    artin_left_normal_form,
    left_weighted,
    normal_form_word,
    permutation_word,
)

__all__ = [
    "ROOT_MOST_STRANDS",
    "NormalForm",
    "SuperSummitSetTooLarge",
    "are_conjugate",
    "braid_root",
    "cyclic_sliding",
    "has_rigid_conjugate",
    "is_rigid",
    "largest_root",
    "same_braid",
    "same_pattern",
    "sliding_circuit_conjugators",
    "sliding_circuit_set",
    "summit_conjugators",
    "summit_values",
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


def summit_values(braid: Braid) -> tuple[int, int]:
    """The infimum and the supremum a braid's conjugates share in the super
    summit set: the greatest infimum and the least supremum any conjugate has.
    Conjugacy invariants, found by cycling and decycling, with no search.

    Args:
        braid: The braid.

    Returns:
        ``(inf, sup)``.
    """
    x = _in_summit(_normal_form(braid))[0]
    return _inf(x), _sup(x)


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


# ── Cyclic sliding ────────────────────────────────────────────────────────────
#
# Cycling and decycling lead into the super summit set, which can be
# exponentially large.  Gebhardt and González-Meneses' *cyclic sliding*
# (Math. Z. 265, 2010) conjugates by the preferred prefix, the most that the
# first factor and the complement of the last have in common: it leads into
# the *sliding circuit set*, the conjugates where it comes round again, a
# subset of the super summit set and often far smaller (Caruso's braids:
# the super summit set grows exponentially in the braid's length, the
# sliding circuit set not).  González-Meneses and Wiest (Algebr. Geom. Topol.
# 11, 2011) show it as good for reducibility, and Gebhardt and
# González-Meneses (Lemma 2.7 of Caruso's paper) that its braids lead to
# each other by conjugating with a simple element that begins the first
# factor or the complement of the last.


def _prefixes(a: Permutation) -> set[Permutation]:
    """Every permutation braid ``s`` that begins ``a``, ``a = s · t`` with
    ``t`` positive: crossing some of the strand pairs ``a`` crosses.  The
    identity and ``a`` itself are among them."""
    n = len(a)
    inside = _inversions(a)
    identity = tuple(range(n))
    found = {identity}
    queue = deque([identity])
    atoms = [_swap(n, i) for i in range(1, n)]
    while queue:
        s = queue.popleft()
        crossed = _inversions(s)
        for atom in atoms:
            grown = _compose(s, atom)
            more = _inversions(grown)
            if grown not in found and crossed < more <= inside:
                found.add(grown)
                queue.append(grown)
    return found


def _keeping_prefixes(
    x: NormalForm, inverse: NormalForm, target: Permutation
) -> tuple[set[Permutation], int]:
    """The simple elements, short of none, that begin ``target`` and keep
    ``x`` in the super summit set when it is conjugated by them
    (:func:`_minimal`'s closure leaves them as they are).

    They are found without looking through all that begin ``target``, which
    are as many as ``n!``: a begun element is closed up to the least one that
    keeps ``x`` there, and that is still one of ``target``'s starts, as any
    that keeps it there and begins with it must be; so every such element is
    reached from the identity, an atom at a time.  Also how many it took
    to close a begun element, the work done."""
    n = len(target)
    inside = _inversions(target)
    atoms = [_swap(n, i) for i in range(1, n)]
    identity = tuple(range(n))
    found: set[Permutation] = set()
    seen = {identity}
    queue = deque([identity])
    closures = 0
    while queue:
        u = queue.popleft()
        for atom in atoms:
            grown = _compose(u, atom)
            if not _inversions(u) < _inversions(grown) <= inside:
                continue
            closures += 1
            closed = _minimal(x, inverse, grown)
            if closed in seen or not _inversions(closed) <= inside:
                continue
            seen.add(closed)
            found.add(closed)
            queue.append(closed)
    return found, closures


def _initial(x: NormalForm) -> Permutation:
    """``ι(x) = Δ^{-p} A_1 Δ^p``: the first factor, seen from the front."""
    p, factors = x
    return _turned(factors[0], p)


def _complement_of_final(x: NormalForm) -> Permutation:
    """``∂φ(x) = φ(x)⁻¹ Δ``: what the last factor lacks of Δ."""
    return _compose(_inverse(x[1][-1]), _delta(len(x[1][-1])))


def _meet(a: Permutation, b: Permutation) -> Permutation:
    """The most two permutation braids begin with in common: a crossing both
    can begin with is taken, and the rest of each looked at again, until no
    crossing is left that both begin with."""
    n = len(a)
    taken = tuple(range(n))
    while True:
        common = _starts_with(a) & _starts_with(b)
        if not common:
            return taken
        atom = _swap(n, min(common))
        taken = _compose(taken, atom)
        a, b = _after(atom, a), _after(atom, b)


def _preferred_prefix(x: NormalForm) -> Permutation:
    """The most that ``ι(x)`` and ``∂φ(x)`` begin with in common."""
    return _meet(_initial(x), _complement_of_final(x))


def _slid(x: NormalForm) -> NormalForm:
    """Cyclic sliding: ``x`` conjugated by its preferred prefix."""
    if not x[1]:
        return x
    return _conjugated(x, _preferred_prefix(x))


def _in_circuit(x: NormalForm) -> bool:
    """Whether sliding brings ``x`` round to itself."""
    seen = {x}
    y = _slid(x)
    while y != x:
        if y in seen:
            return False
        seen.add(y)
        y = _slid(y)
    return True


def _slide_into_circuit(x: NormalForm) -> tuple[NormalForm, Conjugator]:
    """A braid of ``x``'s sliding circuit: slid until it comes round again,
    and what conjugates ``x`` to it."""
    seen = {x}
    taken: Conjugator = []
    while True:
        if x[1]:
            prefix = _preferred_prefix(x)
            y, taken = _conjugated(x, prefix), taken + permutation_word(prefix)
        else:
            y = x
        if y in seen:
            return y, taken
        seen.add(y)
        x = y


def cyclic_sliding(braid: Braid) -> Braid:
    """The braid conjugated by its preferred prefix: one cyclic sliding
    (Gebhardt and González-Meneses).  Done over and over it comes to a braid
    of the sliding circuit set (:func:`sliding_circuit_set`).

    Args:
        braid: The braid.

    Returns:
        The conjugate, as a braid word of its left normal form.
    """
    n = braid.n_strands
    return Braid(tuple(_word(_slid(_normal_form(braid)), n)), n)


# How many steps, closing up a simple element or conjugating by one, a search
# for the sliding circuit set may take for each braid it may find: each braid
# of the set is conjugated by every simple element that keeps it in the super
# summit set and begins its first factor or the complement of its last, a few
# dozen on five strands, more on seven; past this the search gives up as it
# does at the limit.
_TRIES_PER_BRAID = 10


def _circuit_search(braid: Braid, limit: int | None) -> dict[NormalForm, Conjugator]:
    """Every conjugate of a braid that cyclic sliding brings back to itself,
    its *sliding circuit set* (Gebhardt and González-Meneses).

    It lies in the super summit set, and is found from one of its braids by
    conjugating with every simple element that begins the first factor or
    the complement of the last, and with ``Δ``, keeping those that are in it.

    Args:
        braid: The braid.
        limit: The most braids to find, and, ten times as many, the steps
            to take in finding them; None for no limit.

    Returns:
        The set, each braid in left normal form.

    Raises:
        SuperSummitSetTooLarge: if it has more than ``limit`` braids, or takes
            more steps than that to find.
    """
    start, taken = _slide_into_circuit(_normal_form(braid))
    found: dict[NormalForm, Conjugator] = {start: taken}
    queue = deque([start])
    tried = 0
    while queue:
        x = queue.popleft()
        if not x[1]:
            continue
        n = len(x[1][0])
        inverse = _inverse_form(x, n)
        # Sliding circuits lie in the super summit set, so only the simple
        # elements that keep a braid there are worth conjugating by; and Δ,
        # which always does.
        first, closed_first = _keeping_prefixes(x, inverse, _initial(x))
        last, closed_last = _keeping_prefixes(x, inverse, _complement_of_final(x))
        tried += closed_first + closed_last
        for u in first | last | {_delta(n)}:
            tried += 1
            if limit is not None and tried > limit * _TRIES_PER_BRAID:
                raise SuperSummitSetTooLarge(
                    f"more than {limit * _TRIES_PER_BRAID} steps taken looking"
                    f" for {limit} braids of the sliding circuit set"
                )
            y = _conjugated(x, u)
            if y not in found and _in_circuit(y):
                found[y] = found[x] + permutation_word(u)
                if limit is not None and len(found) > limit:
                    raise SuperSummitSetTooLarge(
                        f"more than {limit} braids in the sliding circuit set"
                    )
                queue.append(y)
    return found


def sliding_circuit_set(braid: Braid, limit: int | None = 10000) -> set[NormalForm]:
    """Every conjugate of a braid that cyclic sliding brings back to itself,
    its *sliding circuit set* (Gebhardt and González-Meneses).

    It lies in the super summit set, and is found from one of its braids by
    conjugating with every simple element that begins the first factor or
    the complement of the last, and with ``Δ``, keeping those that are in it.

    Args:
        braid: The braid.
        limit: The most braids to find, and, ten times as many, the steps
            to take in finding them; None for no limit.

    Returns:
        The set, each braid in left normal form.

    Raises:
        SuperSummitSetTooLarge: if it has more than ``limit`` braids, or takes
            more steps than that to find.
    """
    return set(_circuit_search(braid, limit))


def sliding_circuit_conjugators(
    braid: Braid, limit: int | None = 10000
) -> dict[NormalForm, Braid]:
    """Every braid of the sliding circuit set (:func:`sliding_circuit_set`),
    each with a braid ``c`` that conjugates the braid to it: the conjugate is
    ``c⁻¹ · braid · c``, as :func:`summit_conjugators` gives.

    Raises:
        SuperSummitSetTooLarge: as :func:`sliding_circuit_set`.
    """
    n = braid.n_strands
    return {
        x: Braid(tuple(word), n) for x, word in _circuit_search(braid, limit).items()
    }


def is_rigid(braid: Braid) -> bool:
    """Whether the braid is rigid: its last factor and its first, seen from
    the front, are left-weighted, so cyclic sliding leaves it as it is.
    A rigid braid is its own sliding circuit.

    Args:
        braid: The braid.

    Returns:
        True if rigid; any braid with no factors, a power of Δ, is.
    """
    p, factors = _normal_form(braid)
    return not factors or _weighted(factors[-1], _turned(factors[0], p)) is None


def has_rigid_conjugate(braid: Braid) -> bool:
    """Whether some conjugate is rigid: then every braid of the sliding
    circuit set is (Gebhardt and González-Meneses, *The cyclic sliding
    operation in Garside groups*, corollary 11), so the one sliding finds
    says.

    Args:
        braid: The braid.

    Returns:
        True if there is a rigid conjugate.
    """
    p, factors = _slide_into_circuit(_normal_form(braid))[0]
    return not factors or _weighted(factors[-1], _turned(factors[0], p)) is None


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
    so then the units are compared, far shorter; and found conjugate, the
    patterns are the same.  But the unit is the word's own repeat, not the
    braid's root: ``(σ₁σ₂)²`` repeats ``σ₁σ₂`` as written, while
    ``σ₂⁻¹(σ₁σ₂)²σ₂``, the same pattern read from another start, repeats
    nothing as written.  So where the words' units are not conjugate and one
    could be a power (:func:`_could_be_a_power`), the braids' own roots repeated
    the most times (:func:`largest_root`) are compared instead, up to
    :data:`ROOT_MOST_STRANDS` strands, the search for them going through the
    ``n!`` permutation braids, and for braids whose crossings do not cancel.  Braids whose roots' fingerprints differ
    (:func:`~braidpy.similarity.same_fingerprint`) are different already: no
    conjugacy search is made.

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
    # Units that are conjugate say it at once, whatever else is.
    (unit, whole), (other_unit, other) = home(a), home(b)
    if same_fingerprint(fingerprint(a), fingerprint(b)):
        if len(whole.generators) * len(other_unit.generators) == len(
            other.generators
        ) * len(unit.generators):
            if are_conjugate(unit, other_unit, limit):
                return True
        elif are_conjugate(whole, other, limit):
            return True
    # Not by the words' own units: by the braids' roots, where one could hide.
    if not (_could_be_a_power(unit) or _could_be_a_power(other_unit)):
        return False
    roots = [_pattern_root(braid, limit) for braid in (a, b)]
    if not same_fingerprint(fingerprint(roots[0]), fingerprint(roots[1])):
        return False
    return are_conjugate(roots[0], roots[1], limit)


#: The most strands a braid's root is searched for on, to compare patterns
#: (:func:`same_pattern`): the search goes through the ``n!`` permutation
#: braids, which is quick to 7 strands and not beyond.
ROOT_MOST_STRANDS = 7


def _could_be_a_power(unit: Braid) -> bool:
    """Whether a braid might be the ``k``-th power of another, ``k`` 2 or
    more, by what is cheap to know: its crossings' signs add up to a multiple
    of ``k``, and its strands' permutation has a ``k``-th root.  A braid whose
    crossings cancel is not asked: any ``k`` up to its crossings would be
    possible, each a search of its own, and it is left to its word's unit."""
    total = abs(unit.writhe())
    if unit.n_strands > ROOT_MOST_STRANDS or not total:
        return False
    return any(
        total % k == 0 and _has_root_permutation(unit, k) for k in range(2, total + 1)
    )


def _pattern_root(braid: Braid, limit: int | None) -> Braid:
    """The braid's pattern as one braid: the root, repeated the most times,
    of the word's own repeating unit.  A unit that cannot be a power
    (:func:`_could_be_a_power`) is its own root; where the search is too large
    (more than :data:`ROOT_MOST_STRANDS` strands, or more braids than
    ``limit``) the word's unit stays, and two writings of one pattern may then
    be told apart."""
    from braidpy.pure_braid import repeating_unit

    unit = Braid(tuple(repeating_unit(braid.generators)), braid.n_strands)
    if not _could_be_a_power(unit):
        return unit
    try:
        return largest_root(unit, limit)[0]
    except SuperSummitSetTooLarge:
        return unit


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
