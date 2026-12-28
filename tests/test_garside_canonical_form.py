# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from braidpy.garside_canonical_form import GarsideCanonicalFactors


def test_init():
    GarsideCanonicalFactors(n_half_twist=2, n_strands=5, Ai=[])

    GarsideCanonicalFactors(n_half_twist=2, n_strands=5, Ai=[1, 2])


def test_floor_bound():
    assert (
        GarsideCanonicalFactors(
            n_half_twist=2, n_strands=5, Ai=[1, 2]
        ).dehornoy_floor_lower_bound
        == 1
    )


def test_the_old_name_of_the_bound_answers_with_a_warning():
    import pytest

    factors = GarsideCanonicalFactors(n_half_twist=5, n_strands=5, Ai=())
    with pytest.warns(DeprecationWarning, match="dehornoy_floor_lower_bound"):
        assert factors.dehornoy_floor == factors.dehornoy_floor_lower_bound == 2


def test_the_bound_counts_a_full_twist_in_the_units_of_each_form():
    """A full twist is 2 half twists Δ in Artin's form and ``n_strands``
    rotations δ in Birman, Ko and Lee's, and floors to 1 in both."""
    for n in range(2, 8):
        artin = GarsideCanonicalFactors(n_half_twist=2, n_strands=n, Ai=())
        band = GarsideCanonicalFactors(n_half_twist=n, n_strands=n, Ai=(), kind="band")
        assert artin.dehornoy_floor_lower_bound == band.dehornoy_floor_lower_bound == 1
        # Short of a full twist, still under it, and negative ones below 0.
        assert (
            GarsideCanonicalFactors(
                n_half_twist=n - 1, n_strands=n, Ai=(), kind="band"
            ).dehornoy_floor_lower_bound
            == 0
        )
        assert (
            GarsideCanonicalFactors(
                n_half_twist=-1, n_strands=n, Ai=(), kind="band"
            ).dehornoy_floor_lower_bound
            == -1
        )


def test_length():
    assert (
        GarsideCanonicalFactors(n_half_twist=2, n_strands=5, Ai=[1, 2]).garside_length
        == 2
    )


def test_a_normal_form_says_where_each_of_its_parts_begins():
    """Caruso's figure 1: the factors of her braid, each a few crossings,
    set apart; the half twists first, each its own."""
    from itertools import pairwise

    from braidpy.garside_canonical_form import (
        artin_left_normal_form,
        normal_form_marks,
        normal_form_word,
        permutation_word,
    )

    word = [2, 1] * 7 + [4] * 6 + [3] + [4] * 3
    form = artin_left_normal_form(word, 5)
    marks = normal_form_marks(form, 5)
    assert len(marks) == abs(form[0]) + len(form[1])
    assert marks == sorted(marks) and marks[0] == 0
    cuts = [*marks, len(normal_form_word(form, 5))]
    parts = [normal_form_word(form, 5)[a:b] for a, b in pairwise(cuts)]
    assert parts == [permutation_word(factor) for factor in form[1]]

    # Half twists: one mark each, 10 crossings apiece on 5 strands.
    twisted = artin_left_normal_form([1, 2, 3, 4, 1, 2, 3, 1, 2, 1, 1], 5)
    assert normal_form_marks(twisted, 5)[: twisted[0]] == [
        10 * k for k in range(twisted[0])
    ]


def test_the_info_card_draws_the_normal_form_of_a_short_braid():
    from braidpy.apps.web._info import _braid_info

    info = _braid_info([2, 1, 2, 1, 2, 1, 4, 3, 4], 5)["garside"]
    assert len(info["word"].split()) >= 1
    assert len(info["marks"]) == abs(info["half_twists"]) + info["factors"]
