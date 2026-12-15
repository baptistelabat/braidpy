# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Hexagonal braiding machines: horn gears of six slots on a hexagonal grid,
driven one by one from a programme, as the Jacquard lace machine is
(:mod:`~braidpy.making.horn_gear.jacquard`).

The lace machine sets its gears in a loop, two notches to a gear; these set
them on a hexagonal grid, a gear's six slots facing its six neighbours. Their
circles cut each other's, as the lace machine's do, and a bobbin sits in a
**notch** two circles cut, going with whichever of the two gears turns
(:class:`~braidpy.making.horn_gear.jacquard.ProgrammedMachine`); two gears sharing a
notch may not turn in one step.

- **Without switches**, as the first hexagonal machine of RWTH Aachen's
  Institut für Textiltechnik and the University of British Columbia, each
  notch is two neighbours': no two neighbours turn together.
- **With switches**, as the second, built with Herzog (seven gears and thirty
  switches), a **rotor** stands at each switch: a horn gear of two slots
  between each two neighbours, and one on each slot of the grid's edge
  (:func:`~braidpy.making.hexagonal.rotors`). Each notch is then a gear's
  and a rotor's, so neighbouring gears may turn together, and a half turn of
  a rotor takes the bobbin in its notch with one gear to its notch with the
  other, or the bobbins in both across, as a lace machine's gears do.

The bobbins move across a whole grid, not round a ring, so the braid they
make is a braid in three dimensions, read as any machine's is
(:func:`~braidpy.making.horn_gear.word.flat_word`), but from a direction off the
grid's rows (:data:`VIEW_ANGLE`): seen along them, notches lie level, one
behind the other, and bobbins passing level would be read as crossing or
not by a hair.

