# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""
horn_gear/visualization.py
===========================

Interactive Plotly visualizations for horn gear braiding machines.

Three entry points:

- ``visualize_machine``:   Static diagram of gear layout and connections.
- ``visualize_tracks``:    Tracks drawn as circular arcs connecting physical
                           gear-contact points (no straight-line jumps).
- ``animate``:             Smooth sub-step animation showing continuous
                           gear rotation (e.g. quarter-turns for 4-slot gears),
                           one full cycle of the machine, played round and
                           round.

Key geometric conventions
--------------------------
Each gear G has a layout position (cx, cy) and radius r.  Two connected gears
meet at a *notch*: for tangent gears that is the single point where they touch,
and for gears that interpenetrate it is the middle of the chord between the two
places their circles cross.  Either way it lies on the line between the two
centres, and a carrier rides at that distance from its gear's centre — on the
rim when the gears merely touch, inside it when they overlap.

The rotation offset ``phi_G`` turns each gear so its connection slots point at
its notches, fitted across all of them (:func:`slot_offsets`); where a line of
gears bends, so that turned rigidly they cannot all meet them, the slots are
drawn spread unevenly instead, so that carriers are handed on without jumping
(:func:`slot_angles`).

Nothing here decides how far a gear has turned, where a carrier goes next, or
which gear is carrying it — those belong to the machine, so that an ordinary
braider and a programme-driven lace machine can both be drawn by this code
without it knowing the difference.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

import numpy as np

from braidpy._renamed import renamed_globals
from braidpy.pure_braid import repeating_unit
from braidpy.utils import PALETTE, lazy_module, play_controls

if TYPE_CHECKING:
    import plotly.graph_objects as go
else:
    go = lazy_module("plotly.graph_objects")

from .layout import (
    GearAngles,
    axial_clearance,
    axial_position,
    carrier_radius,
    carrier_xy,
    compute_layout,
    contact_angle,
    contact_point,
    gear_radii,
    slot_angles,
)
from .model import BraidingMachine
from .simulation import (
    CollisionError,
    MachineState,
    carrier_places,
    simulate,
    state_period,
)
from .tracks import Position, Track, simulation_period, slot_cycles, walk

# Which way a gear is turning, at a glance: green clockwise, red the other
# way, grey standing still.  An ordinary machine turns every gear every step,
# so its colours show the alternation its braid depends on; a machine driven
# gear by gear greys out whatever its programme is holding.
# How far in a slot's radial mark reaches, as a fraction of the gear radius.
# It stops here rather than at the centre so the gear's label stays clear.
_SLOT_MARK_INNER = 0.38

# A bobbin sits in its notch, a little smaller than the notch itself.
_BOBBIN_FILL = 0.82

# Plot width the bobbin sizing is worked out against, in pixels.
_NOMINAL_PLOT_PX = 700

# Gears named in a track's label before it is trimmed.
_TRACK_LABEL_GEARS = 8
# Points along each arc of a track drawn round a gear.
_ARC_POINTS = 60

# How strongly the track channels show through behind the machine.
_TRACK_OPACITY = 0.28

# Decimals kept on the coordinates written into an animation frame.
_COORD_DECIMALS = 4

# Plotly plays an animation once and stops on the last frame.  A machine does
# not: it comes back to where it started and goes round again, which is the
# whole point of animating one cycle of it.  This starts the sequence on load
# and starts it afresh each time it runs out, so the page keeps turning.
# Pause and the slider hand control back, and Play takes it again.
_LOOP_SCRIPT = """
var gd = document.getElementById('{plot_id}');
if (gd) {
    var opts = {
        frame: {duration: __DURATION__, redraw: true},
        transition: {duration: 0},
        mode: 'immediate'
    };
    var looping = true;
    gd.on('plotly_buttonclicked', function (e) {
        var label = (e && e.button && e.button.label) || '';
        looping = label.indexOf('Play') !== -1;
    });
    gd.on('plotly_sliderchange', function () { looping = false; });
    gd.on('plotly_animated', function () {
        if (!looping) { return; }
        // Out of the handler before asking for the next round, so Plotly is
        // done with the one that has just finished.
        setTimeout(function () {
            if (looping) { Plotly.animate(gd, null, opts); }
        }, 0);
    });
    Plotly.animate(gd, null, opts);
}
"""

_GEAR_COLORS = {
    "clockwise": ("rgba(60,170,90,0.20)", "rgba(35,135,65,0.85)"),
    "trigonometric": ("rgba(205,60,55,0.16)", "rgba(165,40,35,0.80)"),
    "held": ("rgba(140,140,140,0.14)", "rgba(110,110,110,0.65)"),
}


def _rounded(trace: go.BaseTraceType) -> go.BaseTraceType:
    """Cut a trace's coordinates down to the precision the picture needs.

    A frame is a list of numbers written out as text, and a full double costs
    around three times what a machine drawn a few hundred pixels across can
    show.  Over the thousand-odd frames of a long cycle that is megabytes of
    page for nothing.
    """
    for axis in ("x", "y"):
        values = getattr(trace, axis, None)
        if values is None:
            continue
        setattr(
            trace,
            axis,
            [None if v is None else round(float(v), _COORD_DECIMALS) for v in values],
        )
    return trace


def _gear_state(direction: int, turning: bool) -> str:
    """Which of the three gear colours applies: the way it turns, or held."""
    if not turning:
        return "held"
    return "clockwise" if direction == -1 else "trigonometric"


def turning_color(direction: int) -> str:
    """The colour of a gear turning this way, as its disc's rim is drawn:
    green clockwise (-1), red the other way."""
    return _GEAR_COLORS[_gear_state(direction, True)][1]


# ── Geometry helpers ───────────────────────────────────────────────────────────


