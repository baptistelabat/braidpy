# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Horn gear braiding machines for the web page."""

import json

import pytest

from braidpy.apps.web import build
from braidpy.catalogs.machines import CATALOG as MACHINES


def test_a_machine_braids_its_cores_in_as_yarns():
    """A core is a yarn that stays where it enters the braid: it is tightened
    with the others, and ends up inside, among them."""
    import numpy as np

    result = build({"source": "machine", "name": "soutache_5", "cycles": 2})
    cores = [s for s in result["strands"] if s["name"].startswith("Core")]
    yarns = [s for s in result["strands"] if not s["name"].startswith("Core")]
    assert [s["name"] for s in cores] == ["Core axial_A", "Core axial_B"]
    assert len(yarns) == 5
    # Each core counted in its word as a strand standing still.
    assert result["info"]["n_strands"] == 7
    assert max(abs(int(g)) for g in result["info"]["word"].split()) == 6
    # Half way up, each core is among the yarns, not off to one side.
    middle = len(cores[0]["points"]) // 2
    xy = np.array([s["points"][middle][:2] for s in yarns])
    low, high = xy.min(axis=0), xy.max(axis=0)
    for core in cores:
        assert np.all(low <= core["points"][middle][:2])
        assert np.all(core["points"][middle][:2] <= high)


@pytest.mark.parametrize("cores", ["yarn", "rigid"])
@pytest.mark.slow
def test_a_machines_cores_never_cross_or_touch_a_yarn(cores):
    """Each core keeps its own place, down to the fell: the yarns are pushed
    off it, and the two cores never come together, let alone pass."""
    import numpy as np

    result = build(
        {"source": "machine", "name": "soutache_7", "cycles": 2, "core": cores}
    )
    d = result["yarn_diameter"]
    assert result["info"]["closest_approach"] >= 0.99 * d
    a, b = [
        np.array(s["points"]) for s in result["strands"] if s["name"].startswith("Core")
    ]
    gap = a[:, :2] - b[:, :2]
    assert np.linalg.norm(gap, axis=1).min() >= 0.99 * d
    # Never on the other side of one another.
    assert np.all(gap[:, 0] * gap[0, 0] > 0)


def test_a_rigid_core_stays_straight_and_a_yarn_core_gives_way():
    import numpy as np

    def spread(cores):
        result = build(
            {"source": "machine", "name": "soutache_5", "cycles": 2, "core": cores}
        )
        core = next(s for s in result["strands"] if s["name"].startswith("Core"))
        xy = np.array(core["points"])[:, :2]
        return float(np.ptp(xy, axis=0).max())

    assert spread("rigid") < 1e-9
    assert spread("yarn") > 0


def test_a_core_is_the_machines_own_none_yarn_or_rigid():
    with pytest.raises(ValueError, match="own, none, yarn, rigid"):
        build({"source": "machine", "name": "soutache_5", "core": "glass"})


def _cores(result):
    return [s for s in result["strands"] if s["name"].startswith("Core")]


def test_a_link_made_before_keeps_its_cores():
    """``cores`` said how stiff a machine's own cores were: it still does,
    and adds none to a machine without."""
    for name, stiff in (("soutache_5", "rigid"), ("tubular_8", "rigid")):
        old = build(
            {"source": "machine", "name": name, "cycles": 1, "cores": stiff},
            tighten=False,
        )
        new = build(
            {"source": "machine", "name": name, "cycles": 1, "core": "own"},
            tighten=False,
        )
        assert len(_cores(old)) == len(_cores(new))
    rigid = build({"source": "machine", "name": "soutache_5", "cores": "rigid"})
    assert (
        rigid["notes"]
        == build({"source": "machine", "name": "soutache_5", "core": "rigid"})["notes"]
    )


def test_a_machine_can_braid_without_its_cores():
    result = build({"source": "machine", "name": "soutache_5", "core": "none"})
    assert _cores(result) == []
    assert "word" in result["info"]


