# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""braidpy.round_curves: which strands of a reducible braid run as a tube."""

import random

from braidpy.braid import Braid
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


def test_the_curve_is_followed_through_the_normal_form_round_each_time():
    """Round before the half twists, after them, and after each factor, at
    the crossings the parts begin; the last at the end of the word."""
    from braidpy.garside_canonical_form import normal_form_marks, normal_form_word

    braid = Braid([2, 2, 4, 4, -2, 3, 4, 3, 4], 5)
    curve = kept_round_curve(braid)
    assert curve is not None
    rings = curve.rings()
    assert len(rings) == len(curve.factors) + 2
    form = (curve.twists, curve.factors)
    rows = [row for row, _ in rings]
    assert rows == sorted(rows) and rows[0] == 0
    assert rows[-1] == len(normal_form_word(form, 5))
    # Each factor but the first begins where a ring stands.
    assert set(normal_form_marks(form, 5)[abs(curve.twists) :]) <= set(rows)
    for _, places in rings:
        assert places == list(range(places[0], places[0] + len(places)))
    assert rings[0][1] == curve.strands
    assert rings[-1][1] == curve.strands
