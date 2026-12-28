# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Horn gear braiding machines: the braid a machine makes, loaded as it loads
itself or by hand, stopped where carriers meet; and the machine as the page
draws it from above, to load it by hand."""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Collection, Hashable
from functools import lru_cache
from typing import (
    TYPE_CHECKING,
    Any,
    cast,
)

import numpy as np

from braidpy.apps.web._info import _braid_info

if TYPE_CHECKING:
    from braidpy.making.horn_gear.jacquard import JacquardLaceMachine
from braidpy.apps.web._result import (
    _place_cores,
    _result,
    _tighten,
    _timeline,
    _with_core,
    grouped,
    tracks_colored,
)
from braidpy.apps.web._settings import (
    CORE,
    CORE_COLOR,
    CORE_KINDS,
    DISK_ITERATIONS,
    OLD_CORES,
    OWN,
    POSSIBLE_TRACK_COLOR,
    Carried,
    Hexagonal,
    Lace,
    Machine,
    Word,
)
from braidpy.apps.web._spec import defaults
from braidpy.apps.web._types import (
    Collision,
    Info,
    MachineGeometry,
    MachineTurned,
    Result,
    Source,
    Spec,
)
from braidpy.utils import PALETTE


def _machines():
    """Every catalogued machine the page can draw and turn by hand, by
    name: the horn gear machines, the lace machines and the hexagonal
    machines."""
    from braidpy.catalogs.machines import CATALOG, HEXAGONAL, LACE

    return {**CATALOG, **LACE, **HEXAGONAL}


# A lace machine with a card of your own goes by its gears and card, for
# the page to draw it and turn it by hand as a catalogued one:
# "lace:6:100000 010000 ...".
OWN_LACE = "lace:"
# A horn gear machine of your own, likewise, by its slots and graph:
# "gears:4:A-B B-C C-D D-A".
OWN_GEARS = "gears:"
# A hexagonal machine of your own, likewise, by its radius, whether it has
# switches (1 or 0), and its programme, its lines joined by "/":
# "hex:1:0:...+... / +...++.".
OWN_HEX = "hex:"

# The most points a track is drawn with, seen from above: a long track, as
# the flat braid of nine's round every gear, is thousands of arc points.
_TRACK_POINTS = 600
# Points round a gear's circle its bobbins may go round, on a machine driven
# by a programme; and how far apart, in radians, the arrows of a gear the
# programme turns both ways.
_CIRCLE_POINTS = 60
_WAYS_APART = 0.6


def _machine(name: str) -> Any:
    """A machine by name: catalogued, or a lace or horn gear machine of
    your own."""
    if name.startswith(OWN_LACE):
        n_gears, _, card = name[len(OWN_LACE) :].partition(":")
        return _own_lace({"n_gears": n_gears, "card": card})
    if name.startswith(OWN_GEARS):
        n_slots, _, graph = name[len(OWN_GEARS) :].partition(":")
        return _own_machine({"n_slots": n_slots, "graph": graph})
    if name.startswith(OWN_HEX):
        radius, switches, program = name[len(OWN_HEX) :].split(":", 2)
        return _own_hex(
            {
                "radius": radius,
                "switches": "yes" if switches == "1" else "no",
                "program": program,
            }
        )
    from braidpy.catalogs.machines import HexagonalPlan, LaceRing

    machines = _machines()
    if name not in machines:
        raise ValueError(f"No machine {name!r}: one of {sorted(machines)}.")
    made = machines[name].make()
    return made.machine() if isinstance(made, LaceRing | HexagonalPlan) else made


def _own_lace(spec: Spec) -> Any:
    """A lace machine of your own: its gears, an even number, and its card."""
    from braidpy.making.horn_gear.jacquard import jacquard_lace_ring
    from braidpy.making.lace import read_card

    n_gears = _own_gears(spec)
    return jacquard_lace_ring(n_gears, read_card(Lace.card.read(spec), n_gears))


def _own_hex(spec: Spec) -> Any:
    """A hexagonal machine of your own: its radius, whether it has switches,
    and its programme, a line a step, or its lines joined by ``/``
    (:func:`~braidpy.making.horn_gear.hexagonal.read_program`)."""
    from braidpy.making.hexagonal import LINES_MARK
    from braidpy.making.horn_gear.hexagonal import HexagonalMachine

    text = Hexagonal.program.read(spec).replace(LINES_MARK, "\n")
    switches = Hexagonal.switches.read(spec) == "yes"
    return HexagonalMachine(Hexagonal.radius.read(spec), text, switches)


def _own_machine(spec: Spec) -> Any:
    """A horn gear machine of your own: the gears that mesh, and their
    slots (:func:`~braidpy.making.horn_gear.described.machine_from_graph`)."""
    from braidpy.making.horn_gear.described import machine_from_graph

    return machine_from_graph(Machine.graph.read(spec), Machine.n_slots.read(spec))


def _own_gears(spec: Spec) -> int:
    """How many gears your own lace ring has: an even number."""
    n_gears = Lace.n_gears.read(spec)
    if n_gears % 2:
        raise ValueError(
            f"{n_gears} gears cannot mesh in a ring: neighbours turn opposite "
            "ways, so give an even number."
        )
    return n_gears


def _from_machine(spec: Spec) -> Result:
    """A horn gear braiding machine's braid, catalogued or your own: its
    carriers loaded as asked, run so many cycles round its cores, read off
    the machine, as a ring or flat braid as it makes one; stopped where
    carriers meet; made by its carriers if asked."""
    from braidpy.catalogs.machines import CATALOG as machines
    from braidpy.making.horn_gear import gear_radii
    from braidpy.making.horn_gear.tracks import ring_order
    from braidpy.making.horn_gear.word import annular_word, flat_word, ring_unit

    name = Machine.name.read(spec)
    if name == OWN:
        machine = _own_machine(spec)
        title = f"Your own machine, {len(machine.gears)} gears"
    elif name in machines:
        machine = machines[name].make()
        title = machines[name].title
    else:
        raise ValueError(f"No machine {name!r}: one of {sorted(machines)}.")
    cycles = Machine.cycles.read(spec)
    radii = gear_radii(machine)
    default = Machine.of_gear_radius * sum(radii.values()) / len(radii)
    diameter = Machine.yarn_diameter.read(spec, default=default)
    machine, cores, rigid = _cored(machine, spec)
    # Loaded by hand, or as the machine loads itself.  Carriers that meet
    # stop the machine: the braid is what it made until then.
    loading = _loading(spec.get("carriers"), machine)
    carriers_at = None if loading is None else dict(enumerate(loading))
    period = None
    if carriers_at is not None:
        from braidpy.making.horn_gear.simulation import state_period

        period = state_period(machine, carriers_at) or machine.contact_period()
    paths, stopped, n_steps, room = _braided(
        machine, carriers_at, cycles, period, diameter
    )
    paths = _place_cores(paths, cores)
    paths = _tighten(paths, spec, diameter, rigid=list(cores) if rigid else [])
    info: Info = {}
    notes = ["Words are read over one cycle of the machine."]
    if stopped is not None:
        # Loaded as it loads itself, carriers can still come to one point.
        started = loading or list(machine.default_carriers().values())
        info["collision"] = _collision(stopped, started)
        notes = [_stopped_note(stopped, n_steps)]
    elif ring_order(machine) is not None:
        # Gears in one ring: the braid is read round it.
        annular = annular_word(machine, carriers=carriers_at)
        info["annular_word"] = " ".join(str(g) for g in annular.generators)
        info["crossings"] = len(annular.generators)
        # The tube, round its core, as what is made over and over.
        unit, per_cycle = ring_unit(machine, carriers=carriers_at)
        info["ring_unit"] = " ".join(str(g) for g in unit.moves)
        info["ring_strands"] = unit.n_strands
        info["ring_repeats"] = per_cycle * cycles
    else:
        # Read over one cycle of the machine.
        info.update(
            _braid_info(flat_word(machine, carriers=carriers_at), len(paths.points))
        )
        info["repeated"] = "cycle"
        info["made"] = cycles
        # The cycles made, not the one read.
        info["pure"] = cycles % (info.get("pure_after") or 1) == 0
    if cores and stopped is None:
        notes = [*notes, _core_note(rigid, len(cores))]
    if room is not None and stopped is None:
        notes = [
            *notes,
            _size_note(machine, room, Machine.bobbin_diameter_mm.read(spec)),
        ]
    keys = list(paths.points)
    carriers = [k for k in keys if k not in cores]
    own = machine.carrier_colors(carriers_at) or {}
    color = {k: own.get(k, PALETTE[i % len(PALETTE)]) for i, k in enumerate(carriers)}
    color.update({k: CORE_COLOR for k in cores})
    result = _result(
        title + f", {cycles} cycles",
        paths,
        diameter,
        colors=[color[k] for k in keys],
        names=[f"Core {k}" if k in cores else f"Yarn {k}" for k in keys],
        info=info,
        notes=notes,
        timeline=_timeline(
            paths.trajectories,
            keys,
            "machine",
            tracks=tracks(machine),
            possible=not machine.has_fixed_tracks,
        ),
    )
    if machine.has_fixed_tracks:
        _grouped_carriers(result, machine, keys, carriers_at)
        # A machine with no colours of its own (a multiband one has its bands'):
        # its carriers by track.
        if not own:
            tracks_colored(result)
    if Machine.settle.read(spec) == Carried.settle:
        if n_steps is None:
            from braidpy.making.horn_gear.simulation import state_period

            own_period = state_period(machine, machine.default_carriers())
            n_steps = cycles * (own_period or machine.contact_period())
        _by_carriers(result, machine, carriers_at, n_steps, cores, stopped)
    return result


def _grouped_carriers(result: Result, machine: Any, keys, loading) -> None:
    """The yarns put into groups to colour together: by the track their
    carrier goes round, as the track plan draws it (a multiband machine's
    bands are its tracks), and by the slot cycle, which several of a
    machine's carriers may share a track with."""
    from braidpy.making.horn_gear import carrier_curves, carrier_cycles

    start = loading if loading is not None else machine.default_carriers()
    for kind, found in (
        ("Track", carrier_curves(machine, start)),
        ("Cycle", carrier_cycles(machine, start)),
    ):
        grouped(
            result,
            kind,
            [found[k][0] if k in found else None for k in keys],
            [found[k][1] if k in found else 0 for k in keys],
        )