@pytest.mark.parametrize(
    "source, name", [("machine", "tubular_8"), ("lace", "lace_tubular_8")]
)
@pytest.mark.parametrize("core", ["yarn", "rigid"])
def test_a_ring_of_gears_braids_round_a_core_down_its_hole(source, name, core):
    """The core stands on the axis, the yarns all round it, none passing
    through it; a rigid one stays straight.  It goes on to the marudai
    after the bobbins."""
    import numpy as np

    result = build({"source": source, "name": name, "cycles": 1, "core": core})
    (made,) = _cores(result)
    assert made["name"] == "Core centre"
    assert result["info"]["closest_approach"] >= 0.99 * result["yarn_diameter"]
    points = np.array(made["points"])
    yarns = [np.array(s["points"]) for s in result["strands"] if s is not made]
    middle = len(points) // 2
    angles = sorted(
        np.arctan2(*(y[middle, 1::-1] - points[middle, 1::-1])) for y in yarns
    )
    gaps = np.diff([*angles, angles[0] + 2 * np.pi])
    assert gaps.max() < np.pi, "the yarns all round the core"
    if core == "rigid":
        assert np.ptp(points[:, :2], axis=0).max() < 1e-9
    assert "word" not in result["info"]
    if source == "lace":
        assert result["disk"]["core"] == core
        assert len(result["disk"]["start"]) == len(yarns)


def test_a_core_needs_a_hole_to_go_down():
    """A flat machine has none, nor the line folded round of the multiband
    machine, nor a ring of four lace gears, whose bobbins cross its middle."""
    for source, name in (
        ("machine", "flat_3"),
        ("machine", "multiband_10_15_10"),
        ("lace", "lace_dutch"),
    ):
        with pytest.raises(ValueError, match="nowhere for a core"):
            build({"source": source, "name": name, "core": "yarn"})


@pytest.mark.parametrize(
    "spec, message",
    [
        ({"source": "machine", "name": "nope"}, "No machine"),
    ],
)
def test_what_cannot_be_made_is_explained(spec, message):
    with pytest.raises(ValueError, match=message):
        build(spec)


def test_a_machine_has_no_disk_to_turn_with():
    """A machine's braid does not hang from a disk: nothing turns it."""
    machine = build(
        {"source": "machine", "name": "flat_3", "cycles": 1, "iterations": 5}
    )
    assert "turn" not in machine["timeline"]


@pytest.mark.parametrize(
    "spec, made",
    [
        ({"source": "machine", "name": "tubular_8", "cycles": 1}, None),
        ({"source": "machine", "name": "flat_3", "cycles": 2}, 2),
    ],
)
def test_a_braid_says_how_many_repeats_were_made(spec, made):
    """Beside how many repeats make it pure, how many were made — and so
    whether what was made is."""
    info = build(spec, tighten=False)["info"]
    assert info.get("made") == made
    if made:
        assert info["pure"] == (made % info["pure_after"] == 0)


def test_a_machine_is_drawn_for_the_page_to_load_by_hand():
    """Its gears, where their slots are, and its own loading."""
    from braidpy.apps.web import machine_geometry
    from braidpy.apps.web.machines import _machines

    shape = machine_geometry("tubular_8")
    json.dumps(shape)
    assert {g["name"] for g in shape["gears"]} == {"A", "B", "C", "D"}
    for gear in shape["gears"]:
        assert {"x", "y", "radius", "ride", "slots", "direction", "angles"} <= set(gear)
    assert shape["contacts"]
    own = _machines()["tubular_8"].make().default_carriers()
    assert shape["loading"] == [list(own[k]) for k in sorted(own)]


def test_a_machine_drawn_once_is_drawn_from_what_it_said():
    """The page asks again as it loads a machine by hand, and each ask of
    the same machine is answered from the first: a machine of many gears
    takes seconds to make from its graph, and typing it in asks often."""
    from braidpy.apps.web import machine_geometry

    drawn = machine_geometry("twin_plait")
    assert machine_geometry("twin_plait") is drawn
    json.dumps(drawn)


