# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""braidpy.round_curves: which strands of a reducible braid run as a tube."""

import random

import pytest

from braidpy.braid import Braid
from braidpy.conjugacy import SuperSummitSetTooLarge, super_summit_set
from braidpy.garside_canonical_form import artin_left_normal_form
from braidpy.round_curves import kept_round_curve, round_curve_path, round_curves


def test_five_strands_have_nine_round_curves():
    """Caruso's figure 3: four about two strands, three about three, two
    about four, the shortest first."""
    curves = round_curves(5)
    assert len(curves) == 9
    assert [last - first + 1 for first, last in curves] == [2] * 4 + [3] * 3 + [4] * 2
    assert round_curves(2) == []


def test_a_braid_that_keeps_a_curve_says_where_and_how_it_is_read():
    """σ₁² on three strands keeps the curve about its first two strands; the
    braid it is read as is conjugate to it by the conjugator given."""
    braid = Braid([1, 1], 3)
    curve = kept_round_curve(braid)
    assert curve is not None
    assert curve.conjugate == curve.conjugator.inverse() * braid * curve.conjugator
    assert curve.n_strands == 3 and 0 <= curve.first < curve.last <= 2
    # In the braid read from there, the strands stay side by side.
    twists, factors = artin_left_normal_form(curve.conjugate.generators, 3)
    path = round_curve_path(set(curve.strands), twists, factors, 3)
    assert path[-1] == set(curve.strands)
    assert all(max(p) - min(p) == len(p) - 1 for p in path[1:])


def test_a_pseudo_anosov_braid_keeps_no_round_curve():
    from braidpy.catalogs.braids import caruso

    assert kept_round_curve(caruso(2, draw=False)[0]) is None


def test_the_curve_is_found_exactly_when_the_braid_is_reducible():
    rng = random.Random(3)
    for _ in range(40):
        n = rng.choice([3, 4])
        word = [rng.choice([-1, 1]) * rng.randint(1, n - 1) for _ in range(6)]
        braid = Braid(word, n)
        assert (kept_round_curve(braid) is not None) == braid.is_reducible()


def test_the_half_twists_turn_the_places_end_for_end():
    path = round_curve_path({0, 1}, 1, [], 5)
    assert path == [{0, 1}, {3, 4}]


def test_the_tube_is_told_in_the_braid_as_it_was_given():
    """In σ₁² the strands that run together are the first two, whichever
    conjugate the curve is found round; in a braid of four strands in a tube
    and one apart, the four."""
    two = kept_round_curve(Braid([1, 1], 3))
    assert two is not None and two.tube() == [0, 1]
    five = kept_round_curve(Braid([2, 2, 4, 4, -2, 3, 4, 3, 4], 5))
    assert five is not None and five.tube() == [1, 2, 3, 4]


def test_the_tube_has_as_many_strands_as_the_curve_goes_round():
    rng = random.Random(4)
    for _ in range(40):
        n = rng.choice([3, 4, 5])
        word = [rng.choice([-1, 1]) * rng.randint(1, n - 1) for _ in range(7)]
        curve = kept_round_curve(Braid(word, n))
        if curve is not None:
            assert len(curve.tube()) == curve.last - curve.first + 1


def _kept_in_summit_set(braid):
    """Whether any conjugate of the super summit set keeps a round curve: the
    search this module made before it looked at the braid as written."""
    n = braid.n_strands
    for twists, factors in super_summit_set(braid, limit=5000):
        for first, last in round_curves(n):
            inside = set(range(first, last + 1))
            path = round_curve_path(inside, twists, factors, n)
            if path[-1] == inside and all(
                max(p) - min(p) == len(p) - 1 for p in path[1:]
            ):
                return True
    return False


def test_looking_at_the_braid_as_written_first_finds_no_curve_that_is_not_there():
    """The braid and its rotations keep a round curve only where the super
    summit set has one: no false curves, on braids of several kinds."""
    rng = random.Random(5)
    seen = 0
    for _ in range(80):
        n = rng.choice([3, 4, 5])
        word = [
            rng.choice([-1, 1]) * rng.randint(1, n - 1)
            for _ in range(rng.randint(3, 9))
        ]
        braid = Braid(word, n)
        try:
            expected = _kept_in_summit_set(braid)
        except SuperSummitSetTooLarge:
            continue
        seen += 1
        assert (kept_round_curve(braid) is not None) == expected, word
    assert seen > 40


