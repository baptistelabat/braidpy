# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/gearmodel.js, the drawn editor's model of a horn gear machine: what
it writes, read by braidpy, is the machine drawn."""

import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

from braidpy.apps.web.machines import machine_geometry
from braidpy.making.horn_gear.described import graph_of, machine_from_graph
from braidpy.making.horn_gear.layout import compute_layout

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "gears_cases.mjs"


def _run(tmp_path, **job):
    path = tmp_path / "job.json"
    path.write_text(json.dumps(job))
    out = subprocess.run(
        ["node", str(CASES), str(path)], capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


def _meshing(machine):
    """What meshes with what, whichever way round and in whatever order."""
    return {frozenset((c.gear_a, c.gear_b)) for c in machine.connections}


@pytest.mark.parametrize("name", ["flat_9", "tubular_8", "soutache_5", "twin_plait"])
def test_a_machine_drawn_is_written_as_the_machine(tmp_path, name):
    """Read from braidpy's drawing and written again: the same gears mesh,
    the same slots, the same split gears."""
    shape = machine_geometry(name)
    if shape["graph"] is None:
        pytest.skip("not a machine of gears")
    n_slots = shape["graph"]["n_slots"]
    text = _run(tmp_path, shape=shape, n_slots=n_slots, placed=False)["text"]
    written = machine_from_graph(text, n_slots=n_slots)
    original = machine_from_graph(shape["graph"]["graph"], n_slots=n_slots)
    assert _meshing(written) == _meshing(original)
    assert {g: v.n_slots for g, v in written.gears.items()} == {
        g: v.n_slots for g, v in original.gears.items()
    }
    assert graph_of(written)[0].split()[-1:] == graph_of(original)[0].split()[-1:]


def test_a_machine_placed_freely_keeps_every_gear_where_it_is_drawn(tmp_path):
    shape = machine_geometry("tubular_8")
    text = _run(tmp_path, shape=shape, n_slots=4, placed=True)["text"]
    layout = compute_layout(machine_from_graph(text, n_slots=4))
    for gear in shape["gears"]:
        x, y = layout[gear["name"]]
        assert x == pytest.approx(gear["x"], abs=1e-4)
        assert y == pytest.approx(gear["y"], abs=1e-4)


def test_snapped_a_gear_goes_against_another_a_quarter_turn_apart(tmp_path):
    out = _run(tmp_path, steps=[["add", 0, 0, 4]], n_slots=4, placed=False)
    assert sorted((round(x, 9), round(y, 9)) for x, y in out["spots"]) == [
        (-4, 0),
        (0, -4),
        (0, 4),
        (4, 0),
    ]
    assert out["alone"] == ["A"]


def test_four_gears_snapped_in_a_square_make_a_ring_that_turns(tmp_path):
    """Each gear put against the last, the fourth against the first too: a
    ring of four, meshing where they touch, braidpy reading it as the ring
    it is, laid out or placed as drawn."""
    steps = [["add", 0, 0, 4], ["add", 4, 0, 4], ["add", 4, 4, 4], ["add", 0, 4, 4]]
    laid = _run(tmp_path, steps=steps, n_slots=4, placed=False)
    machine = machine_from_graph(laid["text"], n_slots=4)
    assert _meshing(machine) == {
        frozenset(p) for p in [("A", "B"), ("B", "C"), ("C", "D"), ("D", "A")]
    }
    assert not laid["alone"]
    placed = _run(tmp_path, steps=steps, n_slots=4, placed=True)["text"]
    assert placed.endswith("A@0,0 B@4,0 C@4,4 D@0,4")
    assert compute_layout(machine_from_graph(placed, n_slots=4))["C"] == (4.0, 4.0)


def test_a_gear_against_two_at_once_closes_the_ring(tmp_path):
    """Two gears apart, a third where it touches both: snapped there, it
    meshes with both."""
    out = _run(
        tmp_path, steps=[["add", 0, 0, 4], ["add", 4, 0, 4]], n_slots=4, placed=False
    )
    both = [
        (x, y)
        for x, y in out["spots"]
        if math.isclose(math.hypot(x, y), 4) and math.isclose(math.hypot(x - 4, y), 4)
    ]
    assert len(both) == 2


def test_a_gear_moved_away_meshes_no_more_and_one_moved_in_does(tmp_path):
    steps = [["add", 0, 0, 4], ["add", 4, 0, 4], ["add", 8, 0, 4], ["move", "C", 0, 4]]
    out = _run(tmp_path, steps=steps, n_slots=4, placed=False)
    machine = machine_from_graph(out["text"], n_slots=4)
    assert _meshing(machine) == {frozenset(("A", "B")), frozenset(("A", "C"))}


def test_a_gear_split_is_written_on_its_axle_and_each_part_meshes_its_own(tmp_path):
    """A row of three, the middle split, its contact with the third clicked
    over to its second part: the twin plait, braidpy reads, B's halves each
    meeting one neighbour."""
    steps = [
        ["add", 0, 0, 4],
        ["add", 4, 0, 4],
        ["add", 8, 0, 4],
        ["split", "B"],
        ["click", "Ba", "C"],
    ]
    out = _run(tmp_path, steps=steps, n_slots=4, placed=False)
    assert out["radii"]["Ba+Bb"] == pytest.approx(math.sqrt(8))
    machine = machine_from_graph(out["text"], n_slots=4)
    assert _meshing(machine) == {frozenset(("A", "Ba")), frozenset(("Bb", "C"))}
    assert "Ba+Bb" in out["text"]


def test_a_gear_removed_takes_its_meshing_with_it(tmp_path):
    steps = [["add", 0, 0, 4], ["add", 4, 0, 4], ["add", 8, 0, 4], ["remove", "C"]]
    out = _run(tmp_path, steps=steps, n_slots=4, placed=False)
    assert out["text"] == "A-B"


def test_a_gear_of_its_own_slots_is_written_so(tmp_path):
    steps = [["add", 0, 0, 4], ["add", 2 + math.sqrt(6), 0, 6]]
    out = _run(tmp_path, steps=steps, n_slots=4, placed=False)
    assert out["text"] == "A-B:6"
    assert machine_from_graph(out["text"], n_slots=4).gears["B"].n_slots == 6


def test_gears_that_mesh_turn_opposite_ways(tmp_path):
    """A ring of four: neighbours turn opposite ways, round the ring and
    back again."""
    steps = [["add", 0, 0, 4], ["add", 4, 0, 4], ["add", 4, 4, 4], ["add", 0, 4, 4]]
    out = _run(tmp_path, steps=steps, n_slots=4, placed=False)
    assert out["turn"] == {"A": 0, "B": 1, "C": 0, "D": 1}


def test_gears_meshing_nothing_turn_as_they_please(tmp_path):
    """Two gears apart, each separate: both begun the same way."""
    out = _run(
        tmp_path, steps=[["add", 0, 0, 4], ["add", 20, 0, 4]], n_slots=4, placed=False
    )
    assert out["turn"] == {"A": 0, "B": 0}


def test_a_gear_split_keeps_one_turn_with_its_halves(tmp_path):
    """A split gear is one axle: one turn for it and its parts, its
    neighbour's the other way."""
    steps = [
        ["add", 0, 0, 4],
        ["add", 4, 0, 4],
        ["split", "A"],
    ]
    out = _run(tmp_path, steps=steps, n_slots=4, placed=False)
    assert set(out["turn"]) == {"Aa+Ab", "B"}
    assert out["turn"] == {"Aa+Ab": 0, "B": 1}
