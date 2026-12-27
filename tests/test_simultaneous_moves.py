# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Moves made at the same time on a kumihimo disk, written in parentheses:
``(1>15, 17>31), (25>7, 9>23)``."""

import pytest

from braidpy.apps.web import build
from braidpy.apps.web._spec import (
    _moves_text,
    parse_move_groups,
    parse_moves,
    together_in,
)
from braidpy.catalogs.mobidai import KONGO_8, CatalogedMobidai
from braidpy.geometry.take_off import disk_annular_word, mobidai_steps


def test_a_parenthesis_groups_the_moves_made_together():
    assert parse_move_groups("1>15, (17>31, 25>7), 9>23") == [
        [(1, 15)],
        [(17, 31), (25, 7)],
        [(9, 23)],
    ]
    # Moves are read as before, groups or not; one move in brackets is that move.
    assert parse_moves("(1>15, 17>31), 25>7") == [(1, 15), (17, 31), (25, 7)]
    assert parse_move_groups("(1, 15) (17, 31)") == [[(1, 15)], [(17, 31)]]
    assert parse_move_groups("(1 15 17 31)") == [[(1, 15), (17, 31)]]


@pytest.mark.parametrize(
    "text", ["(1>2, (3>4, 5>6))", "(1>2, 3>4", "1>2, 3>4)", "(1>2, 3)"]
)
def test_parentheses_that_do_not_group_moves_are_refused(text):
    with pytest.raises(ValueError):
        parse_move_groups(text)


def test_moves_are_written_with_their_parentheses():
    text = "1>15, (17>31, 25>7), 9>23"
    steps = parse_move_groups(text)
    moves = parse_moves(text)
    assert together_in(steps) == (2,)
    assert _moves_text(moves, together_in(steps)) == text
    assert _moves_text(moves) == "1>15, 17>31, 25>7, 9>23"


def test_moves_made_together_are_one_step():
    flat = KONGO_8.to_config()
    pairs = CatalogedMobidai(
        KONGO_8.name,
        KONGO_8.n_slots,
        KONGO_8.initial_slots,
        KONGO_8.moves,
        KONGO_8.n_shift_after_cycle,
        together=(1, 3),
    ).to_config()
    assert [move.together for move in pairs.moves] == [False, True, False, True]
    _, one_by_one = mobidai_steps(flat, n_cycles=1)
    _, in_pairs = mobidai_steps(pairs, n_cycles=1)
    assert len(one_by_one) == 4
    assert len(in_pairs) == 2
    # The same strands go the same way, two to a step.
    assert in_pairs[0] == {**one_by_one[0], **one_by_one[1]}
    assert in_pairs[1] == {**one_by_one[2], **one_by_one[3]}


def test_moves_made_together_make_the_braid_they_make_one_after_the_other():
    base = {
        "source": "mobidai",
        "name": "custom",
        "slots": "32 1 17 16 25 24 8 9",
        "n_slots": 32,
        "shift": 1,
        "cycles": 2,
    }
    one_by_one = build({**base, "moves": "1>15, 17>31, 25>7, 9>23"}, tighten=False)
    together = build({**base, "moves": "(1>15, 17>31), (25>7, 9>23)"}, tighten=False)
    assert [s["points"] for s in together["strands"]] == [
        s["points"] for s in one_by_one["strands"]
    ]
    assert together["info"]["word"] == one_by_one["info"]["word"]
    # Two to a step: fewer steps for the disk to go through.
    assert len(together["disk"]["steps"]) < len(one_by_one["disk"]["steps"])


def test_kaku_yatsu_moves_in_pairs_across_the_disk():
    """Each of kaku yatsu's moves is made with the one across the disk from
    it, and the braid is the one its moves make one after the other."""
    from braidpy.catalogs.mobidai import KAKU_YATSU

    moves = KAKU_YATSU.moves
    for k in KAKU_YATSU.together:
        (a, b), (c, d) = moves[k - 1], moves[k]
        assert (c - a) % KAKU_YATSU.n_slots == (d - b) % KAKU_YATSU.n_slots == 16
    flat = CatalogedMobidai(
        KAKU_YATSU.name, KAKU_YATSU.n_slots, KAKU_YATSU.initial_slots, moves
    )
    paired = KAKU_YATSU.to_config()
    _, one_by_one = mobidai_steps(flat.to_config(), n_cycles=2)
    _, in_pairs = mobidai_steps(paired, n_cycles=2)
    assert len(in_pairs) * 2 == len(one_by_one)
    word = lambda steps: disk_annular_word(
        {i: slot for i, (slot, _) in enumerate(KAKU_YATSU.initial_slots)},
        steps,
        KAKU_YATSU.n_slots,
    )
    assert word(in_pairs) == word(one_by_one)
