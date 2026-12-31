# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""braidpy.conjugacy: whether two braids are the same however written."""

import itertools
import random

import pytest

from braidpy.braid import Braid
from braidpy.conjugacy import (
    SuperSummitSetTooLarge,
    _word,
    are_conjugate,
    same_pattern,
    super_summit_set,
)
from braidpy.garside_canonical_form import artin_left_normal_form, left_weighted


def _inverse(word):
    return [-g for g in reversed(word)]


def test_left_weighted_gives_the_normal_form_of_any_product():
    """Permutation braids in any order, the half twist and the identity
    among them, are the braid their words make."""
    rng = random.Random(0)
    for _ in range(100):
        n = rng.randint(2, 6)
        factors = [tuple(rng.sample(range(n), n)) for _ in range(rng.randint(0, 5))]
        k = rng.randint(-2, 2)
        assert left_weighted(k, factors) == artin_left_normal_form(
            _word((k, tuple(factors)), n), n
        )


def test_a_braid_is_conjugate_to_itself_read_from_anywhere():
    """``c⁻¹ a c`` for random ``a`` and ``c``: conjugate."""
    rng = random.Random(1)
    for _ in range(40):
        n = rng.randint(3, 5)
        a = [rng.choice([-1, 1]) * rng.randint(1, n - 1) for _ in range(8)]
        c = [rng.choice([-1, 1]) * rng.randint(1, n - 1) for _ in range(5)]
        assert are_conjugate(Braid(a, n), Braid(_inverse(c) + a + c, n))


def test_conjugacy_agrees_with_trying_every_short_conjugator():
    """On three strands, braids of up to five crossings: conjugate by the
    proof exactly when some conjugator of up to four crossings makes one
    the other — which, so short, it always does here."""
    n, gens = 3, [1, -1, 2, -2]
    conjugators = [list(c) for k in range(5) for c in itertools.product(gens, repeat=k)]
    rng = random.Random(3)
    words = [[rng.choice(gens) for _ in range(rng.randint(2, 5))] for _ in range(20)]
    for a in words:
        tried = {artin_left_normal_form(_inverse(c) + a + c, n) for c in conjugators}
        for b in words:
            found = artin_left_normal_form(b, n) in tried
            assert are_conjugate(Braid(a, n), Braid(b, n)) == found


def test_every_braid_of_a_super_summit_set_finds_the_same_set():
    braid = Braid([1, -2, 3, 1, -2, -3, 2], 4)
    whole = super_summit_set(braid)
    assert len(whole) > 1
    for x in whole:
        assert super_summit_set(Braid(_word(x, 4), 4)) == whole


def test_the_plait_is_its_own_mirror_read_another_way():
    """σ₁σ₂⁻¹ and σ₂⁻¹σ₁ are one braid read from two starting points;
    σ₁σ₂ is another braid."""
    assert same_pattern(Braid([1, -2], 3), Braid([-2, 1], 3))
    assert not same_pattern(Braid([1, -2], 3), Braid([1, 2], 3))


def test_numbering_the_strands_from_the_other_side_is_conjugation():
    word = [1, 2, -3, 1, -2]
    flipped = [(4 - abs(g)) * (1 if g > 0 else -1) for g in word]
    assert are_conjugate(Braid(word, 4), Braid(flipped, 4))


@pytest.mark.parametrize(
    "a, b, n",
    [
        # Edo yatsu and ABOK #3070.
        (
            [7, 6, 5, 4, 3, 2, -3, -5, -7, -1, -2, -3, -4, -5, -6, 5, 3, 1],
            [6, 5, -3, -4, -5, -6, -7, 5, 4, 3, 2, 1, -3, -4],
            8,
        ),
        # A flat braid of six and ABOK #3021.
        (
            [-4, -3, -2, 1, 2, 3, 2, 3, 4, -5, -4, -3],
            [5, 3, -2, -3, -4, -5, 4, 3, 2, 1, -2, -4],
            6,
        ),
    ],
)
@pytest.mark.slow
def test_braids_alike_in_every_number_measured_are_proven_different(a, b, n):
    """Their loops, writhe and linking numbers are equal and their
    Alexander polynomials vanish: the fingerprint told them apart only once
    it held the Burau polynomial.  The search tells them apart without it."""
    assert not are_conjugate(Braid(a, n), Braid(b, n))
    assert not same_pattern(Braid(a, n), Braid(b, n))


def test_a_search_too_large_says_so():
    with pytest.raises(SuperSummitSetTooLarge):
        super_summit_set(Braid([1, -2, 3, -4, 5, -6, 7], 8), limit=2)


@pytest.mark.slow
def test_braids_repeated_as_often_are_compared_by_their_units():
    """ABOK #3057's unit closes after 20 repeats, 460 crossings: compared by
    the unit instead, read from another starting point, it is found the
    same."""
    unit = [7, 6, 5, 4, 3, 7, 6, 5, 4, -6, -7, -8, 4, 3, 2, 1, -3, -4, -5]
    unit += [-2, -3, -4, -5]
    turned = unit[5:] + unit[:5]
    assert same_pattern(Braid(unit * 2, 9), Braid(turned, 9))


# ── Cyclic sliding and Caruso's braids ────────────────────────────────────────


def _random_braid(rng):
    n = rng.choice([3, 4, 5])
    word = tuple(
        rng.choice([-1, 1]) * rng.randint(1, n - 1) for _ in range(rng.randint(3, 12))
    )
    return Braid(word, n)


