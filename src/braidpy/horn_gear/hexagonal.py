# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Hexagonal braiding machines: horn gears of six slots on a hexagonal grid,
driven one by one from a programme, as the Jacquard lace machine is
(:mod:`~braidpy.horn_gear.jacquard`).

The lace machine sets its gears in a loop, two notches to a gear; these set
them on a hexagonal grid, a gear's six slots facing its six neighbours. A
slot facing a neighbour is the **notch** the two gears' circles cut, shared
by both; a slot on the edge of the grid is a gear's own. Each step of the
programme turns some gears a slot, either way, and a bobbin in a notch goes
with one of its two gears (:class:`~braidpy.horn_gear.jacquard.ProgrammedMachine`):

- **Without switches**, as the lace machine, whichever of the two turns;
  two gears sharing a notch may not turn in one step, as they would both
  reach for its bobbin.
- **With switches**, as the 3D hexagonal braiding machine of RWTH Aachen's
  Institut für Textiltechnik and Herzog (Schreiber, Gries and others, 2012),
  a switch at each notch says which of the two gears takes its bobbin, each
  step: neighbours may then turn together, the switch sharing the notch
  between them.

The bobbins move across a whole grid, not round a ring, so the braid they
make is a braid in three dimensions, read as any machine's is
(:func:`~braidpy.horn_gear.word.flat_word`, looking along the deck's ``y``
axis).

