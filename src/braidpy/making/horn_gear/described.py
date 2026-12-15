# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A horn gear machine written as its graph: which gears mesh with which.

A machine is gears that mesh, so it can be written as the pairs that do:
``A-B B-C C-D D-A`` is four gears in a ring, ``A-B`` two side by side.  A
gear's name is any run of letters, digits and underscores (``B``, ``g2``,
``left``): no name has to come first.  A gear may be given its own number
of slots, ``A:6``, anywhere it is named; the others have as many as
:func:`machine_from_graph`'s ``n_slots``, 4 unless given (Braid Studio's
*Slots per gear*).

A **split gear** — gears on one axle, turning as one, their horns taking
turns round it, each meeting only its own neighbours, so that the bands
they serve never exchange a carrier
(:mod:`~braidpy.making.horn_gear.multiband`) — is written as its parts, each a
gear in the pairs, joined on their axle: ``A-B1 B2-C B1+B2`` is the twin
plait, its middle gear of six horns split in two.  A gear may be split in
more parts, ``H1+H2+H3``, its parts as many slots each; and split gears
may be anywhere in the graph.

Two split gears may mesh **more than once**, a band to each pairing of
their parts: ``A1-B1 A2-B2 A1+A2 B1+B2`` is two bands side by side, each
on its own pair of halves, and neither can reach the other.  What may not
happen is one part meeting one axle twice -- a carrier of that band could
then leave by either contact, which is the split undone -- so a whole gear
meshing with both parts of a split one (``A-B1 A-B2 B1+B2``) is refused.
The two axles touch, at one contact.  A horn of each comes round to it
once a horn's pitch, as often in a step as each has parts, the parts in
turn: the pairing named first hands over there at the end of each step,
the next a ``1/k`` step on, and so on (a step of ``k`` ticks, a hand-over
at each; :class:`~braidpy.making.horn_gear.model.Connection`'s ``phase``).  The
bands so share the one contact without their carriers meeting.  Turning
opposite ways, the two axles bring their parts round in opposite orders,
which for parts in three or more the pairings named have to follow.

The rest follows from the graph:

- Two gears that mesh turn opposite ways, so each gear's direction is the
  graph's two colours, the first gear named turning anticlockwise, a split
  gear's parts all one way.  A ring of an odd number of gears cannot turn
  at all, and is refused.  Which gear is named first is all the order of
  the pairs says: ``A-B B-C`` and ``B-C A-B`` turn their gears opposite
  ways.
- A ring is laid out clockwise, seen from above, from the gear whose name
  sorts first towards its neighbour whose name sorts first
  (:func:`~braidpy.making.horn_gear.layout.compute_layout`): ``A-B B-C C-D D-A``
  and ``A-D D-C C-B B-A`` are one machine, A, B, C and D clockwise round
  it, whichever way the pairs are written.  Names that sort otherwise lay
  it the other way round.
- Where the gears stand is where the layout puts them
  (:func:`~braidpy.making.horn_gear.layout.compute_layout`, from the graph and the
  gears' sizes alone, a split gear's parts at one centre, as large as the
  whole); in a tree of gears, each neighbour of a split gear's part where a
  horn of that part comes round.
- Each gear's contacts are where the layout puts them, if whole slots can
  say so, and otherwise as evenly spread as its slots allow, in the order
  the layout puts them, its first contact named at slot 0.

A machine may also be **placed**: every gear's centre given, as
``A@1.5,-2``, in the layout's units, where a gear of n slots is √n across
its radius (:func:`~braidpy.making.horn_gear.layout.gear_radii`). Placed, it is not
laid out: each contact is at the slot nearest the way its neighbour lies,
as evenly spread as its slots allow, and a ring is not timed. Where gears
that mesh do not touch, they mesh as written all the same. Every gear is
placed, or none; a split gear's parts at one place, given at any of them.

Where it feeds axial yarns is written as the places, ``B`` up a gear's
spindle or ``A-B-C-D`` down the hole of a ring of gears
(:func:`read_axials`); the carriers it starts with, if it is not to load
itself, as ``A:0 B:2`` (:func:`read_loading`).  The catalogue's machines
are written so (:mod:`braidpy.making.horn_gear.examples`).

:func:`graph_of` writes a machine back as its graph, :func:`axials_of` and
:func:`loading_of` its axials and a loading.  A machine written so and read
again is the same machine, its slots perhaps numbered from another one
round.
"""

from __future__ import annotations

import dataclasses
import math
import re
from collections import Counter
from typing import Optional

import networkx as nx
import numpy as np

from braidpy._renamed import renamed_attribute, renamed_keywords

from .model import Axial, BraidingMachine, Connection, HornGear

__all__ = [
    "axial_text",
    "axials_of",
    "graph_of",
    "loading_of",
    "machine_from_graph",
    "read_axials",
    "read_loading",
]

# A gear's name, and its own number of slots if given: A, B2, left:6.
_GEAR = r"([A-Za-z0-9_]+)(?::(\d+))?"
_PAIR = re.compile(rf"{_GEAR}-{_GEAR}")
# The parts of a split gear, on one axle: B1+B2, or more.
_AXLE = re.compile(rf"{_GEAR}(?:\+{_GEAR})+")
# Where a gear's centre is, in the layout's units: A@1.5,-2.
_NUMBER = r"-?\d+(?:\.\d*)?|-?\.\d+"
_PLACE = re.compile(rf"([A-Za-z0-9_]+)@({_NUMBER}),({_NUMBER})")


def _read(
    text: str,
) -> tuple[
    list[tuple[str, str]],
    list[tuple[str, ...]],
    dict[str, int],
    dict[str, tuple[float, float]],
]:
    """The pairs of gears that mesh, in order; the gears split into parts on
    one axle, each as its parts; the gears given their own number of slots;
    and the gears given their place."""
    pairs: list[tuple[str, str]] = []
    axles: list[tuple[str, ...]] = []
    slots: dict[str, int] = {}
    places: dict[str, tuple[float, float]] = {}

    def given(gear: str, count: str | None) -> None:
        if count is None:
            return
        if slots.get(gear, int(count)) != int(count):
            raise ValueError(
                f"Gear {gear} is given {slots[gear]} slots and {count}: give one."
            )
        slots[gear] = int(count)

    # A place's comma is no separator: kept as a bar while the text is cut.
    text = re.sub(rf"@({_NUMBER}),({_NUMBER})", r"@\1|\2", text)
    for token in re.split(r"[\s,;]+", text.strip()):
        if not token:
            continue
        place = _PLACE.fullmatch(token.replace("|", ","))
        if place is not None:
            name, x, y = place.groups()
            if name in places:
                raise ValueError(f"Gear {name} is given two places: give one.")
            places[name] = (float(x), float(y))
            continue
        pair = _PAIR.fullmatch(token)
        axle = _AXLE.fullmatch(token)
        if pair is not None:
            a, a_slots, b, b_slots = pair.groups()
            if a == b:
                raise ValueError(f"{token!r}: a gear cannot mesh with itself.")
            given(a, a_slots)
            given(b, b_slots)
            pairs.append((a, b))
        elif axle is not None:
            parts = []
            for part in token.split("+"):
                name, _, count = part.partition(":")
                given(name, count or None)
                parts.append(name)
            if len(set(parts)) != len(parts):
                raise ValueError(f"{token!r} names a part twice.")
            axles.append(tuple(parts))
        else:
            raise ValueError(
                f"Cannot read {token!r}: give two gears that mesh as A-B, a gear "
                "with its own number of slots as A:6, the parts of a split gear "
                "as B1+B2, where a gear is as A@1.5,-2."
            )
    if not pairs:
        raise ValueError("Give the gears that mesh, as A-B B-C C-D D-A.")
    return pairs, axles, slots, places


def _split_hint(components: list[set[str]]) -> str:
    """For separate machines, the split gears they may have been meant to
    share: gears of different machines whose names differ only by a last
    letter, ``A3a`` and ``A3b``, written joined on their axle -- or
    nothing, if no names are so."""
    by_stem: dict[str, list[str]] = {}
    for gears in components:
        for gear in sorted(gears):
            if "+" not in gear and re.fullmatch(r".*\d[A-Za-z]", gear):
                by_stem.setdefault(gear[:-1], []).append(gear)
    machine_of = {gear: k for k, gears in enumerate(components) for gear in gears}
    axles = [
        "+".join(parts)
        for parts in by_stem.values()
        if len({machine_of[part] for part in parts}) > 1
    ]
    if not axles:
        return ""
    return (
        " If they are parts of split gears, join each on its axle: "
        + " ".join(axles)
        + "."
    )


def machine_from_graph(
    text: str, n_slots: int = 4, axials: str = "", loading: str = ""
) -> BraidingMachine:
    """The machine whose gears mesh as written.

    Args:
        text: The pairs of gears that mesh, as ``A-B B-C``, separated by
            spaces, commas or semicolons; a gear's own number of slots as
            ``A:6``; a gear split into parts on one axle as ``B1+B2`` (or
            more parts), each part a gear of its own in the pairs; and,
            for every gear or none, where its centre is, as ``A@1.5,-2``.
        n_slots: How many slots a gear, or a part, has when the text does
            not say.
        axials: Where it feeds axial yarns (:func:`read_axials`): none if
            empty.
        loading: The carriers it starts with when not told otherwise
            (:func:`read_loading`); if empty, as it loads itself
            (:meth:`~braidpy.making.horn_gear.model.BraidingMachine.default_carriers`).

    Returns:
        The machine, its gears' directions and contacts worked out.

    Raises:
        ValueError: If the text cannot be read, names a pair twice, falls
            into separate machines, has a ring of an odd number of gears, or
            a split gear whose parts mesh with one another, with the same
            gear, or with none; or if an axial or a carrier cannot be where
            it is given.
    """
    machine = _meshed(text, n_slots)
    if axials.strip():
        machine = machine.with_axials(read_axials(machine, axials))
    if loading.strip():
        machine = machine.with_loading(read_loading(loading, machine))
    return machine


# How far (radians) a ring's whole-slot contacts may miss their horns and be
# taken as on them: a layout's rounding, as a tubular braider of eight gears
# has, and not a miss to time (:func:`_timed`).
OFF_HORN = 1e-3


def _meshed(text: str, n_slots: int) -> BraidingMachine:
    """The machine whose gears mesh as written, without axials, loaded as
    it loads itself (:func:`machine_from_graph`)."""
    from .layout import (
        _layout_bfs,
        compute_layout,
        offset_residuals,
        ring_geometry,
    )

    pairs, axles, own, places = _read(text)
    named = list(dict.fromkeys(gear for pair in pairs for gear in pair))
    # Each gear's axle: its own, or the split gear it is a part of.
    axle_of = {gear: gear for gear in named}
    for parts in axles:
        whole = "+".join(parts)
        for part in parts:
            if part not in axle_of:
                raise ValueError(f"Part {part} of {whole} meshes with no gear.")
            if axle_of[part] != part:
                raise ValueError(f"Gear {part} is on two axles: give it one.")
            axle_of[part] = whole
    # The machine as its axles: what meshes, which way each turns, where.
    graph = nx.Graph()
    graph.add_nodes_from(dict.fromkeys(axle_of[g] for g in named))
    # What meshes with what, by the part rather than the axle: two axles may
    # mesh once for each pairing of their parts -- a band to each -- but a
    # part meeting one axle twice would be a carrier of its band leaving by
    # either contact, which is the split undone.
    met: set[tuple[str, str]] = set()
    for a, b in pairs:
        u, v = axle_of[a], axle_of[b]
        if u == v:
            raise ValueError(f"Parts {a} and {b} of {u} cannot mesh: they turn as one.")
        for part, other in ((a, v), (b, u)):
            if (part, other) in met:
                raise ValueError(
                    f"Gears {part} and {other} are named as meshing twice."
                )
            met.add((part, other))
        graph.add_edge(u, v)
    if not nx.is_connected(graph):
        components = list(nx.connected_components(graph))
        groups = [" ".join(sorted(part)) for part in components]
        raise ValueError(
            "These gears make separate machines: "
            + "; ".join(groups)
            + "."
            + _split_hint(components)
        )
    colors = nx.bipartite.color(graph) if nx.is_bipartite(graph) else None
    if colors is None:
        cycle = next(c for c in nx.cycle_basis(graph) if len(c) % 2)
        raise ValueError(
            f"Gears {'-'.join(cycle)} make a ring of {len(cycle)}: neighbours turn "
            "opposite ways, so a ring of an odd number cannot turn."
        )
    first = colors[axle_of[named[0]]]
    slots = {gear: own.get(gear, n_slots) for gear in named}
    # A split gear is as large as all its parts' slots together.
    size = {axle: 0 for axle in graph}
    for gear in named:
        size[axle_of[gear]] += slots[gear]
    gears = [
        HornGear(
            name,
            slots[name],
            direction=1 if colors[axle_of[name]] == first else -1,
            size=None if axle_of[name] == name else size[axle_of[name]],
        )
        for name in named
    ]
    for parts in axles:
        if len({slots[part] for part in parts}) > 1:
            counts = ", ".join(f"{part}:{slots[part]}" for part in parts)
            raise ValueError(
                f"The parts of {'+'.join(parts)} have {counts} slots: a split "
                "gear's parts take turns round it, so give them as many each."
            )
    # Laid out from the axles and their sizes, which is all the layout reads:
    # the contacts' slots, not known yet, are left at 0.
    sketch = BraidingMachine(
        [HornGear(axle, size[axle]) for axle in graph],
        [
            Connection(u, v, 0, 0)
            for u, v in dict.fromkeys((axle_of[a], axle_of[b]) for a, b in pairs)
        ],
    )
    # Which part of a split gear meets each of its neighbouring axles; where
    # two of its parts meet one axle, the first named, which is the part the
    # layout then faces towards it.
    meets: dict[tuple[str, str], str] = {}
    for a, b in pairs:
        meets.setdefault((axle_of[a], axle_of[b]), a)
        meets.setdefault((axle_of[b], axle_of[a]), b)
    # Two split gears meshing more than once touch at one contact, where a
    # horn of each comes round once a pitch, as often as their parts in a
    # step: their pairings of parts hand over there in turn, a tick apart
    # (Connection.phase), the first named at the step's end.  A gear turning
    # brings its next part round to the contact a tick on: the part after,
    # round the axle, for one turning clockwise, before for one turning
    # anticlockwise, so the two axles, turning opposite ways, bring theirs
    # in opposite orders round them.
    parts_of = {"+".join(parts): len(parts) for parts in axles}
    order = {part: i for parts in axles for i, part in enumerate(parts)}
    turning = {gear.name: gear.direction for gear in gears}
    paired: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for a, b in pairs:
        paired.setdefault((axle_of[a], axle_of[b]), []).append((a, b))
    phase: dict[tuple[str, str], float] = {}
    for (u, v), shared in paired.items():
        if len(shared) < 2:
            continue
        if parts_of[u] != parts_of[v]:
            raise ValueError(
                f"{u} and {v} mesh more than once but are split in "
                f"{parts_of[u]} and {parts_of[v]}: their horns meet at their "
                "contact in turn, a pitch apart, so split them alike."
            )
        k = parts_of[u]
        (a0, b0) = shared[0]
        for a, b in shared:
            tick = ((order[a] - order[a0]) * -turning[a]) % k
            if ((order[b] - order[b0]) * -turning[b]) % k != tick:
                raise ValueError(
                    f"{a}-{b} cannot both come round to the contact of {u} and "
                    f"{v} at once: turning opposite ways, their parts come round "
                    "in opposite orders, so pair them in those orders."
                )
            phase[(a, b)] = phase[(b, a)] = tick / k
    solved_radii = False
    placed = _placed(places, axle_of, named)
    if placed is not None:
        # Where the text puts them, each contact at the slot nearest its
        # neighbour, whole slots or not: no layout, and no timing of a ring.
        centers = placed
    elif axles and nx.is_forest(graph):
        centers = _layout_bfs(
            sketch, directions=_interleaved(axles, meets, slots, axle_of)
        )
    elif nx.is_forest(graph):
        centers = compute_layout(sketch)
    else:
        # A ring: drawn to touch, sizes and all (ring_geometry).
        centers, radius = ring_geometry(sketch)
        solved_radii = True
    at = {gear: centers[axle_of[gear]] for gear in named}
    slot = {
        gear.name: _contact_slots(
            gear,
            [b if a == gear.name else a for a, b in pairs if gear.name in (a, b)],
            at,
            {b: phase[(a, b)] for a, b in phase if a == gear.name},
        )
        for gear in gears
    }
    connections = [
        Connection(
            a, b, slot[a][b], slot[b][a], name=f"{a}-{b}", phase=phase.get((a, b), 0.0)
        )
        for a, b in pairs
    ]
    if placed is not None:
        return DescribedMachine(gears, connections, at, placed=True)
    if solved_radii:
        drawn = DescribedMachine(
            gears, connections, at, radii={g: radius[axle_of[g]] for g in named}
        )
        if max(offset_residuals(drawn, compute_layout(drawn)).values()) > OFF_HORN:
            # Whole slots cannot put every contact on a horn, as round a ring
            # of twelve gears of four slots, or in a matrix of gears: each
            # contact hands over when the horns come round to it
            # (layout.time_ring).
            # Timed, a split gear's parts are stacked, each its own horn
            # plate (_timed): sketched again with an axle as large as a part,
            # band by band.
            centers, radius = _banded(pairs, axle_of, slots)
            return _timed(gears, pairs, axle_of, centers, radius)
    if not axles:
        return BraidingMachine(gears, connections)
    return DescribedMachine(
        gears,
        connections,
        at,
        radii=(
            {gear: radius[axle_of[gear]] for gear in named} if solved_radii else None
        ),
    )


def _placed(
    places: dict[str, tuple[float, float]],
    axle_of: dict[str, str],
    named: list[str],
) -> dict[str, tuple[float, float]] | None:
    """Each axle's centre as the text places it, a split gear's at any of
    its parts; None if the text places no gear."""
    if not places:
        return None
    for gear in places:
        if gear not in axle_of:
            raise ValueError(f"Gear {gear} is given a place but meshes with no gear.")
    at: dict[str, tuple[float, float]] = {}
    for gear, where in places.items():
        axle = axle_of[gear]
        if at.setdefault(axle, where) != where:
            raise ValueError(
                f"The parts of {axle} are given different places: they are on "
                "one axle, so give it one."
            )
    unplaced = sorted({axle_of[g] for g in named} - set(at))
    if unplaced:
        which = (
            f"Gears {' '.join(unplaced)} are"
            if len(unplaced) > 1
            else f"Gear {unplaced[0]} is"
        )
        raise ValueError(
            f"{which} given no place: place every gear, or none for the layout "
            "to place them."
        )
    return at


def _banded(
    pairs: list[tuple[str, str]],
    axle_of: dict[str, str],
    slots: dict[str, int],
) -> tuple[dict[str, tuple[float, float]], dict[str, float]]:
    """Where the axles of a ring stand, and how large they are, its split
    gears' parts stacked: each band (the gears its carriers ride, parts
    and all) laid out alone, an axle as large as its part
    (:func:`~braidpy.making.horn_gear.layout.ring_geometry`), then each further
    band turned, and mirrored if that leaves it clearer of the others, so
    that the split axles it shares with them come where they stand.  Two
    matrices of gears joined by split gears so start as one matrix and its
    mirror image.

    Args:
        pairs: The gears that mesh, as written.
        axle_of: Each gear's axle: its own name, or its split gear's.
        slots: Each gear's slots.

    Returns:
        Each axle's centre, and its radius.
    """
    from .layout import compute_layout, gear_radii, ring_geometry

    parts = nx.Graph(pairs)
    centers: dict[str, np.ndarray] = {}
    radius: dict[str, float] = {}
    for band in sorted(nx.connected_components(parts), key=lambda b: min(b)):
        sketch = BraidingMachine(
            [HornGear(axle_of[g], slots[g]) for g in sorted(band)],
            [Connection(axle_of[a], axle_of[b], 0, 0) for a, b in pairs if a in band],
        )
        if nx.is_forest(
            nx.Graph((axle_of[a], axle_of[b]) for a, b in pairs if a in band)
        ):
            here, size = compute_layout(sketch), gear_radii(sketch)
        else:
            here, size = ring_geometry(sketch)
        own = {axle: np.array(here[axle], dtype=float) for axle in here}
        shared = [axle for axle in own if axle in centers]
        if shared:
            own = _onto(own, shared, centers)
        for axle, at in own.items():
            centers.setdefault(axle, at)
            radius.setdefault(axle, float(size[axle]))
    return {axle: (float(at[0]), float(at[1])) for axle, at in centers.items()}, radius


def _onto(
    own: dict[str, np.ndarray],
    shared: list[str],
    placed: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    """A band's centres turned and moved, mirrored if that leaves it
    farther from those placed, so that its axles ``shared`` with them come
    where they stand.

    With two shared axles or more, the band is turned so that the first of
    them points from their middle as it does among those placed, and moved
    so that the middles meet; with one, it is turned about it to point away
    from those placed.  Of the band as it is and mirrored, the one whose
    nearest new axle is farthest from those placed.

    Args:
        own: The band's centres, by axle, as laid out alone.
        shared: Its axles already placed: the split gears joining it to
            the bands before it.
        placed: The centres placed so far, by axle.

    Returns:
        The band's centres, by axle, where it is to stand.
    """
    pinned = np.array([placed[axle] for axle in shared])
    mine = np.array([own[axle] for axle in shared])
    middle_placed, middle_mine = pinned.mean(axis=0), mine.mean(axis=0)
    rest = np.array(list(placed.values())).mean(axis=0)

    def moved(flip: bool) -> dict[str, np.ndarray]:
        """The band turned and moved onto those placed, mirrored if
        ``flip``."""
        sign = -1.0 if flip else 1.0
        if len(shared) > 1:
            a, b = mine[0] - middle_mine, pinned[0] - middle_placed
            a = a * np.array([1.0, sign])
            turn = math.atan2(b[1], b[0]) - math.atan2(a[1], a[0])
        else:
            # About the one shared axle: pointing away from the others.
            a = np.array(list(own.values())).mean(axis=0) - middle_mine
            a = a * np.array([1.0, sign])
            b = middle_placed - rest
            turn = math.atan2(b[1], b[0]) - math.atan2(a[1], a[0])
        c, s = math.cos(turn), math.sin(turn)
        rotate = np.array([[c, -s], [s, c]])
        return {
            axle: rotate @ ((at - middle_mine) * np.array([1.0, sign])) + middle_placed
            for axle, at in own.items()
        }

    def clearance(band: dict[str, np.ndarray]) -> float:
        """How near the band's new axles come to those placed."""
        return float(
            min(
                np.linalg.norm(at - other)
                for axle, at in band.items()
                if axle not in placed
                for other in placed.values()
            )
        )

    return max((moved(False), moved(True)), key=clearance)


