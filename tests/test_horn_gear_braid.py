# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The braid coming off a horn gear machine."""

import itertools
import math

import numpy as np
import pytest

from braidpy.catalogs.machines import CATALOG as MACHINES
from braidpy.making.horn_gear.examples import (
    flat_braid_3,
    flat_braid_4,
    flat_braid_9,
    soutache_braid,
    triaxial_braid_16,
    tubular_braid_8,
    tubular_braid_16,
)
from braidpy.making.horn_gear.layout import (
    carrier_radius,
    compute_layout,
    gear_radii,
    tube_axials,
)
from braidpy.making.horn_gear.loading import load_carriers
from braidpy.making.horn_gear.model import BraidingMachine, Connection, HornGear
from braidpy.making.horn_gear.simulation import (
    simulate,
    state_period,
)
from braidpy.making.horn_gear.tracks import (
    simulation_period,
)

# ── The braid coming off the machine ──────────────────────────────────────────


def test_a_triaxial_braid_lays_each_axial_between_the_two_sets():
    """The tubular braid of 16 round an axial yarn up each gear: at every
    axial, the carriers going round one way all pass it on one side, inside
    the braid or out, and those going the other way all on the other, so it
    lies between the two sets braided at plus and minus the braid angle."""
    from braidpy.making.horn_gear.layout import axial_positions
    from braidpy.making.horn_gear.take_off import carrier_trajectories
    from braidpy.making.horn_gear.word import deck_center

    m = triaxial_braid_16()
    plain = tubular_braid_16()
    assert m.default_carriers() == plain.default_carriers()
    assert sorted(a.anchor for a in m.axials) == [(g,) for g in sorted(m.gears)]

    period = simulation_period(m)
    traj = carrier_trajectories(m, period, n_substeps=24)
    center = np.array(deck_center(m))
    sides: dict[tuple[str, bool], set[str]] = {}
    for xy in traj.xy.values():
        rel = xy - center
        angle = np.unwrap(np.arctan2(rel[:, 1], rel[:, 0]))
        radius = np.hypot(rel[:, 0], rel[:, 1])
        anticlockwise = bool(angle[-1] > angle[0])
        for name, at in axial_positions(m, traj.layout).items():
            dx, dy = at[0] - center[0], at[1] - center[1]
            turns = (angle - math.atan2(dy, dx)) / (2 * math.pi)
            passing = np.nonzero(np.floor(turns[:-1]) != np.floor(turns[1:]))[0]
            assert len(passing)
            for i in passing:
                side = "inside" if radius[i] < math.hypot(dx, dy) else "outside"
                sides.setdefault((name, anticlockwise), set()).add(side)
    for name in (a.name for a in m.axials):
        assert len(sides[name, True]) == len(sides[name, False]) == 1
        assert sides[name, True] != sides[name, False]


def test_trajectories_follow_the_animation_and_stay_continuous():
    from braidpy.making.horn_gear.layout import carrier_xy
    from braidpy.making.horn_gear.take_off import carrier_trajectories

    m = tubular_braid_8()
    traj = carrier_trajectories(m, 8, n_substeps=6)
    assert len(traj.times) == 8 * 6 + 1
    assert traj.times[0] == 0 and traj.times[-1] == 8

    # The last sample is where the simulation leaves the carrier.
    layout = compute_layout(m)
    from braidpy.making.horn_gear.layout import slot_angles

    angles = slot_angles(m, layout)
    riding = {g: carrier_radius(m, layout, g) for g in m.gears}
    last = simulate(m, 8, m.default_carriers())[-1]
    for c in last.carriers:
        expected = carrier_xy(m, layout, angles, riding, c.position, 8)
        assert traj.xy[c.carrier_id][-1] == pytest.approx(expected)

    # No jumps, transfers included: a sample never moves further than the arc
    # its gear turns in one substep.
    radii = gear_radii(m)
    bound = max(2 * math.pi * r / m.gears[g].n_slots for g, r in radii.items()) / 6
    for xy in traj.xy.values():
        steps = [math.dist(a, b) for a, b in itertools.pairwise(xy)]
        assert max(steps) <= bound * 1.01


