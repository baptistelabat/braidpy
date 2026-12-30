# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The strands of a braid in groups to colour together: the strands of a
machine's track, of a sinnet's, of a cable's bundle."""

from itertools import pairwise

import pytest

from braidpy.apps.web import build
from braidpy.apps.web._settings import Cabled


def _kinds(result):
    return {g["name"]: g["groups"] for g in result["groupings"]}


def _groups(result, kind):
    return [strand.get("group", {}).get(kind) for strand in result["strands"]]


def _places(result, kind):
    return [strand.get("place", {}).get(kind) for strand in result["strands"]]


def test_a_cables_strands_are_grouped_by_bundle():
    result = build({"source": "cabled", **Cabled.starts}, tighten=False)
    assert _kinds(result)["Bundle"] == ["Bundle 1", "Bundle 2", "Bundle 3"]
    # The bundles first, then its tracks and the loops of its closure.
    assert [kind["name"] for kind in result["groupings"]] == ["Bundle", "Track", "Loop"]
    assert _groups(result, "Bundle") == [0, 0, 1, 1, 2, 2]
    assert _places(result, "Bundle") == [0, 1, 0, 1, 0, 1]


@pytest.mark.parametrize(
    "name, tracks, sizes",
    [
        # One curve each way round the ring, as the track plan draws them.
        ("tubular_8", 2, [4, 4]),
        ("tubular_16", 2, [8, 8]),
        # A flat braid's one track, all its carriers on it.
        ("flat_9", 1, [9]),
        # A multiband machine's bands are its tracks.
        ("multiband_10_15_10", 3, [10, 15, 10]),
    ],
)
def test_a_machines_yarns_are_grouped_by_the_track_the_plan_draws(name, tracks, sizes):
    result = build({"source": "machine", "name": name, "cycles": 1}, tighten=False)
    # As many tracks as the track plan draws, and as many strands on each.
    assert len(result["timeline"]["tracks"]) == tracks
    assert len(_kinds(result)["Track"]) == tracks
    groups = _groups(result, "Track")
    assert [groups.count(g) for g in range(tracks)] == sizes
    # Along each, places from 0 and all told apart.
    for g in range(tracks):
        along = sorted(p for p, k in zip(_places(result, "Track"), groups) if k == g)
        assert along == list(range(sizes[g]))


def test_a_machines_yarns_are_also_grouped_by_the_slot_cycle():
    result = build(
        {"source": "machine", "name": "tubular_8", "cycles": 1}, tighten=False
    )
    # Four cycles of two carriers: finer than the two tracks the plan draws.
    assert _groups(result, "Cycle") == [0, 0, 1, 1, 2, 2, 3, 3]
    assert len(_kinds(result)["Cycle"]) == 4


def test_a_core_is_in_no_group():
    result = build(
        {"source": "machine", "name": "princess", "cycles": 1}, tighten=False
    )
    core = [s for s in result["strands"] if "group" not in s]
    assert len(core) == 1


def test_a_sinnets_strands_are_grouped_by_the_track_that_moves_them():
    from braidpy.catalogs.solid_sinnets import CATALOG
    from braidpy.making.ashley import shape_tracks
    from braidpy.making.ashley_solid_sinnet import strand_tracks

    for name in ("abok_3042", "abok_3047", "abok_3073"):
        sinnet = CATALOG[name].make()
        found = strand_tracks(sinnet)
        # Every strand is on a track, and the sinnet's tracks are the ones used.
        assert sorted(found) == list(range(1, sinnet.n_strands + 1))
        assert {t for t, _ in found.values()} == set(
            range(len(shape_tracks(sinnet.moves)))
        )
    result = build(
        {"source": "sinnet", "name": "abok_3042", "cycles": 1}, tighten=False
    )
    assert len(_kinds(result)["Track"]) == 2
    assert sorted(_groups(result, "Track")) == [0] * 4 + [1] * 4


def test_a_disks_strands_are_grouped_by_the_slots_they_go_through():
    result = build({"source": "mobidai", "name": "KONGO_8", "cycles": 1}, tighten=False)
    groups = _groups(result, "Track")
    assert sorted(groups) == [0] * 4 + [1] * 4
    result = build(
        {"source": "mobidai", "name": "HAYATOMO_GENJI", "cycles": 1}, tighten=False
    )
    sizes = sorted(_groups(result, "Track").count(g) for g in range(4))
    assert sizes == [4, 4, 6, 6]