def _timed(
    gears: list[HornGear],
    pairs: list[tuple[str, str]],
    axle_of: dict[str, str],
    centers: dict[str, tuple[float, float]],
    radius: dict[str, float],
) -> DescribedMachine:
    """A ring of gears whose contacts cannot all be whole slots apart, laid
    out and timed so that each contact hands over when a horn of each gear
    is at it (:func:`~braidpy.making.horn_gear.layout.time_ring`).

    The parts of a split gear, stacked on one axle, each meet only their
    own neighbours: each keeps its own time, its horn plate set on the axle
    where its contacts want it, as when the machine is assembled, rather
    than a fixed share of a step from the others.  Two matrices of gears
    joined by split gears then each braid as a matrix alone does.

    Args:
        gears: The gears, parts of split gears each a gear.
        pairs: The gears that mesh, as written.
        axle_of: Each gear's axle: its own name, or its split gear's.
        centers: Each axle's centre, from :func:`ring_geometry`, an axle as
            large as its largest part.
        radius: Each axle's radius, from the same.

    Returns:
        The machine, its contacts on horns and handing over between steps
        where they must.
    """
    from .layout import RingContacts, _gear_radius, time_ring

    axles = list(centers)
    index = {axle: i for i, axle in enumerate(axles)}
    by_name = {gear.name: gear for gear in gears}
    of_axle = {axle_of[gear.name]: gear for gear in gears}

    # Each part keeps its own time (time_ring's timers).
    timer = {gear.name: k for k, gear in enumerate(gears)}
    split = [
        [gear.name for gear in gears if axle_of[gear.name] == axle]
        for axle in dict.fromkeys(axle_of.values())
        if sum(1 for gear in gears if axle_of[gear.name] == axle) > 1
    ]

    first = np.array([index[axle_of[a]] for a, _ in pairs])
    second = np.array([index[axle_of[b]] for _, b in pairs])
    turning = np.array([of_axle[axle].direction for axle in axles], dtype=float)
    slots = np.array([of_axle[axle].n_slots for axle in axles], dtype=float)
    # Stacked, each part a horn plate of its own: an axle is as large as
    # its largest part's horns, not all of them.
    horns = np.array([of_axle[axle].n_slots for axle in axles], dtype=float)
    meshes = sorted({tuple(sorted(pair)) for pair in zip(first, second)})
    others = [
        (p, q)
        for p in range(len(axles))
        for q in range(p + 1, len(axles))
        if (p, q) not in set(meshes)
    ]
    center, radii, turned, phases = time_ring(
        np.array([centers[axle] for axle in axles], dtype=float),
        np.array([radius[axle] for axle in axles], dtype=float),
        np.array([_gear_radius(int(h)) for h in horns]),
        meshes,
        others,
        RingContacts(
            first,
            second,
            turning * slots / (2 * math.pi),
            np.zeros(len(pairs)),
            np.zeros(len(pairs)),
            # A miss of a step, as a share of the gap between two horns:
            # a horn moves a part's slot, of the axle's horns, a step.
            (2 * math.pi / slots[first]) / (2 * np.sin(math.pi / horns[first])),
            timer_first=np.array([timer[a] for a, _ in pairs]),
            timer_second=np.array([timer[b] for _, b in pairs]),
            n_timers=len(gears),
            # A split gear's parts take turns round its axle, part j's horns
            # j of k shares of a pitch on from the first part's.
            apart=tuple(
                (timer[part], timer[parts[0]], by_name[part].direction * j / len(parts))
                for parts in split
                for j, part in enumerate(parts)
                if j
            ),
        ),
    )
    connections = []
    for (a, b), phase in zip(pairs, phases):
        slot = {}
        for gear, other in ((a, b), (b, a)):
            g, i = by_name[gear], index[axle_of[gear]]
            (x, y), (u, v) = center[i], center[index[axle_of[other]]]
            # The gear's slot 0 starts here: its part's own start.
            start = 2 * math.pi * turned[timer[gear]] / (g.direction * g.n_slots)
            at_contact = (math.atan2(v - y, u - x) - start) * g.n_slots / (2 * math.pi)
            slot[gear] = round(at_contact - g.direction * phase) % g.n_slots
        connections.append(
            Connection(a, b, slot[a], slot[b], name=f"{a}-{b}", phase=phase)
        )
    return DescribedMachine(
        # A part drawn, and its horns spaced, as a gear of its own slots.
        [dataclasses.replace(g, size=None) for g in gears],
        connections,
        {
            g.name: (
                float(center[index[axle_of[g.name]]][0]),
                float(center[index[axle_of[g.name]]][1]),
            )
            for g in gears
        },
        radii={g.name: float(radii[index[axle_of[g.name]]]) for g in gears},
    )


