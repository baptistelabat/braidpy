# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braid Studio's loop braids (braidpy.apps.web.loops)."""

import pytest

from braidpy.apps.web import build, catalog
from braidpy.apps.web._settings import OWN, Loop
from braidpy.apps.web.loops import _sections
from braidpy.making.loop_plan import loop_plan, loop_sinnet


def _spec(**given):
    return {"source": "loop", **given}


def test_every_plan_the_page_offers_is_made_as_the_strands_its_sinnet_has():
    entries = catalog()["loop"]["entries"]
    assert [e["name"] for e in entries][-1] == OWN
    for entry in entries[:-1]:
        flags = entry["pattern"]["plan"]
        layout = entry["defaults"]["layout"]
        result = build(
            _spec(plan=flags, layout=layout, cycles=1), tighten=False, kind_now=False
        )
        if "\n" not in flags:
            sinnet = loop_sinnet(loop_plan(flags, ring=layout == "ring"))
            assert len(result["strands"]) == sinnet.n_strands, entry["name"]


def test_sections_are_a_line_each_with_the_cycles_it_is_made():
    assert _sections("XXOX", 3) == [("XXOX", 3)]
    assert _sections("XXXX 2\nOOOO x4\n\n x o 1", 3) == [
        ("XXXX", 2),
        ("OOOO", 4),
        ("x o", 1),
    ]
    for bad in ("", "XQ", "2"):
        with pytest.raises(ValueError):
            _sections(bad, 3)


def test_a_braid_that_parts_and_closes_up_is_made():
    result = build(_spec(plan="XXXX 2\nOOOO 2\nXXXX 2"), tighten=False, kind_now=False)
    assert len(result["strands"]) == 11


def test_round_columns_make_the_double_tubular_braid_of_four_tracks():
    result = build(_spec(plan="OOOO", layout="ring"), tighten=False, kind_now=False)
    assert len(result["strands"]) == 12


@pytest.mark.parametrize(
    "given",
    [
        {"plan": "XQ"},
        {"plan": "XXXX", "layout": "square"},
        {"plan": "XXXX\nXXX"},
        {"plan": "XX", "layout": "ring"},
        {"plan": "XXXX", "turned": "3"},
    ],
)
def test_a_plan_that_is_not_one_is_refused(given):
    with pytest.raises(ValueError):
        build(_spec(**given), tighten=False, kind_now=False)


def test_the_book_s_plans_are_each_named_once():
    names = [plan["name"] for plan in Loop.plans]
    assert len(names) == len(set(names))


def test_a_loop_braid_comes_with_its_track_plan_drawn():
    result = build({"source": "loop", "plan": "XOXO"}, tighten=False, kind_now=False)
    assert result["loop_plan"].startswith("<svg")
    many = build(
        {"source": "loop", "plan": "XOXO 2\nOOOO 3"}, tighten=False, kind_now=False
    )
    assert many["loop_plan"].count("<animateMotion") == 4
