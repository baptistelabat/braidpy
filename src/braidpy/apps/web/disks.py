# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Disk braids: kumihimo's own S/R moves, a mobidai braid, an Ashley solid
sinnet.  Each is laid round a ring with its rows in the order the disk
makes their crossings, so the page can show the disk and the braid in step,
and comes with its moves, for the page to make it move by move as on a
marudai."""

from __future__ import annotations

import re
from collections.abc import Callable, Hashable, Sequence
from typing import cast

from braidpy.apps.web._info import _disk_info, _disk_unit
from braidpy.apps.web._result import (
    _hues,
    _place_cores,
    _result,
    _tightened,
    _timeline,
    _with_core,
    grouped,
    grouped_by_cycles,
    tracks_colored,
)
from braidpy.apps.web._settings import (
    CORE_COLOR,
    DISK_CORE,
    DISK_CORE_KINDS,
    DISK_ITERATIONS,
    DISK_YARN,
    OWN,
    Kumihimo,
    Mobidai,
)
from braidpy.apps.web._spec import (
    _moves_text,
    _numbers,
    defaults,
    parse_move_groups,
    together_in,
)
from braidpy.apps.web._types import (
    DiskProgram,
    Entry,
    Result,
    Source,
    Spec,
)


def _mobidais():
    """The catalogue of kumihimo disk (mobidai) braids, by name, read when
    asked."""
    from braidpy.catalogs.mobidai import CATALOG

    return CATALOG


def _disk_program(
    start, steps, n_slots: int, clockwise: bool, keys: Sequence[Hashable]
) -> DiskProgram:
    """What a disk does, for the page to make the braid itself, move by
    move: each strand's slot to start with, in the order of the strands
    given, and per step the strands that move, by index, and by how many
    slots."""
    index = {k: i for i, k in enumerate(keys)}
    return {
        "n_slots": int(n_slots),
        "clockwise": bool(clockwise),
        "start": [int(start[k]) for k in keys],
        "steps": [
            [[index[k], int(delta)] for k, delta in step.items() if delta]
            for step in steps
        ],
    }


# A disk braid's core, by name among its strands.
CORE_NAME = "core"


def _disk_core(spec: Spec) -> str:
    """The core asked for down the disk's middle: none, yarn or rigid."""
    core = DISK_CORE.read(spec)
    if core not in DISK_CORE_KINDS:
        raise ValueError(f"A disk's core is one of {', '.join(DISK_CORE_KINDS)}.")
    return core


def _disk_in_step(
    start,
    steps,
    n_slots: int,
    diameter: float,
    iterations: int,
    clockwise: bool,
    core: str = "none",
):
    """A disk's braid, laid round a ring with its rows made in the order
    the disk makes their crossings — as the side view of
    :class:`~braidpy.visualization.disk_animation.BraidGrowth` does — so the page can show
    the disk and the braid in step.

    A core goes down the disk's middle, as kumihimo braids round one: it
    stands on the ring's axis, the yarns drawn in round it, of yarn or
    rigid as a machine's core is (:func:`braidpy.apps.web.machines._cored`).

    Returns:
        The braid, and its clock: the disk's time at each crossing, and the
        braid's then; and the ring, without the core.
    """
    from braidpy.geometry.take_off import (
        crossing_rows,
        disk_crossing_steps,
        lay_yarns,
        ring_trajectories,
    )

    order, crossings, made_at = disk_crossing_steps(start, steps, n_slots)
    if not crossings:
        raise ValueError("These moves cross no strands: there is no braid.")
    rows = crossing_rows(order, crossings, in_turn=True)
    cores = [] if core == "none" else [CORE_NAME]
    # The core a yarn as thick as the others.
    ring = ring_trajectories(
        order,
        crossings,
        diameter,
        clockwise=clockwise,
        rows=rows,
        core_diameter=diameter if cores else 0.0,
    )
    laid = _with_core(ring, CORE_NAME) if cores else ring
    paths = lay_yarns(laid, take_off=1.5 * diameter, yarn_diameter=diameter)
    paths = _place_cores(paths, cores)
    paths = _tightened(
        paths, diameter, iterations, rigid=cores if core == "rigid" else []
    )
    clock = {
        "source": [0.0, *map(float, made_at), float(len(steps))],
        "braid": [0.0, *(r + 0.5 for r in rows), float(rows[-1] + 1)],
    }
    return paths, clock, ring


