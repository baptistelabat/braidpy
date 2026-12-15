# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A machine's carrier tracks, as the demo draws them and Braid Studio shows
them: on the machine to load, and in the view of it turning."""

import numpy as np

from braidpy.apps import web
from braidpy.apps.web.machines import machine_geometry
from braidpy.catalogs.machines import CATALOG
from braidpy.making.horn_gear.layout import compute_layout
from braidpy.making.horn_gear.visualization import track_arcs, track_curves


def test_a_tubular_braid_has_a_track_each_way_round_and_a_plait_one():
    """The ring's carriers go round it both ways; the plait's all follow one
    figure of eight."""
    for name, count in [("tubular_8", 2), ("flat_3", 1)]:
        machine = CATALOG[name].make()
        curves = track_curves(machine, compute_layout(machine))
        assert len(curves) == count, name
        for _, points in curves:
            assert np.allclose(points[0], points[-1]), "closed"


def test_a_track_runs_round_each_gear_the_way_the_gear_turns():
    """A track is its arcs round the gears, one after another: each goes
    the way its gear turns, and ends where the next starts, at a contact —
    within a hundredth of a radius, each gear's carriers riding at their
    own; the page draws a curved arrow outside each, the way it goes."""
    for name in ("tubular_8", "flat_3"):
        machine = CATALOG[name].make()
        layout = compute_layout(machine)
        directions = {
            tuple(np.round(layout[g], 6)): gear.direction
            for g, gear in machine.gears.items()
        }
        for _, arcs in track_arcs(machine, layout):
            ends = []
            for cx, cy, r, start, end in arcs:
                assert np.sign(end - start) == directions[(round(cx, 6), round(cy, 6))]
                ends.append(
                    (
                        (cx + r * np.cos(start), cy + r * np.sin(start)),
                        (cx + r * np.cos(end), cy + r * np.sin(end)),
                    )
                )
            near = 0.01 * min(r for _, _, r, _, _ in arcs)
            for (_, out), (into, _) in zip(ends, ends[1:] + ends[:1]):
                assert np.allclose(out, into, atol=near), name


def test_a_track_lies_under_its_carriers():
    """Every carrier's path, seen from above, keeps to some track: within a
    twentieth of a gear's radius, which the carriers leave only where they
    hand over between gears."""
    made = web.build(
        {"source": "machine", "name": "tubular_8", "cycles": 1}, tighten=False
    )
    timeline = made["timeline"]
    tracks = np.vstack([np.asarray(t["points"]) for t in timeline["tracks"]])
    near = machine_geometry("tubular_8")["gears"][0]["radius"] / 20
    for strand in timeline["strands"]:
        for point in np.asarray(strand):
            assert np.min(np.hypot(*(tracks - point).T)) < near


def test_braid_studio_draws_the_tracks_on_the_machine_to_load():
    drawn = machine_geometry("tubular_8")
    assert [t["colour"] for t in drawn["tracks"]] == ["#e41a1c", "#377eb8"]
    # In the plane the gears are drawn in, round them.
    centers = np.array([[g["x"], g["y"]] for g in drawn["gears"]])
    for track in drawn["tracks"]:
        points = np.asarray(track["points"])
        assert np.allclose(points[0], points[-1])
        nearest = np.min(
            np.hypot(*(points[:, None] - centers[None]).transpose(2, 0, 1)), axis=1
        )
        # The points are rounded to 1e-4.
        assert np.max(nearest) <= max(g["radius"] for g in drawn["gears"]) + 1e-3


def test_a_long_track_is_thinned_but_stays_closed():
    track = machine_geometry("flat_9")["tracks"][0]["points"]
    assert len(track) <= 600 + 1
    assert track[0] == track[-1]


def test_a_machine_driven_by_a_programme_shows_the_circles_its_bobbins_may_take():
    """A lace machine has no tracks of its own: round each gear, in grey, the
    circle its bobbins may go round, at their radius, with a whole turn — a
    curved arrow on the page — each way its card turns it, in the colour of
    a gear turning that way; none for a gear the card never turns.  The
    view from above has them too."""
    from braidpy.apps.web._settings import POSSIBLE_TRACK_COLOR
    from braidpy.apps.web.machines import _machine
    from braidpy.making.horn_gear.layout import carrier_radius
    from braidpy.making.horn_gear.visualization import turning_color

    machine = _machine("lace_dutch")
    layout = compute_layout(machine)
    shown = machine_geometry("lace_dutch")["tracks"]
    ways = machine.turning_ways()
    assert len(shown) == len(machine.gears)
    for (name, gear), track in zip(machine.gears.items(), shown):
        assert track["colour"] == POSSIBLE_TRACK_COLOR
        r = carrier_radius(machine, layout, name)
        assert np.allclose(
            np.hypot(*(np.asarray(track["points"]) - layout[name]).T), r, atol=1e-3
        )
        assert [np.sign(end - start) for *_, start, end in track["turns"]] == list(
            ways[name]
        )
        assert track["turn_colours"] == [turning_color(way) for way in ways[name]]
    assert ways == {"A": (), "B": (-1,), "C": (1,), "D": ()}
    assert machine_geometry("lace_dutch")["tracks_possible"]
    assert not machine_geometry("tubular_8")["tracks_possible"]
    made = web.build(
        {"source": "lace", "name": "lace_dutch", "cycles": 1}, tighten=False
    )
    assert len(made["timeline"]["tracks"]) == len(machine.gears)
    assert made["timeline"]["tracks_possible"]


def test_tracks_count_a_path_once_with_its_carriers_phases():
    """slot_cycles follows every slot from step 0 and counts a path
    entered at another time as another cycle: three for the plait's one
    figure of eight, twelve for the three-band machine.  Grouping the
    carriers by the points they pass gives one and three, and says where
    along it each carrier is."""
    from braidpy.making.horn_gear.examples import flat_braid_3, flat_braid_4
    from braidpy.making.horn_gear.multiband import multiband_10_15_10
    from braidpy.making.horn_gear.tracks import slot_cycles, tracks

    plait = flat_braid_3()
    assert len(slot_cycles(plait)) == 3
    (track,) = tracks(plait)
    assert track.uniform and track.phases == (0, 1, 2) and track.n_steps == 6
    (uneven,) = tracks(flat_braid_4())
    assert not uneven.uniform and (uneven.n_phases, uneven.phases) == (8, (0, 2, 5, 7))
    bands = multiband_10_15_10()
    assert len(slot_cycles(bands)) == 12
    assert [len(t.carriers) for t in tracks(bands)] == [10, 15, 10]
    tubular = CATALOG["tubular_8"].make()
    assert [len(t.carriers) for t in tracks(tubular)] == [4, 4]


def test_a_flat_machine_s_track_is_its_braid_s():
    """Read off the machine and off the braid it makes, the same: carriers
    evenly spaced round one track make a braid of one uniform track, and
    unevenly spaced ones a braid that is not uniform."""
    from braidpy.braid import Braid
    from braidpy.making.horn_gear.examples import (
        flat_braid_3,
        flat_braid_4,
        flat_braid_9,
    )
    from braidpy.making.horn_gear.simulation import state_period
    from braidpy.making.horn_gear.tracks import tracks
    from braidpy.making.horn_gear.word import flat_word
    from braidpy.one_track import uniform_root

    for make in (flat_braid_3, flat_braid_4, flat_braid_9):
        machine = make()
        carriers = machine.default_carriers()
        (track,) = tracks(machine, carriers)
        word = flat_word(machine, carriers, n_steps=state_period(machine, carriers))
        root = uniform_root(Braid(tuple(word), len(carriers)))
        assert (root is not None) == track.uniform, make.__name__


def test_slot_cycles_answer_to_their_old_names_warning():
    import pytest

    from braidpy.making import horn_gear
    from braidpy.making.horn_gear import tracks

    for module, old, new in (
        (tracks, "compute_tracks", "slot_cycles"),
        (tracks, "compute_track", "slot_cycle"),
        (tracks, "tracks_summary", "slot_cycles_summary"),
        (horn_gear, "compute_tracks", "slot_cycles"),
        (horn_gear, "compute_track", "slot_cycle"),
    ):
        with pytest.warns(DeprecationWarning, match=new):
            assert getattr(module, old) is getattr(tracks, new)