@pytest.mark.parametrize("name", list(MACHINES))
def test_a_carrier_is_handed_on_where_it_is(name):
    """At every transfer, the end of the step on the gear it leaves is where
    it starts on the gear it joins: no jump, even where a line of gears bends
    so that a gear's slots, turned rigidly, cannot meet both its contacts."""
    from braidpy.making.horn_gear.layout import carrier_xy, slot_angles

    m = MACHINES[name].make()
    layout = compute_layout(m)
    angles = slot_angles(m, layout)
    riding = {g: carrier_radius(m, layout, g) for g in m.gears}

    def apart(a, b):
        """How far apart two gears' riding circles are where they meet: a
        layout found numerically leaves them a hair apart, or none."""
        if a == b:
            return 0.0
        return abs(math.dist(layout[a], layout[b]) - riding[a] - riding[b])

    history = simulate(m, 24, m.default_carriers())
    for now, nxt in itertools.pairwise(history):
        after = {c.carrier_id: c.position for c in nxt.carriers}
        for c in now.carriers:
            joins = after[c.carrier_id]
            left = carrier_xy(m, layout, angles, riding, c.position, now.time, 1.0)
            joined = carrier_xy(m, layout, angles, riding, joins, nxt.time)
            gap = apart(
                *(
                    m.riding_position(p, t)[0]
                    for p, t in ((c.position, now.time), (joins, nxt.time))
                )
            )
            assert math.dist(left, joined) <= gap + 1e-9, (c, joins)


@pytest.mark.slow
@pytest.mark.parametrize("name", list(MACHINES))
def test_a_machine_lays_its_braid_finely_enough_to_tighten(name):
    """Laid as Braid Studio lays it, no yarn moves so far sideways between two
    levels that tightening could let another through it unseen: carriers
    jumping as they were handed on did, and the three-band machine's bands
    came apart."""
    from braidpy.apps.web._settings import Machine
    from braidpy.geometry.take_off import SAFE_STEP, longest_step
    from braidpy.making.horn_gear.take_off import yarn_paths

    m = MACHINES[name].make()
    radii = gear_radii(m)
    d = Machine.of_gear_radius * sum(radii.values()) / len(radii)
    paths = yarn_paths(m, n_cycles=1, yarn_diameter=d)
    assert longest_step(paths) < SAFE_STEP * d


def test_yarns_are_laid_off_along_the_axis():
    from braidpy.making.horn_gear.take_off import yarn_paths

    m = tubular_braid_8()
    paths = yarn_paths(m, n_steps=16, take_off=0.5, n_substeps=4)
    assert len(paths.points) == len(m.default_carriers())
    assert paths.length == pytest.approx(8.0)
    for cid, pts in paths.points.items():
        # Oldest yarn highest, the newest at the deck under its carrier.
        assert pts[0, 2] == pytest.approx(8.0)
        assert pts[-1, 2] == pytest.approx(0.0)
        assert all(a > b for a, b in zip(pts[:-1, 2], pts[1:, 2]))
        assert pts[:, :2] == pytest.approx(paths.trajectories.xy[cid])


def test_tubular_yarns_wind_both_ways_round_the_axis():
    from braidpy.making.horn_gear.take_off import yarn_paths

    m = tubular_braid_8()
    paths = yarn_paths(m)  # three full cycles
    center = np.mean(list(paths.trajectories.layout.values()), axis=0)
    windings = []
    for pts in paths.points.values():
        angle = np.unwrap(np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0]))
        windings.append((angle[-1] - angle[0]) / (2 * math.pi))
    # A tubular braid: half the yarns go round one way and half the other,
    # each by the same whole number of turns.
    assert sum(w > 0.5 for w in windings) == sum(w < -0.5 for w in windings) == 4
    assert all(abs(abs(w) - round(abs(w))) < 1e-6 for w in windings)


def test_yarn_paths_default_length_and_validation():
    from braidpy.making.horn_gear.take_off import default_take_off, yarn_paths

    m = flat_braid_3()
    cycle = state_period(m)
    paths = yarn_paths(m, n_cycles=2, n_substeps=2)
    assert paths.times[-1] == 2 * cycle
    assert paths.take_off == pytest.approx(default_take_off(m))
    with pytest.raises(ValueError):
        yarn_paths(m, n_steps=3, take_off=0.0)


def test_yarn_paths_as_parametric_braid():
    from braidpy.making.horn_gear.take_off import yarn_paths

    paths = yarn_paths(flat_braid_3(), n_steps=6, take_off=1.0, n_substeps=3)
    braid = paths.to_parametric_braid()
    assert braid.n_strands == 3
    for strand, pts in zip(braid.strands, paths.points.values()):
        assert strand.evaluate(0.0) == pytest.approx(tuple(pts[-1]))
        assert strand.evaluate(1.0) == pytest.approx(tuple(pts[0]))