def _cored(result: Result, core: str, keys: Sequence[Hashable], program) -> Result:
    """A disk braid's result with the moves for the page's marudai, round
    its core if it has one: the core grey, named, after the yarns, and the
    note saying so."""
    result["disk"] = program
    if core == "none":
        return result
    program["core"] = core
    for strand, key in zip(result["strands"], keys):
        if key == CORE_NAME:
            strand["name"] = "Core"
            strand["colour"] = CORE_COLOR
    kind = "rigid, it stays straight" if core == "rigid" else "of yarn, it gives way"
    result["notes"] = [
        *result["notes"],
        (
            f"Braided round a core down the disk's middle, drawn in grey: {kind}. "
            "The word is the yarns' alone."
        ),
    ]
    return result


def _kumihimo_cycles(pattern: str, n_strands: int):
    """A kumihimo pattern's disk: where its strands start, its steps and how
    many slots it has, in the order :func:`_disk_unit` takes them."""
    from braidpy.geometry.take_off import kumihimo_steps

    n_slots, start, steps = kumihimo_steps(pattern, n_strands)
    return start, steps, n_slots


def _to_repeat(start, config) -> str:
    """What to do after a cycle of a disk's moves to make them again: where
    the strands do not come back to the slots they started in, the next
    cycle's moves are each so many slots round from this one's (read off the
    cycle, as :func:`braidpy.geometry.take_off.mobidai_steps` does), the
    same as turning the disk the other way by as many; nothing to do if the
    disk turns by itself (``n_shift_after_cycle``) or they come back."""
    from braidpy.geometry.take_off.sources import cycle_drift

    drift = cycle_drift(
        list(start.values()), config.moves, config.n_slots, config.n_shift_after_cycle
    )
    if not drift:
        return ""
    by = abs(drift)
    plural = "s" if by != 1 else ""
    way = "higher" if drift > 0 else "lower"
    return (
        f"To repeat: make the same moves again, offset by {by} slot{plural}: "
        f"every slot number {by} slot{plural} {way} than before (the strands end "
        f"the cycle {by} slot{plural} round from where they started). It is the "
        f"same as turning the disk {by} slot{plural} the other way and keeping "
        "the numbers."
    )


def _moves_page(
    title: str, start, steps, n_slots: int, clockwise: bool, colors, after: str = ""
) -> str:
    """A disk's moves, one cycle, one by one, as a page (:func:`braidpy.making.moves_page.moves_html`)."""
    from braidpy.making.moves_page import disk_legends, moves_html

    way = "clockwise" if clockwise else "anticlockwise"
    return moves_html(
        f"{title}: the moves",
        disk_legends(start, steps, n_slots, clockwise, colors, after),
        f"One cycle, on a disk of {n_slots} slots numbered {way} from the top; "
        "a strand moves the short way round, over those it passes.",
        clockwise,
    )


def _from_kumihimo(spec: Spec) -> Result:
    """A kumihimo pattern of S and R moves, repeated so many times on so
    many strands, made on its disk, round a core if asked."""
    from braidpy.geometry.take_off import kumihimo_steps, kumihimo_trajectories

    pattern = re.sub(r"\s+", "", Kumihimo.pattern.read(spec)).upper()
    n_strands = Kumihimo.n_strands.read(spec)
    repeat = Kumihimo.repeat.read(spec)
    diameter = DISK_YARN.read(spec)
    core = _disk_core(spec)
    n_slots, start, steps = kumihimo_steps(pattern * repeat, n_strands)
    paths, clock, ring = _disk_in_step(
        start,
        steps,
        n_slots,
        diameter,
        DISK_ITERATIONS.read(spec),
        clockwise=False,
        core=core,
    )
    disk = kumihimo_trajectories(pattern * repeat, n_strands)
    if core != "none":
        disk = _with_core(disk, CORE_NAME)
    result = _result(
        f"Kumihimo {pattern} × {repeat}, {n_strands} strands",
        paths,
        diameter,
        colors=_hues(n_strands),
        info=_disk_unit(
            _disk_info(start, steps, n_slots, clockwise=False),
            lambda k: _kumihimo_cycles(pattern * k, n_strands),
            False,
            "repeat",
        ),
        timeline=_timeline(disk, list(paths.points), "disk", clock, ring),
    )
    keys = list(paths.points)
    yarns = [k for k in keys if k != CORE_NAME]
    result = _cored(
        result, core, keys, _disk_program(start, steps, n_slots, False, yarns)
    )
    result["info"]["made"] = repeat
    once = kumihimo_steps(pattern, n_strands)[2]
    result["moves_page"] = _moves_page(
        f"Kumihimo {pattern}, {n_strands} strands",
        start,
        once,
        n_slots,
        False,
        dict(zip(start, _hues(n_strands))),
    )
    return result


