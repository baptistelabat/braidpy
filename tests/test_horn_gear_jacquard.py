# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The Jacquard lace machine."""

import itertools
import math

import pytest

from braidpy.making.horn_gear.examples import (
    diamond_braid,
    flat_braid_3,
    flat_braid_4,
    flat_braid_9,
    princess_braid,
    soutache_braid,
    tubular_braid_8,
    tubular_braid_12,
    tubular_braid_16,
)
from braidpy.making.horn_gear.jacquard import (
    JacquardLaceMachine,
    JacquardProgramError,
    jacquard_lace_ring,
    notch_positions,
)
from braidpy.making.horn_gear.layout import (
    carrier_radius,
    compute_layout,
    contact_point,
    gear_radii,
)
from braidpy.making.horn_gear.loading import load_carriers
from braidpy.making.horn_gear.model import Connection, HornGear
from braidpy.making.horn_gear.simulation import (
    simulate,
)
from braidpy.making.horn_gear.tracks import (
    NoFixedTracks,
    circulation,
    ring_order,
    simulation_period,
    slot_cycles,
    walk,
)
from braidpy.making.horn_gear.visualization import animate, visualize_machine

# ── Jacquard lace machine ─────────────────────────────────────────────────────


def test_jacquard_has_no_tracks_to_compute():
    """A programmed machine has no closed tracks, and must say so.

    Where a bobbin goes is decided by the programme, not by the wiring, so its
    path need never come back on itself.  Inventing a track or a period here
    would be inventing a fact about the machine.
    """
    m = jacquard_lace_ring(6)
    assert m.has_fixed_tracks is False

    for call in (slot_cycles, simulation_period):
        with pytest.raises(NoFixedTracks, match="driven by a"):
            call(m)

    # An ordinary machine is unaffected.
    assert tubular_braid_8().has_fixed_tracks is True
    assert slot_cycles(tubular_braid_8())


def test_jacquard_is_threaded_one_bobbin_per_notch():
    """A notch is shared by two gears, so there is one bobbin position per contact."""
    m = jacquard_lace_ring(6)
    cp = notch_positions(m)

    assert len(cp) == len(m.connections) == 6
    assert cp == m.default_carriers()
    assert len(set(cp.values())) == len(cp), "two bobbins in one notch"

    simulate(m, 12, cp)  # raises on any collision


def test_jacquard_bobbins_travel_round_the_ring():
    """Fully enabled, every bobbin should work its way round every gear."""
    m = jacquard_lace_ring(6)
    cp = notch_positions(m)
    history = simulate(m, 12, cp)

    for cid in cp:
        visited = {history[t].carrier_positions()[cid][0] for t in range(13)}
        assert visited == set(m.gears), f"bobbin {cid} only reached {sorted(visited)}"


def test_mask_gates_which_gears_turn():
    """A gear left out of the mask must not turn, and one in it must."""
    # Punched step 0 turns everything; step 1 holds C and D.
    m = jacquard_lace_ring(6, [("101010", "010101"), ("100010", "010001")])

    assert m.steps_per_pass == 4, "two mask lines make two simulation steps"
    assert m.turning_gears(0) == frozenset({"A", "C", "E"})
    assert m.turning_gears(1) == frozenset({"B", "D", "F"})
    assert m.turning_gears(2) == frozenset({"A", "E"})
    assert m.turning_gears(3) == frozenset({"B", "F"})

    per_pass = {n: m.rotation(n, m.steps_per_pass) for n in m.gears}
    assert per_pass == {"A": 2, "B": -2, "C": 1, "D": -1, "E": 2, "F": -2}
    assert m.rotation("A", 2 * m.steps_per_pass) == 4
    assert m.rotation("C", 2 * m.steps_per_pass) == 2


def test_a_bobbin_stays_put_while_both_its_gears_are_idle():
    """Nothing moves a bobbin whose own gear and notch-neighbour are both held."""
    # Only A and B ever turn; C..F never do.
    m = jacquard_lace_ring(6, [("100000", "010000")])
    idle = {0: ("C", 0), 1: ("D", 0), 2: ("E", 0)}
    history = simulate(m, 8, idle)
    for state in history:
        assert state.carrier_positions() == idle, "an idle bobbin moved"


