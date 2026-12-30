# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The moves of a kumihimo disk and of a sinnet, as legends and a page."""

from __future__ import annotations

from braidpy.apps.web import build
from braidpy.making.moves_page import disk_legends, moves_html, sinnet_legends


def test_a_move_over_a_strand_is_told():
    legends = disk_legends({0: 1, 1: 3}, [{0: 4}], 8)
    assert legends[0].text == (
        "The strand in slot 1 goes to slot 5, clockwise, over the strand in slot 3."
    )
    assert (legends[0].source, legends[0].target) == (0, 4)


def test_a_move_the_other_way_is_anticlockwise_on_a_clockwise_disk():
    legends = disk_legends({0: 5}, [{0: -2}], 8)
    assert "slot 3, anticlockwise, passing no strand" in legends[0].text


def test_the_disk_turned():
    legends = disk_legends({0: 1, 1: 3}, [{0: 2, 1: 2}, {0: 2}], 8)
    assert legends[0].text == "Turn the disk 2 slots clockwise."
    # The strands moved on: the second step moves the one now in slot 3.
    assert "slot 3 goes to slot 5" in legends[1].text


def test_moves_made_together_are_one_legend():
    legends = disk_legends({0: 1, 1: 5}, [{0: 1, 1: 1}, {0: 1, 1: 1}], 8)
    assert len(legends) == 2
    legends = disk_legends({0: 1, 1: 3, 2: 5}, [{0: 1, 1: 1}], 8)
    assert legends[0].text.startswith("At the same time: the strand in slot 1")


def test_a_sinnets_move_counts_the_strands_it_passes():
    legends = sinnet_legends([1, 2, 1, 0], [(1, 3)])
    assert legends[0].text == (
        "The right-hand strand of space 1 goes to space 3, anticlockwise, "
        "over the 2 strands in space 2."
    )
    assert legends[0].labels == ("1", "2", "1", "")


def test_a_sinnets_counts_move_on():
    legends = sinnet_legends([1, 1, 1, 1], [(1, 2), (2, 3)])
    assert legends[1].labels == ("", "2", "1", "1")


def test_even_spaces_go_clockwise_unless_all_right():
    assert "clockwise, " in sinnet_legends([1, 1, 1], [(2, 1)])[0].text
    assert "left-hand" in sinnet_legends([1, 1, 1], [(2, 1)])[0].text
    assert "anticlockwise" in sinnet_legends([1, 1, 1], [(2, 1)], True)[0].text


def test_the_page_has_its_title_and_every_move():
    page = moves_html("A <title>", disk_legends({0: 1}, [{0: 2}, {0: 2}], 8), "Intro")
    assert "<title>A &lt;title&gt;</title>" in page
    assert "<h1>A &lt;title&gt;</h1>" in page
    assert "Move 1</b> of 2" in page and "Move 2</b> of 2" in page
    assert page.count("<figure") == 2 and page.count("<svg") == 2


def test_studio_gives_a_page_for_a_disk_and_a_sinnet():
    for spec, words in [
        ({"source": "kumihimo", "pattern": "SRSR", "n_strands": 8}, "Turn the disk"),
        ({"source": "mobidai", "name": "KONGO_8"}, "goes to slot"),
        ({"source": "sinnet", "name": "abok_2965"}, "goes to space"),
    ]:
        page = build(spec)["moves_page"]
        assert "<h1>" in page and words in page, spec


def test_a_word_has_no_page():
    assert "moves_page" not in build({"source": "word", "word": "1 2 1 2"})


def test_a_disk_whose_strands_drift_says_how_to_repeat():
    # Kongo gumi: the strands end a cycle one slot round, the disk not turned.
    page = build({"source": "mobidai", "name": "KONGO_8"})["moves_page"]
    assert (
        "To repeat: make the same moves again, offset by 1 slot: every slot number 1 slot lower than before"
        in page
    )
    # A last legend after the moves, with no arrow.
    legends = disk_legends({0: 1}, [{0: 2}], 8, after="Then repeat.")
    assert [legend.text for legend in legends][-1] == "Then repeat."
    assert legends[-1].source is None
    # A kumihimo pattern comes back to where it began: nothing to say.
    assert (
        "To repeat"
        not in build({"source": "kumihimo", "pattern": "SRSR", "n_strands": 8})[
            "moves_page"
        ]
    )