def _by_carriers(
    result: Result,
    machine: Any,
    carriers_at: dict[int, tuple[str, int]] | None,
    n_steps: int,
    cores: Collection[Hashable],
    stopped: Any,
) -> None:
    """What the page needs to make the braid by its carriers going round
    (:func:`braidpy.making.carried.carriers_job`), over at most
    ``Carried.most_steps`` steps: not round cores, which it has none of
    yet, nor once carriers have met."""
    from braidpy.making.carried import carriers_job

    if cores or stopped is not None:
        return
    steps = min(n_steps, Carried.most_steps)
    result["carriers"] = carriers_job(machine, steps, carriers_at)
    if steps < n_steps:
        result["notes"] = [
            *result["notes"],
            f"Made by its carriers over its first {steps} steps of {n_steps}.",
        ]


def _cored(machine: Any, spec: Spec) -> tuple[Any, dict[str, Any], bool]:
    """The machine braiding round the core asked for (``CORE``): its own
    cores — or those fed where ``axials`` says
    (:func:`~braidpy.making.horn_gear.described.read_axials`), none if it says
    ``none`` — none at all, or, for a machine with none that is one ring of
    gears, one down the hole of the ring
    (:func:`~braidpy.making.horn_gear.ring_core`).

    The cores run up the braid, each in its own place, where the machine
    lays it; the yarns are drawn in round them.  A rigid core stays straight
    there; a core of yarn is held there at both ends, and gives way between
    to the yarns pressing on it — never so far as to pass another core.

    Returns:
        The machine, where its cores stand, by name, and whether they are
        rigid.

    Raises:
        ValueError: For a core asked of a machine with nowhere for one.
    """
    from braidpy.making.horn_gear import axial_positions, compute_layout, ring_core

    if CORE.key in spec:
        asked = CORE.read(spec)
    else:
        # A link made before says only how stiff the machine's own cores are.
        asked = "rigid" if OLD_CORES.read(spec) == "rigid" and machine.axials else "own"
    if asked not in CORE_KINDS:
        raise ValueError(f"A core is one of {', '.join(CORE_KINDS)}.")
    fed = str(Machine.axials.read(spec)).strip()
    if fed.lower() == Machine.no_axials:
        machine = machine.with_axials([])
    elif fed:
        from braidpy.making.horn_gear.described import read_axials

        machine = machine.with_axials(read_axials(machine, fed))
    layout = compute_layout(machine)
    if asked == "none":
        machine = machine.with_axials([])
    elif asked != "own" and not machine.axials:
        core = ring_core(machine, layout)
        if core is None:
            raise ValueError(
                "This machine has nowhere for a core: a core goes down the hole "
                "a ring of gears encloses, where the carriers leave room for it."
            )
        machine = machine.with_axials([core])
    return machine, axial_positions(machine, layout), asked == "rigid"