def test_a_turning_gear_takes_the_bobbin_from_its_idle_neighbor():
    """The point of interpenetrating gears: one turns while the other stands still.

    A bobbin in the notch shared by A and B is swept out by whichever of the
    two turns — so with A idle and B turning, it ends up on B.
    """
    m = jacquard_lace_ring(6, [("000000", "010000")])
    assert m.turning_gears(0) == frozenset()
    assert m.turning_gears(1) == frozenset({"B"})

    # Find the slot of A that faces B, and put a bobbin in that notch.
    conn = next(c for c in m.connections if {c.gear_a, c.gear_b} == {"A", "B"})
    notch = (conn.gear_a, conn.slot_a0)

    history = simulate(m, 2, {0: notch})
    assert history[1].carrier_positions()[0] == notch, "nothing turned yet"
    assert history[2].carrier_positions()[0][0] == "B", "B should have taken it"


@pytest.mark.parametrize(
    "program,message",
    [
        ([("111111", "000000")], "turns the other way"),
        ([("1010", "0101")], "has 4 bits"),
        ([], "needs a programme"),
        ([("10101x", "010101")], "may only contain 0 and 1"),
        ([("101010",)], "expected a"),
    ],
)
def test_invalid_programmes_are_rejected(program, message):
    with pytest.raises(JacquardProgramError, match=message):
        jacquard_lace_ring(6, program)


def test_touching_gears_may_not_turn_together():
    """Two neighbours turning at once would fight over the notch they share.

    A ring whose gears alternate direction can never express this, because the
    two mask lines already separate the neighbours — so this needs a machine
    built by hand with two touching gears turning the same way.
    """
    gears = [
        HornGear("A", 2, direction=+1),
        HornGear("B", 2, direction=+1),
        HornGear("C", 2, direction=-1),
        HornGear("D", 2, direction=-1),
    ]
    conns = [
        Connection("A", "B", 0, 1),
        Connection("B", "C", 0, 1),
        Connection("C", "D", 0, 1),
        Connection("D", "A", 0, 1),
    ]
    with pytest.raises(JacquardProgramError, match="share a notch"):
        JacquardLaceMachine(gears, conns, [("1100", "0000")])


@pytest.mark.parametrize("n_gears", [3, 5, 2, 0])
def test_jacquard_ring_needs_an_even_number_of_gears(n_gears):
    """Meshing gears turn opposite ways, so a ring cannot have an odd count."""
    with pytest.raises(ValueError, match="even number"):
        jacquard_lace_ring(n_gears)


def test_jacquard_machine_draws():
    """The drawing code is machine-driven, so it must handle a programme."""
    m = jacquard_lace_ring(6, [("101010", "010101"), ("100010", "010001")])
    assert len(visualize_machine(m).data) > 0

    fig = animate(m, n_steps=6)
    assert fig.frames
    for frame in fig.frames:
        assert "Carriers" in [t.name for t in frame.data if t.name]


@pytest.mark.parametrize("n_gears", [4, 6, 8, 12])
def test_lace_bobbin_sits_in_the_notch(n_gears):
    """A bobbin rides inside the notch, not out on the rim.

    Overlapping circles cut a chord between their two crossings; the bobbin
    sits at the middle of it, which lies on the line between the two centres
    and is closer in than either rim.
    """
    m = jacquard_lace_ring(n_gears)
    layout, radii = compute_layout(m), gear_radii(m)
    assert m.gears_interpenetrate is True

    for conn in m.connections:
        a, b = conn.gear_a, conn.gear_b
        centers = math.dist(layout[a], layout[b])
        assert centers < radii[a] + radii[b], "the circles only touch"

        notch = contact_point(m, layout, a, b)
        # On the line of centres, and the same point seen from either gear.
        assert contact_point(m, layout, b, a) == pytest.approx(notch)
        assert math.dist(layout[a], notch) + math.dist(notch, layout[b]) == (
            pytest.approx(centers)
        )
        # Cut back inside both rims.
        assert math.dist(layout[a], notch) < radii[a]

    for gear in m.gears:
        assert carrier_radius(m, layout, gear) < radii[gear]