A programme is written a line a step, a sign a gear and, with switches, a
sign a rotor (:mod:`braidpy.making.hexagonal`, which writes the grid and the
example programmes without loading this machine's code).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, Optional, cast

from braidpy.making.hexagonal import (
    DIRECTIONS,
    HEX_SLOTS,
    ROTOR_SLOTS,
    SWITCH_MARK,
    TURNS,
    cell_names,
    grid_contacts,
    hexagon_cells,
    rotor_notches,
    rotor_program,
    rotors,
    routed_program,
    turn_classes,
)

from .jacquard import JacquardProgramError, ProgrammedMachine, ProgramPhase
from .model import Connection, HornGear

if TYPE_CHECKING:
    from braidpy.braid import Braid

#: How far apart two circles that cut each other stand, as a fraction of
#: their radii added: a notch is cut where they overlap, inside both rims,
#: as on the lace machine.
OVERLAP = 0.9

#: The direction its braid is seen from: half way between two of the
#: grid's slot directions, 30° apart, so that no two notches lie level, one
#: behind the other, as along the grid's rows they do.
VIEW_ANGLE = math.pi / 12


def hexagonal_grid(
    radius: int, switches: bool = False
) -> tuple[list[HornGear], list[Connection]]:
    """The gears of a hexagon of radius ``radius``, six slots each, and the
    notches their circles cut: without switches, one between each two
    neighbours (:func:`~braidpy.making.hexagonal.grid_contacts`); with,
    a rotor of two slots at each switch and a notch between it and each
    gear it meets (:func:`~braidpy.making.hexagonal.rotor_notches`).

    Every gear is built to turn anticlockwise; the programme says which
    way each step turns it.

    Returns:
        The gears, in the order of
        :func:`~braidpy.making.hexagonal.hexagon_cells`, then the rotors, in
        the order of :func:`~braidpy.making.hexagonal.rotors`; and the
        notches.
    """
    names = cell_names(radius)
    gears = [HornGear(names[cell], HEX_SLOTS) for cell in hexagon_cells(radius)]
    if not switches:
        connections = [
            Connection(a, b, slot_a0=k, slot_b0=k + HEX_SLOTS // 2, name=f"{a}-{b}")
            for a, b, k in grid_contacts(radius)
        ]
        return gears, connections
    gears += [HornGear(name, ROTOR_SLOTS) for name, _, _, _ in rotors(radius)]
    connections = [
        Connection(gear, rotor, slot_a0=k, slot_b0=side, name=f"{gear}-{rotor}")
        for gear, rotor, k, side in rotor_notches(radius)
    ]
    return gears, connections


def read_program(
    text: str | Iterable[str],
    gears: Sequence[str],
    rotor_names: Sequence[str] = (),
) -> list[ProgramPhase]:
    """A hexagonal machine's programme from its text, a line a step
    (see the module): the gears' turns, then, with switches, the rotors'.

    Args:
        text: The programme, as one text or a line a step; blank lines and
            spaces are ignored.
        gears: The gears' names, in their order on a line.
        rotor_names: The rotors' names, in their order on a line after
            ``|``; none for a machine without switches.

    Returns:
        The steps, as :class:`~braidpy.making.horn_gear.jacquard.ProgrammedMachine`
        takes them.

    Raises:
        JacquardProgramError: If a line is not of the machine.
    """
    lines = text.splitlines() if isinstance(text, str) else list(text)
    steps: list[ProgramPhase] = []
    for number, line in enumerate((ln for ln in lines if ln.strip()), start=1):
        turns_text, mark, rotor_text = line.partition(SWITCH_MARK)
        turns_text = "".join(turns_text.split())
        rotor_text = "".join(rotor_text.split())
        if len(turns_text) != len(gears) or set(turns_text) - set(TURNS):
            raise JacquardProgramError(
                f"Step {number}: {len(gears)} gears, each +, - or ., "
                f"not {turns_text!r}."
            )
        turns = {g: TURNS[c] for g, c in zip(gears, turns_text, strict=True)}
        if not rotor_names:
            if mark:
                raise JacquardProgramError(
                    f"Step {number}: this machine has no switches to turn."
                )
        elif mark:
            if len(rotor_text) != len(rotor_names) or set(rotor_text) - set(TURNS):
                raise JacquardProgramError(
                    f"Step {number}: after {SWITCH_MARK}, {len(rotor_names)} "
                    f"rotors, each +, - or ., not {rotor_text!r}."
                )
            turns.update(
                {r: TURNS[c] for r, c in zip(rotor_names, rotor_text, strict=True)}
            )
        steps.append(turns)
    return steps


class HexagonalMachine(ProgrammedMachine):
    """Six-slot gears on a hexagonal grid, driven from a programme, with or
    without a rotor at each switch (see the module).

    Args:
        radius: Gears from the middle one to an edge.
        program: The programme's text, a line a step, or its steps.
        switches: Whether the machine has a rotor at each switch.
        threaded: The notches a bobbin is put in, by their index in
            :attr:`connections`; every one if None.

    Raises:
        JacquardProgramError: If the programme cannot run on the machine.
    """

    view_angle = VIEW_ANGLE

    def __init__(
        self,
        radius: int,
        program: str | Iterable[str] | Sequence[ProgramPhase],
        switches: bool = False,
        threaded: Optional[Sequence[int]] = None,
    ) -> None:
        gears, connections = hexagonal_grid(radius, switches)
        self.radius = radius
        self.switches = switches
        n_gears = len(cell_names(radius))
        #: The gears on the grid, then the rotors, by name.
        self.grid_gears = [g.name for g in gears[:n_gears]]
        self.rotors = [g.name for g in gears[n_gears:]]
        given = (
            list(program.splitlines()) if isinstance(program, str) else list(program)
        )
        steps: list[ProgramPhase]
        if all(isinstance(line, str) for line in given):
            lines = [line for line in given if isinstance(line, str)]
            steps = read_program(lines, self.grid_gears, self.rotors)
        else:
            steps = [cast(ProgramPhase, step) for step in given]
        super().__init__(gears, connections, steps, threaded=threaded)

    def preferred_layout(
        self, scale: float = 1.0
    ) -> dict[str, tuple[float, float]] | None:
        """The gears on their grid, their circles cutting each other's
        (:data:`OVERLAP`); with switches, each rotor between the two gears
        it meets, or out from the gear on the edge."""
        from .layout import _gear_radius

        gear = _gear_radius(HEX_SLOTS, scale)
        reach = (
            OVERLAP * (gear + _gear_radius(ROTOR_SLOTS, scale))
            if self.switches
            else OVERLAP * gear
        )
        spacing = 2 * reach
        names = cell_names(self.radius)

        def at(q: float, r: float) -> tuple[float, float]:
            return (spacing * (q + r / 2), spacing * r * math.sqrt(3) / 2)

        layout = {names[(q, r)]: at(q, r) for q, r in hexagon_cells(self.radius)}
        if self.switches:
            cell = {name: c for c, name in names.items()}
            for name, first, k, _ in rotors(self.radius):
                q, r = cell[first]
                dq, dr = DIRECTIONS[k]
                layout[name] = at(q + dq / 2, r + dr / 2)
        return layout

    def program_text(self) -> list[str]:
        """The programme as text, a line a step, as :func:`read_program`
        reads it."""
        sign = {v: c for c, v in TURNS.items()}
        lines = []
        for turns in self._phases:
            line = "".join(sign[turns.get(name, 0)] for name in self.grid_gears)
            if self.switches:
                line += f" {SWITCH_MARK} " + "".join(
                    sign[turns.get(name, 0)] for name in self.rotors
                )
            lines.append(line)
        return lines


def hexagonal_lace(radius: int = 1) -> HexagonalMachine:
    """The hexagonal machine without switches, each class of
    :func:`~braidpy.making.hexagonal.color_classes` turning anticlockwise in
    turn, a bobbin in every notch."""
    return HexagonalMachine(radius, turn_classes(radius))


def hexagonal_switched(radius: int = 2) -> HexagonalMachine:
    """The hexagonal machine with switches: every gear turning, then the
    rotors of one direction (:func:`~braidpy.making.hexagonal.rotor_program`)."""
    lines, threaded = rotor_program(radius)
    return HexagonalMachine(radius, lines, switches=True, threaded=threaded)


def hexagonal_routed(braid: Braid, radius: Optional[int] = None) -> HexagonalMachine:
    """A hexagonal machine with switches making ``braid``, its bobbins routed
    across the grid (:func:`~braidpy.making.hexagonal.routed_program`)."""
    routed = routed_program(braid, radius)
    return HexagonalMachine(
        routed.radius, routed.lines, switches=True, threaded=routed.threaded
    )
