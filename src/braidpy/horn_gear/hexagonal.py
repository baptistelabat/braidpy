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

A programme is written a line a step, a character a gear, in the order
:func:`hexagon_cells` gives them, row by row from the top:

- ``+`` the gear turns a slot anticlockwise, ``-`` clockwise, ``.`` not;
- on a machine with switches, then ``|`` and a character a notch, in the
  order :attr:`HexagonalMachine.connections` gives them: ``a`` its first
  gear takes the bobbin, ``b`` its second, ``.`` whichever turns; with no
  ``|``, every notch's bobbin goes to whichever of its gears turns.

So ``"+.+.+.+ | ab.ab.ab..b."``.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from typing import Optional, cast

from .jacquard import JacquardProgramError, ProgrammedMachine, ProgramPhase
from .model import Connection, HornGear

#: A gear's slots, one facing each of its six neighbours on the grid.
HEX_SLOTS = 6

#: The six neighbours of a cell in axial coordinates ``(q, r)``, in the order
#: of the slots facing them: slot ``k`` faces direction ``k``, at ``60°·k``
#: (:meth:`~braidpy.horn_gear.model.HornGear.angle_at_rotation`), a cell at
#: ``(q + r/2, r·√3/2)`` gear spacings across the deck.
DIRECTIONS = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))

#: A programme's characters: a gear turning anticlockwise, clockwise, or not;
#: a notch's bobbin taken by its first gear, its second, or whichever turns;
#: and what parts a step's gears from its switches.
TURNS = {"+": 1, "-": -1, ".": 0}
TAKERS = ("a", "b", ".")
SWITCH_MARK = "|"

#: The largest grid built, its radius in gears from the middle one: 61 gears,
#: 156 notches, as large as such machines are built.
MOST_RADIUS = 4


def hexagon_cells(radius: int) -> list[tuple[int, int]]:
    """The cells of a hexagon of gears, ``radius`` from the middle one, in
    axial coordinates ``(q, r)``: row by row from the top (``r`` from
    ``radius`` down), each row left to right.

    Args:
        radius: Gears from the middle to an edge; 0 for one gear.

    Returns:
        The cells, ``3·radius·(radius + 1) + 1`` of them.
    """
    if not 0 <= radius <= MOST_RADIUS:
        raise ValueError(f"A hexagon of radius 0 to {MOST_RADIUS}, not {radius}.")
    return [
        (q, r)
        for r in range(radius, -radius - 1, -1)
        for q in range(-radius, radius + 1)
        if abs(q + r) <= radius
    ]


def cell_names(radius: int) -> dict[tuple[int, int], str]:
    """Each cell's gear's name: its row's letter from the top, ``A``, and
    its place in the row from the left, from 1: ``A1``, ``A2``, … ``B1``."""
    names: dict[tuple[int, int], str] = {}
    rows: dict[int, int] = {}
    for q, r in hexagon_cells(radius):
        row = radius - r
        rows[row] = rows.get(row, 0) + 1
        names[(q, r)] = f"{chr(ord('A') + row)}{rows[row]}"
    return names