def _core_note(rigid: bool, n_cores: int = 1) -> str:
    """What the card says of a braid made round cores: how many, and whether
    rigid or of yarn, and that its word counts them as strands."""
    if n_cores == 1:
        kind = (
            "rigid, it stays straight"
            if rigid
            else "of yarn, it gives way to the others"
        )
        return (
            f"It braids round a core, drawn in grey: {kind}. Its word counts "
            "the core as a strand, standing still, after the carriers."
        )
    kind = (
        "rigid, they stay straight" if rigid else "of yarn, they give way to the others"
    )
    return (
        f"It braids round {n_cores} cores, drawn in grey: {kind}. Its word "
        "counts each core as a strand, standing still, after the carriers."
    )


def _braided(
    machine: Any,
    carriers_at: dict[int, tuple[str, int]] | None,
    cycles: int,
    period: int | None,
    diameter: float,
) -> tuple[Any, Any, int | None, Any]:
    """The yarns a machine lays, ``cycles`` times ``period`` steps — or its
    own cycles, if no period is given — stopped where carriers meet.

    Returns:
        The yarn paths, the collision that stopped the machine if one did,
        the steps turned (None for the machine's own cycles), and how close
        its carriers came (:func:`~braidpy.making.horn_gear.take_off.clearance`;
        None for fewer than two, or a machine driven by a card).

    Raises:
        ValueError: If carriers meet as soon as the machine turns.
    """
    from braidpy.making.horn_gear import yarn_paths
    from braidpy.making.horn_gear.simulation import (
        CollisionError,
        simulate,
        state_period,
    )
    from braidpy.making.horn_gear.take_off import TooCloseError, clearance

    stopped: Any = None
    n_steps = None
    if period is not None:
        n_steps = cycles * period
        try:
            simulate(machine, n_steps, carriers_at)
        except CollisionError as error:
            stopped = error
            n_steps = error.step - 1
    # Carriers in different slots can come to one point all the same:
    # stopped there too, whichever comes first.
    own = machine.default_carriers() if carriers_at is None else carriers_at
    looked = n_steps
    if looked is None:
        looked = cycles * (state_period(machine, own) or machine.contact_period())
    room = clearance(machine, looked, carriers_at) if looked >= 1 else None
    if room is not None and room.met is not None:
        stopped = room.met
        n_steps = room.met.step - 1
    if stopped is not None and n_steps is not None and n_steps < 1:
        raise ValueError(
            "Those carriers "
            + ("come to one point" if isinstance(stopped, TooCloseError) else "meet")
            + " as soon as the machine turns: "
            + _met(stopped)
            + "."
        ) from None
    paths = yarn_paths(
        machine,
        n_steps=n_steps,
        carrier_positions=carriers_at,
        n_cycles=cycles,
        yarn_diameter=diameter,
        axials=True,
    )
    return paths, stopped, n_steps, room


def _collision(stopped: Any, loading: list[tuple[str, int]]) -> Collision:
    """The carriers that met, where they started: as the page draws the
    machine, before it turns."""
    return {
        "step": int(stopped.step),
        "at": [
            [loading[k][0], int(loading[k][1])]
            for ids in stopped.collisions.values()
            for k in ids
        ],
    }


