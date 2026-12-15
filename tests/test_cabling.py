# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""braidpy.cabling: a braid's strands made bundles, a braid inside each."""

import pytest

from braidpy.braid import Braid
from braidpy.cabling import Cabling, cable, find_cabling, side_by_side, slid_to_end
from braidpy.catalogs.braids import double_flat3

PLAIT = Braid([1, -2], 3) ** 3


def test_two_pairs_crossing_are_four_crossings_the_same_way_over():
    assert cable(Braid([1], 2), 2).generators == [2, 3, 1, 2]
    assert cable(Braid([-1], 2), 2).generators == [-2, -1, -3, -2]


def test_a_bundle_of_three_crossing_a_strand_left_alone():
    # Three strands one way across a single one, then back the other way.
    braid = cable(Braid([1, 1], 2), [Braid([], 3), Braid([], 1)])
    assert braid.n_strands == 4
    assert len(braid.generators) == 6
    assert braid.perm() == [1, 2, 3, 4]


def test_cabling_keeps_products_and_inverses():
    first, second = Braid([1, -2], 3), Braid([2, 2, 1], 3)
    assert cable(first * second, 2) == cable(first, 2) * cable(second, 2)
    assert cable(first.inverse(), 3) == cable(first, 3).inverse()


@pytest.mark.parametrize("outer", [Braid([1, -2, -2], 3), Braid([1, -2], 3)])
def test_an_inner_braid_slides_to_the_end_onto_the_bundle_its_strand_reaches(outer):
    """A swap, and a turn of three, whose strands do not come back by the
    way they went."""
    inner = [Braid([1], 2), Braid([-1, -1], 2), Braid([1, 1, 1], 2)]
    at_end = slid_to_end(outer, inner)
    assert cable(outer, inner) == cable(outer, 2) * side_by_side(at_end)


@pytest.mark.parametrize("sizes", [(2, 2, 2), (1, 3, 1), (2, 1, 3)])
def test_a_braid_cabled_each_repeat_is_the_braid_cabled_once(sizes):
    """The inner braids made once each repeat, rather than all at the
    start: the same braid, its bundles unlike or not, and found again."""
    from braidpy.cabling import cable_each

    outer = Braid([1, -2], 3)
    inner = [Braid([1] * (k - 1), k) for k in sizes]
    each = cable_each(outer, inner, 3)
    assert each == cable(outer**3, [b**3 for b in inner])
    found = find_cabling(each, list(sizes))
    assert found is not None and found.outer == outer**3


@pytest.mark.parametrize(
    "inner",
    [
        2,
        Braid([1, 1], 2),
        [Braid([1], 2), Braid([], 2), Braid([-1, -1], 2)],
        3,
    ],
)
def test_a_cable_is_found_again_its_bundles_and_what_runs_in_them(inner):
    braid = cable(PLAIT, inner)
    found = find_cabling(braid)
    assert found is not None
    assert found.outer == PLAIT
    assert found.braid() == braid


def test_bundles_of_different_sizes_are_found_when_named():
    inner = [Braid([1], 2), Braid([], 1), Braid([1, -2], 3)]
    braid = cable(PLAIT, inner)
    found = find_cabling(braid, [2, 1, 3])
    assert found == Cabling(PLAIT, tuple(inner))
    assert found.sizes == (2, 1, 3)
    assert not found.laid


def test_a_braid_that_is_no_cable_is_not_taken_for_one():
    assert find_cabling(PLAIT) is None
    assert find_cabling(Braid([1, -2, 3], 4) ** 3) is None


def test_half_a_full_turn_of_four_strands_is_two_pairs_swapping():
    """(σ₁σ₂σ₃)², every strand two places on: the two pairs change
    places, and one of them twists round once on the way."""
    found = find_cabling(Braid([1, 2, 3, 1, 2, 3], 4))
    assert found == Cabling(Braid([1], 2), (Braid([1, 1], 2), Braid([], 2)))


def test_a_cable_is_reducible_and_the_plait_is_not():
    assert cable(PLAIT, 2).is_reducible()
    assert not PLAIT.is_reducible()