@pytest.mark.parametrize(
    "factory", [tubular_braid_8, flat_braid_9, princess_braid, diamond_braid]
)
def test_tangent_machines_carry_bobbins_on_the_rim(factory):
    """Gears that merely touch hold their bobbins out on the rim, as before."""
    m = factory()
    assert m.gears_interpenetrate is False

    layout, radii = compute_layout(m), gear_radii(m)
    for gear in m.gears:
        assert carrier_radius(m, layout, gear) == pytest.approx(radii[gear])


def test_tangent_machines_keep_contacts_on_the_line_of_centers():
    """Ordinary gears touch, so their contact must stay where it always was."""
    m = tubular_braid_8()
    layout, radii = compute_layout(m), gear_radii(m)
    for conn in m.connections:
        ax, ay = layout[conn.gear_a]
        bx, by = layout[conn.gear_b]
        dist = math.hypot(bx - ax, by - ay)
        expected = (
            ax + radii[conn.gear_a] * (bx - ax) / dist,
            ay + radii[conn.gear_a] * (by - ay) / dist,
        )
        assert contact_point(m, layout, conn.gear_a, conn.gear_b) == pytest.approx(
            expected, abs=0.01
        )


def test_programme_is_drawn_as_a_punchcard():
    """The mask is shown as the punchcard it is, one row per phase.

    The clockwise row of each step is offset half a punch from its
    trigonometric partner, because the two are driven one after the other.
    """
    from braidpy.making.horn_gear.visualization import _punchcard_traces

    m = jacquard_lace_ring(6, [("101010", "010101"), ("100010", "010001")])
    rows = m.program_rows()
    assert [label for label, _ in rows] == [
        "trigonometric",
        "clockwise",
        "trigonometric",
        "clockwise",
    ]
    assert rows[0][1] == (True, False, True, False, True, False)

    traces = _punchcard_traces(m, compute_layout(m), gear_radii(m), current_phase=0)
    card = next(t for t in traces if t.name == "Programme")

    # Every punch has a place on the card, whether or not it is punched.
    n = len(m.gears)
    assert len(card.x) == len(rows) * n

    # The row being driven is lit, and only the gears turning in it.
    lit = [x for x, size in zip(card.x, card.marker.size) if size == 12]
    assert len(lit) == len(m.turning_gears(0)) == 3

    # A clockwise row sits half a punch right of its trigonometric partner.
    trig_xs = sorted(card.x[:n])
    cw_xs = sorted(card.x[n : 2 * n])
    pitch = trig_xs[1] - trig_xs[0]
    assert cw_xs[0] - trig_xs[0] == pytest.approx(pitch / 2)


GREEN, RED, GRAY = "60,170,90", "205,60,55", "140,140,140"


def _disc_colors(figure_or_frame):
    """The fill of every gear disc, in gear order."""
    return [t.fillcolor for t in figure_or_frame.data if t.fill == "toself"]


@pytest.mark.parametrize(
    "factory", [tubular_braid_8, flat_braid_9, princess_braid, diamond_braid]
)
def test_wired_machine_gears_are_colored_by_direction(factory):
    """Green turns clockwise, red the other way — and a wired machine never stops.

    Every gear of a geared-together machine turns on every step, so none of
    them may be grey, and the colours show the alternation the braid needs.
    """
    m = factory()
    colors = _disc_colors(visualize_machine(m))
    assert len(colors) == len(m.gears)

    for color, gear in zip(colors, m.gears.values()):
        wanted = GREEN if gear.direction == -1 else RED
        assert wanted in color, f"gear {gear.name} turns {gear.direction:+d}"
        assert GRAY not in color, "a geared-together machine never holds a gear"


def test_held_gears_are_gray():
    """A gear its programme is not turning goes grey, whichever way it turns."""
    m = jacquard_lace_ring(6, [("101010", "010101"), ("100010", "010001")])
    fig = animate(m, n_steps=4)

    for frame in fig.frames:
        turning = m.turning_gears(frame.name and int(frame.name.split("_")[0]) or 0)
        for color, (name, gear) in zip(_disc_colors(frame), m.gears.items()):
            if name not in turning:
                assert GRAY in color, f"{name} is held but not grey"
            else:
                wanted = GREEN if gear.direction == -1 else RED
                assert wanted in color, f"{name} turns {gear.direction:+d}"