def test_a_machine_loaded_by_hand():
    """Its carriers given as gear:slot: its own loading is the same braid; a
    carrier fewer, a yarn fewer."""
    from braidpy.apps.web import machine_geometry

    loading = machine_geometry("flat_9")["loading"]
    text = " ".join(f"{g}:{s}" for g, s in loading)
    spec = {"source": "machine", "name": "flat_9", "cycles": 1}
    own = build(spec, tighten=False)
    same = build({**spec, "carriers": text}, tighten=False)
    assert same["info"] == own["info"]
    fewer = build({**spec, "carriers": " ".join(text.split()[1:])}, tighten=False)
    assert len(fewer["strands"]) == len(own["strands"]) - 1


def test_carriers_that_meet_stop_the_braiding():
    """Two carriers meeting stops the machine: the braid is made up to there,
    and the note says where."""
    from braidpy.apps.web import machine_geometry

    loading = machine_geometry("flat_9")["loading"]
    # One carrier more, on A:1, meets another four steps on.
    crowded = " ".join(f"{g}:{s}" for g, s in loading) + " A:1"
    result = build(
        {"source": "machine", "name": "flat_9", "cycles": 2, "carriers": crowded},
        tighten=False,
    )
    assert any("stopped" in note for note in result["notes"])
    assert result["info"]["collision"]["step"] == 4
    # Ringed where they started, the one added among them.
    assert ["A", 1] in result["info"]["collision"]["at"]
    assert len(result["strands"]) == len(loading) + 1


def test_carriers_that_meet_at_once_cannot_be_braided():
    with pytest.raises(ValueError, match="meet as soon as"):
        build(
            {"source": "machine", "name": "tubular_8", "carriers": "A:0 B:0"},
            tighten=False,
        )


@pytest.mark.parametrize(
    "carriers, message",
    [
        ("A:0 A:0", "same"),
        ("Z:0", "No gear"),
        ("A:99", "slot"),
        ("A0", "gear:slot"),
        ("none", "at least one"),
    ],
)
def test_a_loading_that_cannot_be_braided_says_so(carriers, message):
    with pytest.raises(ValueError, match=message):
        build(
            {"source": "machine", "name": "tubular_8", "carriers": carriers},
            tighten=False,
        )


@pytest.mark.parametrize("name", sorted(MACHINES))
def test_a_track_is_drawn_round_its_loop_once(name):
    """A carrier walked over its machine's period can go round its loop many
    times, as on the three-band machine, whose period is long.  Drawn so,
    and thinned to the points the page keeps, a track joined points laps
    apart by straight lines across the deck.  Each is drawn round once:
    thinned, it still follows its gears, a step never as long as half the
    smallest gear's radius."""
    import math
    from itertools import pairwise

    from braidpy.apps.web.machines import tracks
    from braidpy.making.horn_gear.layout import gear_radii

    machine = MACHINES[name].make()
    smallest = min(gear_radii(machine).values())
    for _, points, *_ in tracks(machine):
        steps = [math.dist(p, q) for p, q in pairwise(points)]
        assert max(steps) < smallest / 2


def test_a_machine_for_bobbins_twice_as_wide_is_twice_as_large():
    """The size note follows ``bobbin_diameter_mm``: every size in it, in
    mm, doubles with the bobbins."""
    import re

    def sizes(bobbin_mm):
        spec = {"source": "machine", "name": "tubular_8", "cycles": 1}
        if bobbin_mm is not None:
            spec["bobbin_diameter_mm"] = bobbin_mm
        made = build(spec, tighten=False)
        (note,) = [n for n in made["notes"] if n.startswith("Sized for bobbins")]
        return [float(x) for x in re.findall(r"(\d+(?:\.\d+)?) (?:to \d+ )?mm", note)]

    usual, wide = sizes(None), sizes(40.0)
    assert usual[0] == 20 and wide[0] == 40
    assert wide[1:] == pytest.approx([2 * x for x in usual[1:]], abs=1)


