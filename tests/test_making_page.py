# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""What Braid Studio shows of the braid made other ways:
braidpy.apps.web.making.for_page and sinnet_for_page."""

import pytest

from braidpy import Braid
from braidpy.apps.web import build
from braidpy.apps.web.making import for_page, sinnet_for_page
from braidpy.braid_pattern import alike
from braidpy.making.disk import DiskMoves, disk_braid


def _info(spec):
    return build({**spec, "iterations": 0}, tighten=False)["info"]


PLAIT = {"source": "word", "word": "1 -2", "n_strands": 3, "repeat": 6}


def test_the_plait_shown_as_a_disk_and_a_lace_card():
    shown = for_page(_info(PLAIT))
    assert shown["crossings"] == 2  # its repeating unit
    disk = shown["disk"]
    assert disk["spec"]["cycles"] == 6  # as many as the braid shown repeats
    moves = DiskMoves(
        32,
        tuple(int(s) for s in disk["spec"]["slots"].split()),
        tuple(tuple(int(p) for p in m.split(">")) for m in disk["moves"].split(", ")),
    )
    assert alike(disk_braid(moves), Braid((1, -2), 3))
    lace = shown["lace"]
    # Begun a notch along, every crossing on a gear of its sign.
    assert lace["gears"] == 4 and lace["threading"] == "B-C C-D D-A"
    assert lace["steps"] == 2
    # The gears named, then two lines a step: anticlockwise, then clockwise.
    assert len(lace["card"].splitlines()) == 1 + 2 * lace["steps"]


def test_braid_studio_makes_what_it_shows():
    made = build({**for_page(_info(PLAIT))["disk"]["spec"], "iterations": 0})
    word = tuple(int(g) for g in made["info"]["word"].split())
    assert Braid(word, 3) == Braid((1, -2) * 6, 3)


@pytest.mark.parametrize(
    "spec",
    [
        PLAIT,
        # Two plaits side by side, as on a line of three gears whose middle
        # one is split between them.
        {"source": "word", "word": "1 -2 4 -5", "n_strands": 6, "repeat": 3},
    ],
)
def test_braid_studio_makes_the_lace_card_it_shows(spec):
    """The lace machine shown is one the page makes, from its own address:
    the same braid comes off it, however written (braidpy.conjugacy)."""
    from braidpy.conjugacy import same_pattern as proven

    lace = for_page(_info(spec))["lace"]["spec"]
    assert lace["name"] == "custom" and lace["cycles"] == spec["repeat"]
    made = build({**lace, "iterations": 0}, tighten=False)["info"]
    word = tuple(int(g) for g in made["word"].split())
    shown = tuple(int(g) for g in spec["word"].split())
    n = spec["n_strands"]
    assert made["n_strands"] == n
    assert proven(Braid(word, n), Braid(shown, n))


def test_ashley_s_stand_is_searched_for_when_asked():
    found = sinnet_for_page(_info(PLAIT))
    assert found["spec"]["counts"] == "2 1"
    assert found["spec"]["moves"] == "1>2, 2>1"
    assert found["spec"]["cycles"] == 6  # as many as the braid shown repeats


def test_a_sinnet_found_is_made_as_long_as_the_stand_takes():
    """Ashley's flat sinnet of 7 (#2968), made as many times as the braid
    shown repeats its unit -- fourteen -- or as near as the stand will take,
    which is twelve.  Asking fourteen is refused when the link is followed.
    """
    found = sinnet_for_page(
        _info(
            {"source": "word", "word": "1 2 3 -6 -5 -4", "n_strands": 7, "repeat": 14}
        )
    )
    assert found["spec"]["counts"] == "4 3"
    assert found["spec"]["cycles"] == 12
    build({**found["spec"], "iterations": 0}, tighten=False)


def test_a_braid_with_no_word_has_nothing_shown():
    # Its carriers meet two steps in: the machine stops, and reads no word.
    info = _info({"source": "machine", "name": "flat_3", "carriers": "A:1 B:2"})
    assert for_page(info) == {}
    assert sinnet_for_page(info)["spec"] is None


def test_the_twin_plait_machine_is_made_on_a_lace_machine():
    """Two plaits braided at once on a line with a split gear: its lace card
    is a link to a lace machine making the same braid."""
    from braidpy.conjugacy import same_pattern as proven

    shown = _info({"source": "machine", "name": "twin_plait"})
    made = build({**for_page(shown)["lace"]["spec"], "iterations": 0}, tighten=False)

    def braid(info):
        word = tuple(int(g) for g in info["word"].split())
        return Braid(word, info["n_strands"])

    assert proven(braid(shown), braid(made["info"]))


def test_a_link_asks_for_no_more_passes_than_its_source_takes():
    """The rectangular braid of 14 repeats its unit fourteen times, where
    Ashley's stand takes twelve: the link asks for twelve and is drawn,
    rather than asking fourteen and being refused when it is followed.  The
    disk and the lace machine take fourteen, so those are left alone.
    """
    from braidpy.apps.web._settings import Sinnet
    from braidpy.catalogs.braids import RECTANGULAR_14

    spec = {"source": "word", "word": RECTANGULAR_14, "n_strands": 14, "repeat": 14}
    info = _info(spec)
    shown = for_page(info)
    assert shown["disk"]["spec"]["cycles"] == 14
    assert shown["lace"]["spec"]["cycles"] == 14
    offered = sinnet_for_page(info, time_limit_s=0.5)
    sinnet = offered["spec"] or offered["exact"]
    assert sinnet["cycles"] == Sinnet.cycles.high == 12
    # Followed, it makes a braid rather than being turned away.
    made = build({**sinnet, "iterations": 0}, tighten=False)
    assert made["info"]["n_strands"] == 14


def test_a_tube_is_shown_made_as_a_tube():
    """A braid made round a core on a ring of gears: its card made as a
    tube, the shortest stretch of the cycle that repeated makes it, round a
    core; made as the link says, its braid round the core is the
    machine's, exactly."""
    from braidpy.annulus_braid import cored_word
    from braidpy.catalogs.machines import CATALOG
    from braidpy.making.horn_gear.word import ring_word
    from braidpy.making.lace import card_program, gear_number, read_card
    from braidpy.making.ring_program import RingProgram

    info = _info({"source": "machine", "name": "tubular_16", "cycles": 1})
    lace = for_page(info)["lace"]
    spec = lace["spec"]
    assert lace["tube"] and spec["core"] == "yarn"
    assert spec["cycles"] == 8 and lace["steps"] < 10
    gears = spec["n_gears"]
    notches = [gear_number(name.split("-")[0]) for name in spec["carriers"].split()]
    once = card_program(gears, read_card(spec["card"], gears), notches)
    whole = RingProgram(once.n_places, once.start, once.rows * spec["cycles"])
    moves, n = whole.ring_word()
    machine = ring_word(CATALOG["tubular_16"].make())
    assert Braid(tuple(cored_word(moves, n)), n + 1) == machine.cored()