def hexagonal_grid(radius: int) -> tuple[list[HornGear], list[Connection]]:
    """The gears of a hexagon of radius ``radius``, six slots each, and a
    notch between each two neighbours: slot ``k`` of one facing slot
    ``k + 3`` of its neighbour in direction ``k`` (:data:`DIRECTIONS`).

    Every gear is built to turn anticlockwise; the programme says which
    way each step turns it.

    Returns:
        The gears, in the order of :func:`hexagon_cells`, and the notches,
        cell by cell in that order, each with its neighbours to the right,
        upper right and upper left.
    """
    names = cell_names(radius)
    gears = [HornGear(names[cell], HEX_SLOTS) for cell in hexagon_cells(radius)]
    connections = []
    for q, r in hexagon_cells(radius):
        for k in range(HEX_SLOTS // 2):
            dq, dr = DIRECTIONS[k]
            other = (q + dq, r + dr)
            if other in names:
                a, b = names[(q, r)], names[other]
                connections.append(
                    Connection(
                        a, b, slot_a0=k, slot_b0=k + HEX_SLOTS // 2, name=f"{a}-{b}"
                    )
                )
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


def colour_classes(radius: int) -> list[list[str]]:
    """The gears in three classes, no two neighbours in one: a cell's class
    ``(q − r) mod 3``. Each class may turn on its own, on a machine without
    switches, as the lace machine's two lines do."""
    names = cell_names(radius)
    classes: list[list[str]] = [[], [], []]
    for q, r in hexagon_cells(radius):
        classes[(q - r) % 3].append(names[(q, r)])
    return classes


def turn_classes(
    radius: int, turns: Sequence[tuple[int, int]] = ((0, 1), (1, 1), (2, 1))
) -> list[str]:
    """A programme for a machine without switches: each step turns one
    class of :func:`colour_classes`, ``(class, +1 or −1)``."""
    names = list(cell_names(radius).values())
    classes = colour_classes(radius)
    lines = []
    for which, turn in turns:
        sign = "+" if turn > 0 else "-"
        lines.append("".join(sign if n in classes[which] else "." for n in names))
    return lines


def program_for(
    turns: Sequence[Mapping[str, int]],
    radius: int,
) -> list[str]:
    """A programme's text from each step's turns, by gear name, for a
    machine without switches."""
    names = list(cell_names(radius).values())
    sign = {v: c for c, v in TURNS.items()}
    return ["".join(sign[step.get(n, 0)] for n in names) for step in turns]


#: The switched programme :func:`switch_classes` writes: each step, two
#: classes of :func:`colour_classes` turning together, ``(class, turn)``
#: twice, and the class whose gear takes the bobbin in a notch the two
#: share; and the class pairs whose notches are threaded.
SWITCH_STEPS = (
    ((0, +1), (1, -1), 1),
    ((1, -1), (2, -1), 2),
    ((2, +1), (0, +1), 0),
)
SWITCH_THREADED = ((0, 1),)


def switch_classes(radius: int) -> tuple[list[str], list[int]]:
    """A programme for a machine with switches, and its threading: each step
    turns two classes of :func:`colour_classes` at once, neighbours among
    them, a switch giving each notch they share to one class's gear
    (:data:`SWITCH_STEPS`); a bobbin in each notch between the class pairs
    of :data:`SWITCH_THREADED`. A machine without switches could not turn
    neighbours together. It was chosen by simulating such programmes long
    after their gears are back square: it never brings two bobbins to one
    notch, on grids of 7, 19 and 37 gears; and from 19 gears, its switches
    set the other way in any one step, two bobbins would come to one. A
    switch shares a notch between two turning gears only if the gears turn
    with few bobbins about: with neighbours turning together, no threading
    of two class pairs' notches ran long without two bobbins meeting.

    Returns:
        The programme's lines, as :func:`read_program` reads them, and the
        notches threaded, by their index in the machine's connections.
    """
    names = list(cell_names(radius).values())
    klass = {n: i for i, c in enumerate(colour_classes(radius)) for n in c}
    _, connections = hexagonal_grid(radius)
    sign = {v: c for c, v in TURNS.items()}
    lines = []
    for (first, turn_first), (second, turn_second), taker in SWITCH_STEPS:
        turns = {first: turn_first, second: turn_second}
        line = "".join(sign[turns.get(klass[n], 0)] for n in names)
        marks = []
        for contact in connections:
            pair = {klass[contact.gear_a], klass[contact.gear_b]}
            if pair != {first, second}:
                marks.append(".")
            else:
                marks.append("a" if klass[contact.gear_a] == taker else "b")
        lines.append(f"{line} {SWITCH_MARK} {''.join(marks)}")
    threaded = [
        k
        for k, contact in enumerate(connections)
        if tuple(sorted((klass[contact.gear_a], klass[contact.gear_b])))
        in SWITCH_THREADED
    ]
    return lines, threaded


def hexagonal_lace(radius: int = 1) -> HexagonalMachine:
    """The hexagonal machine without switches, each class of
    :func:`colour_classes` turning anticlockwise in turn, a bobbin in every
    notch."""
    return HexagonalMachine(radius, turn_classes(radius))


def hexagonal_switched(radius: int = 2) -> HexagonalMachine:
    """The hexagonal machine with switches, two classes turning at once
    (:func:`switch_classes`)."""
    lines, threaded = switch_classes(radius)
    return HexagonalMachine(radius, lines, switches=True, threaded=threaded)
