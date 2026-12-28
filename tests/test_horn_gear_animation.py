# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Horn gear machines: the animation's continuity, one cycle and round again."""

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
)
from braidpy.making.horn_gear.jacquard import (
    jacquard_lace_ring,
)
from braidpy.making.horn_gear.layout import (
    gear_radii,
)
from braidpy.making.horn_gear.loading import load_carriers
from braidpy.making.horn_gear.simulation import (
    carrier_places,
    simulate,
    state_period,
)
from braidpy.making.horn_gear.tracks import (
    simulation_period,
    slot_cycles,
)
from braidpy.making.horn_gear.visualization import animate

# ── Animation continuity ───────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "factory,n_steps",
    [
        (flat_braid_4, 8),
        (tubular_braid_8, 8),
        (tubular_braid_12, 8),
    ],
)
def test_animation_continuity(factory, n_steps):
    """Carrier (x,y) positions must not jump between consecutive animation frames.

    The maximum acceptable displacement per frame is 2×(arc of one full slot per
    sub-frame).  This is already generous; the original bug produced jumps of a
    full slot (9× larger than a sub-frame arc), which triggers this test easily.
    """
    from braidpy.making.horn_gear.visualization import animate

    n_substeps = 9
    machine = factory()
    fig = animate(machine, n_steps=n_steps, n_substeps=n_substeps)

    radii = gear_radii(machine)
    max_r = max(radii.values())
    n_slots_min = min(g.n_slots for g in machine.gears.values())

    # Per-sub-frame arc for one slot on the largest gear.
    # Allow 3× that to accommodate the transfer arc (carrier sweeping to contact).
    arc_per_substep = max_r * 2 * math.pi / n_slots_min / n_substeps
    threshold = arc_per_substep * 3

    frames = list(fig.frames)
    violations = []
    for i in range(len(frames) - 1):
        xs_a = frames[i].data[-1].x
        ys_a = frames[i].data[-1].y
        xs_b = frames[i + 1].data[-1].x
        ys_b = frames[i + 1].data[-1].y
        for j, (xa, ya, xb, yb) in enumerate(zip(xs_a, ys_a, xs_b, ys_b)):
            dist = math.hypot(xb - xa, yb - ya)
            if dist > threshold:
                violations.append((i, j, dist))

    assert not violations, (
        f"Continuity violations (threshold={threshold:.4f}):\n"
        + "\n".join(
            f"  frame {i}→{i + 1}, carrier {j}: jump={d:.4f}"
            for i, j, d in violations[:20]
        )
    )


# ── One cycle, and round again ────────────────────────────────────────────────


@pytest.mark.parametrize(
    "factory",
    [
        flat_braid_3,
        flat_braid_4,
        flat_braid_9,
        soutache_braid,
        princess_braid,
        tubular_braid_8,
        tubular_braid_12,
    ],
)
def test_a_cycle_puts_every_carrier_back_where_it_started(factory):
    """Each bobbin at its own place again — and nothing shorter does it."""
    m = factory()
    period = state_period(m)
    assert period is not None

    history = simulate(m, period, m.default_carriers())
    start = carrier_places(m, history[0])
    assert carrier_places(m, history[period]) == start
    assert all(carrier_places(m, history[t]) != start for t in range(1, period))


def test_a_carrier_comes_home_to_a_place_not_to_a_slot():
    """A slot index is a label on a turning gear, and the gear takes it away.

    Every step turns each gear by one slot, so its notches land back on notch
    angles: the gear is indistinguishable from the gear a step earlier.  On the
    flat braid of nine, eighteen steps bring every bobbin back to the point it
    set off from, drawn to the last decimal — in a *different* notch.  Waiting
    for the notches to match as well takes 180 steps and shows the same picture
    ten times over.
    """
    from braidpy.making.horn_gear.visualization import animate

    m = flat_braid_9()
    assert state_period(m) == 18

    history = simulate(m, 180, m.default_carriers())
    assert carrier_places(m, history[18]) == carrier_places(m, history[0])
    assert history[18].carrier_positions() != history[0].carrier_positions()
    assert history[180].carrier_positions() == history[0].carrier_positions()

    # What is drawn is the place, so the picture really does repeat.
    frames = {f.name: f for f in animate(m, n_steps=20, n_substeps=1).frames}
    first, again = frames["0_0"].data[-1], frames["18_0"].data[-1]
    assert list(first.text) == list(again.text), "the bobbins have been shuffled"
    assert max(
        math.hypot(xb - xa, yb - ya)
        for xa, ya, xb, yb in zip(first.x, first.y, again.x, again.y)
    ) == pytest.approx(0, abs=1e-9)


@pytest.mark.parametrize(
    "factory", [flat_braid_4, soutache_braid, tubular_braid_8, flat_braid_9]
)
def test_an_animation_runs_exactly_one_cycle_by_default(factory):
    """Asked for no particular length, an animation covers the cycle once.

    It stops one step short of starting over, because that step *is* the first
    one: drawing it would show the opening frame twice at the join.
    """
    m = factory()
    fig = animate(m)
    steps = sorted({int(f.name.split("_")[0]) for f in fig.frames})
    assert steps == list(range(state_period(m)))