@pytest.mark.parametrize("k", [2, 3])
def test_caruso_s_braid_has_the_summit_invariants_of_her_paper(k):
    """Lemma 2.1: its left normal form has infimum 0 and supremum 4k - 1; and
    Theorem 3.1: neither periodic nor reducible, so pseudo-Anosov."""
    from braidpy.catalogs.braids import caruso

    braid, _ = caruso(k, draw=False)
    assert braid.infimum() == braid.summit_infimum() == 0
    assert braid.supremum() == braid.summit_supremum() == 4 * k - 1
    assert braid.canonical_length() == 4 * k - 1
    assert not braid.is_periodic()
    assert not braid.is_reducible()


def test_caruso_s_family_starts_at_two():
    from braidpy.catalogs.braids import caruso

    with pytest.raises(ValueError, match="k = 2"):
        caruso(1, draw=False)


def test_caruso_s_super_summit_set_is_at_least_exponential():
    """Theorem 3.1 for k = 2: at least 2^(2k-2) braids (there are 424)."""
    from braidpy.catalogs.braids import caruso

    assert len(super_summit_set(caruso(2, draw=False)[0])) >= 2**2


@pytest.mark.parametrize("k", [2, 3, 4])
def test_caruso_s_sliding_circuit_set_is_the_orbit_of_a_rigid_braid(k):
    """Lemma 2.4: its sliding circuit set is one orbit of a rigid braid under
    cycling (4k - 1 factors) and conjugation by Δ: 2 (4k - 1) braids, where
    the super summit set grows exponentially."""
    from braidpy.catalogs.braids import caruso
    from braidpy.conjugacy import has_rigid_conjugate, is_rigid, sliding_circuit_set

    braid, _ = caruso(k, draw=False)
    assert len(sliding_circuit_set(braid)) == 2 * (4 * k - 1)
    assert has_rigid_conjugate(braid)
    assert not is_rigid(braid)


def test_a_far_larger_caruso_braid_is_classified_at_once():
    """Past what the super summit set could be searched: 2^18 or more
    braids at k = 10, and 78 in the sliding circuit set."""
    from braidpy.catalogs.braids import caruso

    braid, _ = caruso(10, draw=False)
    assert not braid.is_periodic()
    assert not braid.is_reducible(limit=1000)


def test_the_sliding_circuit_set_is_the_super_summit_set_braids_sliding_returns():
    """Gebhardt and González-Meneses: the braids of the super summit set that
    cyclic sliding brings back to themselves, found without the rest."""
    from braidpy.conjugacy import _in_circuit, sliding_circuit_set

    rng = random.Random(1)
    smaller = 0
    for _ in range(25):
        braid = _random_braid(rng)
        try:
            summit = super_summit_set(braid, limit=2000)
        except SuperSummitSetTooLarge:
            continue
        circuit = sliding_circuit_set(braid)
        assert circuit == {x for x in summit if _in_circuit(x)}
        smaller += len(circuit) < len(summit)
    assert smaller


def test_cyclic_sliding_is_a_conjugation():
    from braidpy.conjugacy import cyclic_sliding

    rng = random.Random(2)
    for _ in range(15):
        braid = _random_braid(rng)
        assert are_conjugate(braid, cyclic_sliding(braid))


def test_a_braid_rigid_is_its_own_sliding_circuit():
    from braidpy.conjugacy import cyclic_sliding, is_rigid

    for word in ([1, 2], [1, -2, 1, -2], [1, 2, 3, 1, 2], [1, 1, 2]):
        braid = Braid(tuple(word), 4)
        if is_rigid(braid):
            assert cyclic_sliding(braid) == braid


def test_the_sliding_circuit_set_is_given_with_what_conjugates_to_each():
    from braidpy.catalogs.braids import caruso
    from braidpy.conjugacy import sliding_circuit_conjugators, sliding_circuit_set

    braid = caruso(2, draw=False)[0]
    found = sliding_circuit_conjugators(braid)
    assert set(found) == sliding_circuit_set(braid)
    for form, c in found.items():
        assert artin_left_normal_form((c.inverse() * braid * c).generators, 5) == form


def test_a_braid_and_a_conjugate_of_it_are_one_pattern_whatever_the_words():
    """The pattern is the braid's own root repeated the most times, not its
    word's repeating unit: ``(σ₁σ₂)²`` repeats ``σ₁σ₂``, but the conjugate
    ``σ₂⁻¹(σ₁σ₂)²σ₂`` repeats nothing as written."""
    a = Braid([1, 2], 3) ** 2
    b = Braid([2], 3).inverse() * a * Braid([2], 3)
    assert are_conjugate(a, b)
    assert same_pattern(a, b) and same_pattern(b, a)


@pytest.mark.parametrize(
    "word, n, power, by",
    [
        ([1, 2], 3, 2, [2]),
        ([1, 2], 3, 3, [-1]),
        ([1, 1, 1, 2], 3, 2, [2, 2]),
        ([1, 2, 3], 4, 2, [3, -1]),
        ([1, 2, 3], 4, 3, [2]),
        ([1, 3], 4, 2, [2]),
    ],
)
def test_conjugating_a_power_never_makes_another_pattern(word, n, power, by):
    braid = Braid(word, n) ** power
    c = Braid(by, n)
    assert same_pattern(braid, c.inverse() * braid * c)


def test_a_power_and_its_root_are_one_pattern_and_other_roots_are_not():
    root = Braid([1, 2], 3)
    assert same_pattern(root**2, root**3)
    assert not same_pattern(root**2, Braid([1, -2], 3) ** 2)