def _interleaved(axles, meets, slots, axle_of):
    """How a tree of gears with split gears is laid out: each gear placed
    from a split gear where a horn of the part it meets stands.

    A split gear's ``k`` parts of ``s`` slots take turns round it, part
    ``j``'s horns ``j`` of the whole gear's ``k s`` pitches on from part 0's,
    each part meeting its own neighbours.  So a neighbour of part ``j`` can
    only be where one of part ``j``'s horns comes round: of those, the one
    nearest where the tree would spread it (:func:`~braidpy.making.horn_gear.layout
    ._spread`), and not one taken.  Other gears are spread as the tree
    spreads them.

    Returns:
        The ``directions`` for :func:`~braidpy.making.horn_gear.layout._layout_bfs`.
    """
    from .layout import _spread

    split = {"+".join(parts): parts for parts in axles}

    def directions(gear, back, onward):
        wanted = _spread(back, len(onward))
        if gear not in split:
            return wanted
        parts = split[gear]
        k, s = len(parts), slots[parts[0]]
        pitch = 2 * math.pi / (k * s)
        # The whole gear's horns turned so that the part meeting the gear it
        # was placed from faces it.
        base = 0.0
        taken = set()
        if back is not None:
            via = parts.index(meets[(gear, _placed_from[gear])])
            base = back - via * pitch
            taken.add(via)
        chosen = []
        for next_gear, target in zip(onward, wanted):
            j = parts.index(meets[(gear, next_gear)])
            horns = [
                base + (j + k * m) * pitch
                for m in range(s)
                if (j + k * m) % (k * s) not in taken
            ]
            angle = min(
                horns, key=lambda h: abs(math.remainder(h - target, 2 * math.pi))
            )
            taken.add(round((angle - base) / pitch) % (k * s))
            chosen.append(angle)
        return chosen

    # The gear each gear is placed from, which the layout does not say:
    # noted as it places them.
    _placed_from: dict[str, str] = {}

    def recording(gear, back, onward):
        for next_gear in onward:
            _placed_from[next_gear] = gear
        return directions(gear, back, onward)

    return recording


