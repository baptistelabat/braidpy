# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.


"""A Jacquard lace machine, as Braid Studio makes it: the braid a punchcard makes
on its ring of gears, made as its machine, on a disk or settled."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import (
    TYPE_CHECKING,
    Any,
    Optional,
    cast,
)

from braidpy.apps.web._info import _braid_info

if TYPE_CHECKING:
    from braidpy.making.horn_gear.jacquard import JacquardLaceMachine
from braidpy.apps.web._result import (
    _place_cores,
    _result,
    _tighten,
    _timeline,
    _with_core,
)
from braidpy.apps.web._settings import (
    CORE,
    CORE_COLOR,
    CORE_KINDS,
    DISK_ITERATIONS,
    OWN,
    Carried,
    Lace,
    Machine,
    Word,
)
from braidpy.apps.web._spec import defaults
from braidpy.apps.web._types import (
    Info,
    Result,
    Source,
    Spec,
)
from braidpy.apps.web.machines import (
    _braided,
    _by_carriers,
    _collision,
    _core_note,
    _cored,
    _loading,
    _machine_result,
    _notch_names,
    _own_gears,
    _own_lace,
    _stopped_note,
)
from braidpy.utils import PALETTE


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
    """A Jacquard lace machine's braid (:func:`_lace_result`), with the
    cardboards its card is cut as (:func:`_planformed`)."""
    return _planformed(_lace_result(spec), spec)


def _segments(text: str) -> Optional[tuple[tuple[int, ...], ...]]:
    """The gears in each segment of each strip as typed: ``16 16`` for one
    strip, ``16 16 / 16 16`` for two; None, the machine's, if nothing is."""
    if not text.strip():
        return None
    try:
        strips = tuple(
            tuple(int(word) for word in strip.split()) for strip in text.split("/")
        )
    except ValueError:
        raise ValueError(
            "The gears in each segment are numbers: 16 16, or 16 16 / 16 16 for "
            "two strips."
        ) from None
    if not all(strips) or any(n < 1 for strip in strips for n in strip):
        raise ValueError("A segment holds one gear or more.")
    return strips


def _number_side(side: str) -> Optional[str]:
    """Which end of a strip its number is at; None, the outer one, if none."""
    side = side.strip().lower()
    if side not in Lace.card_number_sides:
        raise ValueError("A number is at the left or the right.")
    return side or None


def _planformed(result: Result, spec: Spec) -> Result:
    """The result with the card's cardboards as one sheet to cut, an SVG
    (:func:`braidpy.making.lace_planform.planform_svg`), as set in millimetres
    in the form; a setting that does not fit the machine is told in the
    notes, the braid still made."""
    from braidpy.making.lace_planform import (
        CardPlanform,
        planform_html,
        planform_svg,
    )

    _, _, steps, _ = _lace_card(spec)
    from braidpy.making.lace_planform import card_unit

    cut = len(card_unit(steps))
    if cut < len(steps):
        # The machine goes round and round its cardboards: a card that
        # repeats is cut once.
        result["notes"] = [
            *result.get("notes", []),
            (
                f"The card repeats every {cut} steps: only those {cut} are cut as "
                "cardboards, the machine going round and round them."
            ),
        ]
    try:
        # A length of 0 is that of a machine of this many gears.
        planform = CardPlanform(
            width_mm=Lace.card_width.read(spec) or None,
            hole_diameter_mm=Lace.card_hole.read(spec),
            hole_gap_mm=Lace.card_gap.read(spec),
            pin_distance_mm=Lace.card_pins.read(spec) or None,
            length_mm=Lace.card_length.read(spec) or None,
            spacing_mm=Lace.card_spacing.read(spec),
            pin_diameter_mm=Lace.card_pin_hole.read(spec),
            lacing_diameter_mm=Lace.card_lacing.read(spec),
            lines_apart_mm=Lace.card_lines.read(spec) or None,
            empty_positions=Lace.card_empty.read(spec),
            segments=_segments(Lace.card_segments.read(spec)),
            number_side=_number_side(Lace.card_number_side.read(spec)),
        )
        result["planform"] = planform_svg(steps, planform)
        result["planform_print"] = planform_html(steps, planform)
        try:
            # The check print, to lay on the machine before cutting: one strip
            # with every gear's hole punched, whatever the card.
            every = [((True,) * len(steps[0][0]), (True,) * len(steps[0][0]))]
            result["planform_diagonal"] = planform_html(every, planform, diagonal=True)
        except ValueError:
            # Not on the diagonal: more than a strip to a step, or too wide.
            pass
    except ValueError as error:
        result["notes"] = [*result.get("notes", []), f"Cardboards not made: {error}"]
    return result


def _lace_result(spec: Spec) -> Result:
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
    result = _machine_result(
        title + f", {cycles} passes",
        paths,
        diameter,
        machine,
        names=[f"Core {k}" if k in cores else f"Bobbin {k}" for k in keys],
        keys=keys,
        colors=[color[k] for k in keys],
        info=info,
        notes=notes,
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


def _lace_entry() -> Source:
    """What Braid Studio offers for a Jacquard lace machine: the catalogued
    ones, each with its gears and card, to show and change; and your own."""
    from braidpy.catalogs.machines import LACE
    from braidpy.making.lace import card_names

    entries: list[Any] = []
    for name, entry in LACE.items():
        ring = entry.make()
        about: dict[str, Any] = {
            "name": name,
            "title": entry.title,
            "pattern": {"n_gears": ring.n_gears, "card": card_names(ring.steps)},
        }
        # What the entry is shown with: its passes, round a core if a tube.
        shown = {
            **({"cycles": entry.cycles} if entry.cycles else {}),
            **({"core": ring.core} if ring.core else {}),
        }
        if shown:
            about["defaults"] = shown
        entries.append(about)
    return {
        "title": "Jacquard lace machine",
        "defaults": defaults(*Lace.shown),
        "entries": entries + [{"name": OWN, "title": "Your own card…"}],
    }


SOURCES: dict[str, tuple[Callable[[], Source], Callable[[Spec], Result]]] = {
    "lace": (_lace_entry, _from_lace),
}