def _slot_angle(
    machine: BraidingMachine,
    gear_name: str,
    slot: int,
    angles: GearAngles,
    t: int = 0,
    frac: float = 0.0,
) -> float:
    """Physical angle (rad) of a slot at continuous time t+frac.

    How far the gear has turned by then is the machine's business — it is
    ``direction * t`` on an ordinary machine and whatever the programme says
    on a Jacquard one — so this only draws it where the layout puts it
    (:class:`~braidpy.making.horn_gear.layout.GearAngles`).
    """
    return angles(machine.slot_angle(gear_name, slot, t, frac))


def _arc_angles(theta_start: float, theta_end: float, direction: int) -> float:
    """Where an arc from ``theta_start`` ends, following the rotation
    direction: +1 CCW (angle increases), -1 CW (angle decreases).  It goes
    the short way in that direction, which may be more than π, as for a gear
    with a single connection."""
    if direction > 0:  # CCW: need theta_end > theta_start
        while theta_end <= theta_start:
            theta_end += 2 * math.pi
    else:  # CW: need theta_end < theta_start
        while theta_end >= theta_start:
            theta_end -= 2 * math.pi
    return theta_end


# ── Track run decomposition ────────────────────────────────────────────────────


def _track_runs(
    track: Track,
) -> list[tuple[str, str, str]]:
    """Decompose a cyclic track into (gear, prev_gear, next_gear) run descriptors.

    A "run" is a maximal consecutive sub-sequence of the (cyclic) track that
    stays on the same gear.  For each run we only need to know which gear the
    carrier came from (prev_gear) and which it goes to (next_gear), because
    the arc is drawn entirely from the incoming contact point to the outgoing
    contact point on the circumference of the current gear.

    Returns a list of (gear_name, prev_gear_name, next_gear_name) tuples.
    """
    n = len(track)
    if n == 0:
        return []

    # Find transfer positions (where gear changes between step i and step i+1)
    transfers = [i for i in range(n) if track[i][0] != track[(i + 1) % n][0]]

    if not transfers:
        # Single-gear track – unusual but handled: one run, no neighbour info.
        # Draw a full circle (dummy prev/next = same gear).
        return [(track[0][0], track[0][0], track[0][0])]

    # Build runs starting from the position right after the first transfer.
    runs: list[tuple[str, str, str]] = []
    # Each transfer[k] ends the k-th run; the run starts at transfers[k-1]+1.
    m = len(transfers)
    for k in range(m):
        # Run k goes from just after transfers[k-1] up to and including transfers[k].
        prev_transfer = transfers[(k - 1) % m]
        this_transfer = transfers[k]
        gear_name = track[(prev_transfer + 1) % n][0]
        prev_gear = track[prev_transfer][0]  # gear we came from
        next_gear = track[(this_transfer + 1) % n][0]  # gear we go to
        runs.append((gear_name, prev_gear, next_gear))

    return runs


# ── Static machine traces ──────────────────────────────────────────────────────


def _notch_radius(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    radii: dict[str, float],
    gear: str,
    scale: float = 1.0,
) -> float:
    """Radius of the notch cut for one slot, in layout units.

    Big enough to read, but never more than a third of the gap between
    neighbouring slots, so the notches of a many-slotted gear stay apart.
    """
    seat = carrier_radius(machine, layout, gear, scale)
    n_slots = machine.gears[gear].n_slots
    return min(radii[gear] * 0.16, 2 * math.pi * seat / n_slots * 0.34)


def _carrier_marker_sizes(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    radii: dict[str, float],
    scale: float = 1.0,
) -> dict[str, float]:
    """Marker size per gear, in points, so a bobbin sits snugly in its notch.

    Plotly sizes markers in pixels while the notches are in layout units, so
    the ratio is worked out against the machine's own extent and scaled by a
    nominal plot width.  It is approximate — a reader who zooms will see the
    bobbin and its notch drift apart — but it keeps a bobbin looking like a
    bobbin in its seat across machines of very different sizes, which a fixed
    pixel size cannot.
    """
    xs = [layout[n][0] for n in machine.gears]
    ys = [layout[n][1] for n in machine.gears]
    margin = max(radii.values())
    span = max(max(xs) - min(xs), max(ys) - min(ys)) + 2 * margin

    return {
        name: _NOMINAL_PLOT_PX
        * (2 * _notch_radius(machine, layout, radii, name, scale) * _BOBBIN_FILL)
        / span
        for name in machine.gears
    }


def _curves(
    machine: BraidingMachine, tracks: list[Track]
) -> tuple[dict[tuple[tuple[str, str, str], ...], None], list[int | None]]:
    """The distinct closed curves the tracks run round, each as the runs of
    gears it is made of, in the order they are first met; and for each track,
    the number of its curve (None for a track that goes nowhere)."""
    period = simulation_period(machine)
    paths: dict[tuple[tuple[str, str, str], ...], None] = {}
    curve_of: list[int | None] = []
    for track in tracks:
        # Walked over the machine's period, a carrier can go round its loop
        # many times: drawn once.
        runs = tuple(repeating_unit(_track_runs(walk(machine, track[0], period))))
        if not runs:
            curve_of.append(None)
            continue
        # Same loop entered at a different gear is still the same loop.
        curve = min(runs[i:] + runs[:i] for i in range(len(runs)))
        paths.setdefault(curve, None)
        curve_of.append(list(paths).index(curve))
    return paths, curve_of