def _stopped_note(stopped: Any, n_steps: int | None) -> str:
    """What the card says of a machine whose carriers met, or came to one
    point: where and when, and that the braiding stopped there."""
    from braidpy.making.horn_gear.take_off import TooCloseError

    if isinstance(stopped, TooCloseError):
        what = (
            f"Two carriers came to one point at step {stopped.step}, near "
            f"{_met(stopped)}, as they would on a machine of any size"
        )
    else:
        what = f"Carriers met at step {stopped.step}, on {_met(stopped)}"
    return (
        f"{what}: the braiding stopped there, after {n_steps} steps. The "
        "carriers that met are ringed where they started. No word is read."
    )


def _size_note(machine: Any, room: Any, bobbin_mm: float) -> str:
    """How large the machine has to be for its bobbins: drawn so many times
    larger that the two carriers coming closest pass
    (:meth:`~braidpy.making.horn_gear.take_off.Clearance.scale_for`)."""
    from braidpy.making.horn_gear import compute_layout, gear_radii

    mm_per_unit = room.scale_for(bobbin_mm)
    layout, radii = compute_layout(machine), gear_radii(machine)
    xs = [layout[g][0] + side * radii[g] for g in layout for side in (-1, 1)]
    ys = [layout[g][1] + side * radii[g] for g in layout for side in (-1, 1)]
    return (
        f"Sized for bobbins {bobbin_mm:g} mm across, which the two carriers coming "
        f"closest, {room.share:.2f} of a horn gap apart, just clear: horns "
        f"{room.gap * mm_per_unit:.0f} mm apart round its smallest gear, gears "
        f"{2 * min(radii.values()) * mm_per_unit:.0f} to {2 * max(radii.values()) * mm_per_unit:.0f} "
        f"mm across, the deck {(max(xs) - min(xs)) * mm_per_unit:.0f} by "
        f"{(max(ys) - min(ys)) * mm_per_unit:.0f} mm."
    )


def _notch_names(n_gears: int) -> dict[str, int]:
    """A lace ring's notches by name, ``A-B``, as its card names them: the
    notch gears A and B cut is notch 0, and so round."""
    from braidpy.making.lace import gear_name

    return {f"{gear_name(k)}-{gear_name((k + 1) % n_gears)}": k for k in range(n_gears)}


def _lace_threading(text: Any, n_gears: int) -> list[int] | None:
    """The notches bobbins are put in, strand after strand: by name, ``A-B``,
    or as ``gear:slot`` at the start — slot 0 of a gear faces the next gear
    round the ring, slot 1 the previous.  None if not given."""
    if text is None or not str(text).strip():
        return None
    if str(text).strip().lower() == "none":
        raise ValueError("Give at least one bobbin.")
    from braidpy.making.lace import gear_number

    named = _notch_names(n_gears)
    threaded: list[int] = []
    for token in re.split(r"[\s,;]+", str(text).strip()):
        match = re.fullmatch(r"([A-Za-z]+):([01])", token)
        if token in named:
            notch = named[token]
        elif match and gear_number(match.group(1)) < n_gears:
            gear = gear_number(match.group(1))
            notch = gear if match.group(2) == "0" else (gear - 1) % n_gears
        else:
            raise ValueError(
                f"Cannot read {token!r}: give each bobbin by its notch, A-B, "
                "or as gear:slot."
            )
        if notch in threaded:
            raise ValueError(f"Two bobbins in the same notch, {token}.")
        threaded.append(notch)
    return threaded


def _lace_card(spec: Spec) -> tuple[str, int, list[Any], list[int] | None]:
    """The lace machine asked for, as its card: its title, its gears, per
    step whether each gear turns anticlockwise, then clockwise, and the
    notches threaded, strand after strand (every one if None).  Read without
    building the machine."""
    from braidpy.catalogs.machines import LACE
    from braidpy.making.lace import read_card

    name = Lace.name.read(spec)
    if name == OWN:
        n_gears = _own_gears(spec)
        steps = read_card(Lace.card.read(spec), n_gears)
        threaded: list[int] | None = None
        title = f"Your own card, {n_gears} gears"
    elif name in LACE:
        ring = LACE[name].make()
        n_gears, steps, title = ring.n_gears, list(ring.steps), LACE[name].title
        threaded = None if ring.threaded is None else list(ring.threaded)
    else:
        raise ValueError(f"No lace machine {name!r}: one of {sorted(LACE)}.")
    threaded = _lace_threading(spec.get("carriers"), n_gears) or threaded
    return title, n_gears, steps, threaded


def _lace_disk(spec: Spec):
    """The card asked for run round its ring, ``cycles`` passes, as a disk
    program for the page's marudai; and one pass, as a ring program."""
    from braidpy.apps.web.words import place_program
    from braidpy.making.lace import card_program
    from braidpy.making.ring_program import RingProgram

    title, n_gears, steps, threaded = _lace_card(spec)
    once = card_program(n_gears, steps, threaded)
    whole = RingProgram(once.n_places, once.start, once.rows * Lace.cycles.read(spec))
    return title, steps, once, place_program(whole)