A programme is written a line a step, a sign a gear and, with switches, a
letter a notch (:mod:`braidpy.making.hexagonal`, which writes the grid and
the example programmes without loading this machine's code).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import Optional, cast

from braidpy.making.hexagonal import (
    HEX_SLOTS,
    SWITCH_MARK,
    TAKERS,
    TURNS,
    cell_names,
    grid_contacts,
    hexagon_cells,
    switch_classes,
    turn_classes,
)

from .jacquard import JacquardProgramError, ProgrammedMachine, ProgramPhase
from .model import Connection, HornGear


def hexagonal_grid(radius: int) -> tuple[list[HornGear], list[Connection]]:
    """The gears of a hexagon of radius ``radius``, six slots each, and a
    notch between each two neighbours
    (:func:`~braidpy.making.hexagonal.grid_contacts`).

    Every gear is built to turn anticlockwise; the programme says which
    way each step turns it.

    Returns:
        The gears, in the order of
        :func:`~braidpy.making.hexagonal.hexagon_cells`, and the notches.
    """
    names = cell_names(radius)
    gears = [HornGear(names[cell], HEX_SLOTS) for cell in hexagon_cells(radius)]
    connections = [
        Connection(a, b, slot_a0=k, slot_b0=k + HEX_SLOTS // 2, name=f"{a}-{b}")
        for a, b, k in grid_contacts(radius)
    ]
    return gears, connections


def read_program(
    text: str | Iterable[str],
    gears: Sequence[str],
    connections: Sequence[Connection],
    switches: bool,
) -> list[ProgramPhase]:
    """A hexagonal machine's programme from its text, a line a step
    (see the module): the gears' turns, then, with switches, the notches'.

    Args:
        text: The programme, as one text or a line a step; blank lines and
            spaces are ignored.
        gears: The gears' names, in their order on a line.
        connections: The notches, in their order on a line.
        switches: Whether the machine has switches: a line then gives each
            notch's, and must not without.

    Returns:
        The steps, as :class:`~braidpy.horn_gear.jacquard.ProgrammedMachine`
        takes them.

    Raises:
        JacquardProgramError: If a line is not of the machine.
    """
    lines = text.splitlines() if isinstance(text, str) else list(text)
    steps: list[ProgramPhase] = []
    for number, line in enumerate((ln for ln in lines if ln.strip()), start=1):
        turns_text, mark, switch_text = line.partition(SWITCH_MARK)
        turns_text = "".join(turns_text.split())
        switch_text = "".join(switch_text.split())
        if len(turns_text) != len(gears) or set(turns_text) - set(TURNS):
            raise JacquardProgramError(
                f"Step {number}: {len(gears)} gears, each +, - or ., "
                f"not {turns_text!r}."
            )
        turns = {g: TURNS[c] for g, c in zip(gears, turns_text, strict=True)}
        if not switches:
            if mark:
                raise JacquardProgramError(
                    f"Step {number}: this machine has no switches to set."
                )
            steps.append((turns, None))
            continue
        if not mark:
            steps.append((turns, {}))  # every notch to whichever gear turns
            continue
        if len(switch_text) != len(connections) or set(switch_text) - set(TAKERS):
            raise JacquardProgramError(
                f"Step {number}: after {SWITCH_MARK}, {len(connections)} notches, "
                f"each a, b or ., not {switch_text!r}."
            )
        takers: dict[int, str] = {}
        for k, (contact, c) in enumerate(zip(connections, switch_text, strict=True)):
            if c != ".":
                takers[k] = contact.gear_a if c == "a" else contact.gear_b
        steps.append((turns, takers))
    return steps


class HexagonalMachine(ProgrammedMachine):
    """Six-slot gears on a hexagonal grid, driven from a programme, with or
    without a switch at each notch (see the module).

    Args:
        radius: Gears from the middle one to an edge.
        program: The programme's text, a line a step, or its steps.
        switches: Whether each notch has a switch.
        threaded: The notches a bobbin is put in, by their index in
            :attr:`connections`; every one if None.

    Raises:
        JacquardProgramError: If the programme cannot run on the machine.
    """

    def __init__(
        self,
        radius: int,
        program: str | Iterable[str] | Sequence[ProgramPhase],
        switches: bool = False,
        threaded: Optional[Sequence[int]] = None,
    ) -> None:
        gears, connections = hexagonal_grid(radius)
        self.radius = radius
        self.switches = switches
        given = (
            list(program.splitlines()) if isinstance(program, str) else list(program)
        )
        steps: list[ProgramPhase]
        if all(isinstance(line, str) for line in given):
            lines = [line for line in given if isinstance(line, str)]
            steps = read_program(lines, [g.name for g in gears], connections, switches)
        else:
            steps = [cast(ProgramPhase, step) for step in given]
        super().__init__(gears, connections, steps, threaded=threaded)

    def preferred_layout(
        self, scale: float = 1.0
    ) -> dict[str, tuple[float, float]] | None:
        """The gears on their grid, neighbours' circles touching at the
        notch between them, so that each notch lands on a slot of both."""
        from .layout import _gear_radius

        spacing = 2 * _gear_radius(HEX_SLOTS, scale)
        names = cell_names(self.radius)
        return {
            names[(q, r)]: (spacing * (q + r / 2), spacing * r * math.sqrt(3) / 2)
            for q, r in hexagon_cells(self.radius)
        }

    def program_text(self) -> list[str]:
        """The programme as text, a line a step, as :func:`read_program`
        reads it."""
        sign = {v: c for c, v in TURNS.items()}
        lines = []
        for turns, takers in zip(self._phases, self._switches, strict=True):
            line = "".join(sign[turns.get(name, 0)] for name in self.gears)
            if self.switches:
                marks = []
                for k, contact in enumerate(self.connections):
                    taker = (takers or {}).get(k)
                    marks.append(
                        "."
                        if taker is None
                        else "a"
                        if taker == contact.gear_a
                        else "b"
                    )
                line += f" {SWITCH_MARK} " + "".join(marks)
            lines.append(line)
        return lines


def hexagonal_lace(radius: int = 1) -> HexagonalMachine:
    """The hexagonal machine without switches, each class of
    :func:`~braidpy.making.hexagonal.color_classes` turning anticlockwise in
    turn, a bobbin in every notch."""
    return HexagonalMachine(radius, turn_classes(radius))


def hexagonal_switched(radius: int = 2) -> HexagonalMachine:
    """The hexagonal machine with switches, two classes turning at once
    (:func:`~braidpy.making.hexagonal.switch_classes`)."""
    lines, threaded = switch_classes(radius)
    return HexagonalMachine(radius, lines, switches=True, threaded=threaded)
