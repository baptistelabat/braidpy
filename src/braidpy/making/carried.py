# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid made by its carriers: each yarn drawn by its carrier going round
the machine, through a forming ring, into the braid taken off above.

Nothing here is laid in advance.  The carriers go round their tracks
(:func:`~braidpy.making.horn_gear.take_off.carrier_trajectories`), and the yarns
follow:

- **To scale.**  Lengths are in yarn diameters, the machine at its real
  size: a gear some 5.5 cm across is ``GEAR_DIAMETER`` of 1100 dtex yarn,
  about 0.4 mm thick; the forming ring stands ``RING_HEIGHT`` above the
  carriers' eyes, 3 cm.
- **Pulled by the carriers.**  Each yarn runs straight from its carrier's
  eye up to ``BELOW`` under the ring; from there to the braid it is a chain
  of beads.  A straight run presses on the other runs, and on the other
  yarns' lowest beads, as two yarns do, so that carriers going round each
  other do not pass one yarn through another.  Its carrier pulls it with a steady tension, as a carrier's
  spring tensioner does: the lowest bead is pulled towards the eye, and
  yarn is paid out — a bead added at the bottom — when the braid draws it
  up, or taken back when it slackens.  No bead is ever renamed, so a
  contact remembers its friction for as long as it lasts.
- **The forming ring**, a torus of wire round the braid's axis, the yarns
  passing inside it: it brings them together where the braid forms.
- **Friction** holds the yarns where they cross, as on a real machine: a
  crossing is beaten up at the fell and carried up with the braid.  With
  none, two taut yarns slide to wherever they touch, and the braid taken
  off would have no crossings at all.
- **The braid taken off**: ``ABOVE`` over the ring, the yarns are made —
  frozen — and drawn up at a steady rate, ``TAKE_OFF`` a step of the
  machine.