def _from_mobidai(spec: Spec) -> Result:
    """A kumihimo disk (mobidai) braid, catalogued or your own — its slots,
    the slots its strands start in, its moves and the shift after each
    cycle — made so many cycles, round a core if asked."""
    from braidpy.catalogs.mobidai import CatalogedMobidai
    from braidpy.geometry.take_off import mobidai_steps, mobidai_trajectories
    from braidpy.making.mobidai import strand_orbits

    mobidais = _mobidais()
    name = Mobidai.name.read(spec)
    if name == OWN:
        n_slots = Mobidai.n_slots.read(spec)
        slots = _numbers(spec.get("slots", ""), "slots the strands start in")
        if len(set(slots)) < len(slots):
            raise ValueError("Two strands start in the same slot.")
        if not all(1 <= slot <= n_slots for slot in slots):
            raise ValueError(f"Slots are numbered from 1 to {n_slots}.")
        typed = parse_move_groups(str(spec.get("moves", "")))
        moves = [move for step in typed for move in step]
        if not all(1 <= p <= n_slots for move in moves for p in move):
            raise ValueError(f"Moves are between slots 1 to {n_slots}.")
        entry = CatalogedMobidai(
            name="your own disk braid",
            n_slots=n_slots,
            initial_slots=tuple(zip(slots, _hues(len(slots)))),
            moves=tuple(moves),
            n_shift_after_cycle=Mobidai.shift.read(spec),
            source="",
            together=together_in(typed),
            by_track=True,
        )
    elif name in mobidais:
        entry = mobidais[name].make()
    else:
        raise ValueError(f"No mobidai braid {name!r}: one of {sorted(mobidais)}.")
    config = entry.to_config()
    # A catalogued braid's own number of cycles, if it has one.
    cycles = Mobidai.cycles.read(
        spec, mobidais[name].cycles if name in mobidais else None
    )
    diameter = DISK_YARN.read(spec)
    core = _disk_core(spec)
    start, steps = mobidai_steps(config, cycles)
    clockwise = getattr(config, "is_clockwise", True)
    paths, clock, ring = _disk_in_step(
        start,
        steps,
        config.n_slots,
        diameter,
        DISK_ITERATIONS.read(spec),
        clockwise=clockwise,
        core=core,
    )
    # Coloured by strand, in the order the braid gives them.
    color_of = {k: color for k, (_, color) in zip(start, entry.initial_slots)}
    color_of[CORE_NAME] = CORE_COLOR
    disk = mobidai_trajectories(config, n_cycles=cycles, slot_offset=0.5)
    if core != "none":
        disk = _with_core(disk, CORE_NAME)
    result = _result(
        f"{entry.name[0].upper()}{entry.name[1:]}, {cycles} cycles",
        paths,
        diameter,
        colors=[color_of[k] for k in paths.points],
        info=_disk_unit(
            _disk_info(start, steps, config.n_slots, clockwise),
            lambda k: (*mobidai_steps(config, k), config.n_slots),
            clockwise,
        ),
        timeline=_timeline(disk, list(paths.points), "disk", clock, ring),
    )
    keys = list(paths.points)
    yarns = [k for k in keys if k != CORE_NAME]
    result = _cored(
        result,
        core,
        keys,
        _disk_program(start, steps, config.n_slots, clockwise, yarns),
    )
    result["info"]["made"] = cycles
    once = mobidai_steps(config, 1)[1]
    result["moves_page"] = _moves_page(
        result["title"],
        start,
        once,
        config.n_slots,
        clockwise,
        color_of,
        _to_repeat(start, config),
    )
    # The track each strand goes round the disk, the slots it goes through.
    orbit = strand_orbits(config)
    grouped(
        result,
        "Track",
        [orbit[k][0] if k in orbit else None for k in keys],
        [orbit[k][1] if k in orbit else 0 for k in keys],
    )
    # Colors nobody chose, a catalogued braid's default or a disk of your own:
    # each track in shades of one color.
    if entry.by_track:
        tracks_colored(result)
    # And the loops of the braid made, which a drifting disk spreads over
    # more of its strands than a track holds: the tracks, seen as the cycles
    # go on, exchange their places and become one.
    _loops(result, config, keys)
    return result