def test_visualize_yarns(tmp_path):
    from braidpy.making.horn_gear.take_off import visualize_yarns, yarn_paths

    m = tubular_braid_8()
    out = tmp_path / "yarns.html"
    fig = visualize_yarns(m, n_steps=8, n_substeps=3, output_html=str(out))
    assert out.exists()
    names = [t.name for t in fig.data]
    assert "Gears" in names
    assert sum(1 for n in names if n.startswith("Yarn")) == 8

    tubes = visualize_yarns(
        m, yarn_paths(m, n_steps=4, n_substeps=2), tube_diameter=0.1
    )
    assert any(t.type == "surface" for t in tubes.data)
    with pytest.raises(TypeError):
        visualize_yarns(m, yarn_paths(m, n_steps=2), n_steps=3)

    cored = BraidingMachine(list(m.gears.values()), m.connections, tube_axials(m))
    fig = visualize_yarns(cored, n_steps=4, n_substeps=2)
    assert any(t.name.startswith("Core") for t in fig.data)


def test_braiding_point_and_fell_circle():
    from braidpy.making.horn_gear.take_off import yarn_paths

    m = tubular_braid_8()
    point = yarn_paths(m, n_steps=8, fell_radius=0.0, n_substeps=4, n_converge=5)
    assert point.contraction == 0.0
    assert point.fell_height > 0
    n = point.formed_count
    for cid, pts in point.points.items():
        # The braid above the fell is a single line up the axis...
        assert pts[:n, :2] == pytest.approx(np.tile(point.axis, (n, 1)))
        assert pts[n - 1, 2] == pytest.approx(point.fell_height)
        # ...and each yarn runs straight down from it to its carrier.
        assert len(pts) == n + 5
        assert pts[-1, :2] == pytest.approx(point.trajectories.xy[cid][-1])
        assert pts[-1, 2] == pytest.approx(0.0)

    ring = yarn_paths(m, n_steps=8, fell_radius=1.5, fell_height=2.0, n_substeps=4)
    radii = np.linalg.norm(ring.formed()[:, :, :2] - ring.axis, axis=-1)
    assert np.max(radii) == pytest.approx(1.5)
    assert ring.fell_height == 2.0
    assert ring.top == pytest.approx(2.0 + ring.length)
    with pytest.raises(ValueError):
        yarn_paths(m, n_steps=2, fell_radius=-1.0)


def test_jammed_braid_just_touches():
    from braidpy.making.horn_gear.take_off import yarn_paths

    m = tubular_braid_8()
    paths = yarn_paths(m, n_steps=16, yarn_diameter=0.4)
    assert 0 < paths.contraction < 1
    assert paths.closest_approach() == pytest.approx(0.4)
    # Drawn in any further, two yarns would overlap.
    tighter = yarn_paths(m, n_steps=16, fell_radius=0.95 * paths.fell_radius)
    assert tighter.closest_approach() < 0.4


def test_jammed_contraction_needs_room_in_height():
    from braidpy.making.horn_gear.take_off import jammed_contraction

    # Two yarns through the same point one sample apart in height.
    rel = np.array([[[1.0, 0.0], [0.0, 0.0]], [[0.0, 0.0], [-1.0, 0.0]]])
    with pytest.raises(ValueError, match="too close together in height"):
        jammed_contraction(rel, spacing=0.1, diameter=0.5)
    # A diameter apart in height they never meet; level by level they are 1
    # apart sideways, so they touch drawn in to half.
    assert jammed_contraction(rel, spacing=1.0, diameter=0.5) == pytest.approx(0.5)
    with pytest.raises(ValueError):
        jammed_contraction(rel, spacing=1.0, diameter=0.0)


def _windings(paths):
    """Turns each yarn makes round the axis, above the fell."""
    formed = paths.formed()
    angle = np.unwrap(
        np.arctan2(formed[:, :, 1] - paths.axis[1], formed[:, :, 0] - paths.axis[0]),
        axis=1,
    )
    return (angle[:, -1] - angle[:, 0]) / (2 * math.pi)


def test_tightening_shortens_without_overlap_or_change_of_braid():
    from braidpy.making.horn_gear.take_off import tighten_yarns, yarn_paths

    m = tubular_braid_8()
    d = 0.4
    paths = yarn_paths(m, n_steps=16, yarn_diameter=d)
    tight, history = tighten_yarns(paths, d, iterations=60)

    assert history["length"][-1] < history["length"][0]
    assert min(history["closest"]) >= d * (1 - 2e-3)
    assert tight.closest_approach() >= d * (1 - 2e-3)
    assert _windings(tight) == pytest.approx(_windings(paths), abs=0.05)
    assert tight.yarn_diameter == d

    n = paths.formed_count
    for cid in paths.points:
        before, after = paths.points[cid], tight.points[cid]
        # Heights untouched; both ends held, and the run down to the carrier
        # unchanged.
        assert after[:, 2] == pytest.approx(before[:, 2])
        assert after[n - 1 :] == pytest.approx(before[n - 1 :])

    for cid in paths.points:
        assert tight.points[cid][0] == pytest.approx(paths.points[cid][0])
    # Left free, the oldest end moves.
    loose, _ = tighten_yarns(paths, d, iterations=5, hold_top=False)
    assert any(
        loose.points[cid][0] != pytest.approx(paths.points[cid][0])
        for cid in paths.points
    )


