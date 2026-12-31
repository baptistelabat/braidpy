# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid's roots: the unit it repeats, however it is written
(braidpy.conjugacy.braid_root, largest_root)."""

import random

import pytest

from braidpy.braid import Braid
from braidpy.conjugacy import (
    _in_summit,
    _inf,
    _normal_form,
    _sup,
    _word,
    braid_root,
    largest_root,
)
from braidpy.garside_canonical_form import artin_left_normal_form


def _in_normal_form(word: list[int], n: int) -> Braid:
    """The braid written as its left normal form: its repeats hidden."""
    return Braid(_word(artin_left_normal_form(word, n), n), n)


@pytest.mark.parametrize(
    "unit, n, k",
    [
        ([1, -2], 3, 3),  # the plait
        ([1, 2], 3, 6),  # the full twist, twice
        ([1, 2, 3], 4, 4),
        ([1, -2, 3], 4, 2),
        ([1], 2, 6),
    ],
)
def test_a_braid_s_unit_is_found_in_its_normal_form(unit, n, k):
    """Written as its left normal form, a braid repeated no longer shows it:
    its root does, repeated as often or more, the braid itself again."""
    braid = Braid(unit * k, n)
    root, times = largest_root(_in_normal_form(unit * k, n))
    assert times % k == 0
    assert root**times == braid


def test_the_full_twist_s_roots():
    """Δ² on three strands is δ³ = (σ₁σ₂)³ and Δ², and no sixth power."""
    full_twist = Braid([1, 2] * 3, 3)
    assert braid_root(full_twist, 3) ** 3 == full_twist
    assert braid_root(full_twist, 2) ** 2 == full_twist
    assert braid_root(full_twist, 6) is None
    assert largest_root(full_twist)[1] == 3


@pytest.mark.parametrize("word, n", [([1, -2], 3), ([1, 2, -1], 3), ([1, 1, 2], 3)])
def test_a_braid_that_repeats_nothing_is_its_own_root(word, n):
    braid = Braid(word, n)
    root, times = largest_root(braid)
    assert times == 1
    assert root == braid


def test_a_root_s_crossings_and_strands_must_divide():
    """σ₁³ has no square root: its crossings are odd.  σ₁σ₂ on three
    strands has none either, though a 3-cycle is a square and its crossings
    are even: it is looked for, and not found.  A root is repeated once or
    more."""
    assert braid_root(Braid([1, 1, 1], 2), 2) is None
    assert braid_root(Braid([1, 2], 3), 2) is None
    with pytest.raises(ValueError):
        braid_root(Braid([1], 2), 0)


def test_a_root_s_summit_is_the_braid_s_divided():
    """What the search rests on: a braid's summit inf and sup, divided by
    k, rounded down and up, are its k-th root's (Lee–Lee's stable inf and
    sup), on braids drawn at random and their powers."""
    rng = random.Random(1)
    for _ in range(150):
        n = rng.randint(2, 5)
        word = [
            rng.choice([-1, 1]) * rng.randint(1, n - 1)
            for _ in range(rng.randint(1, 6))
        ]
        root = _in_summit(_normal_form(Braid(word, n)))[0]
        for k in range(2, 5):
            power = _in_summit(_normal_form(Braid(word * k, n)))[0]
            assert _inf(power) // k == _inf(root)
            assert -(-_sup(power) // k) == _sup(root)


@pytest.mark.slow
def test_random_braids_repeated_are_found_again():
    """Random braids, repeated two to four times and written in normal
    form: a root is found as often or more, and it is the braid's."""
    rng = random.Random(3)
    for _ in range(40):
        n = rng.randint(2, 4)
        k = rng.randint(2, 3)
        unit = [
            rng.choice([-1, 1]) * rng.randint(1, n - 1)
            for _ in range(rng.randint(1, 4))
        ]
        braid = _in_normal_form(unit * k, n)
        if braid.is_trivial():
            continue
        root, times = largest_root(braid)
        assert times % k == 0
        assert root**times == braid