@pytest.mark.parametrize("factory", [tubular_braid_8, flat_braid_9, princess_braid])
def test_wired_machines_get_no_punchcard(factory):
    """A machine with no programme has no punchcard to show."""
    from braidpy.making.horn_gear.visualization import _punchcard_traces

    m = factory()
    assert m.program_rows() is None
    assert _punchcard_traces(m, compute_layout(m), gear_radii(m)) == []


def test_animation_traces_keep_their_identity_between_frames():
    """Only what actually moves may move.

    Plotly pairs traces between frames by position, so a trace has to mean the
    same thing in every frame.  Batching the gear discs by colour broke this:
    one slot held the turning gears in one frame and the held ones in the next,
    and the circles appeared to fly around the machine instead of just
    changing colour.  The same trap catches the punchcard if its lit and unlit
    punches are split into separate traces.
    """
    m = jacquard_lace_ring(6, [("101010", "010101"), ("100010", "010001")])
    frames = list(animate(m, n_steps=6).frames)
    assert len({len(f.data) for f in frames}) == 1, "trace count changes"

    base = frames[0].data
    for index, trace in enumerate(base):
        moved = any(list(f.data[index].x) != list(trace.x) for f in frames[1:])

        if trace.fill == "toself":  # a gear disc
            assert not moved, f"gear disc {index} moved between frames"
            assert any(
                f.data[index].fillcolor != trace.fillcolor for f in frames[1:]
            ), "a gear disc never changes colour, so nothing shows it turning"

        if trace.name == "Programme":  # the punchcard
            assert not moved, "a punch moved between frames"
            assert any(
                str(f.data[index].marker.color) != str(trace.marker.color)
                for f in frames[1:]
            ), "the punchcard never lights the row being driven"

    # Exactly two things are entitled to move: the tick marks turning with
    # their gears, and the carriers.
    movers = sum(
        any(list(f.data[i].x) != list(tr.x) for f in frames[1:])
        for i, tr in enumerate(base)
    )
    assert movers == 2, f"{movers} traces move, expected the ticks and the carriers"


@pytest.mark.parametrize("n_gears", [6, 12, 24])
def test_lace_carriers_never_jump_across_a_gear(n_gears):
    """A bobbin must be drawn on whatever is actually sweeping it.

    On this machine the gear that moves a bobbin is often *not* the one it is
    recorded on: an idle gear's neighbour reaches into the shared notch and
    takes it.  Drawing it on its own gear leaves it still for the whole step
    and then flings it across to the neighbour — which measured 6.4x a normal
    sub-frame step before this was fixed.
    """
    n_substeps = 9
    m = jacquard_lace_ring(n_gears)
    fig = animate(m, n_steps=4, n_substeps=n_substeps)

    layout = compute_layout(m)
    radius = max(carrier_radius(m, layout, g) for g in m.gears)
    pitch = min(2 * math.pi / g.n_slots for g in m.gears.values())
    smooth = radius * pitch / n_substeps

    carriers = [f.data[-1] for f in fig.frames]
    worst = max(
        math.hypot(xb - xa, yb - ya)
        for a, b in itertools.pairwise(carriers)
        for xa, ya, xb, yb in zip(a.x, a.y, b.x, b.y)
    )
    assert worst < 3 * smooth, (
        f"a bobbin moved {worst / smooth:.1f}x a normal sub-frame step, so it is "
        f"being drawn on a gear that is not carrying it"
    )


def test_a_bobbin_is_drawn_on_the_gear_that_sweeps_it():
    """The receiving gear carries the bobbin through the step, not the idle one."""
    m = jacquard_lace_ring(6)

    # Find a bobbin whose own gear is idle while a neighbour takes it.
    cp = notch_positions(m)
    history = simulate(m, 2, cp)
    moved = [
        c
        for c in history[0].carriers
        if history[1].carrier_positions()[c.carrier_id][0] != c.gear
    ]
    assert moved, "this programme should hand bobbins over on its first step"

    for c in moved:
        assert c.gear not in m.turning_gears(0), "its own gear should be idle"
        riding = m.riding_position(c.position, 0)
        assert riding == history[1].carrier_positions()[c.carrier_id]
        assert riding[0] in m.turning_gears(0), "drawn on the gear that turns"

    # A wired machine keeps its carriers on their own gear all step.
    wired = tubular_braid_8()
    for gear, slot in load_carriers(wired).values():
        assert wired.riding_position((gear, slot), 0) == (gear, slot)