def _loops(result: Result, config, keys) -> None:
    """The strands grouped by the loop of the braid's closure they are on:
    the cycles of the permutation of the braid of the cycles made.  The word
    numbers the strands in order round the disk from slot 1."""
    from braidpy.braid import Braid

    word = result["info"].get("word")
    if not word:
        return
    order = sorted(range(len(config.strands)), key=lambda i: config.strands[i].position)
    ring = {strand: place for place, strand in enumerate(order)}
    braid = Braid([int(g) for g in word.split()], result["info"]["n_strands"])
    grouped_by_cycles(result, "Loop", braid, keys, lambda k: ring.get(k))


def from_b3d(text: str) -> Spec:
    """A design saved by braid3d, as your own mobidai braid's description
    (:func:`~braidpy.apps.b3d.mobidai_from_b3d`): its disk, where each yarn
    starts, in its colour, a cycle's moves and how many cycles.

    Args:
        text: The ``.b3d`` file's text.

    Returns:
        The description, for the page to fill its fields with and make.

    Raises:
        ValueError: If the file holds no design, or one not read here.
    """
    from braidpy.apps.b3d import mobidai_from_b3d

    entry, cycles = mobidai_from_b3d(text, most_slots=Mobidai.n_slots.high)
    if cycles > Mobidai.cycles.high:
        raise ValueError(
            f"It repeats {cycles} times: a mobidai braid is made at most "
            f"{Mobidai.cycles.high} times."
        )
    return cast(
        Spec,
        {
            "source": "mobidai",
            "name": OWN,
            "n_slots": entry.n_slots,
            "slots": " ".join(str(slot) for slot, _ in entry.initial_slots),
            "moves": _moves_text(entry.moves, entry.together),
            "shift": 0,
            "cycles": cycles,
            "colours": ",".join(color for _, color in entry.initial_slots),
        },
    )


def _kumihimo_entry() -> Source:
    """What Braid Studio offers for a kumihimo pattern: its title and
    defaults."""
    return {
        "title": "Kumihimo (S/R moves)",
        "defaults": defaults(*Kumihimo.shown),
    }


def _mobidai_entry() -> Source:
    """What Braid Studio offers for a kumihimo disk braid: the catalogued
    ones, each with what it is made of, to show and change, and its own
    cycles; and your own."""
    entries: list[Entry] = [
        {
            "name": key,
            "title": cataloged.title,
            "pattern": {
                "n_slots": braid.n_slots,
                "slots": " ".join(str(slot) for slot, _ in braid.initial_slots),
                "moves": _moves_text(braid.moves, braid.together),
                "shift": braid.n_shift_after_cycle,
            },
        }
        for key, cataloged in _mobidais().items()
        for braid in [cataloged.make()]
    ]
    for entry, cataloged in zip(entries, _mobidais().values()):
        if cataloged.cycles:
            entry["defaults"] = {"cycles": cataloged.cycles}
    return {
        "title": "Kumihimo disk (mobidai)",
        "defaults": defaults(*Mobidai.shown),
        "entries": entries + [{"name": OWN, "title": "Your own moves…"}],
    }


# Each source: its catalogue entry, and what builds it.
SOURCES: dict[str, tuple[Callable[[], Source], Callable[[Spec], Result]]] = {
    "kumihimo": (_kumihimo_entry, _from_kumihimo),
    "mobidai": (_mobidai_entry, _from_mobidai),
}