def test_ashleys_double_flat_sinnets_are_one_braid_the_plait_doubled():
    """#2971 turns each pair over at one edge and back at the other: in
    the ribbon, not in the braid, which is #2972's, the plait laid double."""
    turned, _ = double_flat3(draw=False)
    parallel, _ = double_flat3(parallel=True, draw=False)
    assert turned == parallel
    found = find_cabling(turned)
    assert found is not None
    assert found.laid
    assert found.outer == PLAIT


def test_ashleys_duplex_sinnet_is_one_strand_laid_double():
    """#2989, the 6-strand duplex: a braid of five, its middle strand a
    pair laid side by side; found as such, its bundles unlike."""
    from braidpy.catalogs.braids import CATALOG

    found = find_cabling(CATALOG["abok_2989"].make())
    assert found is not None
    assert found.sizes == (1, 1, 2, 1, 1)
    assert found.laid


@pytest.mark.parametrize(
    "word, k, turns",
    [
        ([1, 1, 1], 2, 3),
        ([-1, -1], 2, -2),
        ([1, 2, 1], 3, 1),
        ([2, 1, 2, 1, 2, 1], 3, 2),
        ([], 3, 0),
        ([1, 2], 3, None),
        ([1, -2], 3, None),
        # A half twist and a plait's crossings: their signs add up to one
        # half twist, but it is no power of it.
        ([1, 2, 1, 1, -2], 3, None),
    ],
)
def test_a_braid_is_a_power_of_the_half_twist_or_none(word, k, turns):
    from braidpy.cabling import half_twist_power

    assert half_twist_power(Braid(word, k)) == turns


@pytest.mark.parametrize(
    "inner, inside",
    [(2, "laid"), (Braid([1, 1], 2), "twisted"), (Braid([1, -2], 3), "braided")],
)
def test_what_runs_in_the_bundles_is_told_laid_twisted_or_braided(inner, inside):
    found = find_cabling(cable(PLAIT, inner))
    assert found is not None and found.inside == inside


def _hidden(conjugator, braid):
    """The braid read from another point, and written in its normal form,
    where no trace of the conjugator is left in the word."""
    from braidpy.conjugacy import _normal_form, _word

    moved = conjugator * braid * conjugator.inverse()
    return moved, Braid(_word(_normal_form(moved), braid.n_strands), braid.n_strands)


@pytest.mark.slow
@pytest.mark.parametrize("conjugator", [[2], [2, -4, 3], [3, 1, -5]])
def test_a_cable_read_from_elsewhere_is_found_among_its_conjugates(conjugator):
    """The plait laid double, its strands apart where the word starts: found
    from the super summit set, with the start it is read from, the braid
    exactly."""
    moved, written = _hidden(Braid(conjugator, 6), cable(PLAIT**3, 2))
    found = find_cabling(written, conjugates=True)
    assert found is not None
    assert found.sizes == (2, 2, 2)
    assert found.whole() == moved


@pytest.mark.slow
def test_a_cable_started_mid_repeat_is_found_among_its_conjugates():
    """The plait laid double begun three crossings into its repeat, where
    every strand crosses the others alike and nothing tells the pairs."""
    unit = list(cable(PLAIT, 2).generators)
    braid = Braid((unit[3:] + unit[:3]) * 3, 6)
    found = find_cabling(braid, conjugates=True)
    assert found is not None and found.sizes == (2, 2, 2)
    assert found.start is not None and found.whole() == braid


def test_conjugators_take_the_braid_to_each_of_its_summit_conjugates():
    from braidpy.conjugacy import _word, summit_conjugators

    braid = Braid([1, 2, -1, 3, 2, -3, 1], 4)
    for (twists, factors), start in summit_conjugators(braid).items():
        assert start.inverse() * braid * start == Braid(_word((twists, factors), 4), 4)


@pytest.mark.parametrize("conjugator", [[2], [2, -4, 3]])
def test_a_cable_whose_outer_braid_moves_its_bundles_is_found_among_its_conjugates(
    conjugator,
):
    """The plait laid double once, not a pure braid: each pair ends where
    another began, and is found all the same, from a start of a crossing or
    two rather than the super summit set's long one."""
    braid = Braid(conjugator, 6) * cable(Braid([1, -2], 3), 2)
    braid = braid * Braid(conjugator, 6).inverse()
    found = find_cabling(braid, conjugates=True)
    assert found is not None and found.sizes == (2, 2, 2)
    assert found.whole() == braid
    assert found.start is not None and len(found.start.generators) <= 2