def carrier_curves(
    machine: BraidingMachine, carriers: dict[int, Position]
) -> dict[int, tuple[int, int]]:
    """The curve each carrier goes round, as the track plan draws it
    (:func:`track_arcs`: the closed curve the carrier's track runs round, which
    several of the machine's slot cycles share), and its place along it: the
    carriers in the order they come to the curve's first gear, as they go
    round, which is the order they follow each other.

    Args:
        machine: The machine, with fixed tracks.
        carriers: Carrier number -> (gear, slot) it starts at.

    Returns:
        Carrier number -> (the curve's number, from 0, in the order
        :func:`track_arcs` draws them; its place among that curve's carriers,
        from 0).  A carrier starting where no track goes is left out.
    """
    paths, _ = _curves(machine, slot_cycles(machine))
    curves = list(paths)
    period = simulation_period(machine)
    along: dict[int, list[tuple[tuple[int, int], int]]] = {}
    for k, (gear, slot) in carriers.items():
        # The carrier's own path: a slot cycle can be walked either way, but
        # a carrier goes round it the way it is set off.
        runs = tuple(repeating_unit(_track_runs(walk(machine, (gear, slot), period))))
        if not runs:
            continue
        curve = curves.index(min(runs[i:] + runs[:i] for i in range(len(runs))))
        # Its place along the curve is when it comes to the curve's first gear:
        # simulated, the carriers go by one after the other, the order they
        # follow each other round.
        ref = curves[curve][0][0]
        path = walk(machine, (gear, slot), period)
        entry = next(
            (
                t
                for t in range(1, len(path))
                if path[t][0] == ref and path[t - 1][0] != ref
            ),
            len(path),
        )
        along.setdefault(curve, []).append(((entry, slot), k))
    found: dict[int, tuple[int, int]] = {}
    for curve, there in along.items():
        for place, (_, k) in enumerate(sorted(there)):
            found[k] = (curve, place)
    return found


def track_arcs(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    tracks: Optional[list[Track]] = None,
    scale: float = 1.0,
) -> list[tuple[str, list[tuple[float, float, float, float, float]]]]:
    """Each carrier track as the closed run of arcs it is, seen from above:
    an arc round each gear it crosses, from the notch the carrier comes in by
    to the one it leaves by, following the gear's rotation, at the radius the
    carriers ride at, in the order the carriers go round.

    Tracks belong to the wiring, so they are the same at every step.  A
    machine driven by a programme has none.

    Args:
        machine: The machine.
        layout: Where its gears are (:func:`compute_layout`).
        tracks: Its tracks, if already worked out.
        scale: The layout's scale.

    Returns:
        Per distinct closed curve, a name — the loop of gears it runs round —
        and its arcs, each ``(cx, cy, radius, start, end)``: the gear's
        centre, the carriers' radius, and the angles the arc goes between,
        ``end`` below ``start`` for a gear turning clockwise.
    """
    if not machine.has_fixed_tracks:
        return []
    if tracks is None:
        tracks = slot_cycles(machine)

    radii = {
        name: carrier_radius(machine, layout, name, scale) for name in machine.gears
    }

    # Several carrier cycles can run round the same loop of gears, offset from
    # one another by a slot.  The drawn arc depends only on which gears the
    # carrier crosses, so those cycles come out as the same closed curve: draw
    # it once.  A square braid has four cycles but only the two paths — one
    # each way round the ring — that its counter-rotating braid is made of.
    # Follow each carrier's real path rather than the track's list of
    # distinct slots: two slots that sit side by side in a track need not be a
    # step apart in time, and on a flat braid reading them as though they were
    # draws a jump between the two end gears, which do not touch.
    paths, _ = _curves(machine, tracks)
    found = []
    for runs in paths:
        arcs = []
        for gear_name, prev_gear, next_gear in runs:
            cx, cy = layout[gear_name]
            start_angle = contact_angle(machine, layout, gear_name, prev_gear, scale)
            end_angle = _arc_angles(
                start_angle,
                contact_angle(machine, layout, gear_name, next_gear, scale),
                machine.gears[gear_name].direction,
            )
            arcs.append(
                (float(cx), float(cy), float(radii[gear_name]), start_angle, end_angle)
            )
        # Name the curve by the loop of gears it runs round, trimmed when the
        # loop is a long one.  Counting the tracks that fall on it would be
        # misleading: a track can be walked either way, so which of the two
        # curves it lands on depends only on the slot its computation happened
        # to start from.
        visited = [gear for gear, _, _ in runs]
        if len(visited) > _TRACK_LABEL_GEARS:
            shown = "-".join(visited[:_TRACK_LABEL_GEARS])
            label = f"Track {shown}… ({len(visited)} crossings)"
        else:
            label = "Track " + "-".join(visited)
        found.append((label, arcs))
    return found


def possible_tracks(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    scale: float = 1.0,
) -> list[tuple[str, float, float, float, tuple[int, ...]]]:
    """The paths a machine driven by a programme lets its bobbins take: no
    track of its own, but round each gear, at the radius its bobbins ride
    at, whichever way the programme turns it
    (:meth:`~braidpy.making.horn_gear.jacquard.ProgrammedMachine.turning_ways`).
    None for a machine with fixed tracks (:func:`track_arcs`).

    Returns:
        Per gear, its name, its centre, the bobbins' radius round it, and
        the ways the programme turns it, +1 anticlockwise, -1 clockwise.
    """
    if machine.has_fixed_tracks:
        return []
    ways = machine.turning_ways()  # type: ignore[attr-defined]
    return [
        (
            name,
            float(layout[name][0]),
            float(layout[name][1]),
            float(carrier_radius(machine, layout, name, scale)),
            ways[name],
        )
        for name in machine.gears
    ]


def track_curves(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    tracks: Optional[list[Track]] = None,
    scale: float = 1.0,
) -> list[tuple[str, np.ndarray]]:
    """Each carrier track as a closed run of arcs, seen from above
    (:func:`track_arcs`), drawn so the tracks lie under the carriers rather
    than beside them.

    Returns:
        Per distinct closed curve, a name — the loop of gears it runs round —
        and its points, shape ``(n, 2)``, the first repeated at the end.
    """
    curves: list[tuple[str, np.ndarray]] = []
    for label, arcs in track_arcs(machine, layout, tracks, scale):
        xs_all: list = []
        ys_all: list = []
        for cx, cy, r, start_angle, end_angle in arcs:
            angles = np.linspace(start_angle, end_angle, _ARC_POINTS)
            xs_all.extend((cx + r * np.cos(angles)).tolist())
            ys_all.extend((cy + r * np.sin(angles)).tolist())
        xs_all.append(xs_all[0])  # close the loop
        ys_all.append(ys_all[0])
        curves.append((label, np.column_stack([xs_all, ys_all])))
    return curves