class DescribedMachine(BraidingMachine):
    """A machine read from its graph with split gears, or placed: its gears
    where the graph lays them out, or where it places them, each part of a
    split gear on its axle, at the split gear's centre, where the layout of
    the parts alone would not put them.

    In a ring of gears it carries their radii too, as the layout drew them
    to touch (:func:`~braidpy.making.horn_gear.layout.ring_geometry`).

    Args:
        gears: The gears, parts of split gears among them.
        connections: The contacts.
        centers: Each gear's centre, at scale 1.
        radii: Each gear's radius at scale 1, where the convention's is not
            the one the geometry asks for; None to leave every gear to it.
        placed: Whether the centres are the graph's own, given as
            ``A@1.5,-2``, rather than laid out from it: written back so
            (:func:`graph_of`).
    """

    # Its name before braidpy's code took American spelling.
    centres = renamed_attribute("centers")

    @renamed_keywords(centres="centers")
    def __init__(
        self,
        gears: list[HornGear],
        connections: list[Connection],
        centers: dict[str, tuple[float, float]],
        radii: dict[str, float] | None = None,
        placed: bool = False,
    ) -> None:
        self.centers = dict(centers)
        self.radii = dict(radii) if radii else None
        self.placed = placed
        super().__init__(gears, connections)

    def preferred_layout(
        self, scale: float = 1.0
    ) -> dict[str, tuple[float, float]] | None:
        """The centres the graph laid out, at this scale."""
        return {g: (x * scale, y * scale) for g, (x, y) in self.centers.items()}

    def preferred_gear_radii(self, scale: float = 1.0) -> dict[str, float] | None:
        """The radii the ring's layout drew, at this scale."""
        if self.radii is None:
            return None
        return {gear: r * scale for gear, r in self.radii.items()}