Between moves of the carriers, the beads settle by FIRE, with the
mechanics of :mod:`braidpy.geometry.rope` — stretching, bending, contact — and the
friction of :mod:`braidpy.geometry.form`.  Pure Python, and slow: a reference, for
checking, and for a few steps of a small machine.
"""

from __future__ import annotations

import math
import warnings
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

import numpy as np

from braidpy._renamed import renamed_attribute
from braidpy.geometry.form import _Bead, friction_force
from braidpy.geometry.rope import (
    fire_mix,
    fire_sums,
    move_beads,
    near_pairs,
    spread,
    stale,
    steer,
    stretch_and_bend,
    touching,
)
from braidpy.utils import lazy_module

if TYPE_CHECKING:
    import plotly.graph_objects as go

    from braidpy.making.horn_gear.model import BraidingMachine
else:
    go = lazy_module("plotly.graph_objects")

__all__ = [
    "CarriedBraid",
    "braid_by_carriers",
    "carriers_job",
    "eyes_job",
    "figure",
    "make",
]

# ------------------------------------------------------------- the machine
# In yarn diameters: 1100 dtex polyester, some 0.4 mm thick.
YARN_MM = 0.4
GEAR_DIAMETER = 140.0  # a gear 5.5 cm across
RING_HEIGHT = 75.0  # the forming ring 3 cm over the carriers' eyes
RING_WIRE = 2.0  # the radius of the ring's wire
RING_ROOM = 2.0  # room inside the ring, round where the yarns start
TAKE_OFF = 1.0  # braid drawn off, a step of the machine
TENSION = 1.0  # each carrier's pull on its yarn

# ---------------------------------------------------------------- the yarns
RADIUS = 0.5  # a yarn's, its diameter being the unit
CLEAR = 1.1  # yarns tied at the start so much further apart than touching
SPACING = 0.5  # beads apart along a yarn
BELOW = 10.0  # beads this far under the ring; below, a straight run
ABOVE = 3.0  # free this far over the ring; above, made
FRICTION = 0.3  # mu, as braidpy.geometry.form's
STRETCH = 100.0  # k_s
BEND = 0.5  # k_b
CONTACT = 100.0  # k_c, the yarns' cores
SOFT = 5.0  # k_r, their soft surfaces
SHELL = 0.1  # how thick the soft surface is, of a diameter
GRIP = 20.0  # k_t, the friction springs' stiffness
NEAR_MADE = 8  # the made beads the free ones can touch, at most, a yarn
# Each yarn's lowest bead-to-bead segments another yarn's straight run can
# touch: some three diameters of it, all that comes down near the runs.
RUN_REACH = 6

# ----------------------------------------------------------------- settling
SUBSTEPS = 60  # the carriers' places between settlings, a step
MOST_STEPS = 400  # FIRE steps to settle, at most, each time
TOLERANCE = 2e-2  # settled once no force is larger
# Cores pressed so deep into each other, a radius, that the two yarns' middles
# were nearer than half a diameter: they may have passed through each other,
# and the braid made is then not the machine's.
PASSED = RADIUS
# Bead names in a friction spring's key, as braidpy.geometry.form's.
KEY = 4194304
# FIRE's own (Bitzek et al., 2006), as braidpy.geometry.form uses them: its first
# and longest steps, its first mix, how it grows the step, shrinks it and
# lessens the mix, and after how many steps downhill.
FIRE = {
    "dt": 0.01,
    "dt_most": 0.05,
    "alpha": 0.1,
    "grow": 1.1,
    "shrink": 0.5,
    "damp": 0.99,
    "after": 5,
}


@dataclass
class _Yarn:
    """A yarn as it is made: the beads in the braid, and the free ones down
    to its carrier."""

    # Made beads, their heights less the braid's take-off so far.
    made: list[_Bead]
    # Free beads, from the braid down towards the carrier.
    free: list[_Bead]


@dataclass
class CarriedBraid:
    """A braid made by its carriers, and how it was made.

    Attributes:
        yarns: Each yarn, oldest first, as ``(n, 3)``: the braid made, then
            the free yarn down to its carrier's eye.
        made: How many of each yarn's points are the braid made.
        eyes: Each carrier's eye, where it is at the end.
        frames: Moments of the making, for an animation: each
            ``{"time", "yarns", "made", "eyes"}`` as above.
        colors: One colour per yarn.
        machine: The deck: gear centres and radii, to scale.
        ring: The forming ring: ``radius``, ``height``, ``wire``.
        deepest: The deepest any two yarns' cores pressed into each other.
        deepest_at: When and where: ``{"step", "yarns", "height"}``, the
            step of the machine, the two yarns and the height over the
            carriers' eyes; None if no two ever pressed in.
    """

    yarns: list[np.ndarray]
    made: list[int]
    eyes: np.ndarray
    frames: list[dict[str, Any]]
    colors: list[str]
    machine: dict[str, Any]
    ring: dict[str, float]
    deepest: float = 0.0
    deepest_at: dict[str, Any] | None = None
    settings: dict[str, float] = field(default_factory=dict)

    # Its name before braidpy's code took American spelling.
    colours = renamed_attribute("colors")


def braid_by_carriers(
    machine: BraidingMachine,
    n_steps: int,
    carriers: Optional[dict[int, tuple[str, int]]] = None,
    frame_every: int = 0,
    progress: Optional[Callable[[dict[str, Any]], None]] = None,
    **options: Any,
) -> CarriedBraid:
    """A braid made by a machine's carriers going round; see the module.

    Args:
        machine: The machine.
        n_steps: Steps of the machine to make.
        carriers: The loading; the machine's own if None.
        frame_every: Keep a moment of the making every so many settlings;
            0 for none.
        progress: Told after each step: ``{"step", "of"}``.
        **options: As :func:`carriers_job` takes them.

    Returns:
        The braid made, and how.

    Warns:
        UserWarning: If two yarns pressed into each other as deep as
            ``PASSED``: they may have passed through each other, and the
            braid made is then not the machine's.
    """
    job = carriers_job(machine, n_steps, carriers, **options)
    made = make(job, frame_every, progress)
    if made["deepest_at"] is not None and made["deepest"] >= PASSED:
        at = made["deepest_at"]
        warnings.warn(
            f"Yarns {at['yarns'][0]} and {at['yarns'][1]} pressed "
            f"{made['deepest']:.2f} of a diameter into each other at step "
            f"{at['step']:.2f}, {at['height']:.1f} diameters over the eyes: they "
            "may have passed through each other.",
            stacklevel=2,
        )
    eyes = np.array([[*e, 0.0] for e in job["eyes"][-1]])

    def points(flat: Sequence[float]) -> np.ndarray:
        return np.asarray(flat, dtype=float).reshape(-1, 3)

    return CarriedBraid(
        yarns=[points(y) for y in made["yarns"]],
        made=made["made"],
        eyes=eyes,
        frames=[
            {
                "time": frame["sample"] / job["substeps"],
                "yarns": [points(y) for y in frame["yarns"]],
                "made": frame["made"],
                "eyes": np.array([[*e, 0.0] for e in job["eyes"][frame["sample"]]]),
            }
            for frame in made["frames"]
        ],
        colors=job["colours"],
        machine=job["deck"],
        ring=job["ring"],
        deepest=made["deepest"],
        deepest_at=made["deepest_at"],
        settings={k: job["settings"][k] for k in ("take_off", "tension", "friction")}
        | {"gear_diameter": job["deck"]["gear_diameter"], "yarn_mm": YARN_MM},
    )


def carriers_job(
    machine: BraidingMachine,
    n_steps: int,
    carriers: Optional[dict[int, tuple[str, int]]] = None,
    gear_diameter: float = GEAR_DIAMETER,
    ring_height: float = RING_HEIGHT,
    ring_radius: Optional[float] = None,
    take_off: float = TAKE_OFF,
    tension: float = TENSION,
    friction: float = FRICTION,
    substeps: int = SUBSTEPS,
    tied: str = "gathered",
) -> dict[str, Any]:
    """What :func:`make` (and ``web/carried.js``) makes a machine's braid
    from: each carrier's eye at each moment, going round its track
    (:func:`eyes_job`), the machine at its real size.

    Args:
        machine: The machine.
        n_steps: Steps of the machine to make.
        carriers: The loading; the machine's own if None.
        gear_diameter: The machine's mean gear, across, in yarn diameters.
        ring_height, ring_radius, take_off, tension, friction, substeps,
            tied: As :func:`eyes_job` takes them.

    Returns:
        The job (:func:`eyes_job`), its ``deck`` the machine's gears.
    """
    from braidpy.making.horn_gear import gear_radii
    from braidpy.making.horn_gear.take_off import carrier_trajectories

    if carriers is None:
        carriers = machine.default_carriers()
    radii = gear_radii(machine)
    scale = gear_diameter / (2 * float(np.mean(list(radii.values()))))
    traj = carrier_trajectories(machine, n_steps, carriers, n_substeps=substeps)
    center = np.asarray(traj.center(), dtype=float)
    keys = list(traj.xy)
    eyes = np.stack([(traj.xy[k] - center) * scale for k in keys], axis=1)
    own: dict[Any, str] = dict(machine.carrier_colors(carriers) or {})
    deck = {
        "gear_diameter": gear_diameter,
        "centres": {
            g: ((np.asarray(c) - center) * scale).tolist()
            for g, c in traj.layout.items()
        },
        "radii": {g: r * scale for g, r in traj.radii.items()},
    }
    return eyes_job(
        eyes,
        [own.get(k) for k in keys],
        deck,
        ring_height=ring_height,
        ring_radius=ring_radius,
        take_off=take_off,
        tension=tension,
        friction=friction,
        substeps=substeps,
        tied=tied,
    )


def eyes_job(
    eyes: np.ndarray,
    colors: Sequence[Optional[str]],
    deck: dict[str, Any],
    ring_height: float = RING_HEIGHT,
    ring_radius: Optional[float] = None,
    take_off: float = TAKE_OFF,
    tension: float = TENSION,
    friction: float = FRICTION,
    substeps: int = SUBSTEPS,
    tied: str = "gathered",
) -> dict[str, Any]:
    """What :func:`make` (and ``web/carried.js``) makes a braid from: each
    yarn's eye at each moment, whatever carries it — a machine's carrier
    (:func:`carriers_job`), a bobbin round a track plan — the yarns as they
    start, the ring, and every setting, as plain data.

    Args:
        eyes: Per moment, each yarn's eye ``[x, y]``, in yarn diameters,
            about the braid's axis; shape ``(moments, yarns, 2)``.
        colors: Each yarn's colour; the palette's where None.
        deck: What the eyes go round, to draw it: ``centres`` and ``radii``
            of circles, by name, in yarn diameters, as a machine's gears.
        ring_height: The forming ring over the eyes.
        ring_radius: The ring's radius, to its wire's middle; by default as
            wide as the yarns' start, with ``RING_ROOM`` to spare.
        take_off: Braid drawn off, a step.
        tension: Each carrier's pull on its yarn.
        friction: mu, between yarns.
        substeps: The eyes' places between settlings, a step.
        tied: How the yarns start, tied together over the ring:
            ``"gathered"``, each where its carrier is, slid straight towards
            the deck's centre until it touches the centre or a yarn gathered
            before it, the nearest the centre first (:func:`_gathered`), so
            that the yarns start packed, apart and in their carriers' order;
            or ``"deck"``, as the carriers lie on the deck, scaled down until
            the nearest two are a little more than touching (:func:`_as_deck`).

    Returns:
        The job: ``eyes``, per moment each carrier's ``[x, y]``; ``start``,
        each yarn's beads flat, the first made; ``ring``; ``settings``;
        ``substeps``; ``colours``; and the ``deck``, to draw it.
    """
    from braidpy.utils import PALETTE

    eyes = np.asarray(eyes, dtype=float)
    n_yarns = eyes.shape[1]

    # The yarns start tied together, the ring round them with room to spare.
    if tied == "gathered":
        ties = list(_gathered(eyes[0]))
    elif tied == "deck":
        ties = list(_as_deck(eyes[0]))
    else:
        raise ValueError(f"The yarns start tied 'gathered' or 'deck', not {tied!r}.")
    start = max(SPACING, *(float(np.linalg.norm(t)) for t in ties))
    if ring_radius is None:
        ring_radius = start + RING_ROOM + RING_WIRE + RADIUS
    if ring_radius - RING_WIRE - RADIUS <= start:
        raise ValueError("The forming ring is too small for the yarns to pass.")
    z_low = ring_height - BELOW
    starts = []
    for k in range(n_yarns):
        eye = eyes[0, k]
        top = np.array([*ties[k], ring_height + ABOVE + SPACING])
        # Straight down through the ring and under its wire, then out along
        # the run to the carrier: the nearer the centre, the lower it turns
        # out, a little more than a diameter lower for every diameter
        # nearer, so that it goes out under the yarns further out, not
        # through them.
        nearer = start - float(np.linalg.norm(ties[k]))
        turn = ring_height - RING_WIRE - RADIUS - SPACING - CLEAR * nearer
        knee = np.array([*ties[k], max(z_low + SPACING, turn)])
        to_eye = np.array([*eye, 0.0]) - knee
        foot = knee + to_eye * ((knee[2] - z_low) / knee[2])
        points = [top]
        for a, b in ((top, knee), (knee, foot)):
            count = max(1, round(float(np.linalg.norm(b - a)) / SPACING))
            points += [a + (b - a) * (i / count) for i in range(1, count + 1)]
        starts.append([float(c) for p in points for c in p])

    return {
        "eyes": eyes.tolist(),
        "start": starts,
        "substeps": substeps,
        "ring": {"radius": ring_radius, "height": ring_height, "wire": RING_WIRE},
        "settings": {
            "radius": RADIUS,
            "spacing": SPACING,
            "below": BELOW,
            "above": ABOVE,
            "take_off": take_off,
            "tension": tension,
            "friction": friction,
            "stretch": STRETCH,
            "bend": BEND,
            "contact": CONTACT,
            "soft": SOFT,
            "shell": SHELL,
            "grip": GRIP,
            "near_made": NEAR_MADE,
            "run_reach": RUN_REACH,
            "most_steps": MOST_STEPS,
            "tolerance": TOLERANCE,
            "key": KEY,
            "fire": FIRE,
        },
        "colours": [
            color or PALETTE[i % len(PALETTE)] for i, color in enumerate(colors)
        ],
        "deck": deck,
    }


def _gathered(eyes: np.ndarray) -> np.ndarray:
    """Where each yarn starts tied, gathered: from its carrier's place, slid
    straight towards the deck's centre until it touches the centre or a
    yarn gathered before it, the nearest the centre first; touching, a
    little more than a diameter apart.

    Sliding along ``r u``, the yarn first touches one gathered at ``q`` at
    the larger root of ``|r u - q| = D``, ``r = u.q + sqrt((u.q)^2 - |q|^2
    + D^2)``; it stops at the largest such root of all, or at the centre.

    Args:
        eyes: Each carrier's ``[x, y]``, from the centre.

    Returns:
        The yarns' ``[x, y]``, a row each.
    """
    apart = 2 * CLEAR * RADIUS
    out = np.zeros_like(eyes, dtype=float)
    placed: list[np.ndarray] = []
    for k in np.argsort(np.linalg.norm(eyes, axis=1), kind="stable"):
        far = float(np.linalg.norm(eyes[k]))
        # A carrier at the very centre slides nowhere: any way out will do.
        u = eyes[k] / far if far > 1e-9 else np.array([1.0, 0.0])
        r = 0.0
        for q in placed:
            along = float(u @ q)
            room = along * along - float(q @ q) + apart * apart
            if room >= 0:
                r = max(r, along + math.sqrt(room))
        out[k] = r * u
        placed.append(out[k])
    return out


def _as_deck(eyes: np.ndarray) -> np.ndarray:
    """Where each yarn starts tied, as its carrier lies on the deck: the
    eyes scaled down about the centre until the nearest two are a little
    more than touching.

    Args:
        eyes: Each carrier's ``[x, y]``, from the centre.

    Returns:
        The yarns' ``[x, y]``, a row each.
    """
    apart = np.linalg.norm(eyes[:, None] - eyes[None], axis=2)
    np.fill_diagonal(apart, np.inf)
    return eyes * (2 * CLEAR * RADIUS / apart.min())


def make(
    job: dict[str, Any],
    frame_every: int = 0,
    progress: Optional[Callable[[dict[str, Any]], None]] = None,
) -> dict[str, Any]:
    """The braid made from a job (:func:`carriers_job`): ``web/carried.js``'s
    ``make``, step for step.

    Args:
        job: What to make it from.
        frame_every: Keep a moment of the making every so many settlings;
            0 for none.
        progress: Told after each step of the machine: ``{"step", "of"}``.

    Returns:
        ``yarns``, each oldest first, flat: the braid made, then the free
        beads; ``made``, how many of each are made; ``deepest``, how deep
        any two yarns' cores pressed into each other, and ``deepest_at``,
        when and where: ``{"step", "yarns", "height"}``, None if none ever
        did; and ``frames``, each ``{"sample", "yarns", "made"}``.
    """
    st = job["settings"]
    ring = job["ring"]
    substeps = job["substeps"]
    z_low = ring["height"] - st["below"]
    z_made = ring["height"] + st["above"]
    v_sub = st["take_off"] / substeps
    next_id = 0

    def bead(p: Sequence[float]) -> _Bead:
        nonlocal next_id
        next_id += 1
        return _Bead([p[0], p[1], p[2]], next_id - 1)

    chains = []
    for flat in job["start"]:
        beads = [bead(flat[i : i + 3]) for i in range(0, len(flat), 3)]
        chains.append(_Yarn(made=beads[:1], free=beads[1:]))
    state: dict[str, Any] = {"offset": 0.0, "deepest": 0.0, "deepest_at": None}
    grips: dict[int, list[float]] = {}
    frames = []

    def snapshot() -> dict[str, Any]:
        yarns = []
        for y in chains:
            flat: list[float] = []
            for b in y.made:
                flat.extend([b.p[0], b.p[1], b.p[2] + state["offset"]])
            for b in y.free:
                flat.extend(b.p)
            yarns.append(flat)
        return {"yarns": yarns, "made": [len(y.made) for y in chains]}

    samples = len(job["eyes"])
    for sample in range(1, samples):
        state["offset"] += v_sub
        eyes = job["eyes"][sample]
        deepest, where = _settle(chains, state["offset"], eyes, grips, st, ring)
        if where is not None and deepest > state["deepest"]:
            state["deepest"] = deepest
            state["deepest_at"] = {
                "step": sample / substeps,
                "yarns": where[:2],
                "height": where[2],
            }
        _feed(chains, eyes, z_low, st["spacing"], bead)
        for y in chains:
            while len(y.free) > 2 and y.free[0].p[2] > z_made:
                b = y.free.pop(0)
                b.p[2] -= state["offset"]
                y.made.append(b)
        if frame_every and sample % frame_every == 0:
            frames.append({"sample": sample, **snapshot()})
        if progress is not None and sample % substeps == 0:
            progress({"step": sample // substeps, "of": (samples - 1) // substeps})
    return {
        **snapshot(),
        "deepest": state["deepest"],
        "deepest_at": state["deepest_at"],
        "frames": frames,
    }


def _feed(
    chains: list[_Yarn],
    eyes: Sequence[Sequence[float]],
    z_low: float,
    spacing: float,
    bead: Callable[[Sequence[float]], _Bead],
) -> None:
    """Each carrier pays yarn out, a bead at the bottom, while the braid has
    drawn its lowest bead up over ``z_low``; and takes it back while the
    yarn has slackened down under it.

    Args:
        chains: The yarns: their free beads, the lowest last, grown or cut
            in place.
        eyes: Each carrier's eye, ``[x, y]``, on the deck.
        z_low: The height the lowest bead is kept about.
        spacing: Beads apart along a yarn: a bead paid out goes so far
            from the last, towards the eye.
        bead: Makes a bead at a point, with a name of its own.
    """
    for k, y in enumerate(chains):
        while True:
            low = y.free[-1].p
            if low[2] > z_low:
                dx, dy, dz = eyes[k][0] - low[0], eyes[k][1] - low[1], -low[2]
                f = spacing / math.sqrt(dx * dx + dy * dy + dz * dz)
                y.free.append(bead([low[0] + dx * f, low[1] + dy * f, low[2] + dz * f]))
            elif low[2] < z_low - spacing and len(y.free) > 2:
                y.free.pop()
            else:
                break


def _settle(
    chains: list[_Yarn],
    offset: float,
    eyes: Sequence[Sequence[float]],
    grips: dict[int, list[float]],
    st: dict[str, Any],
    ring: dict[str, float],
) -> tuple[float, list[float] | None]:
    """The free beads settled by FIRE: stretching and bending, contacts and
    their friction, each carrier's pull, the straight runs and the ring.

    Args:
        chains: The yarns: their made beads, of which the nearest the free
            ones are touched but stay put, and their free beads, moved in
            place.
        offset: How far the braid has been taken off so far: added to the
            made beads' heights.
        eyes: Each carrier's eye, ``[x, y]``, on the deck.
        grips: The friction springs of the contacts that last, by the two
            beads' key: kept from one settling to the next.
        st: The job's settings (:func:`carriers_job`).
        ring: The forming ring: ``radius``, ``height``, ``wire``.

    Returns:
        How deep any two yarns' cores pressed into each other, and where:
        the two yarns and the height; None where none pressed in.
    """
    spacing = st["spacing"]
    core = 1 - st["shell"]
    mu, kt, key_of = st["friction"], st["grip"], st["key"]
    fire = st["fire"]
    # Near enough to touch before beads move a quarter diameter, as
    # braidpy.geometry.form finds them.
    gap = math.ceil(2 / spacing) + 1
    reach = 1 + 2 * spacing + 0.5
    xs: list[float] = []
    ids: list[int] = []
    moves: list[int] = []
    yarn_of: list[int] = []
    spans: list[tuple[int, int]] = []
    low = min(b.p[2] for y in chains for b in y.free)
    for a, y in enumerate(chains):
        first = len(ids)
        # The made braid near the free yarns, then the free beads.
        near = [b for b in y.made[-st["near_made"] :] if b.p[2] + offset > low - reach]
        if not near:
            near = y.made[-1:]
        for b in near:
            xs.extend([b.p[0], b.p[1], b.p[2] + offset])
            ids.append(b.id)
            moves.append(0)
            yarn_of.append(a)
        for b in y.free:
            xs.extend(b.p)
            ids.append(b.id)
            moves.append(1)
            yarn_of.append(a)
        spans.append((first, len(ids) - 1))
    n = len(ids)
    x = xs
    segs = [g for first, last in spans for g in range(first, last)]
    cells = [0] * (3 * n)
    built = list(x)
    pairs: list[int] = []
    keys_here: set[int] = set()

    def accept(g: int, h: int) -> bool:
        return bool(moves[g] or moves[g + 1] or moves[h] or moves[h + 1])

    def neighbors() -> None:
        nonlocal pairs, keys_here
        pairs = near_pairs(x, segs, yarn_of, gap, reach, cells, accept)
        built[:] = x
        keys_here = {
            ids[pairs[e]] * key_of + ids[pairs[e + 1]] for e in range(0, len(pairs), 2)
        }

    f = [0.0] * (3 * n)
    v = [0.0] * (3 * n)
    touched: set[int] = set()
    now: dict[str, Any] = {"dt": fire["dt"], "deepest": 0.0, "where": None}

    def touch(
        e: int, u: float, w: float, px: float, py: float, pz: float, r2: float
    ) -> None:
        g, h = pairs[e], pairs[e + 1]
        i, j = 3 * g, 3 * h
        r = math.sqrt(r2)
        push = st["soft"] * (1 - r)
        if r < core:
            if core - r > now["deepest"]:
                now["deepest"] = core - r
                now["where"] = [yarn_of[g], yarn_of[h], x[i + 2]]
            push += st["contact"] * (core - r)
        nx, ny, nz = px / max(r, 1e-9), py / max(r, 1e-9), pz / max(r, 1e-9)
        qx, qy, qz = push * nx, push * ny, push * nz
        if mu > 0:
            key = ids[g] * key_of + ids[h]
            touched.add(key)
            tx, ty, tz = friction_force(
                grips, key, v, i, j, u, w, nx, ny, nz, push, now["dt"], mu, kt
            )
            qx, qy, qz = qx + tx, qy + ty, qz + tz
        spread(f, i, j, u, w, qx, qy, qz)

    clear = ring["wire"] + st["radius"]

    def forces() -> None:
        f[:] = [0.0] * (3 * n)
        for first, last in spans:
            stretch_and_bend(x, f, first, last, spacing, st["stretch"], st["bend"])
        # Each carrier's pull on its lowest bead.
        for a, (_, last) in enumerate(spans):
            i = 3 * last
            dx, dy, dz = eyes[a][0] - x[i], eyes[a][1] - x[i + 1], -x[i + 2]
            r = math.sqrt(dx * dx + dy * dy + dz * dz)
            f[i] += st["tension"] * dx / r
            f[i + 1] += st["tension"] * dy / r
            f[i + 2] += st["tension"] * dz / r
        # The ring's wire: a bead closer to it than its radius and a yarn's
        # is pushed off it.
        for g in range(n):
            if not moves[g]:
                continue
            i = 3 * g
            r = math.hypot(x[i], x[i + 1])
            qr, qz = r - ring["radius"], x[i + 2] - ring["height"]
            dist = math.hypot(qr, qz)
            if dist < clear:
                push = st["contact"] * (clear - dist) / max(dist, 1e-9)
                f[i] += push * qr * x[i] / max(r, 1e-9)
                f[i + 1] += push * qr * x[i + 1] / max(r, 1e-9)
                f[i + 2] += push * qz
        now["deepest"] = 0.0
        now["where"] = None
        _runs_touch(x, f, spans, eyes, st, now)
        touched.clear()
        touching(x, pairs, touch)
        for key in keys_here - touched:
            grips.pop(key, None)

    dt, alpha, downhill = fire["dt"], fire["alpha"], 0
    none: list[float] = []
    neighbors()
    deepest, where = 0.0, None
    for _ in range(st["most_steps"]):
        if stale(x, built):
            neighbors()
        now["dt"] = dt
        forces()
        if now["deepest"] > deepest:
            deepest, where = now["deepest"], now["where"]
        sums = [0.0, 0.0, 0.0, 0.0]
        fire_sums(f, v, moves, none, none, none, sums)
        if sums[3] < st["tolerance"]:
            break
        mix = fire_mix(sums, alpha)
        steer(v, f, moves, [], none, alpha, mix)
        if sums[0] > 0:
            downhill += 1
            if downhill > fire["after"]:
                dt = min(dt * fire["grow"], fire["dt_most"])
                alpha *= fire["damp"]
        else:
            downhill = 0
            dt *= fire["shrink"]
            alpha = fire["alpha"]
            v[:] = [0.0] * (3 * n)
        move_beads(x, v, f, dt, moves)
    for a, y in enumerate(chains):
        _, last = spans[a]
        for k, b in enumerate(y.free):
            g = last - len(y.free) + 1 + k
            b.p = [x[3 * g], x[3 * g + 1], x[3 * g + 2]]
    return deepest, where


def _runs_touch(
    x: list[float],
    f: list[float],
    spans: Sequence[tuple[int, int]],
    eyes: Sequence[Sequence[float]],
    st: dict[str, Any],
    now: dict[str, Any],
) -> None:
    """The yarns' straight runs, each from its lowest bead down to its
    carrier's eye, pressing on each other and on the other yarns' lowest
    beads: where two come nearer than a diameter, they are pushed apart as
    two beads would be, the push on a run borne by its lowest bead as much
    as the run's far end, the eye, does not bear it.  Without it a run
    passes through another, or through the yarn beside it just over the
    runs, as the carriers go round, and the yarns over them are dragged
    through each other.

    Args:
        x: Every bead's ``[x, y, z]``, flat, as :func:`_settle` lays them
            out: each yarn's beads in turn, the lowest last.
        f: The force on each bead, flat like ``x``: the pushes are added
            to it.
        spans: Each yarn's first and last bead in ``x``, by index.
        eyes: Each carrier's eye, ``[x, y]``, on the deck (``z`` 0).
        st: The job's settings (:func:`carriers_job`): ``shell``, ``soft``,
            ``contact`` and ``run_reach`` are used.
        now: Where the deepest press so far is noted: ``deepest``, how
            deep, and ``where``, the two yarns and the height.
    """
    ends = [(3 * last, eyes[a]) for a, (_, last) in enumerate(spans)]
    runs = []
    for i, eye in ends:
        p = (x[i], x[i + 1], x[i + 2])
        runs.append((p, (eye[0] - p[0], eye[1] - p[1], -p[2])))
    for a, (i, _) in enumerate(ends):
        p1, d1 = runs[a]
        for b in range(a + 1, len(ends)):
            j = ends[b][0]
            pressed = _pressed(p1, d1, *runs[b], st, now, a, b)
            if pressed is not None:
                s, t, q = pressed
                for k in range(3):
                    f[i + k] += (1 - s) * q[k]
                    f[j + k] -= (1 - t) * q[k]
        for b, (first, last) in enumerate(spans):
            if b == a:
                continue
            for g in range(max(first, last - st["run_reach"]), last):
                j, h = 3 * g, 3 * g + 3
                p2 = (x[j], x[j + 1], x[j + 2])
                d2 = (x[h] - p2[0], x[h + 1] - p2[1], x[h + 2] - p2[2])
                pressed = _pressed(p1, d1, p2, d2, st, now, a, b)
                if pressed is not None:
                    s, t, q = pressed
                    for k in range(3):
                        f[i + k] += (1 - s) * q[k]
                        f[j + k] -= (1 - t) * q[k]
                        f[h + k] -= t * q[k]


def _pressed(
    p1: Sequence[float],
    d1: Sequence[float],
    p2: Sequence[float],
    d2: Sequence[float],
    st: dict[str, Any],
    now: dict[str, Any],
    a: int,
    b: int,
) -> tuple[float, float, tuple[float, float, float]] | None:
    """How two segments, of yarns ``a`` and ``b``, push each other apart,
    as two beads would.

    Args:
        p1: Where the first segment starts, ``[x, y, z]``.
        d1: The first segment, from its start to its end.
        p2: Where the second starts.
        d2: The second segment.
        st: The job's settings: ``shell``, ``soft`` and ``contact`` are
            used.
        now: Where the deepest press so far is noted, as in
            :func:`_runs_touch`.
        a: The first segment's yarn, to note.
        b: The second's.

    Returns:
        Where on each they come nearest, ``s`` along the first and ``t``
        along the second, from 0 at its start to 1 at its end, and the
        push on the first, ``[x, y, z]`` (the second takes the opposite);
        None if they are a diameter apart or more.
    """
    core = 1 - st["shell"]
    s, t = _nearest_on_segments(p1, d1, p2, d2)
    px = p1[0] + s * d1[0] - p2[0] - t * d2[0]
    py = p1[1] + s * d1[1] - p2[1] - t * d2[1]
    pz = p1[2] + s * d1[2] - p2[2] - t * d2[2]
    r = math.sqrt(px * px + py * py + pz * pz)
    if r >= 1:
        return None
    push = st["soft"] * (1 - r)
    if r < core:
        if core - r > now["deepest"]:
            now["deepest"] = core - r
            now["where"] = [a, b, p1[2] + s * d1[2]]
        push += st["contact"] * (core - r)
    push /= max(r, 1e-9)
    return s, t, (push * px, push * py, push * pz)


def _nearest_on_segments(
    p1: Sequence[float], d1: Sequence[float], p2: Sequence[float], d2: Sequence[float]
) -> tuple[float, float]:
    """Where two segments come nearest (C. Ericson, *Real-Time Collision
    Detection*, 2005, 5.1.9).

    Args:
        p1: Where the first segment starts, ``[x, y, z]``.
        d1: The first segment, from its start to its end: its points are
            ``p1 + s d1`` for ``s`` from 0 to 1.  Not of length 0.
        p2: Where the second starts.
        d2: The second segment, its points ``p2 + t d2``.  Not of length 0.

    Returns:
        ``s`` on the first and ``t`` on the second, each from 0 to 1.
    """
    r = (p1[0] - p2[0], p1[1] - p2[1], p1[2] - p2[2])
    a = d1[0] * d1[0] + d1[1] * d1[1] + d1[2] * d1[2]
    e = d2[0] * d2[0] + d2[1] * d2[1] + d2[2] * d2[2]
    b = d1[0] * d2[0] + d1[1] * d2[1] + d1[2] * d2[2]
    c = d1[0] * r[0] + d1[1] * r[1] + d1[2] * r[2]
    g = d2[0] * r[0] + d2[1] * r[1] + d2[2] * r[2]
    denom = a * e - b * b
    s = min(1.0, max(0.0, (b * g - c * e) / denom)) if denom > 1e-12 * a * e else 0.0
    t = (b * s + g) / e
    if t < 0:
        t, s = 0.0, min(1.0, max(0.0, -c / a))
    elif t > 1:
        t, s = 1.0, min(1.0, max(0.0, (b - c) / a))
    return s, t


# --------------------------------------------------------------- the views


def figure(braid: CarriedBraid, view: str = "braid", n_around: int = 12) -> go.Figure:
    """The braid in 3D.

    Args:
        braid: What :func:`braid_by_carriers` made.
        view: ``"braid"``, the braid made and the yarns into it, as tubes,
            near; or ``"machine"``, everything to scale — the deck, the
            carriers, the yarns' straight runs up to the ring, the ring, and
            the braid as small as it is beside them.
        n_around: Points round each tube.

    Returns:
        The figure.
    """
    from braidpy.geometry.parametric_strand import tube_mesh

    if view not in ("braid", "machine"):
        raise ValueError("A view is 'braid' or 'machine'.")
    traces: list[go.BaseTraceType] = []
    ring = braid.ring
    for k, yarn in enumerate(braid.yarns):
        color = braid.colors[k]
        shown = yarn if view == "machine" else yarn[yarn[:, 2] > ring["height"] - BELOW]
        if len(shown) >= 2:
            tx, ty, tz = tube_mesh(shown, RADIUS, n_around)
            traces.append(
                go.Surface(
                    x=tx,
                    y=ty,
                    z=tz,
                    colorscale=[[0, color], [1, color]],
                    showscale=False,
                    name=f"Yarn {k}",
                    lighting={"ambient": 0.5, "diffuse": 0.8, "specular": 0.3},
                )
            )
        if view == "machine":
            # Its straight run from the lowest bead to the carrier's eye.
            run = np.array([yarn[-1], braid.eyes[k]])
            traces.append(
                go.Scatter3d(
                    x=run[:, 0],
                    y=run[:, 1],
                    z=run[:, 2],
                    mode="lines",
                    line={"color": color, "width": 2},
                    showlegend=False,
                )
            )
    if view == "machine":
        traces.append(
            go.Scatter3d(
                x=braid.eyes[:, 0],
                y=braid.eyes[:, 1],
                z=braid.eyes[:, 2],
                mode="markers",
                marker={"size": 4, "color": braid.colors},
                name="Carriers",
            )
        )
        angle = np.linspace(0, 2 * np.pi, 120)
        for name, (cx, cy) in braid.machine["centres"].items():
            r = braid.machine["radii"][name]
            traces.append(
                go.Scatter3d(
                    x=cx + r * np.cos(angle),
                    y=cy + r * np.sin(angle),
                    z=np.zeros_like(angle),
                    mode="lines",
                    line={"color": "#999999", "width": 2},
                    showlegend=False,
                )
            )
    traces.append(_ring_trace(ring, n_around))
    layout = {
        "scene": {"aspectmode": "data"},
        "margin": {"l": 0, "r": 0, "t": 30, "b": 0},
        "title": (
            "The braid made by its carriers"
            if view == "braid"
            else "To scale: the deck, the carriers, the ring and the braid"
        ),
    }
    return go.Figure(data=traces, layout=layout)


def _ring_trace(ring: dict[str, float], n_around: int) -> go.Surface:
    """The forming ring: a torus of wire round the axis."""
    around = np.linspace(0, 2 * np.pi, 96)
    tube = np.linspace(0, 2 * np.pi, n_around + 1)
    a, t = np.meshgrid(around, tube)
    r = ring["radius"] + ring["wire"] * np.cos(t)
    return go.Surface(
        x=r * np.cos(a),
        y=r * np.sin(a),
        z=ring["height"] + ring["wire"] * np.sin(t),
        colorscale=[[0, "#b8b8b8"], [1, "#b8b8b8"]],
        showscale=False,
        opacity=0.6,
        name="Forming ring",
    )