def _cross_section(paths, fraction):
    """Width and thickness of the braid, at a fraction of the way down it."""
    level = paths.formed()[:, int(fraction * (paths.formed_count - 1)), :2]
    level = level - level.mean(axis=0)
    axes = np.linalg.svd(level)[2]
    return np.ptp(level @ axes.T, axis=0)


def test_braid_settles_to_its_own_shape_whatever_the_fell():
    """Far from the fell, a braid's shape is set by its yarns, not the fell."""
    from braidpy.making.horn_gear.take_off import tighten_yarns, yarn_paths

    m = flat_braid_4()
    d = 0.2 * gear_radii(m)["A"]
    jam = yarn_paths(m, yarn_diameter=d).fell_radius
    sections = []
    for fell in (0.0, jam, 2 * jam):
        paths = yarn_paths(m, yarn_diameter=d, fell_radius=fell)
        tight, _ = tighten_yarns(paths, d, iterations=80)
        assert tight.closest_approach(include_fell=False) >= d * (1 - 2e-3)
        sections.append(_cross_section(tight, 0.5))
    for section in sections[1:]:
        assert section == pytest.approx(sections[0], rel=0.05)
    # And a flat braid comes out flat.
    width, thickness = sections[0]
    assert width > 1.5 * thickness


def test_fell_and_braid_sizes_are_separate():
    from braidpy.making.horn_gear.take_off import yarn_paths

    m = tubular_braid_8()
    paths = yarn_paths(m, n_steps=16, yarn_diameter=0.4, fell_radius=0.0)
    assert paths.fell_radius == 0.0
    assert 0 < paths.contraction < 1
    formed = paths.formed()
    radius = np.linalg.norm(formed[:, :, :2] - paths.axis, axis=-1)
    # On the axis at the fell, and the jammed size far above it.
    assert np.max(radius[:, -1]) == pytest.approx(0.0, abs=1e-12)
    jammed = yarn_paths(m, n_steps=16, yarn_diameter=0.4)
    top = np.linalg.norm(jammed.formed()[:, 0, :2] - paths.axis, axis=-1)
    assert radius[:, 0] == pytest.approx(top)


def test_tightening_respects_a_core():
    from braidpy.making.horn_gear.take_off import tighten_yarns, yarn_paths

    m = tubular_braid_8()
    paths = yarn_paths(m, n_steps=8, yarn_diameter=0.4)
    tight, _ = tighten_yarns(paths, 0.4, iterations=20, core_radius=0.6)
    inner = tight.formed()[:, 1:-1, :2] - tight.axis
    assert np.min(np.linalg.norm(inner, axis=-1)) >= 0.8 * (1 - 2e-3)
    with pytest.raises(ValueError):
        tighten_yarns(paths, 0.0)
    with pytest.raises(ValueError):
        tighten_yarns(paths, 0.4, step=0.0)


def test_visualize_converging_yarns():
    from braidpy.making.horn_gear.take_off import visualize_yarns, yarn_paths

    m = flat_braid_3()
    fig = visualize_yarns(m, yarn_paths(m, n_steps=6, fell_radius=0.0))
    assert "braiding point" in fig.layout.title.text
    assert any(t.name == "Braiding point" for t in fig.data)
    fig = visualize_yarns(m, yarn_paths(m, n_steps=6, fell_radius=0.5))
    assert any(t.name == "Fell" for t in fig.data)
    # Made for a yarn, drawn as one; 0 asks for lines instead.
    made = yarn_paths(m, n_steps=6, yarn_diameter=0.4)
    assert any(t.type == "surface" for t in visualize_yarns(m, made).data)
    lines = visualize_yarns(m, made, tube_diameter=0)
    assert not any(t.type == "surface" for t in lines.data)