def colored_tracks(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    tracks: Optional[list[Track]] = None,
    scale: float = 1.0,
) -> list[tuple[str, str, np.ndarray]]:
    """Each carrier track (:func:`track_curves`) in its colour: the
    palette's, one after another, wherever the tracks are drawn.

    Returns:
        Per track, its name, its colour and its points.
    """
    return [
        (label, PALETTE[index % len(PALETTE)], points)
        for index, (label, points) in enumerate(
            track_curves(machine, layout, tracks, scale)
        )
    ]


def _track_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    tracks: Optional[list[Track]] = None,
    scale: float = 1.0,
    width: float = 2.5,
    opacity: float = 1.0,
) -> list[go.BaseTraceType]:
    """Each carrier track (:func:`colored_tracks`) as a Plotly trace."""
    return [
        go.Scatter(
            x=points[:, 0].tolist(),
            y=points[:, 1].tolist(),
            mode="lines",
            line=dict(color=color, width=width),
            opacity=opacity,
            name=label,
            hoverinfo="skip",
        )
        for label, color, points in colored_tracks(machine, layout, tracks, scale)
    ]


def _disc_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    radii: dict[str, float],
    t: int = 0,
) -> list[go.BaseTraceType]:
    """One disc per gear, coloured by which way it is turning.

    Discs are coloured green while a gear turns clockwise and red the other
    way, grey while it is held — the last only happens on a machine driven gear
    by gear, since one whose gears are geared together is always turning.

    One trace per gear, always in the same order.  Plotly matches traces
    between frames by position, so a gear must keep its own trace: batching the
    discs by colour would put different gears in the same slot from one frame
    to the next and the circles would appear to fly about.  Only the fill
    changes; the geometry is identical every frame.
    """
    turning = machine.turning_gears(t)
    theta = np.linspace(0, 2 * math.pi, 90)

    traces: list[go.BaseTraceType] = []
    for name in machine.gears:
        cx, cy = layout[name]
        r = radii[name]
        fill, edge = _GEAR_COLORS[
            _gear_state(machine.gears[name].direction, name in turning)
        ]
        traces.append(
            go.Scatter(
                x=cx + r * np.cos(theta),
                y=cy + r * np.sin(theta),
                fill="toself",
                fillcolor=fill,
                line=dict(color=edge, width=1.8),
                mode="lines",
                showlegend=False,
                hoverinfo="skip",
            )
        )
    return traces


def _slot_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    radii: dict[str, float],
    angles: dict[str, GearAngles],
    t: int = 0,
    frac: float = 0.0,
    scale: float = 1.0,
) -> list[go.BaseTraceType]:
    """The slots of every gear, as one trace, at the angle they have reached.

    This is the one part of a gear that really moves, and on a long animation
    it is most of what a frame weighs — hence a single ``None``-separated
    trace, whatever the machine's slot count.
    """
    # Slots, drawn as what they are: a rounded notch cut into the rim with a
    # radial mark through it, so they stay legible as the gear turns.  Notch
    # and mark share one trace, separated by None, which keeps the number of
    # traces fixed however many slots a machine has.
    slot_xs: list = []
    slot_ys: list = []
    for name, gear in machine.gears.items():
        cx, cy = layout[name]
        rim = radii[name]
        seat = carrier_radius(machine, layout, name, scale)
        notch = _notch_radius(machine, layout, radii, name, scale)

        for slot in range(gear.n_slots):
            angle = _slot_angle(machine, name, slot, angles[name], t, frac)
            px = cx + seat * math.cos(angle)
            py = cy + seat * math.sin(angle)

            # The half facing into the gear: the cut itself.
            arc = np.linspace(angle + math.pi / 2, angle + 3 * math.pi / 2, 24)
            slot_xs.extend((px + notch * np.cos(arc)).tolist() + [None])
            slot_ys.extend((py + notch * np.sin(arc)).tolist() + [None])

            # A radial mark running inward from the notch, stopping short of
            # the middle so it does not cross the gear's label.
            slot_xs += [px, cx + rim * _SLOT_MARK_INNER * math.cos(angle), None]
            slot_ys += [py, cy + rim * _SLOT_MARK_INNER * math.sin(angle), None]

    return [
        go.Scatter(
            x=slot_xs,
            y=slot_ys,
            mode="lines",
            line=dict(color="rgba(70,70,160,0.75)", width=1.4),
            showlegend=False,
            hoverinfo="skip",
        )
    ]


def _gear_label_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
) -> list[go.BaseTraceType]:
    """Name, slot count and turning direction at the middle of each gear."""
    return [
        go.Scatter(
            x=[layout[n][0] for n in machine.gears],
            y=[layout[n][1] for n in machine.gears],
            mode="text",
            text=[
                f"<b>{n}</b><br>{g.n_slots}s {'↺' if g.direction == 1 else '↻'}"
                for n, g in machine.gears.items()
            ],
            textposition="middle center",
            showlegend=False,
            hoverinfo="skip",
            textfont=dict(size=11),
        )
    ]


def _gear_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    radii: dict[str, float],
    angles: dict[str, GearAngles],
    t: int = 0,
    frac: float = 0.0,
    scale: float = 1.0,
) -> list[go.BaseTraceType]:
    """Discs, slots and labels for *all* the gears, in a handful of traces.

    Every gear could have its own traces, but a real lace machine has dozens of
    them and a trace per gear per frame makes an animation crawl.  Plotly draws
    a separate polygon for each ``None``-separated run, so all the slots go in
    one trace and all the labels in another — a fixed handful however many
    gears there are.  Only the discs keep a trace each, because they change
    colour and Plotly pairs traces up by position.
    """
    return (
        _disc_traces(machine, layout, radii, t)
        + _slot_traces(machine, layout, radii, angles, t, frac, scale)
        + _gear_label_traces(machine, layout)
    )