@pytest.mark.parametrize(
    "spec",
    [
        {"source": "machine", "name": "flat_4", "cycles": 1},
        PLAIT,
    ],
)
def test_a_braid_not_made_round_a_core_is_shown_as_before(spec):
    assert not for_page(_info(spec))["lace"]["tube"]


def test_a_cable_laid_double_is_made_as_its_outer_braid_on_doubled_bobbins():
    """ABOK #2972, the plait laid double: on a disk, as the plait itself,
    each of its three bobbins wound with two yarns; the moves make the
    plait."""
    shown = for_page(_info({"source": "cabled", "repeat": 6, "inside": "laid"}))
    bundled = shown["bundled"]
    assert bundled["yarns"] == [2, 2, 2]
    moves = DiskMoves(
        bundled["spec"]["n_slots"],
        tuple(int(s) for s in bundled["spec"]["slots"].split()),
        tuple(
            tuple(int(p) for p in m.split(">")) for m in bundled["moves"].split(", ")
        ),
    )
    assert alike(disk_braid(moves), Braid((1, -2), 3))
    assert len(bundled["moves"].split(", ")) < len(shown["disk"]["moves"].split(", "))


def test_a_braid_whose_bundles_twist_is_not_made_on_doubled_bobbins():
    shown = for_page(_info({"source": "cabled", "repeat": 6, "inside": "twisted"}))
    assert "bundled" not in shown
    assert "bundled" not in for_page(_info(PLAIT))


@pytest.mark.parametrize(
    "spec",
    [
        PLAIT,
        {"source": "word", "word": "1 -2 4 -5", "n_strands": 6, "repeat": 3},
    ],
)
def test_braid_studio_makes_the_hexagonal_programme_it_shows(spec):
    """The hexagonal machine shown, its bobbins routed across the grid, is
    one the page makes, from its own address: the braid comes off it, its
    strands in another row, its unit repeated (braidpy.conjugacy)."""
    from braidpy.conjugacy import same_pattern as proven

    shown = for_page(_info(spec))["hexagonal"]
    assert shown["gears"] == 7 and len(shown["threading"].split()) == spec["n_strands"]
    assert len(shown["program"].splitlines()) == shown["steps"]
    hexagonal = shown["spec"]
    assert hexagonal["name"] == "custom" and hexagonal["switches"] == "yes"
    made = build({**hexagonal, "iterations": 0}, tighten=False)
    assert made["title"].startswith("Your own programme, 7 gears")
    word = tuple(int(g) for g in made["info"]["word"].split())
    unit = tuple(int(g) for g in spec["word"].split())
    n = spec["n_strands"]
    # Read over the steps that bring every rotor back square: two passes.
    assert proven(Braid(word, n), Braid(unit * 2, n))


def test_the_page_functions_moved_from_making_still_answer_there():
    """Moved to braidpy.apps.web.making, Braid Studio's own: the old names answer
    for a release, warning."""
    import braidpy.apps.web.making
    import braidpy.making

    for name in ("for_page", "sinnet_for_page", "TUBE_CORE"):
        with pytest.warns(DeprecationWarning, match=f"braidpy.apps.web.making.{name}"):
            assert getattr(braidpy.making, name) is getattr(
                braidpy.apps.web.making, name
            )


def test_the_lace_card_made_for_the_gears_asked():
    info = _info({"source": "machine", "name": "tubular_12", "cycles": 1})
    fewest = for_page(info)["lace"]
    asked = for_page(info, gears=32)["lace"]
    assert asked["gears"] == 32 and asked["gears"] > fewest["gears"]


def test_gears_that_cannot_be_asked_say_why_instead_of_a_card():
    info = _info(PLAIT)
    for gears in (13, 100, 2):
        shown = for_page(info, gears=gears)
        assert "lace" not in shown and shown["lace_error"]