def test_a_machine_lays_its_cores_only_when_asked():
    """Asked for, each axial core is laid as a yarn of its own, named after
    it, drawn in to the fell with the others."""
    from braidpy.making.horn_gear.take_off import yarn_paths

    machine = soutache_braid()
    plain = yarn_paths(machine, n_cycles=1, yarn_diameter=0.2).points
    cored = yarn_paths(machine, n_cycles=1, yarn_diameter=0.2, axials=True).points
    assert set(cored) - set(plain) == {"axial_A", "axial_B"}


def test_a_rigid_core_stays_straight_and_a_yarn_core_gives_way():
    """Tightened, a core held rigid does not move, and the yarns are pushed
    off it; tightened as a yarn, it gives way to them."""
    from braidpy.geometry.take_off import tighten_yarns
    from braidpy.making.horn_gear.take_off import yarn_paths

    machine = soutache_braid()
    paths = yarn_paths(
        machine, n_cycles=2, yarn_diameter=0.2, fell_radius=0.0, axials=True
    )
    cores = ["axial_A", "axial_B"]
    rigid, _ = tighten_yarns(paths, 0.2, iterations=60, rigid=cores)
    free, _ = tighten_yarns(paths, 0.2, iterations=60)
    for name in cores:
        laid = np.asarray(paths.points[name])
        assert np.allclose(np.asarray(rigid.points[name]), laid)
        assert not np.allclose(np.asarray(free.points[name]), laid)


def _side_by_side(machine, copies):
    """The machine several times over, the copies sharing no contact."""
    from braidpy.making.horn_gear.model import BraidingMachine, Connection, HornGear

    gears, connections = [], []
    for k in range(copies):
        for name, gear in machine.gears.items():
            gears.append(
                HornGear(
                    f"{k}{name}", gear.n_slots, direction=gear.direction, size=gear.size
                )
            )
        for c in machine.connections:
            connections.append(
                Connection(
                    f"{k}{c.gear_a}",
                    f"{k}{c.gear_b}",
                    c.slot_a0,
                    c.slot_b0,
                    name=f"{k}{c.name}",
                )
            )
    return BraidingMachine(gears, connections)


def test_a_machine_in_parts_holds_what_its_parts_hold():
    """Three bands side by side hold three bands' worth of carriers.

    Slots of different parts never meet, so the fullest loading is the
    fullest of each part.  Seventy-two slots is past the limit on the exact
    search, which counts the largest part — twenty-four here — rather than
    the whole machine, so the loading stays exact instead of falling back on
    greedy and losing a third of the carriers.
    """
    from braidpy.making.horn_gear.loading import _is_collision_free, _parts
    from braidpy.making.horn_gear.multiband import multiband_band
    from braidpy.making.horn_gear.simulation import simulate
    from braidpy.making.horn_gear.tracks import simulation_period

    band = multiband_band(0)
    own = len(load_carriers(band))
    assert own == 12 and band.total_slots() == 24

    machine = _side_by_side(band, 3)
    assert len(_parts(machine)) == 3
    assert machine.total_slots() == 72
    loading = load_carriers(machine)
    assert len(loading) == 3 * own

    period = simulation_period(machine)
    assert _is_collision_free(machine, loading, period)
    history = simulate(machine, period, loading)
    first = {c.carrier_id: c.position for c in history[0].carriers}
    assert first == {c.carrier_id: c.position for c in history[-1].carriers}


def test_one_part_is_what_an_ordinary_machine_has():
    """So loading a machine that does not split is unchanged."""
    from braidpy.making.horn_gear.loading import _parts

    for machine in (flat_braid_3(), flat_braid_9(), tubular_braid_8()):
        assert _parts(machine) == [sorted(machine.gears)]


def test_a_carrier_handed_on_twice_in_a_step_is_stopped_where_it_meets_another():
    """Contacts handing over during a step can hand a carrier on twice in
    it: from A to B a quarter of a step in, from B to C three quarters in,
    where a carrier on C is handed to B at the same moment.  The two pass
    through each other at that contact; comparing the gears before and
    after the step (A to C, C to B) does not see it, walking the step's
    hand-overs in their order does."""
    from braidpy.making.horn_gear.simulation import CollisionError

    gears = [HornGear("A", 4, 1), HornGear("B", 4, -1), HornGear("C", 4, 1)]
    machine = BraidingMachine(
        gears,
        [
            Connection("A", "B", 0, 0, phase=0.25),
            Connection("B", "C", 0, 0, phase=0.75),
        ],
    )
    assert machine.next_position(("A", 0), 0) == ("C", 0)
    assert machine.next_position(("C", 0), 0) == ("B", 0)
    with pytest.raises(CollisionError, match="step 1"):
        simulate(machine, 1, {0: ("A", 0), 1: ("C", 0)})