@pytest.mark.parametrize(
    "factory,expected_paths",
    [
        (tubular_braid_8, 2),
        (tubular_braid_12, 2),
        (tubular_braid_16, 2),
        (diamond_braid, 2),
        (flat_braid_3, 1),
        (flat_braid_9, 1),
        (soutache_braid, 1),
        (princess_braid, 1),
    ],
)
def test_a_track_is_drawn_once_however_many_cycles_share_it(factory, expected_paths):
    """Several carrier cycles can run round the same loop of gears.

    The drawn arc depends only on which gears a carrier crosses, never on the
    slot, so cycles offset from one another by a slot come out as the very same
    closed curve.  Drawing one trace per cycle stacked them invisibly and
    claimed more paths than the machine has: a square braid drew four for the
    two — one each way round the ring — that its braid is actually made of.
    """
    from braidpy.making.horn_gear.visualization import _track_traces

    m = factory()
    traces = _track_traces(m, compute_layout(m))
    assert len(traces) == expected_paths

    # What is drawn must really be that many distinct curves.
    shapes = {
        (tuple(round(x, 6) for x in t.x), tuple(round(y, 6) for y in t.y))
        for t in traces
    }
    assert len(shapes) == expected_paths, "two traces drew the same curve"

    # Every slot of the machine is accounted for by some drawn path.
    assert sum(len(t) for t in slot_cycles(m)) >= m.total_slots()


def test_ring_braids_run_two_ways_round():
    """A tubular braid is two paths, one clockwise and one anticlockwise."""
    from braidpy.making.horn_gear.visualization import _track_runs

    for factory in (tubular_braid_8, tubular_braid_12, tubular_braid_16):
        m = factory()
        paths = set()
        for track in slot_cycles(m):
            runs = tuple(g for g, _, _ in _track_runs(track))
            paths.add(min(runs[i:] + runs[:i] for i in range(len(runs))))
        assert len(paths) == 2, f"{factory.__name__} should run two ways round"

        # The two are the same loop of gears walked in opposite directions.
        one, other = (list(p) for p in paths)
        assert sorted(one) == sorted(other)
        assert one != other


def _laps_per_carrier(m):
    """Signed laps each carrier makes round the machine over one period.

    Measured from where the carriers actually are, rather than inferred from
    the tracks, so it is independent of how tracks are computed or drawn.
    """
    from braidpy.making.horn_gear.layout import carrier_radius, slot_angles

    layout = compute_layout(m)
    angles = slot_angles(m, layout)
    radii = {n: carrier_radius(m, layout, n) for n in m.gears}
    hub_x = sum(p[0] for p in layout.values()) / len(layout)
    hub_y = sum(p[1] for p in layout.values()) / len(layout)

    def angle(carrier, time):
        a = angles[carrier.gear](m.slot_angle(carrier.gear, carrier.slot, time))
        x = layout[carrier.gear][0] + radii[carrier.gear] * math.cos(a)
        y = layout[carrier.gear][1] + radii[carrier.gear] * math.sin(a)
        return math.atan2(y - hub_y, x - hub_x)

    period = simulation_period(m)
    history = simulate(m, period, load_carriers(m))
    swept = {}
    for t in range(period):
        now = {c.carrier_id: c for c in history[t].carriers}
        nxt = {c.carrier_id: c for c in history[t + 1].carriers}
        for cid, carrier in now.items():
            step_angle = angle(nxt[cid], t + 1) - angle(carrier, t)
            step_angle = (step_angle + math.pi) % (2 * math.pi) - math.pi
            swept[cid] = swept.get(cid, 0.0) + step_angle
    return {cid: total / (2 * math.pi) for cid, total in swept.items()}