def _lace_on_disk(spec: Spec) -> Result:
    """A lace machine's braid made on a marudai: the card run round its ring
    of notches, each gear's turn its two notches swapping bobbins
    (:func:`~braidpy.making.lace.card_program`), the bobbins moved as a
    disk's.  Worked out from the card alone: no machine is built, so nothing
    is loaded that the machine needs.

    Round a core, it goes down the marudai's middle, as a disk braid's
    (:func:`~braidpy.apps.web.disks._disk_in_step`): a marudai has room for one
    whatever card it is made from.
    """
    from braidpy.apps.web.disks import CORE_NAME, _cored, _disk_in_step
    from braidpy.apps.web.words import _in_order, _ring_steps
    from braidpy.geometry.take_off import disk_trajectories
    from braidpy.making.lace import punchcard_text

    core = CORE.read(spec)
    if core not in CORE_KINDS:
        raise ValueError(f"A core is one of {', '.join(CORE_KINDS)}.")
    # A lace machine has no core of its own.
    core = "none" if core == "own" else core
    title, steps, once, disk = _lace_disk(spec)
    cycles = Lace.cycles.read(spec)
    diameter = Machine.yarn_diameter.read(spec, default=Word.yarn_diameter.default)
    start, moves = _ring_steps(disk)
    paths, clock, ring_seen = _disk_in_step(
        start,
        moves,
        disk["n_slots"],
        diameter,
        DISK_ITERATIONS.read(spec),
        clockwise=True,
        core=core,
    )
    keys = list(paths.points)
    bobbins = [k for k in keys if k != CORE_NAME]
    trajectories = disk_trajectories(start, moves, disk["n_slots"], clockwise=True)
    if core != "none":
        trajectories = _with_core(trajectories, CORE_NAME)
    info: Info = {}
    word = [int(g) for g in once.braid().generators]
    info.update(_braid_info(word, len(bobbins)))
    info["repeated"] = "cycle"
    info["made"] = cycles
    info["pure"] = cycles % (info.get("pure_after") or 1) == 0
    result = _result(
        title + f", {cycles} passes",
        paths,
        diameter,
        colors=[PALETTE[i % len(PALETTE)] for i in range(len(keys))],
        names=[f"Bobbin {k}" for k in keys],
        info=info,
        notes=[
            "Made on a marudai: the card run round its ring of notches, each "
            "gear's turn its two notches swapping bobbins. Words are read over "
            "one pass of the card. The card, a column a gear, two lines a step "
            "— the gears turning anticlockwise ↺, then clockwise ↻ — ● "
            "punched:\n" + punchcard_text(steps)
        ],
        timeline=_timeline(trajectories, keys, "disk", clock, ring_seen),
    )
    return _cored(result, core, keys, _in_order(disk, bobbins))


def _from_lace(spec: Spec) -> Result:
    """A Jacquard lace machine's braid: its card run so many passes, read
    off the machine itself (:func:`~braidpy.making.lace.ring_braid`) — or,
    to be made on a marudai, off its card (:func:`_lace_on_disk`)."""
    if Lace.settle.read(spec) == "marudai":
        return _lace_on_disk(spec)
    from braidpy.catalogs.machines import LACE
    from braidpy.making.horn_gear import gear_radii
    from braidpy.making.lace import punchcard_text, ring_braid

    name = Lace.name.read(spec)
    if name == OWN:
        machine = cast("JacquardLaceMachine", _own_lace(spec))
        title = f"Your own card, {len(machine.gears)} gears"
    elif name in LACE:
        machine = cast("JacquardLaceMachine", LACE[name].make().machine())
        title = LACE[name].title
    else:
        raise ValueError(f"No lace machine {name!r}: one of {sorted(LACE)}.")
    cycles = Lace.cycles.read(spec)
    radii = gear_radii(machine)
    default = Machine.of_gear_radius * sum(radii.values()) / len(radii)
    diameter = Machine.yarn_diameter.read(spec, default=default)
    # Threaded by hand, or as the card says; a pass of the card is two of
    # the machine's steps a punched step.
    loading = _loading(spec.get("carriers"), machine)
    own = machine.default_carriers()
    carriers_at = dict(enumerate(loading)) if loading else own
    machine, cores, rigid = _cored(machine, spec)
    paths, stopped, n_steps, _ = _braided(
        machine, carriers_at, cycles, machine.steps_per_pass, diameter
    )
    paths = _place_cores(paths, cores)
    paths = _tighten(paths, spec, diameter, rigid=list(cores) if rigid else [])
    info: Info = {}
    card = (
        "The card, a column a gear, two lines a step — the gears turning "
        "anticlockwise ↺, then clockwise ↻ — ● punched:\n"
        + punchcard_text(machine.program)
    )
    notes = ["Words are read over one pass of the card. " + card]
    if stopped is not None:
        info["collision"] = _collision(
            stopped, loading or [own[k] for k in sorted(own)]
        )
        notes = [_stopped_note(stopped, n_steps)]
    elif cores:
        notes = [_core_note(rigid), card]
    else:
        word = ring_braid(machine, carriers_at).generators
        info.update(_braid_info([int(g) for g in word], len(paths.points)))
        info["repeated"] = "cycle"
        info["made"] = cycles
        info["pure"] = cycles % (info.get("pure_after") or 1) == 0
    keys = list(paths.points)
    bobbins = [k for k in keys if k not in cores]
    color = {k: PALETTE[i % len(PALETTE)] for i, k in enumerate(bobbins)}
    color.update({k: CORE_COLOR for k in cores})
    result = _result(
        title + f", {cycles} passes",
        paths,
        diameter,
        colors=[color[k] for k in keys],
        names=[f"Core {k}" if k in cores else f"Bobbin {k}" for k in keys],
        info=info,
        notes=notes,
        timeline=_timeline(
            paths.trajectories,
            keys,
            "machine",
            tracks=tracks(machine),
            possible=not machine.has_fixed_tracks,
        ),
    )
    if Lace.settle.read(spec) == Carried.settle and n_steps is not None:
        _by_carriers(result, machine, carriers_at, n_steps, cores, stopped)
    # To make it on a marudai, as asked later, from the card; its core, if
    # it has one, after the bobbins, as the marudai has it.
    if stopped is None:
        from braidpy.apps.web.words import _in_order

        bobbins = [k for k in keys if k not in cores]
        assert keys[len(bobbins) :] == list(cores)
        result["disk"] = _in_order(_lace_disk(spec)[3], bobbins)
        if cores:
            result["disk"]["core"] = "rigid" if rigid else "yarn"
    return result


