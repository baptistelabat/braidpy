# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Loop braids' track plans (https://loopbraider.com/track-plans/): the tracks
follow the parity of the turned transfers, as the book says, and a plan makes
a sinnet that is the braid the pictures name."""

import itertools

import pytest

from braidpy.making.ashley import shape_tracks, sinnet_from_shape
from braidpy.making.ashley_grid import (
    grid_across,
    grid_halfway,
    grid_outline,
    grid_shape,
)
from braidpy.making.loop_plan import (
    MOST_COLUMNS,
    loop_braid,
    loop_plan,
    loop_sinnet,
    parse_flags,
)


def _every(columns: int):
    return ["".join(f) for f in itertools.product("XO", repeat=columns)]


@pytest.mark.parametrize("flags", _every(3) + _every(4) + _every(5))
def test_an_odd_number_of_turned_transfers_makes_one_track_an_even_number_two(flags):
    plan = loop_plan(flags)
    assert len(plan.tracks) == (1 if flags.count("X") % 2 else 2)
    # Every bump is on one track, once.
    bumps = [b for track in plan.tracks for b in track]
    assert len(bumps) == len(set(bumps)) == 2 * len(flags)


@pytest.mark.parametrize(
    "flags, tracks",
    [
        ("XXXX", 2),  # solid rectangle
        ("XXOX", 1),  # half-hollow rectangle
        ("XXOO", 2),  # semi-flat, humped
        ("XXXO", 1),  # single side-slit
        ("OXXO", 2),  # side-slit
        ("XOOO", 1),  # flat double
        ("XOOX", 2),  # hollow double
        ("OOOO", 2),  # divided
        ("XXX", 1),  # solid, a square and a half
        ("XOX", 2),  # hollow
        ("OXO", 1),  # side-slit
        ("XOO", 1),  # flat
        ("XXO", 2),  # single side-slit
    ],
)
def test_the_books_pictures_have_the_tracks_it_draws(flags, tracks):
    assert len(loop_plan(flags).tracks) == tracks


def test_every_transfer_straight_round_a_core_is_the_double_tubular_braid():
    # Two tubular braids, one in the other: four tracks.
    assert len(loop_plan("OOOO", ring=True).tracks) == 4


def test_the_diamond_oblong_has_the_spaces_and_tracks_of_the_solid_rectangle():
    grid = "diagonal"
    outline = grid_outline(grid, grid_shape(grid, "oblong", 4, 2))[0]
    ashley = sinnet_from_shape(
        outline, across=grid_across(grid), halfway=grid_halfway(grid)
    )
    plan = loop_plan("XXXX")
    assert len(ashley.initial_counts_per_space) == plan.n_spaces
    assert sorted(len(t) for t in shape_tracks(ashley.moves)) == sorted(
        len(t) for t in plan.space_tracks()
    )


def test_the_moves_give_and_receive_one_strand_per_space():
    for flags in ("XXXX", "XOOX", "OXO"):
        moves = loop_plan(flags).moves()
        n = 2 * len(flags)
        assert sorted(a for a, _ in moves) == list(range(1, n + 1))
        assert sorted(b for _, b in moves) == list(range(1, n + 1))
        assert all(a != b for a, b in moves)


def test_turning_a_track_runs_its_moves_the_other_way_round():
    plan = loop_plan("XXXX")
    straight, turned = plan.moves(), plan.moves(turned=[1])
    n = len(plan.space_tracks()[0])
    assert {(b, a) for a, b in straight[:n]} == set(turned[:n])
    assert turned[n:] == straight[n:]
    with pytest.raises(ValueError):
        plan.moves(turned=[3])


def test_a_divided_braid_is_two_flat_braids_that_never_cross():
    braid = loop_sinnet(loop_plan("OOOO")).braid(2)
    assert len(braid.strand_groups()) == 2
    assert not loop_sinnet(loop_plan("XXXX")).braid(2).is_split()


def test_a_plan_makes_a_braid_of_as_many_strands_as_its_sinnet():
    sinnet = loop_sinnet(loop_plan("XOOX"))
    assert sinnet.braid(1).n_strands == sinnet.n_strands


def test_a_braid_goes_from_one_plan_to_another_and_back():
    braid = loop_braid([("XXXX", 2), ("OOOO", 2), ("XXXX", 2)])
    solid = loop_braid([("XXXX", 2)])
    assert braid.n_strands >= solid.n_strands
    # The slit is a stretch in which two sets of strands never cross: the
    # braid of its cycles alone is split, the whole is not.
    slit = loop_braid([("XXXX", 1), ("OOOO", 1)])
    assert slit.n_strands == braid.n_strands
    assert not braid.is_split()
    only = loop_braid([("OOOO", 1), ("OOOO", 1)])
    assert only.is_split()


def test_sections_must_have_the_same_columns():
    with pytest.raises(ValueError):
        loop_braid([("XXXX", 1), ("XXX", 1)])
    with pytest.raises(ValueError):
        loop_braid([])


def test_transfers_are_read_from_text():
    assert parse_flags("x X o, 0") == "XXOO"
    for bad in ("", "XQ", "X" * (MOST_COLUMNS + 1)):
        with pytest.raises(ValueError):
            parse_flags(bad)
    with pytest.raises(ValueError):
        loop_plan("XX", ring=True)


def test_one_section_made_so_many_cycles_is_the_sinnet_made_so_many_times():
    plan = loop_plan("XOOX")
    assert loop_braid([("XOOX", 3)]).generators == loop_sinnet(plan).braid(3).generators


def test_the_plan_is_drawn_a_curve_and_a_moving_strand_for_each_track():
    import xml.etree.ElementTree as ET

    from braidpy.making.loop_plan import loop_plan_svg

    svg = loop_plan_svg([("XOXO", 1)])
    root = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"
    # Two tracks: a curve and a dot going round each, and a bump a space.
    curves = [p for p in root.iter(f"{ns}path")]
    dots = [m for m in root.iter(f"{ns}animateMotion")]
    assert len(curves) == len(dots) == len(loop_plan("XOXO").tracks) == 2
    assert [t.text for t in root.iter(f"{ns}text")].count("X") == 2
    assert len([c for c in root.iter(f"{ns}circle") if c.get("r") == "7.5"]) == 8
    # A ring of straight transfers: four tracks.
    ring = ET.fromstring(loop_plan_svg([("OOOO", 1)], ring=True))
    assert len(list(ring.iter(f"{ns}animateMotion"))) == 4


def test_a_turned_track_is_drawn_going_the_other_way_and_one_not_there_is_refused():
    from braidpy.making.loop_plan import loop_plan_svg

    assert loop_plan_svg([("XOXO", 1)], turned=[1]) != loop_plan_svg([("XOXO", 1)])
    with pytest.raises(ValueError, match="No track 3"):
        loop_plan_svg([("XOXO", 1)], turned=[3])


def test_plans_braided_one_after_another_are_drawn_one_under_another():
    from braidpy.making.loop_plan import loop_plan_svg

    one = loop_plan_svg([("XOXO", 1)])
    two = loop_plan_svg([("XOXO", 2), ("OOOO", 3)])
    assert "XOXO × 2" in two and "OOOO × 3" in two
    height = lambda svg: float(svg.split('height="')[1].split('"')[0])
    assert height(two) > 1.8 * height(one)