def test_the_loop_joins_up_as_smoothly_as_any_other_frame():
    """The step from the last frame back to the first is an ordinary step.

    This is what makes a looping page read as a machine running rather than as
    a clip restarting.
    """

    m = tubular_braid_8()
    fig = animate(m)

    carriers = [f.data[-1] for f in fig.frames]
    jumps = [
        max(math.hypot(xb - xa, yb - ya) for xa, ya, xb, yb in zip(a.x, a.y, b.x, b.y))
        for a, b in zip(carriers, carriers[1:] + carriers[:1])
    ]
    wrap = jumps[-1]
    assert wrap <= max(jumps[:-1]) * 1.05, (
        f"the join jumps {wrap:.4f} against {max(jumps[:-1]):.4f} elsewhere"
    )
    assert wrap < max(gear_radii(m).values())  # a real step, not a teleport


def test_a_programmed_machine_has_no_cycle_to_run():
    """A carrier goes where the programme sends it and need never come back."""
    m = jacquard_lace_ring(6, [("101010", "010101"), ("100010", "010001")])
    assert state_period(m, max_steps=200) is None

    # It is still animatable: the drive's own period stands in, so the
    # punchcard at least ends where it started.
    fig = animate(m)
    steps = sorted({int(f.name.split("_")[0]) for f in fig.frames})
    assert steps == list(range(m.contact_period() + 1)), "the last step is shown"


def test_a_written_animation_starts_itself_and_plays_round_again(tmp_path):
    """The page loops: Plotly stops at the last frame, so the page restarts it."""
    path = tmp_path / "loop.html"
    animate(tubular_braid_8(), output_html=str(path))
    page = path.read_text()

    assert "plotly_animated" in page, "nothing notices the sequence running out"
    assert "Plotly.animate(gd, null, opts);" in page, "nothing starts it again"
    assert "plotly_buttonclicked" in page, "Pause would never take"


def test_only_whole_steps_are_numbered_on_the_slider():
    """Every frame keeps a notch to scrub to; only whole steps carry a number.

    Reading "31" tells you nothing about a machine whose period is 8, and a
    number part-way through a step would be worse.  Plotly writes the numbers
    by striding over the notches at an interval it works out for itself, so the
    sub-frames are given nothing to say: wherever the stride lands on one, it
    prints nothing, and a number can only ever appear at a whole step.
    """
    n_substeps = 4
    m = tubular_braid_8()
    fig = animate(m, n_substeps=n_substeps)
    slider = fig.layout.sliders[0]

    assert len(slider.steps) == len(fig.frames), "a frame with no notch"
    for index, (entry, frame) in enumerate(zip(slider.steps, fig.frames)):
        assert list(entry.args[0]) == [frame.name], "a notch plays the wrong frame"
        step, substep = (int(part) for part in frame.name.split("_"))
        assert entry.label == (str(step) if substep == 0 else "")
        assert index == step * n_substeps + substep

    numbered = [s.label for s in slider.steps if s.label]
    assert numbered == [str(t) for t in range(state_period(m))]


def test_a_frame_carries_only_what_changes():
    """On a geared machine only the slots turn and the bobbins ride.

    Everything else — links, contact crosses, discs, labels, columns — is drawn
    into the figure once.  Repeating it in every frame of a long cycle is most
    of what such a page would weigh.
    """
    fig = animate(tubular_braid_8())
    assert all(len(f.data) == 2 for f in fig.frames)
    assert all(len(f.traces) == 2 for f in fig.frames)


def test_a_long_cycle_trades_smoothing_rather_than_its_length():
    """The cycle is the thing to keep; the sub-frames are what give way."""
    m = flat_braid_9()
    period = state_period(m)

    fig = animate(m, max_frames=period * 2)
    assert len(fig.frames) <= period * 2
    assert sorted({int(f.name.split("_")[0]) for f in fig.frames}) == list(
        range(period)
    )


def test_diamond_braid_is_tubular_braid_8_relabeled():
    """The 2x2 grid and the 4-gear ring are one machine, so one must delegate.

    Both are a 4-cycle of 4-slot gears with alternating rotations.  If they
    ever diverge, one of them has been edited without the other.
    """
    from networkx.algorithms.isomorphism import (
        GraphMatcher,
        categorical_node_match,
    )

    d, t = diamond_braid(), tubular_braid_8()

    def annotated(m):
        g = m.graph.copy()
        for name, gear in m.gears.items():
            g.nodes[name]["spec"] = (gear.n_slots, gear.direction)
        return g

    matcher = GraphMatcher(
        annotated(d), annotated(t), node_match=categorical_node_match("spec", None)
    )
    assert matcher.is_isomorphic(), "diamond and tubular_8 have diverged"

    assert d.total_slots() == t.total_slots()
    assert len(load_carriers(d)) == len(load_carriers(t))
    assert simulation_period(d) == simulation_period(t)
    assert sorted(len(x) for x in slot_cycles(d)) == sorted(
        len(x) for x in slot_cycles(t)
    )