def _connection_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    radii: dict[str, float],
) -> list[go.BaseTraceType]:
    """Dashed link and label for every connection, batched into two traces.

    A lace machine has dozens of connections and this is redrawn every frame,
    so all the links go in one ``None``-separated trace and all the labels in
    another, rather than a pair of traces per connection.
    """
    xs: list = []
    ys: list = []
    label_x, label_y, labels = [], [], []
    for conn in machine.connections:
        cx_a, cy_a = layout[conn.gear_a]
        cx_b, cy_b = layout[conn.gear_b]
        dx = cx_b - cx_a
        dy = cy_b - cy_a
        dist = math.hypot(dx, dy) or 1.0
        ex_a = cx_a + radii[conn.gear_a] * dx / dist
        ey_a = cy_a + radii[conn.gear_a] * dy / dist
        ex_b = cx_b - radii[conn.gear_b] * dx / dist
        ey_b = cy_b - radii[conn.gear_b] * dy / dist
        xs += [ex_a, ex_b, None]
        ys += [ey_a, ey_b, None]
        label_x.append(ex_b)
        label_y.append(ey_b)
        labels.append(conn.name or f"{conn.gear_a}↔{conn.gear_b}")

    return [
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line=dict(color="rgba(80,80,80,0.35)", width=2, dash="dash"),
            showlegend=False,
            hoverinfo="skip",
        ),
        go.Scatter(
            x=label_x,
            y=label_y,
            mode="text",
            text=labels,
            textposition="top center",
            showlegend=False,
            hoverinfo="skip",
        ),
    ]


def _axial_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
) -> list[go.BaseTraceType]:
    """Column marker for each axial — a ring with a dot, the column end-on.

    Axials never move, so the same marker is drawn in every animation frame.
    """
    if not machine.axials:
        return []
    xs, ys, labels = [], [], []
    for axial in machine.axials:
        x, y = axial_position(machine, layout, axial)
        xs.append(x)
        ys.append(y)
        clear = axial_clearance(machine, layout, (x, y))
        labels.append(
            f"{axial.name}<br>anchor: {'-'.join(axial.anchor)}"
            f"<br>clearance: {clear:.2f}"
        )
    return [
        go.Scatter(
            x=xs,
            y=ys,
            mode="markers",
            marker=dict(
                size=17,
                symbol="circle-open-dot",
                color="rgba(150,105,30,0.95)",
                line=dict(width=2.5, color="rgba(150,105,30,0.95)"),
            ),
            text=labels,
            hoverinfo="text",
            name="Axials",
            showlegend=False,
        )
    ]