# Angles closer than this, in slots, are taken as equal: a ring of eight
# gears puts a gear's two contacts one and a half slots apart, which is a
# tie to be broken the same way on every gear, not by rounding error.
_SAME = 1e-6
# A contact this many degrees or less from a slot is on it: a ring is laid
# out numerically, its contacts a hundredth of a degree from where they
# would be exactly.
_FITS_DEG = 1.0


def _contact_slots(
    gear: HornGear,
    neighbors: list[str],
    at: dict[str, tuple[float, float]],
    phases: Optional[dict[str, float]] = None,
) -> dict[str, int]:
    """The slot of a gear at each of its contacts at the start — or, for a
    contact handing over ``phases`` of the way through a step, then.

    Its first contact named is its slot 0; the others follow anticlockwise,
    each a whole number of slots on from the one before, those numbers
    together the gear's slots: where the layout puts the contacts, if whole
    numbers of slots can say that exactly; otherwise as even as they can
    be, and of those, as close as they can be to where the layout puts
    them.  So a ring of four gears, whose contacts are a slot apart on each
    gear, has them a slot apart; a ring of six or eight, where no whole
    number of slots is right, has them as far apart as the slots allow.

    Raises:
        ValueError: If the gear has more contacts than slots.
    """
    n, k = gear.n_slots, len(neighbors)
    if k > n:
        raise ValueError(
            f"Gear {gear.name} meshes with {k} gears but has {n} slots: give it "
            f"at least {k}, as {gear.name}:{k}."
        )
    if k == 1:
        return {neighbors[0]: 0}
    x, y = at[gear.name]

    def turn(name: str) -> float:
        # Where the slot at this contact is at the start: towards the
        # neighbour's centre, or, handing over a phase into the step, that
        # phase of a slot back.
        u, v = at[name]
        back = gear.direction * (phases or {}).get(name, 0.0) * 2 * math.pi / n
        return math.atan2(v - y, u - x) - back

    first = turn(neighbors[0])
    # Anticlockwise from the first contact, in slots.
    ahead = sorted(
        (((turn(name) - first) % (2 * math.pi)) / (2 * math.pi) * n, name)
        for name in neighbors
    )
    wanted = [
        round(((ahead[(i + 1) % k][0] - ahead[i][0]) % n) / _SAME) * _SAME
        for i in range(k)
    ]

    def off(gaps: tuple[int, ...]) -> float:
        return sum(abs(g - w) for g, w in zip(gaps, wanted))

    best = min(
        _gaps(n, k),
        key=lambda gaps: (
            off(gaps) > k * n * _FITS_DEG / 360,
            sum((g - n / k) ** 2 for g in gaps),
            off(gaps),
        ),
    )
    slots, at_slot = {}, 0
    for (_, name), gap in zip(ahead, best):
        slots[name] = at_slot
        at_slot += gap
    return slots


