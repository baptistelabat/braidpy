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

A programme is written a line a step, a character a gear, in the order
:func:`hexagon_cells` gives them, row by row from the top:

- ``+`` the gear turns a slot anticlockwise, ``-`` clockwise, ``.`` not;
- on a machine with switches, then ``|`` and a character a notch, in the
  order :func:`grid_contacts` gives them: ``a`` its first gear takes the
  bobbin, ``b`` its second, ``.`` whichever turns; with no ``|``, every
  notch's bobbin goes to whichever of its gears turns.

So ``"+.+.+.+ | ab.ab.ab..b."``.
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


#: The switched programme :func:`switch_classes` writes: each step, two
#: classes of :func:`color_classes` turning together, ``(class, turn)``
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
    turns two classes of :func:`color_classes` at once, neighbours among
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
        The programme's lines, as
        :func:`~braidpy.horn_gear.hexagonal.read_program` reads them, and
        the notches threaded, by their index in :func:`grid_contacts`.
    """
    names = list(cell_names(radius).values())
    klass = {n: i for i, c in enumerate(color_classes(radius)) for n in c}
    contacts = grid_contacts(radius)
    sign = {v: c for c, v in TURNS.items()}
    lines = []
    for (first, turn_first), (second, turn_second), taker in SWITCH_STEPS:
        turns = {first: turn_first, second: turn_second}
        line = "".join(sign[turns.get(klass[n], 0)] for n in names)
        marks = []
        for a, b, _ in contacts:
            if {klass[a], klass[b]} != {first, second}:
                marks.append(".")
            else:
                marks.append("a" if klass[a] == taker else "b")
        lines.append(f"{line} {SWITCH_MARK} {''.join(marks)}")
    threaded = [
        k
        for k, (a, b, _) in enumerate(contacts)
        if tuple(sorted((klass[a], klass[b]))) in SWITCH_THREADED
    ]
    return lines, threaded