def test_a_lace_machine_offers_the_cardboards_of_its_card_to_cut():
    result = build(
        {"source": "lace", "name": "lace_flat6"}, tighten=False, kind_now=False
    )
    assert result["planform"].startswith("<?xml")
    assert 'inkscape:label="Engrave: numbers"' in result["planform"]
    assert "<section" in result["planform_print"]
    assert "rotate(" in result["planform_diagonal"]
    wide = build(
        {"source": "lace", "name": "lace_flat6", "card_width": 30},
        tighten=False,
        kind_now=False,
    )["planform"]
    assert wide != result["planform"]


def test_every_cardboard_setting_can_be_given_and_none_is_by_default():
    spec = {"source": "lace", "name": "lace_flat6"}
    plain = build(spec, tighten=False, kind_now=False)["planform"]
    # What the form gives when untouched is what was always made.
    defaults = {
        "card_pin_hole": 8,
        "card_lacing": 5,
        "card_lines": 0,
        "card_empty": 2,
        "card_segments": "",
        "card_number_side": "",
    }
    same = build({**spec, **defaults}, tighten=False, kind_now=False)["planform"]
    assert same == plain
    # And each, given, changes the cardboards.
    for setting, value in {
        "card_pin_hole": 6,
        "card_lacing": 4,
        "card_lines": 7,
        "card_empty": 3,
        "card_number_side": "left",
    }.items():
        changed = build({**spec, setting: value}, tighten=False, kind_now=False)
        assert changed["planform"] != plain, setting
    # The gears in each segment, as typed: eight gears, in 2 and 6 or all one.
    cut = build({**spec, "card_segments": "2 6"}, tighten=False, kind_now=False)
    assert cut["planform"] != plain
    one = build({**spec, "card_segments": "8"}, tighten=False, kind_now=False)
    assert one["planform"].startswith("<?xml")


def test_cardboard_settings_that_are_not_understood_are_told():
    for setting, value in [
        ("card_segments", "three"),
        ("card_segments", "3 / "),
        ("card_segments", "2 2"),
        ("card_number_side", "middle"),
    ]:
        result = build(
            {"source": "lace", "name": "lace_flat6", setting: value},
            tighten=False,
            kind_now=False,
        )
        assert "planform" not in result, (setting, value)
        assert any(n.startswith("Cardboards not made") for n in result["notes"])


def test_cardboards_that_do_not_fit_are_told_and_the_braid_still_made():
    result = build(
        {"source": "lace", "name": "lace_flat6", "card_hole": 99},
        tighten=False,
        kind_now=False,
    )
    assert "planform" not in result
    assert any("Cardboards not made" in note for note in result["notes"])
    assert result["strands"]


def test_a_ring_of_gears_says_where_its_ring_word_is_read_round():
    """The point the carriers are ordered by their angle about
    (:func:`~braidpy.making.horn_gear.word.annular_word`'s ``around``), to be
    marked on the machine's drawing and in the 3D view; none for a machine
    whose gears are not in one ring."""
    import numpy as np

    from braidpy.apps.web import machine_geometry
    from braidpy.making.horn_gear.word import deck_center

    shape = machine_geometry("tubular_12")
    assert shape["center"] == pytest.approx(
        list(deck_center(MACHINES["tubular_12"].make()))
    )
    # And the braid's own info says the same, in the frame its strands are in.
    result = build({"source": "machine", "name": "tubular_12", "iterations": 0})
    assert result["info"]["ring_center"] == pytest.approx(shape["center"])
    assert machine_geometry("flat_4")["center"] is None
    assert "ring_center" not in build({"source": "machine", "name": "flat_4"})["info"]
    assert np.isfinite(shape["center"]).all()


@pytest.mark.parametrize(
    "spec",
    [
        {"source": "mobidai", "name": "KONGO_8"},
        {"source": "word", "layout": "ring", "word": "1 2 3 -4", "n_strands": 4},
    ],
)
def test_a_disk_braid_and_a_ring_word_are_read_round_the_origin(spec):
    assert build({**spec, "iterations": 0})["info"]["ring_center"] == [0.0, 0.0]