def _from_hex(spec: Spec) -> Result:
    """A hexagonal machine's braid: its programme run so many passes, read
    off the machine looking along the deck's ``y`` axis
    (:func:`~braidpy.making.horn_gear.word.flat_word`) over a pass of the
    programme, or as many as bring its gears back square."""
    from braidpy.catalogs.machines import HEXAGONAL
    from braidpy.making.horn_gear import gear_radii
    from braidpy.making.horn_gear.word import flat_word

    name = Hexagonal.name.read(spec)
    if name == OWN:
        machine = _own_hex(spec)
        title = f"Your own programme, {len(machine.grid_gears)} gears"
    elif name in HEXAGONAL:
        machine = HEXAGONAL[name].make().machine()
        title = HEXAGONAL[name].title
    else:
        raise ValueError(f"No hexagonal machine {name!r}: one of {sorted(HEXAGONAL)}.")
    cycles = Hexagonal.cycles.read(spec)
    radii = gear_radii(machine)
    default = Machine.of_gear_radius * sum(radii.values()) / len(radii)
    diameter = Machine.yarn_diameter.read(spec, default=default)
    loading = _loading(spec.get("carriers"), machine)
    own = machine.default_carriers()
    carriers_at = dict(enumerate(loading)) if loading else own
    period = machine.contact_period()
    paths, stopped, n_steps, _ = _braided(
        machine, carriers_at, cycles, period, diameter
    )
    paths = _tighten(paths, spec, diameter)
    info: Info = {}
    program = (
        "The programme, a line a step: + a gear turning anticlockwise, - "
        "clockwise, . not"
        + ("; after |, each rotor, the same" if machine.switches else "")
        + ":\n"
        + "\n".join(machine.program_text())
    )
    notes = [
        "Words are read over the steps that bring the gears back square. " + program
    ]
    if stopped is not None:
        info["collision"] = _collision(
            stopped, loading or [own[k] for k in sorted(own)]
        )
        notes = [_stopped_note(stopped, n_steps)]
    else:
        word = flat_word(machine, carriers=carriers_at, n_steps=period)
        info.update(_braid_info([int(g) for g in word], len(paths.points)))
        info["repeated"] = "cycle"
        info["made"] = cycles
        info["pure"] = cycles % (info.get("pure_after") or 1) == 0
    keys = list(paths.points)
    color = {k: PALETTE[i % len(PALETTE)] for i, k in enumerate(keys)}
    result = _result(
        title + f", {cycles} passes",
        paths,
        diameter,
        colors=[color[k] for k in keys],
        names=[f"Bobbin {k}" for k in keys],
        info=info,
        notes=notes,
        timeline=_timeline(
            paths.trajectories,
            keys,
            "machine",
            tracks=tracks(machine),
            possible=not machine.has_fixed_tracks,
        ),
    )
    if Hexagonal.settle.read(spec) == Carried.settle and n_steps is not None:
        _by_carriers(result, machine, carriers_at, n_steps, (), stopped)
    return result


def _loading(text: Any, machine: Any) -> list[tuple[str, int]] | None:
    """Carriers given as ``gear:slot``, each once
    (:func:`~braidpy.making.horn_gear.described.read_loading`); None if not given."""
    from braidpy.making.horn_gear.described import read_loading
    from braidpy.making.horn_gear.jacquard import JacquardLaceMachine, notch_positions

    if text is None or not str(text).strip():
        return None
    if str(text).strip().lower() == "none":
        raise ValueError("Give at least one carrier.")
    # A lace machine's bobbins may be named by their notch, "A-B", as its
    # card names them: the notch the two gears' circles cut.
    notches = {}
    if isinstance(machine, JacquardLaceMachine):
        at = notch_positions(machine)
        notches = {name: at[k] for name, k in _notch_names(len(machine.gears)).items()}
    return read_loading(str(text), machine, named=notches)


def _met(error: Any) -> str:
    """Where carriers met, as gear:slot."""
    return " and ".join(f"{g}:{slot}" for g, slot in error.collisions)


def machine_geometry(name: str) -> MachineGeometry:
    """A machine as the page draws it from above, to load it by hand: its
    gears — where, how big, the circle their carriers ride, their slots, the
    way they turn and where each slot is at step 0, drawn as braidpy draws it
    (:class:`~braidpy.making.horn_gear.layout.GearAngles`) — the contacts between
    them, the machine's own loading, every place it could feed an axial
    yarn (:func:`~braidpy.making.horn_gear.layout.axial_spots`), those it does, in
    the colour cores are drawn in, and, for a machine of gears geared
    together, the machine written as the gears that mesh
    (:func:`~braidpy.making.horn_gear.described.graph_of`), for your own to start
    from.

    The page asks again as it loads a machine by hand, and each ask would
    otherwise make the machine from its graph again, seconds for one of
    many gears: asked once, a machine is drawn from what it said before.
    The answer is the page's to read, not to change.
    """
    return _geometry(name)