@pytest.mark.parametrize(
    "factory", [tubular_braid_8, tubular_braid_12, tubular_braid_16, diamond_braid]
)
def test_ring_braids_are_loaded_with_equal_carriers_each_way(factory):
    """A tubular braid needs as many carriers going one way as the other.

    Which way a carrier travels is decided by the slot it is put in, not by the
    track it lands on: two carriers on the same track circulate opposite ways,
    because one placed there at t=0 sits at a different phase from one that
    arrived.  So a machine can be threaded balanced or lopsided, and the
    loading has to choose — tubular_braid_8 ran six one way against two before
    the loader weighed this, while still being a perfectly good machine.
    """
    m = factory()
    laps = _laps_per_carrier(m)

    assert all(abs(abs(v) - 1.0) < 0.01 for v in laps.values()), (
        "every carrier should make exactly one lap per period"
    )

    clockwise = sum(1 for v in laps.values() if v < 0)
    anticlockwise = sum(1 for v in laps.values() if v > 0)
    assert clockwise == anticlockwise, (
        f"{factory.__name__} is threaded {clockwise} one way against "
        f"{anticlockwise} the other"
    )


@pytest.mark.parametrize(
    "factory", [tubular_braid_8, tubular_braid_12, tubular_braid_16]
)
def test_circulation_agrees_with_the_angle_actually_swept(factory):
    """The combinatorial sense must match the geometric one.

    ``circulation`` counts steps around the connection graph and never looks at
    a layout, so it is worth checking against the angle a carrier really sweeps
    about the machine's centre.
    """
    m = factory()
    period = simulation_period(m)
    laps = _laps_per_carrier(m)

    for cid, pos in load_carriers(m).items():
        steps = circulation(m, pos, period)
        assert steps != 0, "a ring braid's carriers must go somewhere"
        assert (steps > 0) == (laps[cid] > 0), (
            f"carrier {cid} counts {steps} steps round but sweeps {laps[cid]:+.2f} laps"
        )


def test_flat_braids_have_no_circulation():
    """There is no way round a chain, so nothing circulates."""
    for factory in (flat_braid_3, flat_braid_9, soutache_braid, princess_braid):
        m = factory()
        assert ring_order(m) is None
        for pos in load_carriers(m).values():
            assert circulation(m, pos) == 0


@pytest.mark.parametrize(
    "factory", [flat_braid_3, flat_braid_4, soutache_braid, princess_braid]
)
def test_a_gear_is_never_left_bare_while_the_machine_runs(factory):
    """Carriers must stay spread over the gears for the whole run, not just at t=0.

    Carriers drift from gear to gear as the machine turns, so a loading that
    looks well spread at the start can pile every one of them onto a single
    gear a step later.  A three-carrier flat braid did exactly that, leaving
    the other gear empty and the braid momentarily undone, and nothing
    collided so the simulation never objected.
    """
    m = factory()
    period = simulation_period(m)
    history = simulate(m, period, load_carriers(m))

    for state in history[:-1]:
        busy = {c.gear for c in state.carriers}
        assert busy == set(m.gears), (
            f"at step {state.time} gear(s) {sorted(set(m.gears) - busy)} carry nothing"
        )


def test_soutache_is_threaded_every_other_slot():
    """Soutache wants its spools spread, not bunched up on one side of a gear."""
    m = soutache_braid()
    placed = set(load_carriers(m).values())

    crowded = sum(
        1
        for name, gear in m.gears.items()
        for slot in range(gear.n_slots)
        if (name, slot) in placed and (name, (slot + 1) % gear.n_slots) in placed
    )
    # Three carriers on a five-slot gear must crowd once; more means bunching.
    assert crowded <= 1, f"{sorted(placed)} bunches carriers together"


@pytest.mark.parametrize(
    "factory", [tubular_braid_8, soutache_braid, princess_braid, flat_braid_3]
)
def test_a_bobbin_fits_inside_its_notch(factory):
    """A bobbin is drawn to sit in its seat, a little smaller than the notch.

    Plotly sizes markers in pixels while the notches are in layout units, so a
    fixed marker size looks right on one machine and wrong on the next.  The
    size is worked out from the machine's own extent instead, and must come
    out under the notch it sits in but not vanishingly small.
    """
    from braidpy.making.horn_gear.visualization import (
        _BOBBIN_FILL,
        _carrier_marker_sizes,
    )

    m = factory()
    sizes = _carrier_marker_sizes(m, compute_layout(m), gear_radii(m))
    assert set(sizes) == set(m.gears)

    for gear, size in sizes.items():
        notch = size / _BOBBIN_FILL
        assert size < notch, f"bobbin on {gear} is not smaller than its notch"
        assert size > 8, f"bobbin on {gear} would be too small to see"