def test_a_braid_that_keeps_its_curve_as_written_has_no_conjugator():
    curve = kept_round_curve(Braid([2, 2, 4, 4, -2, 3, 4, 3, 4], 5))
    assert curve is not None and not curve.conjugator.generators
    word, (start, end) = curve.tube_form()
    assert (start, end) == (0, 9) and word == [2, 2, 4, 4, -2, 3, 4, 3, 4]


def test_a_braid_written_to_show_its_tube_is_the_braid_with_a_round_stretch():
    """σ₂ σ₁² σ₂⁻¹: the tube is strands 1 and 3, not side by side as written,
    and the word it is shown in is the same braid with a stretch where they
    are."""
    braid = Braid([2, 1, 1, -2], 3)
    curve = kept_round_curve(braid)
    assert curve is not None and curve.tube() == [0, 2]
    shown, (start, end) = curve.tube_form()
    assert Braid(shown, 3) == braid
    assert shown[start:end] == [int(g) for g in curve.conjugate.generators]
    assert start > 0 or end < len(shown)


def test_a_braid_has_each_of_its_tubes_once_and_each_is_its_braid_written_so():
    """σ₂σ₁²σ₂⁻¹σ₃²: two tubes, one inside the other, found once each, each
    shown by writing the same braid."""
    from braidpy.round_curves import round_tubes

    braid = Braid([2, 1, 1, -2, 3, 3], 4)
    tubes = round_tubes(braid)
    assert [curve.tube() for curve in tubes] == [[0, 3], [0, 2, 3]]
    for curve in tubes:
        word, (start, end) = curve.tube_form()
        assert Braid(word, 4) == braid
        assert word[start:end] == [int(g) for g in curve.conjugate.generators]


def test_showing_one_tube_after_another_ends_and_stays_ended():
    """Pressed again each time, the button shows the next tube until there
    are none, and the words do not grow: a tube is shown the same whatever word
    the braid is written in."""
    from braidpy.apps.web import tube_section

    spec = {
        "source": "word",
        "layout": "row",
        "word": "2 1 1 -2 3 3",
        "n_strands": 4,
        "repeat": 1,
    }
    after, lengths = None, []
    for number in (1, 2):
        shown = tube_section(spec, after)
        assert (shown["number"], shown["of"]) == (number, 2)
        lengths.append(len(shown["word"].split()))
        spec, after = {**spec, "word": shown["word"]}, shown["strands"]
    with pytest.raises(ValueError, match="Every tube is shown"):
        tube_section(spec, after)
    assert max(lengths) <= 2 * len(spec["word"].split()) and len(set(lengths)) == 1
    # Asked again from the start, the first tube, in the same length.
    again = tube_section(spec, None)
    assert again["number"] == 1 and len(again["word"].split()) == lengths[0]


def test_the_card_says_no_outer_braid_where_the_bundles_only_cross_and_uncross():
    """σ₂σ₁²σ₂⁻¹σ₃²: found as one strand and a bundle of three, whose outer
    braid is a crossing and its inverse: nothing, not "1 -1"."""
    from braidpy.apps.web._info import _braid_info

    cabled = _braid_info([2, 1, 1, -2, 3, 3], 4)["cabled"]
    assert cabled["sizes"] == [1, 3] and cabled["outer"] == ""


def test_a_braid_written_to_show_its_bundles_is_the_same_braid_with_a_cable_stretch():
    """σ₂σ₁²σ₂⁻¹σ₃²: one strand and a bundle of three once read from after σ₁⁻¹,
    written start · cable · start⁻¹ with the cable shorter than the word."""
    from braidpy.apps.web import bundle_section

    spec = {
        "source": "word",
        "layout": "row",
        "word": "2 1 1 -2 3 3",
        "n_strands": 4,
        "repeat": 1,
    }
    shown = bundle_section(spec)
    word = [int(g) for g in shown["word"].split()]
    assert Braid(word, 4) == Braid([2, 1, 1, -2, 3, 3], 4)
    start, end = shown["rows"]
    assert shown["sizes"] == [1, 3]
    assert word[:start] == [-1] and word[end:] == [1]
    with pytest.raises(ValueError, match="No strands lie together"):
        bundle_section({**spec, "word": "1 -2", "n_strands": 3})