@lru_cache(maxsize=4)
def _geometry(name: str) -> MachineGeometry:
    """A machine as the page draws it, made once."""
    from braidpy.making.horn_gear.described import axial_text
    from braidpy.making.horn_gear.layout import (
        axial_position,
        axial_spots,
        carrier_radius,
        compute_layout,
        contact_point,
        gear_radii,
        slot_angles,
    )

    machine = _machine(name)
    layout = compute_layout(machine)
    radii = gear_radii(machine)
    angles = slot_angles(machine, layout)
    own = machine.default_carriers()
    return {
        "name": name,
        "gears": [
            {
                "name": gear_name,
                "x": float(layout[gear_name][0]),
                "y": float(layout[gear_name][1]),
                "radius": float(radii[gear_name]),
                "ride": float(carrier_radius(machine, layout, gear_name)),
                "slots": int(gear.n_slots),
                "direction": int(gear.direction),
                "angles": [
                    float(angles[gear_name](machine.slot_angle(gear_name, slot, 0)))
                    for slot in range(gear.n_slots)
                ],
            }
            for gear_name, gear in machine.gears.items()
        ],
        "contacts": [
            {
                "a": conn.gear_a,
                "b": conn.gear_b,
                "x": float(point[0]),
                "y": float(point[1]),
            }
            for conn in machine.connections
            for point in [contact_point(machine, layout, conn.gear_a, conn.gear_b)]
        ],
        "loading": [[own[k][0], int(own[k][1])] for k in sorted(own)],
        # A lace machine, turned by its card, feeds no axial.
        "axials": [
            {"at": axial_text(spot), "x": float(x), "y": float(y)}
            for spot in (
                axial_spots(machine, layout) if machine.has_fixed_tracks else []
            )
            for x, y in [axial_position(machine, layout, spot)]
        ],
        "own_axials": [axial_text(axial) for axial in machine.axials],
        "core_colour": CORE_COLOR,
        # A lace machine, turned by its card, is not written as a graph.
        "graph": _graph(machine) if machine.has_fixed_tracks else None,
        "tracks": [
            {
                "colour": color,
                "points": np.round(points, 4).tolist(),
                "turns": np.round(turns, 4).tolist(),
                "turn_colours": turn_colors,
            }
            for color, points, turns, turn_colors in tracks(machine, layout)
        ],
        # Driven by a programme, its tracks are only those it may take.
        "tracks_possible": not machine.has_fixed_tracks,
    }


def _graph(machine: Any) -> dict[str, Any]:
    """A machine as the fields of your own: the gears that mesh, and the
    slots most of its gears have."""
    from braidpy.making.horn_gear.described import graph_of

    graph, n_slots = graph_of(machine)
    return {"graph": graph, "n_slots": n_slots}


def tracks(machine: Any, layout: Any = None) -> list[tuple[str, Any, Any, list[str]]]:
    """A machine's carrier tracks, seen from above as the demo draws them
    (:func:`~braidpy.making.horn_gear.visualization.colored_tracks`), each in its
    colour, with fewer points, and the arcs it runs round the gears
    (:func:`~braidpy.making.horn_gear.visualization.track_arcs`), for the
    page to show the way it turns round each.  A machine driven by a
    programme has none: its bobbins may go round each gear, a circle at
    their radius (:func:`~braidpy.making.horn_gear.visualization.possible_tracks`),
    each in ``POSSIBLE_TRACK_COLOR``, its arcs whole turns the ways the
    programme turns it, about the side away from the machine's middle, each
    in the colour of a gear turning that way
    (:func:`~braidpy.making.horn_gear.visualization.turning_color`).

    Args:
        machine: The machine.
        layout: Where its gears are; worked out if None.

    Returns:
        Per track, its colour, its points, shape ``(n, 2)``, and its arcs,
        each ``(cx, cy, radius, start, end)``, in the order the carriers go
        round, ``end`` below ``start`` round a gear turning clockwise, in the
        layout's plane — the carriers' too; and each arc's own colour,
        none if each is the track's.
    """
    from braidpy.making.horn_gear.layout import compute_layout
    from braidpy.making.horn_gear.visualization import (
        colored_tracks,
        possible_tracks,
        track_arcs,
    )

    if layout is None:
        layout = compute_layout(machine)
    if not machine.has_fixed_tracks:
        return _possible(possible_tracks(machine, layout), layout)
    found: list[tuple[str, Any, Any, list[str]]] = []
    arcs = track_arcs(machine, layout)
    for (_, color, points), (_, turns) in zip(colored_tracks(machine, layout), arcs):
        # One point in so many, the last kept: the track stays closed.
        every = max(1, math.ceil(len(points) / _TRACK_POINTS))
        kept = np.vstack([points[:-1:every], points[-1:]])
        found.append((color, kept, np.array(turns, dtype=float).reshape(-1, 5), []))
    return found