def test_bobbins_and_notches_scale_together():
    """Halving the slot spacing must shrink bobbin and notch alike."""
    from braidpy.making.horn_gear.visualization import _carrier_marker_sizes

    roomy_machine = soutache_braid(n_slots=5)
    roomy = _carrier_marker_sizes(
        roomy_machine, compute_layout(roomy_machine), gear_radii(roomy_machine)
    )
    crowded_machine = soutache_braid(n_slots=9)
    crowded = _carrier_marker_sizes(
        crowded_machine, compute_layout(crowded_machine), gear_radii(crowded_machine)
    )
    # More slots on the same gear means a tighter seat for each.
    assert crowded["A"] <= roomy["A"]


@pytest.mark.parametrize(
    "factory", [tubular_braid_8, tubular_braid_12, soutache_braid, flat_braid_9]
)
def test_tracks_are_drawn_as_wide_as_a_bobbin_and_stay_behind(factory):
    """A track should read as the channel its carriers run along.

    Drawn as a hairline it disappeared under the machine entirely, so it is
    now as wide as the narrowest bobbin that threads it — wide enough to see,
    never wider than the notches it passes through — and faint, and drawn
    before everything else so it stays in the background.
    """
    from braidpy.making.horn_gear.visualization import (
        _TRACK_OPACITY,
        _carrier_marker_sizes,
    )

    m = factory()
    fig = animate(m, n_steps=4)
    drawn = [
        (i, t) for i, t in enumerate(fig.data) if t.name and t.name.startswith("Track")
    ]
    assert drawn, f"{factory.__name__} should draw its tracks"

    bobbin = min(_carrier_marker_sizes(m, compute_layout(m), gear_radii(m)).values())
    for index, trace in drawn:
        assert trace.line.width == pytest.approx(bobbin)
        assert trace.opacity == _TRACK_OPACITY
        assert index < len(fig.data) - 1, "a track is drawn over the machine"

    # And they stay put: the tracks never change, so no frame redraws them.
    for frame in fig.frames:
        assert not [t for t in frame.data if t.name and t.name.startswith("Track")], (
            "a track is being redrawn every frame"
        )


@pytest.mark.parametrize(
    "factory",
    [tubular_braid_8, tubular_braid_12, flat_braid_3, flat_braid_9, princess_braid],
)
def test_a_drawn_track_only_steps_between_connected_gears(factory):
    """A track must be drawn along the path a carrier really takes.

    A track lists the *distinct* slots on a loop, so a slot the carrier returns
    to is not recorded twice and two entries side by side in the list need not
    be a step apart in time.  Drawing straight from that list made a flat
    braid's track jump between its two end gears, which are not connected at
    all — the carrier walks all the way back down the chain in between.
    """
    from braidpy.making.horn_gear.visualization import _track_runs

    m = factory()
    period = simulation_period(m)

    for track in slot_cycles(m):
        runs = _track_runs(walk(m, track[0], period))
        gears = [gear for gear, _, _ in runs]
        for here, nxt in zip(gears, gears[1:] + gears[:1]):
            assert here == nxt or m.graph.has_edge(here, nxt), (
                f"{factory.__name__}: drawn track steps {here} -> {nxt}, "
                f"but they share no contact"
            )


def test_the_stored_track_is_not_a_path():
    """Guard the distinction the drawing bug turned on.

    flat_braid_9's track genuinely contains slots that sit next to each other
    in the list while being far apart in time, so anything that needs the real
    path must walk it rather than read the track.
    """
    m = flat_braid_9()
    track = slot_cycles(m)[0]

    jumps = [
        (track[i], track[(i + 1) % len(track)])
        for i in range(len(track))
        if track[i][0] != track[(i + 1) % len(track)][0]
        and not m.graph.has_edge(track[i][0], track[(i + 1) % len(track)][0])
    ]
    assert jumps, "if this track became a path, the walk above can be simplified"

    # Walking it never does that.
    path = walk(m, track[0], simulation_period(m))
    for here, nxt in itertools.pairwise(path):
        assert here[0] == nxt[0] or m.graph.has_edge(here[0], nxt[0])
