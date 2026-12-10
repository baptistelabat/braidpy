# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Programmes for the hexagonal braiding machines
(:mod:`braidpy.horn_gear.hexagonal`): their grid of cells, their gears'
names, the three classes no two neighbours share, and the example
programmes, written as text, a line a step.

Nothing here loads the machine's code, so Braid Studio lists the machines,
programmes and all, before any is asked for, as it does the lace machines
(:mod:`braidpy.making.lace`).

A machine with switches has a **rotor** at each switch: a horn gear of two
slots between each two neighbouring gears, and one on each slot of the
grid's edge (:func:`rotors`), its circle cutting theirs, as the lace
machine's gears cut each other's. A half turn of a rotor takes the bobbin
in its notch with one gear to its notch with the other.

A programme is written a line a step, a character a gear, in the order
:func:`hexagon_cells` gives them, row by row from the top: ``+`` the gear
turns a slot anticlockwise, ``-`` clockwise, ``.`` not. On a machine with
switches, then ``|`` and a character a rotor, in the order :func:`rotors`
gives them, the same three: ``"+++++++ | ......"``.
"""

from __future__ import annotations

from collections.abc import Sequence

#: A gear's slots, one facing each of its six neighbours on the grid.
HEX_SLOTS = 6

#: The six neighbours of a cell in axial coordinates ``(q, r)``, in the order
#: of the slots facing them: slot ``k`` faces direction ``k``, at ``60°·k``
#: (:meth:`~braidpy.horn_gear.model.HornGear.angle_at_rotation`), a cell at
#: ``(q + r/2, r·√3/2)`` gear spacings across the deck.
DIRECTIONS = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))

#: A rotor's slots: one facing each of the two gears it sits between.
ROTOR_SLOTS = 2

#: A programme's characters: a gear or rotor turning anticlockwise,
#: clockwise, or not; and what parts a step's gears from its rotors.
TURNS = {"+": 1, "-": -1, ".": 0}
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


def grid_contacts(radius: int) -> list[tuple[str, str, int]]:
    """The notches of a hexagon of radius ``radius``: each two neighbours,
    ``(first gear, second gear, k)``, slot ``k`` of the first facing slot
    ``k + 3`` of the second, its neighbour in direction ``k``
    (:data:`DIRECTIONS`). Cell by cell in the order of :func:`hexagon_cells`,
    each with its neighbours to the right, upper right and upper left."""
    names = cell_names(radius)
    contacts = []
    for q, r in hexagon_cells(radius):
        for k in range(HEX_SLOTS // 2):
            dq, dr = DIRECTIONS[k]
            other = (q + dq, r + dr)
            if other in names:
                contacts.append((names[(q, r)], names[other], k))
    return contacts


def color_classes(radius: int) -> list[list[str]]:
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
    class of :func:`color_classes`, ``(class, +1 or −1)``."""
    names = list(cell_names(radius).values())
    classes = color_classes(radius)
    lines = []
    for which, turn in turns:
        sign = "+" if turn > 0 else "-"
        lines.append("".join(sign if n in classes[which] else "." for n in names))
    return lines


def rotors(radius: int) -> list[tuple[str, str, int, str | None]]:
    """The rotors of a hexagon of radius ``radius`` with switches: one
    between each two neighbours, in the order of :func:`grid_contacts`,
    named for the two, ``A1_A2``; then one on each slot of the edge, cell by
    cell in the order of :func:`hexagon_cells`, slot by slot, named for the
    gear and the slot, ``A1_3``.

    Returns:
        Each rotor: its name, the gear its slot 0 faces and that gear's slot
        facing it, and the gear its slot 1 faces (at that gear's slot
        ``k + 3``), None on the edge.
    """
    names = cell_names(radius)
    found: list[tuple[str, str, int, str | None]] = [
        (f"{a}_{b}", a, k, b) for a, b, k in grid_contacts(radius)
    ]
    for q, r in hexagon_cells(radius):
        for k, (dq, dr) in enumerate(DIRECTIONS):
            if (q + dq, r + dr) not in names:
                found.append((f"{names[(q, r)]}_{k}", names[(q, r)], k, None))
    return found


#: The switched programme :func:`rotor_program` writes: every gear turning,
#: each class of :func:`color_classes` its own way; then the rotors between
#: neighbours in one direction of the grid (:data:`DIRECTIONS` 0 to 2) a
#: half turn, ``(direction, turn)``, and the gears again, and so on.
ROTOR_GEARS = (+1, +1, -1)
ROTOR_STEPS = ((0, +1), (1, +1), (2, +1))

#: Its threading: a bobbin in each notch between a gear of this class and
#: a rotor between neighbours, and in both notches of each rotor of this
#: direction.
ROTOR_THREADED_CLASS = 2
ROTOR_THREADED_DIRECTION = 2


def rotor_program(radius: int) -> tuple[list[str], list[int]]:
    """A programme for a machine with switches, and its threading: every
    gear turning together, as only rotors let neighbours do, then the rotors
    of one direction a half turn, each taking its bobbins across to the
    other gear (:data:`ROTOR_GEARS`, :data:`ROTOR_STEPS`).  It was chosen by
    simulating such programmes: on grids of 7, 19 and 37 gears it runs
    thousands of steps without two bobbins meeting, and each bobbin
    threaded (:data:`ROTOR_THREADED_CLASS`,
    :data:`ROTOR_THREADED_DIRECTION`) crosses five gears or more; a bobbin
    in any other notch of a rotor between neighbours goes round its own
    gear for ever.

    Returns:
        The programme's lines, as
        :func:`~braidpy.horn_gear.hexagonal.read_program` reads them, and
        the notches threaded, by their index in :func:`rotor_notches`.
    """
    names = list(cell_names(radius).values())
    klass = {n: i for i, c in enumerate(color_classes(radius)) for n in c}
    placed = rotors(radius)
    sign = {v: c for c, v in TURNS.items()}
    gears = "".join(sign[ROTOR_GEARS[klass[n]]] for n in names)
    idle = "." * len(names)
    lines = []
    for direction, turn in ROTOR_STEPS:
        turning = "".join(
            sign[turn] if other is not None and k == direction else "."
            for _, _, k, other in placed
        )
        lines.append(f"{gears} {SWITCH_MARK} {'.' * len(placed)}")
        lines.append(f"{idle} {SWITCH_MARK} {turning}")
    where = {name: (k, other) for name, _, k, other in placed}
    threaded = [
        index
        for index, (gear, rotor, _, _) in enumerate(rotor_notches(radius))
        if where[rotor][1] is not None
        and (
            klass[gear] == ROTOR_THREADED_CLASS
            or where[rotor][0] == ROTOR_THREADED_DIRECTION
        )
    ]
    return lines, threaded


def rotor_notches(radius: int) -> list[tuple[str, str, int, int]]:
    """The notches of a hexagon with switches: each where a gear's circle
    and a rotor's cut, ``(gear, rotor, gear's slot, rotor's slot)``, rotor
    by rotor in the order of :func:`rotors`, its slot 0's first."""
    found = []
    for name, gear, k, other in rotors(radius):
        found.append((gear, name, k, 0))
        if other is not None:
            found.append((other, name, (k + HEX_SLOTS // 2) % HEX_SLOTS, 1))
    return found
