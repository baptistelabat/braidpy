# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from braidpy.garside_canonical_form import GarsideCanonicalFactors


def test_init():
    GarsideCanonicalFactors(n_half_twist=2, n_strands=5, Ai=[])

    GarsideCanonicalFactors(n_half_twist=2, n_strands=5, Ai=[1, 2])


def test_floor():
    assert (
        GarsideCanonicalFactors(n_half_twist=2, n_strands=5, Ai=[1, 2]).dehornoy_floor
        == 1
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
