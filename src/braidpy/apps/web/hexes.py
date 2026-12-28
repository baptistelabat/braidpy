# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.


"""A hexagonal braiding machine, as Braid Studio makes it: the braid a programme
makes on its grid of gears, with or without switches."""

from __future__ import annotations

from collections.abc import Callable
from typing import (
    Any,
)

from braidpy.apps.web._info import _braid_info
from braidpy.apps.web._result import (
    _result,
    _tighten,
    _timeline,
)
from braidpy.apps.web._settings import (
    OWN,
    Carried,
    Hexagonal,
    Machine,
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
    _loading,
    _own_hex,
    _stopped_note,
    tracks,
)
from braidpy.utils import PALETTE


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
    "hexagonal": (_hex_entry, _from_hex),
}