def _possible(circles, layout) -> list[tuple[str, Any, Any, list[str]]]:
    """Each gear's circle its bobbins may go round, as a track: its points,
    and a whole turn for each way the programme turns it, in that way's
    colour, centred on the
    side of the gear away from the machine's middle — two ways a little
    either side of it (``_WAYS_APART``), so as not to overlap."""
    from braidpy.making.horn_gear.visualization import turning_color

    middle = np.mean(np.asarray(list(layout.values()), dtype=float), axis=0)
    angles = np.linspace(0.0, 2 * math.pi, _CIRCLE_POINTS + 1)
    found: list[tuple[str, Any, Any, list[str]]] = []
    for _, cx, cy, r, ways in circles:
        out = np.array([cx, cy]) - middle
        # The middle gear of a machine has no side away from it: its top.
        away = math.atan2(out[1], out[0]) if np.hypot(*out) > 1e-9 else math.pi / 2
        points = np.column_stack([cx + r * np.cos(angles), cy + r * np.sin(angles)])
        turns = [
            [cx, cy, r, mid - way * math.pi, mid + way * math.pi]
            for k, way in enumerate(ways)
            for mid in [away + (k - (len(ways) - 1) / 2) * _WAYS_APART]
        ]
        found.append(
            (
                POSSIBLE_TRACK_COLOR,
                points,
                np.array(turns, dtype=float).reshape(-1, 5),
                [turning_color(way) for way in ways],
            )
        )
    return found


@lru_cache(maxsize=4)
def _worked(name: str) -> tuple[Any, Any]:
    """A machine to turn by hand, and its drawing: made once."""
    from braidpy.making.horn_gear.handle import drawing

    machine = _machine(name)
    return machine, drawing(machine)


def machine_turned(
    name: str, loading: list[list[Any]], time: int, frames: int = 8
) -> MachineTurned:
    """A machine's handle turned ``time`` steps by hand, as the page shows
    it (see :mod:`braidpy.making.horn_gear.handle`): stopped where carriers meet,
    and drawn through the next step, for the page to turn it smoothly.

    Args:
        name: The machine.
        loading: The carriers at step 0, as (gear, slot).
        time: How many steps to turn.
        frames: Pictures of the next step.

    Returns:
        ``time``, the step reached; ``carriers`` there, in the loading's
        order; ``met``, where carriers met, if they did; ``slots``, every
        slot gear by gear; and ``frames``, the slots' and carriers' places
        through the next step, the first at the step reached.
    """
    from braidpy.making.horn_gear.handle import sweep, turn

    machine, drawn = _worked(name)
    turned = turn(machine, [(str(g), int(s)) for g, s in loading], int(time))
    slots, slot_xy, carrier_xy = sweep(machine, turned.state, frames, drawn)

    def rounded(points: list[list[float]]) -> list[list[float]]:
        return [[round(x, 4), round(y, 4)] for x, y in points]

    return {
        "time": turned.time,
        "carriers": [[g, int(s)] for g, s in turned.positions],
        "met": [[g, int(s)] for g, s in turned.met],
        "slots": [[g, int(s)] for g, s in slots],
        "frames": [
            {"slots": rounded(slot_xy[k]), "carriers": rounded(carrier_xy[k])}
            for k in range(frames)
        ],
    }


def machine_origin(name: str, place: list[Any], time: int) -> list[Any] | None:
    """The slot at step 0 whose carrier is at ``place`` at step ``time``:
    where a carrier put on the machine there goes in its loading.

    Args:
        name: The machine.
        place: As (gear, slot), at step ``time``.
        time: The step.

    Returns:
        (gear, slot) at step 0; None if no slot leads there.
    """
    from braidpy.making.horn_gear.handle import origin

    machine, _ = _worked(name)
    found = origin(machine, (str(place[0]), int(place[1])), int(time))
    return None if found is None else [found[0], int(found[1])]


def _machine_entry() -> Source:
    """What Braid Studio offers for a horn gear machine: the catalogued ones
    and your own."""
    from braidpy.catalogs.machines import CATALOG

    # Your own starts from the machine drawn before, written as its graph
    # (machine_geometry): the catalogue makes no machine, which would load
    # networkx before one is asked for.
    entries: list[Any] = [
        {"name": name, "title": entry.title} for name, entry in CATALOG.items()
    ]
    return {
        "title": "Horn gear braiding machine",
        "defaults": defaults(*Machine.shown),
        "entries": entries + [{"name": OWN, "title": "Your own machine…"}],
    }


def _lace_entry() -> Source:
    """What Braid Studio offers for a Jacquard lace machine: the catalogued
    ones, each with its gears and card, to show and change; and your own."""
    from braidpy.catalogs.machines import LACE
    from braidpy.making.lace import card_names

    entries: list[Any] = []
    for name, entry in LACE.items():
        ring = entry.make()
        entries.append(
            {
                "name": name,
                "title": entry.title,
                "pattern": {"n_gears": ring.n_gears, "card": card_names(ring.steps)},
            }
        )
    return {
        "title": "Jacquard lace machine",
        "defaults": defaults(*Lace.shown),
        "entries": entries + [{"name": OWN, "title": "Your own card…"}],
    }


def _hex_entry() -> Source:
    """What Braid Studio offers for a hexagonal machine: the catalogued
    ones, each with its radius, switches and programme, to show and change;
    and your own."""
    from braidpy.catalogs.machines import HEXAGONAL

    entries: list[Any] = []
    for name, entry in HEXAGONAL.items():
        plan = entry.make()
        entries.append(
            {
                "name": name,
                "title": entry.title,
                "pattern": {
                    "radius": plan.radius,
                    "switches": "yes" if plan.switches else "no",
                    "program": "\n".join(plan.program),
                },
            }
        )
    return {
        "title": "Hexagonal braiding machine",
        "defaults": defaults(*Hexagonal.shown),
        "entries": entries + [{"name": OWN, "title": "Your own programme…"}],
    }


SOURCES: dict[str, tuple[Callable[[], Source], Callable[[Spec], Result]]] = {
    "machine": (_machine_entry, _from_machine),
    "lace": (_lace_entry, _from_lace),
    "hexagonal": (_hex_entry, _from_hex),
}