def _gaps(n: int, k: int):
    """Every way of cutting ``n`` slots into ``k`` gaps of one or more, in
    order."""
    if k == 1:
        yield (n,)
        return
    for first in range(1, n - k + 2):
        for rest in _gaps(n - first, k - 1):
            yield (first, *rest)


def axial_text(axial: Axial) -> str:
    """Where an axial is fed, as written: its gear, ``B``, or the ring of
    gears round its hole, ``A-B-C-D``."""
    return "-".join(axial.anchor)


def read_axials(machine: BraidingMachine, text: str) -> list[Axial]:
    """The axials fed where written, each one of the machine's
    :func:`~braidpy.making.horn_gear.layout.axial_spots`.

    Args:
        machine: The machine.
        text: The places, separated by spaces, commas or semicolons: a gear,
            ``B``, up its spindle (a split gear by any of its parts); or the
            ring of gears round a hole, ``A-B-C-D``, in any order, down it.

    Returns:
        The axials, in the order written.

    Raises:
        ValueError: For a place the machine has no room for an axial at, or
            one given twice.
    """
    from .layout import _axle, axial_spots, compute_layout

    layout = compute_layout(machine)
    spots = axial_spots(machine, layout)
    by_gears = {frozenset(spot.anchor): spot for spot in spots}
    # A part of a split gear is fed through its axle's spot.
    up_axle = {_axle(layout, s.anchor[0]): s for s in spots if len(s.anchor) == 1}
    for name in machine.gears:
        by_gears.setdefault(frozenset((name,)), up_axle[_axle(layout, name)])
    chosen: list[Axial] = []
    for token in re.split(r"[\s,;]+", text.strip()):
        if not token:
            continue
        spot = by_gears.get(frozenset(token.split("-")))
        if spot is None:
            places = ", ".join(axial_text(s) for s in spots) or "none"
            raise ValueError(
                f"No place for an axial at {token}: up a gear, or down a ring of "
                f"gears that leaves room for it ({places})."
            )
        if spot in chosen:
            raise ValueError(f"An axial is given twice at {token}.")
        chosen.append(spot)
    return chosen