def test_a_braid_words_strands_are_grouped_by_the_loop_of_its_closure():
    result = build({"source": "word", "word": "1 3", "n_strands": 4}, tighten=False)
    # 1 3 swaps strands 0 and 1, and 2 and 3: two loops of two.
    groups = _groups(result, "Track")
    assert sorted(groups) == [0, 0, 1, 1]
    assert groups[0] == groups[1] and groups[2] == groups[3]


def test_carriers_follow_each_other_along_a_track_in_the_order_they_go_by():
    """A track's carriers are placed by simulating them: the order they come to
    its first gear.  On a tubular machine the carriers of two slot cycles
    that share a track go round it in turn, one of each after the other."""
    from braidpy.catalogs.machines import CATALOG
    from braidpy.making.horn_gear import carrier_curves, carrier_cycles

    machine = CATALOG["tubular_16"].make()
    carriers = machine.default_carriers()
    curves = carrier_curves(machine, carriers)
    cycles = carrier_cycles(machine, carriers)
    for curve in {c for c, _ in curves.values()}:
        along = sorted((place, k) for k, (c, place) in curves.items() if c == curve)
        assert [p for p, _ in along] == list(range(len(along)))
        cycle_along = [cycles[k][0] for _, k in along]
        # Neighbours along the track are of different cycles, alternately.
        assert all(a != b for a, b in pairwise(cycle_along))


def test_a_braid_words_tracks_are_the_cycles_of_its_repeating_unit():
    """A word's tracks are found in its word as a machine's are: made once, its
    repeating unit takes strands round one another, and the cycles of that are
    the tracks.  1 2 made three times is pure, but its unit is a 3-cycle."""
    repeated = build(
        {"source": "word", "word": "1 2 1 2 1 2", "n_strands": 3}, tighten=False
    )
    assert _groups(repeated, "Track") == [0, 0, 0]
    assert sorted(_places(repeated, "Track")) == [0, 1, 2]
    # Nothing repeats and the word is pure: each strand goes round alone.
    pure = build({"source": "word", "word": "1 1 2 2", "n_strands": 3}, tighten=False)
    assert sorted(_groups(pure, "Track")) == [0, 1, 2]


def test_a_drifting_disks_loops_come_together_as_cycles_are_made():
    """Kongo gumi's tracks are two groups of four whatever the cycles made, but
    the loops of its closure are those of the braid made: it drifts a slot a
    cycle, so after two cycles the two groups have exchanged places and are
    one loop, and after eight are two again."""

    def loops(cycles):
        result = build(
            {"source": "mobidai", "name": "KONGO_8", "cycles": cycles}, tighten=False
        )
        assert sorted(_groups(result, "Track")) == [0] * 4 + [1] * 4
        groups = _groups(result, "Loop")
        return sorted(groups.count(g) for g in set(groups))

    assert loops(1) == [1, 1, 1, 1, 4]
    assert loops(2) == [8]
    assert loops(8) == [4, 4]


def _colors(spec):
    return [strand["colour"] for strand in build(spec, tighten=False)["strands"]]


def test_structured_braids_start_in_shades_of_a_color_a_track():
    """A machine, a sinnet and a disk, where there are several tracks and one
    of them has several strands, start with each track in shades of one color
    of the palette; with every strand alone on its track, or all on one, the
    colors they had stay; and a disk keeps its author's."""
    from braidpy.utils import PALETTE

    # Two tracks of four: a color each, each in shades.
    machine = _colors({"source": "machine", "name": "tubular_8", "cycles": 1})
    assert [c in PALETTE for c in machine].count(True) == 2
    assert machine[0] != machine[1] and machine[4] != machine[5]
    sinnet = _colors({"source": "sinnet", "name": "abok_3042", "cycles": 1})
    assert len(set(sinnet)) == len(sinnet) and sum(c in PALETTE for c in sinnet) == 2
    # One track: the colors each strand had.
    assert _colors({"source": "machine", "name": "flat_9", "cycles": 1}) == PALETTE[:9]
    assert _colors({"source": "sinnet", "name": "abok_2965", "cycles": 1}) == [
        "#ff0000",
        "#00ff00",
        "#0000ff",
    ]
    # A catalogued disk whose colors nobody chose is in shades a track; one
    # whose author did keeps them.
    for name in ("EDO_YATSU", "MOJIKOU_YATSUSE_GUMI"):
        disk = _colors({"source": "mobidai", "name": name, "cycles": 1})
        assert len(set(disk)) == len(disk) and sum(c in PALETTE for c in disk) == 2
    assert set(_colors({"source": "mobidai", "name": "KONGO_8", "cycles": 1})) == {
        "red",
        "green",
    }
    assert "white" in _colors(
        {"source": "mobidai", "name": "MOJIKOU_RIKYU_GUMI_ARARE", "cycles": 1}
    )