def _punchcard_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    radii: dict[str, float],
    current_phase: Optional[int] = None,
) -> list[go.BaseTraceType]:
    """Draw the machine's programme below it, as the punchcard it is.

    One column per gear and one row per phase, read downwards.  A punched hole
    means that gear is let turn; an unpunched position means it is held.  The
    clockwise row of each step is shifted half a punch to the right of its
    trigonometric partner, because the two are driven one after the other
    rather than together.

    Returns an empty list for a machine that has no programme.
    """
    rows = machine.program_rows()
    if not rows:
        return []

    names = list(machine.gears)
    xs_gear = [layout[n][0] for n in names]
    ys_gear = [layout[n][1] for n in names]
    span = max(max(xs_gear) - min(xs_gear), 1.0) + 2 * max(radii.values())
    dx = span / max(len(names), 1)
    dy = dx * 0.62
    x0 = (min(xs_gear) + max(xs_gear)) / 2 - (len(names) - 1) * dx / 2 - dx / 4
    y0 = min(ys_gear) - max(radii.values()) - dy * 2.0

    # Every punch keeps its own place in one trace, with colour, symbol and
    # size carried per point.  Splitting them into "lit" and "unlit" traces
    # would shuffle which punch sits at which index from frame to frame, and
    # Plotly — which pairs traces up by index — would slide them about.
    xs: list[float] = []
    ys: list[float] = []
    colors: list[str] = []
    symbols: list[str] = []
    sizes: list[int] = []
    hovers: list[str] = []

    for row_index, (label, flags) in enumerate(rows):
        shift = dx / 2 if label == "clockwise" else 0.0
        y = y0 - row_index * dy
        live = row_index == current_phase
        for column, (name, on) in enumerate(zip(names, flags)):
            xs.append(x0 + column * dx + shift)
            ys.append(y)
            if not on:
                colors.append("rgba(150,150,150,0.45)")
                symbols.append("circle-open")
                sizes.append(7)
            elif live:
                colors.append("rgba(35,135,65,0.95)")
                symbols.append("circle")
                sizes.append(12)
            else:
                colors.append("rgba(45,45,45,0.85)")
                symbols.append("circle")
                sizes.append(9)
            hovers.append(
                f"step {row_index // 2} · {label}<br>{name} {'turns' if on else 'held'}"
            )

    traces: list[go.BaseTraceType] = [
        go.Scatter(
            x=xs,
            y=ys,
            mode="markers",
            marker=dict(
                size=sizes,
                color=colors,
                symbol=symbols,
                line=dict(width=1, color="rgba(255,255,255,0.8)"),
            ),
            text=hovers,
            hoverinfo="text",
            name="Programme",
            showlegend=False,
        )
    ]

    # Row labels, with an arrow on the row being driven.
    traces.append(
        go.Scatter(
            x=[x0 - dx * 0.85] * len(rows),
            y=[y0 - i * dy for i in range(len(rows))],
            mode="text",
            text=[
                f"{'▶ ' if i == current_phase else ''}{i // 2}"
                f"{'↺' if label == 'trigonometric' else '↻'}"
                for i, (label, _) in enumerate(rows)
            ],
            textposition="middle left",
            textfont=dict(size=9, color="rgba(90,90,90,0.9)"),
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Gear names across the top of the card.
    traces.append(
        go.Scatter(
            x=[x0 + i * dx for i in range(len(names))],
            y=[y0 + dy * 0.8] * len(names),
            mode="text",
            text=names,
            textfont=dict(size=9, color="rgba(90,90,90,0.9)"),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    return traces


def _contact_point_traces(
    machine: BraidingMachine,
    layout: dict[str, tuple[float, float]],
    radii: dict[str, float],
) -> list[go.BaseTraceType]:
    """X marker at each notch where two gear circles meet."""
    xs, ys, labels = [], [], []
    for conn in machine.connections:
        x, y = contact_point(machine, layout, conn.gear_a, conn.gear_b)
        xs.append(x)
        ys.append(y)
        labels.append(conn.name or f"{conn.gear_a}↔{conn.gear_b}")
    return [
        go.Scatter(
            x=xs,
            y=ys,
            mode="markers",
            marker=dict(
                size=14,
                symbol="x",
                color="rgba(220,80,0,0.90)",
                line=dict(width=2.5, color="rgba(180,60,0,0.90)"),
            ),
            text=labels,
            hoverinfo="text",
            name="Contact points",
            showlegend=False,
        )
    ]


def visualize_machine(
    machine: BraidingMachine,
    scale: float = 1.0,
    output_html: Optional[str] = None,
    title: str = "Horn Gear Braiding Machine",
) -> go.Figure:
    """Static diagram of the machine layout with oriented slot tick marks."""
    layout = compute_layout(machine, scale=scale)
    radii = gear_radii(machine, scale=scale)
    angles = slot_angles(machine, layout)

    traces: list[go.BaseTraceType] = []
    traces.extend(_connection_traces(machine, layout, radii))
    traces.extend(_contact_point_traces(machine, layout, radii))
    traces.extend(_gear_traces(machine, layout, radii, angles, scale=scale))

    # Slot dots, in the notches the bobbins ride in.
    seat_sizes = _carrier_marker_sizes(machine, layout, radii, scale)
    xs, ys, labels, dot_sizes = [], [], [], []
    for name, gear in machine.gears.items():
        cx, cy = layout[name]
        r_carrier = carrier_radius(machine, layout, name, scale)
        for s in range(gear.n_slots):
            ang = _slot_angle(machine, name, s, angles[name])
            xs.append(cx + r_carrier * math.cos(ang))
            ys.append(cy + r_carrier * math.sin(ang))
            labels.append(f"{name}[{s}]")
            dot_sizes.append(seat_sizes[name] * 0.55)
    traces.append(
        go.Scatter(
            x=xs,
            y=ys,
            mode="markers",
            marker=dict(
                size=dot_sizes,
                color="rgba(60,60,60,0.55)",
                line=dict(width=1, color="white"),
            ),
            text=labels,
            hoverinfo="text",
            showlegend=False,
        )
    )

    traces.extend(_axial_traces(machine, layout))
    traces.extend(_punchcard_traces(machine, layout, radii))

    fig = go.Figure(data=traces)
    fig.update_layout(
        title=title,
        xaxis=dict(
            scaleanchor="y", scaleratio=1, showgrid=False, zeroline=False, visible=False
        ),
        yaxis=dict(showgrid=False, zeroline=False, visible=False),
        plot_bgcolor="white",
        margin=dict(l=20, r=20, t=60, b=20),
        hovermode="closest",
    )
    if output_html:
        fig.write_html(output_html)
    return fig


def visualize_tracks(
    machine: BraidingMachine,
    tracks: Optional[list[Track]] = None,
    scale: float = 1.0,
    output_html: Optional[str] = None,
    title: str = "Carrier Tracks",
) -> go.Figure:
    """Draw carrier tracks as circular arcs that meet at physical contact points.

    For each run of consecutive positions on the same gear, the arc runs from
    the physical contact point with the incoming gear to the physical contact
    point with the outgoing gear, following the gear's rotation direction.
    Gear transfers happen exactly at the tangent point between gear
    circumferences – no jump lines.

    Args:
        machine: The machine to visualise.
        tracks: Precomputed tracks (computed if None).
        scale: Layout scale.
        output_html: If given, write figure to this HTML file path.
        title: Figure title.

    Returns:
        Plotly Figure.
    """
    if tracks is None:
        tracks = slot_cycles(machine)

    fig = visualize_machine(machine, scale=scale, title=title)
    layout = compute_layout(machine, scale=scale)

    for trace in _track_traces(machine, layout, tracks, scale):
        fig.add_trace(trace)

    if output_html:
        fig.write_html(output_html)
    return fig


@dataclass(frozen=True)
class _Scene:
    """What an animation's frames share: the machine as laid out, the
    carriers' colors and sizes, and the traces that never change from one
    frame to the next.

    Most of a frame is the same picture as the frame before it.  The links,
    the contact crosses, the gear labels and the axial columns never move at
    all; the discs only change colour, and only on a machine that holds a
    gear; the punchcard only lights a different row, and only if there is a
    programme.  Those are built once and drawn once into the figure — copying
    them into every frame of a long cycle is most of what such a page would
    weigh, and most of the time it takes to write.
    """

    machine: BraidingMachine
    scale: float
    layout_pos: dict
    radii_dict: dict
    angles: dict
    carrier_radii: dict
    bobbin_sizes: dict
    phases: int
    collision_info: CollisionError | None
    carrier_colors: dict
    still_links: list
    still_contacts: list
    still_labels: list
    still_axials: list
    discs_change: bool
    still_discs: list | None
    card_changes: bool
    still_card: list | None

    @staticmethod
    def of(
        machine: BraidingMachine,
        *,
        scale: float,
        n_steps: int,
        history: list,
        collision_info: CollisionError | None,
        layout_pos: dict,
        radii_dict: dict,
        angles: dict,
        carrier_radii: dict,
        bobbin_sizes: dict,
        phases: int,
    ) -> _Scene:
        """The scene of a machine's run of ``n_steps`` steps, ``history``."""
        carrier_colors = {
            c.carrier_id: PALETTE[i % len(PALETTE)]
            for i, c in enumerate(history[0].carriers)
        }
        discs_change = len({machine.turning_gears(t) for t in range(n_steps + 1)}) > 1
        card_changes = phases > 1
        return _Scene(
            machine=machine,
            scale=scale,
            layout_pos=layout_pos,
            radii_dict=radii_dict,
            angles=angles,
            carrier_radii=carrier_radii,
            bobbin_sizes=bobbin_sizes,
            phases=phases,
            collision_info=collision_info,
            carrier_colors=carrier_colors,
            still_links=_connection_traces(machine, layout_pos, radii_dict),
            still_contacts=_contact_point_traces(machine, layout_pos, radii_dict),
            still_labels=_gear_label_traces(machine, layout_pos),
            still_axials=_axial_traces(machine, layout_pos),
            discs_change=discs_change,
            still_discs=(
                None
                if discs_change
                else _disc_traces(machine, layout_pos, radii_dict, 0)
            ),
            card_changes=card_changes,
            still_card=(
                None
                if card_changes
                else _punchcard_traces(machine, layout_pos, radii_dict, current_phase=0)
            ),
        )


def _carrier_trace(scene: _Scene, state: MachineState, frac: float) -> go.BaseTraceType:
    """The carriers at a moment, a fraction ``frac`` of the way to the next
    step."""
    machine = scene.machine
    t = state.time
    xs, ys, htexts, colors_list, texts, sizes = [], [], [], [], [], []
    for c in state.carriers:
        x, y = carrier_xy(
            machine,
            scene.layout_pos,
            scene.angles,
            scene.carrier_radii,
            c.position,
            t,
            frac,
        )
        gear_name, _ = machine.riding_position(c.position, t)
        xs.append(x)
        ys.append(y)
        htexts.append(f"C{c.carrier_id} @ {c.gear}[{c.slot}]")
        colors_list.append(scene.carrier_colors[c.carrier_id])
        texts.append(str(c.carrier_id))
        sizes.append(scene.bobbin_sizes[gear_name])

    return go.Scatter(
        x=xs,
        y=ys,
        mode="markers+text",
        marker=dict(
            size=sizes,
            color=colors_list,
            line=dict(width=1.5, color="white"),
        ),
        text=texts,
        textposition="middle center",
        textfont=dict(size=9, color="white"),
        hovertext=htexts,
        hoverinfo="text",
        name="Carriers",
        showlegend=False,
    )


def _met_trace(scene: _Scene, state: MachineState) -> go.BaseTraceType:
    """The carriers that met, ringed, at the step they met; nothing at
    any other."""
    collision_info = scene.collision_info
    xs, ys = [], []
    if collision_info is not None and state.time == collision_info.step:
        for c in state.carriers:
            if c.position in collision_info.collisions:
                x, y = carrier_xy(
                    scene.machine,
                    scene.layout_pos,
                    scene.angles,
                    scene.carrier_radii,
                    c.position,
                    state.time,
                )
                xs.append(x)
                ys.append(y)
    return go.Scatter(
        x=xs,
        y=ys,
        mode="markers",
        marker=dict(
            size=[2 * max(scene.bobbin_sizes.values())] * len(xs),
            color="rgba(0,0,0,0)",
            line=dict(width=3, color="#d62728"),
        ),
        hoverinfo="skip",
        name="Met",
        showlegend=False,
    )


def _frame_traces(
    scene: _Scene, state: MachineState, frac: float
) -> tuple[list[go.BaseTraceType], list[bool]]:
    """One frame's traces in drawing order, each flagged if it can change."""
    machine, layout_pos, radii_dict = scene.machine, scene.layout_pos, scene.radii_dict
    t = state.time
    parts: list[tuple[list[go.BaseTraceType], bool]] = [
        (scene.still_links, False),
        (scene.still_contacts, False),
        (
            scene.still_discs
            if scene.still_discs is not None
            else _disc_traces(machine, layout_pos, radii_dict, t),
            scene.discs_change,
        ),
        (
            _slot_traces(
                machine, layout_pos, radii_dict, scene.angles, t, frac, scene.scale
            ),
            True,
        ),
        (scene.still_labels, False),
        (scene.still_axials, False),
        (
            scene.still_card
            if scene.still_card is not None
            else _punchcard_traces(
                machine, layout_pos, radii_dict, current_phase=t % scene.phases
            ),
            scene.card_changes,
        ),
        # Under the carriers, wider than them: the carriers stay the last
        # thing drawn.  Empty all the way through unless carriers met.
        ([_met_trace(scene, state)], scene.collision_info is not None),
        ([_carrier_trace(scene, state, frac)], True),
    ]
    traces: list[go.BaseTraceType] = []
    moves: list[bool] = []
    for group, changes in parts:
        traces.extend(group)
        moves.extend([changes] * len(group))
    return traces, moves


def animate(
    machine: BraidingMachine,
    n_steps: Optional[int] = None,
    carrier_positions: Optional[dict] = None,
    scale: float = 1.0,
    output_html: Optional[str] = None,
    title: str = "Carrier Animation",
    frame_duration_ms: int = 40,
    n_substeps: int = 9,
    max_frames: int = 900,
) -> go.Figure:
    """Animate carriers with smooth gear rotation between simulation steps.

    By default the animation runs for exactly one cycle of the machine — the
    point at which every carrier is back at the place it set off from, with the
    drive in its starting phase
    (:func:`~braidpy.making.horn_gear.simulation.state_period`) — so the last frame
    hands straight back to the first and the page written by ``output_html``
    plays it round and round.  That is a good deal shorter than a carrier's
    whole journey: the machine comes back long before any one carrier has been
    everywhere its track goes.

    Each simulation step is split into ``n_substeps`` intermediate frames.
    Carrier and tick-mark positions are interpolated so a 4-slot gear shows
    a smooth 90° (quarter-turn) rotation per step.

    Args:
        machine: The machine definition.
        n_steps: Number of simulation steps to animate.  One full cycle if
            None, falling back to the drive's own period for a programmed
            machine, whose carriers need never come back at all.
        carrier_positions: Optional initial carrier placement.
        scale: Layout scale.
        output_html: If given, write figure to this HTML file path.
        title: Figure title.
        frame_duration_ms: Duration of each sub-frame in ms.
        n_substeps: Intermediate frames per simulation step.
        max_frames: Frame budget.  A long cycle gets fewer sub-frames per step
            rather than a page too big to open.

    Returns:
        Plotly Figure with animation frames.
    """
    layout_pos = compute_layout(machine, scale=scale)
    radii_dict = gear_radii(machine, scale=scale)
    angles = slot_angles(machine, layout_pos)
    bobbin_sizes = _carrier_marker_sizes(machine, layout_pos, radii_dict, scale)

    # The tracks are a property of the wiring, so they are identical in
    # every frame: build them once and hand the same traces to each.
    #
    # Drawn as wide as a bobbin, so a track reads as the channel its carriers
    # run along rather than a hairline beside them, and faint enough to stay
    # behind everything else.  The narrowest bobbin sets the width, so the
    # band never grows wider than the notches it threads.
    track_traces = _track_traces(
        machine,
        layout_pos,
        scale=scale,
        width=min(bobbin_sizes.values()),
        opacity=_TRACK_OPACITY,
    )
    _rows = machine.program_rows()
    _phases = len(_rows) if _rows else 1
    carrier_radii = {
        name: carrier_radius(machine, layout_pos, name, scale) for name in machine.gears
    }
    if carrier_positions is None:
        carrier_positions = machine.default_carriers()

    if n_steps is None:
        cycle = state_period(machine, carrier_positions)
        # A machine driven by a programme need not ever come back, so there is
        # no cycle to show; run its drive round once instead, which at least
        # leaves the punchcard where it started.
        n_steps = cycle if cycle is not None else machine.contact_period()

    # A cycle a hundred steps long does not need a ninth of a slot per frame,
    # and asking for it writes a page too big to open.  Trade the smoothing
    # down rather than the cycle short.
    n_substeps = max(1, min(n_substeps, max_frames // max(n_steps, 1)))

    collision_info: CollisionError | None = None
    try:
        history = simulate(machine, n_steps, carrier_positions)
    except CollisionError as e:
        collision_info = e
        history = e.history
        n_steps = len(history) - 1  # animate only the valid steps

    if collision_info is not None:
        coll_detail = "; ".join(
            f"{g}[{s}]: C{ids}" for (g, s), ids in collision_info.collisions.items()
        )
        title = f"{title} — COLLISION at step {collision_info.step} ({coll_detail})"

    scene = _Scene.of(
        machine,
        scale=scale,
        n_steps=n_steps,
        history=history,
        collision_info=collision_info,
        layout_pos=layout_pos,
        radii_dict=radii_dict,
        angles=angles,
        carrier_radii=carrier_radii,
        bobbin_sizes=bobbin_sizes,
        phases=_phases,
    )

    frames: list[go.Frame] = []
    # Every frame gets its own notch on the slider, so it can be scrubbed to
    # and the handle travels smoothly, but only the frames that open a step are
    # *numbered*: the rest carry an empty label.  Plotly writes the numbers by
    # striding over the notches at whatever interval they happen to fit, and it
    # will not be told what that interval is — but a notch with nothing to say
    # prints nothing wherever the stride lands on it, so a number can only ever
    # appear at a whole step.
    slider_marks: list[tuple[str, str]] = []

    # The tracks go in first so they sit underneath, and every frame is told
    # which traces it carries — only the ones that can change.  Plotly pairs
    # traces between frames by index, so the indices are taken from the one
    # full build and stay the same all the way through.
    base_traces, moves = _frame_traces(scene, history[0], 0.0)
    n_below = len(track_traces)
    updates = [n_below + i for i, changes in enumerate(moves) if changes]

    # One cycle ends where it began, so its closing frame is the opening one
    # over again and is left out: the animation loops without a hiccup.  A run
    # that stops mid-cycle keeps it, so the last step is actually shown.
    # Not turned at all, there is one picture: the machine as loaded.
    closes = n_steps > 0 and (
        carrier_places(machine, history[n_steps]) == carrier_places(machine, history[0])
        and n_steps % _phases == 0
    )

    for t_idx in range(n_steps if closes else n_steps + 1):
        state = history[t_idx]
        last = not closes and t_idx == n_steps
        for k in range(1 if last else n_substeps):
            fname = f"{t_idx}_{k}"
            slider_marks.append((fname, str(t_idx) if k == 0 else ""))
            traces, _ = _frame_traces(scene, state, k / n_substeps)
            frames.append(
                go.Frame(
                    data=[
                        _rounded(tr) for tr, changes in zip(traces, moves) if changes
                    ],
                    traces=updates,
                    name=fname,
                )
            )

    fig = go.Figure(data=track_traces + base_traces, frames=frames)
    fig.update_layout(
        title=title,
        xaxis=dict(
            scaleanchor="y", scaleratio=1, showgrid=False, zeroline=False, visible=False
        ),
        yaxis=dict(showgrid=False, zeroline=False, visible=False),
        plot_bgcolor="white",
        margin=dict(l=20, r=20, t=80, b=20),
        **play_controls(frame_duration_ms, slider_marks),
    )

    if output_html:
        # ``auto_play`` is left off because Plotly's own kick-off only settles
        # once the whole sequence has run, and the looping below has to be
        # listening before that: it starts the first round itself instead.
        fig.write_html(
            output_html,
            auto_play=False,
            post_script=_LOOP_SCRIPT.replace("__DURATION__", str(frame_duration_ms)),
        )
    return fig


# The names these went by before braidpy's code took American spelling.
__getattr__ = renamed_globals(
    __name__,
    {"coloured_tracks": "colored_tracks"},
)