def axials_of(machine: BraidingMachine) -> str:
    """Where a machine feeds its axials, as :func:`read_axials` reads it."""
    return " ".join(axial_text(axial) for axial in machine.axials)


def read_loading(
    text: str,
    machine: BraidingMachine,
    named: dict[str, tuple[str, int]] | None = None,
) -> list[tuple[str, int]]:
    """Carriers as written, ``A:0 B:2``: each its gear and slot, once.

    Args:
        text: The carriers, separated by spaces, commas or semicolons.
        machine: The machine they are on.
        named: Other names a carrier's place may go by, with its gear and
            slot: a lace machine's notches.

    Returns:
        Each carrier's (gear, slot), in the order written.

    Raises:
        ValueError: For a carrier that cannot be read or is not on the
            machine, two on one slot, or none at all.
    """
    named = named or {}
    loading: list[tuple[str, int]] = []
    for token in re.split(r"[\s,;]+", text.strip()):
        if not token:
            continue
        if token in named:
            place = named[token]
        else:
            matched = re.fullmatch(r"([^:\s]+):(\d+)", token)
            if not matched:
                raise ValueError(
                    f"Cannot read {token!r}: give each carrier as gear:slot."
                )
            place = (matched.group(1), int(matched.group(2)))
            gear, slot = place
            if gear not in machine.gears:
                raise ValueError(f"No gear {gear!r}: one of {sorted(machine.gears)}.")
            n = machine.gears[gear].n_slots
            if slot >= n:
                raise ValueError(f"Gear {gear} has slots 0 to {n - 1}.")
        if place in loading:
            if token in named:
                raise ValueError(f"Two bobbins in the same notch, {token}.")
            raise ValueError(f"Two carriers on the same slot, {token}.")
        loading.append(place)
    if not loading:
        raise ValueError("Give at least one carrier.")
    return loading


def loading_of(loading: dict[int, tuple[str, int]]) -> str:
    """A loading as :func:`read_loading` reads it, carrier after carrier."""
    return " ".join(f"{gear}:{slot}" for _, (gear, slot) in sorted(loading.items()))


def graph_of(machine: BraidingMachine) -> tuple[str, int]:
    """A machine written as its graph, for :func:`machine_from_graph`.

    Gears on one axle — the parts of a split gear, drawn as large as the
    whole (:attr:`HornGear.size`) and at one centre — are written as one,
    ``B1+B2``.

    Args:
        machine: The machine.

    Returns:
        The pairs of gears that mesh, and the number of slots most of its
        gears have: a gear with another number is written with its own.
    """
    from .layout import compute_layout

    common = Counter(g.n_slots for g in machine.gears.values()).most_common(1)[0][0]
    named: set[str] = set()

    def gear(name: str) -> str:
        n = machine.gears[name].n_slots
        written = name if n == common or name in named else f"{name}:{n}"
        named.add(name)
        return written

    # The first gear named turns anticlockwise when read back: named first,
    # of the first pair, the one of the two that does.
    meshing = [(c.gear_a, c.gear_b) for c in machine.connections]
    a, b = meshing[0]
    if machine.gears[a].direction < 0:
        meshing[0] = (b, a)
    pairs = [f"{gear(a)}-{gear(b)}" for a, b in meshing]
    split = [g for g in machine.gears.values() if g.size not in (None, g.n_slots)]
    axles: dict[tuple[float, float], list[str]] = {}
    if split:
        centers = compute_layout(machine)
        for g in split:
            x, y = centers[g.name]
            axles.setdefault((round(x, 6), round(y, 6)), []).append(g.name)
    together = ["+".join(parts) for parts in axles.values() if len(parts) > 1]
    # Placed by its graph, its places too: an axle's at its first part.
    places = []
    if isinstance(machine, DescribedMachine) and machine.placed:
        written: set[tuple[float, float]] = set()
        for name, (x, y) in machine.centers.items():
            if (x, y) not in written:
                written.add((x, y))
                places.append(f"{name}@{_number(x)},{_number(y)}")
    return " ".join(pairs + together + places), common


def _number(value: float) -> str:
    """A place's coordinate, in decimals, as short as it is exact to
    PLACE_DIGITS: 4, 1.5, -0.25."""
    text = f"{value:.{PLACE_DIGITS}f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


#: The decimals a gear's place is written to (:func:`graph_of`).
PLACE_DIGITS = 4
