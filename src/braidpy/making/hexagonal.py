# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Programmes for the hexagonal braiding machines
(:mod:`braidpy.making.horn_gear.hexagonal`): their grid of cells, their gears'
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
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from braidpy.braid import Braid
    from braidpy.making.ring_program import RingProgram

#: A gear's slots, one facing each of its six neighbours on the grid.
HEX_SLOTS = 6

#: The six neighbours of a cell in axial coordinates ``(q, r)``, in the order
#: of the slots facing them: slot ``k`` faces direction ``k``, at ``60°·k``
#: (:meth:`~braidpy.making.horn_gear.model.HornGear.angle_at_rotation`), a cell at
#: ``(q + r/2, r·√3/2)`` gear spacings across the deck.
DIRECTIONS = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))

#: A rotor's slots: one facing each of the two gears it sits between.
ROTOR_SLOTS = 2

#: A programme's characters: a gear or rotor turning anticlockwise,
#: clockwise, or not; and what parts a step's gears from its rotors.
TURNS = {"+": 1, "-": -1, ".": 0}
SWITCH_MARK = "|"

#: What parts a programme's lines written on one line, as Braid Studio's
#: field for your own programme takes them.
LINES_MARK = "/"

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
        :func:`~braidpy.making.horn_gear.hexagonal.read_program` reads them, and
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


#: A rotor's half turn anticlockwise (``+``) makes a negative crossing of
#: the two bobbins it takes across, as braidpy reads the machine
#: (:func:`~braidpy.making.horn_gear.word.flat_word`); clockwise, a positive one.
ROTOR_CROSSING = -1


def snake_cells(radius: int) -> list[tuple[int, int]]:
    """The cells of a hexagon in a line, each the next one's neighbour: row
    by row from the top, every other row right to left.

    Args:
        radius: Gears from the middle to an edge.

    Returns:
        The cells, as :func:`hexagon_cells` has them, in another order.
    """
    rows: dict[int, list[tuple[int, int]]] = {}
    for q, r in hexagon_cells(radius):
        rows.setdefault(r, []).append((q, r))
    line: list[tuple[int, int]] = []
    for k, r in enumerate(sorted(rows, reverse=True)):
        line += rows[r] if k % 2 == 0 else rows[r][::-1]
    return line


def _facing(a: tuple[int, int], b: tuple[int, int]) -> int:
    """The slot of cell ``a``'s gear facing its neighbour ``b``."""
    return DIRECTIONS.index((b[0] - a[0], b[1] - a[1]))


@dataclass(frozen=True)
class RoutedProgram:
    """A braid as a programme for a hexagonal machine with switches
    (:func:`routed_program`).

    Args:
        radius: The grid's, in gears from the middle one to an edge.
        lines: The programme, a line a step, as
            :func:`~braidpy.making.horn_gear.hexagonal.read_program` reads it.
        threaded: The notches a bobbin is put in, by their index in
            :func:`rotor_notches`: strand after strand.
    """

    radius: int
    lines: tuple[str, ...]
    threaded: tuple[int, ...]


def routed_program(braid: Braid, radius: Optional[int] = None) -> RoutedProgram:
    """A braid as a programme for a hexagonal machine with switches: its
    bobbins routed across the grid, one to a gear, crossing by crossing.

    The strands are laid along a line of gears, each the next one's
    neighbour (:func:`snake_cells`), a bobbin on each, as a braid word has
    them in a row. A gear holding one bobbin turns it round its own circle,
    past no other bobbin, so a turn of it crosses nothing; a rotor's half
    turn takes the bobbins in its two notches across, a crossing, its sign
    the way the rotor turns (:data:`ROTOR_CROSSING`). So each crossing
    ``σᵢ^±1`` is the gears of places ``i`` and ``i + 1`` turned, both at
    once, until their bobbins face each other across the rotor between them,
    and that rotor turned. Crossings of no place in common are made at once,
    a row of them as :func:`braidpy.making.ring_program.from_braid` packs them; at
    the end each bobbin is turned back to where it started, so the programme
    runs round and round.

    Read back off the machine, the braid is the word's, up to conjugacy: the
    strands are in a row along the line of gears, and in another across the
    machine as it is seen from the front.

    This is :func:`routed_from_program` of the braid's ring program
    (:func:`~braidpy.making.ring_program.from_braid`).

    Args:
        braid: The braid.
        radius: The grid's; the smallest with a gear for each strand if None.

    Returns:
        The programme and its threading.

    Raises:
        ValueError: If the grid has fewer gears than the braid has strands.
    """
    from braidpy.making.ring_program import from_braid

    return routed_from_program(from_braid(braid), radius)


def routed_from_program(
    program: RingProgram, radius: Optional[int] = None
) -> RoutedProgram:
    """A ring program as a programme for a hexagonal machine with switches:
    the step from a ring program, without a braid word between.  Each swap
    is made as :func:`routed_program` makes a crossing, a row of swaps at
    once.

    The program must be a row, as a braid word's is: its strands at places
    0 to ``n - 1`` in order, every swap between two of them, none across the
    ring's seam.  A program whose strands are elsewhere, or go round the
    ring, has no such row to lay along the line of gears.

    Args:
        program: The ring program.
        radius: The grid's; the smallest with a gear for each strand if None.

    Returns:
        The programme and its threading.

    Raises:
        ValueError: If the program is not a row, or the grid has fewer gears
            than it has strands.
    """
    n = program.n_strands
    if program.start[:n] != tuple(range(n)) or any(
        not 0 <= swap.place < n - 1 for swap in program.swaps()
    ):
        raise ValueError(
            "A hexagonal machine takes a ring program that is a row: strands "
            "at places 0 to n - 1 in order, swaps between them, none across "
            "the seam."
        )
    if radius is None:
        radius = next(
            (r for r in range(MOST_RADIUS + 1) if len(hexagon_cells(r)) >= n),
            MOST_RADIUS,
        )
    line = snake_cells(radius)
    if n > len(line):
        raise ValueError(
            f"A grid of radius {radius} has {len(line)} gears, one a strand: "
            f"too few for {n} strands."
        )
    names = cell_names(radius)
    gears = list(names.values())
    placed = rotors(radius)
    between = {}
    for index, (_, a, _, b) in enumerate(placed):
        if b is not None:
            between[a, b] = between[b, a] = index
    cell = line[:n]
    gear = [names[c] for c in cell]
    # Each bobbin starts facing its neighbour along the line, and where it
    # faces is followed as its gear turns and rotors take it across.
    start = [
        _facing(cell[p], cell[p + 1] if p + 1 < n else cell[p - 1]) for p in range(n)
    ]
    facing = list(start)
    sign = {v: c for c, v in TURNS.items()}
    lines: list[str] = []

    def step(gear_turns: dict[str, int], rotor_turns: dict[int, int]) -> None:
        turned = "".join(sign[gear_turns.get(g, 0)] for g in gears)
        crossed = "".join(sign[rotor_turns.get(k, 0)] for k in range(len(placed)))
        lines.append(f"{turned} {SWITCH_MARK} {crossed}")

    def turn_to(wanted: dict[int, int]) -> None:
        """The places' gears turned, the shorter way, until each bobbin
        faces where it is wanted; all at once, a slot a step."""
        left = {}
        for p, d in wanted.items():
            slots = (d - facing[p]) % HEX_SLOTS
            left[p] = slots if slots <= HEX_SLOTS // 2 else slots - HEX_SLOTS
        while any(left.values()):
            turns = {}
            for p, slots in left.items():
                if slots:
                    way = 1 if slots > 0 else -1
                    turns[gear[p]] = way
                    facing[p] = (facing[p] + way) % HEX_SLOTS
                    left[p] -= way
            step(turns, {})

    for row in program.rows:
        wanted = {}
        rotor_turns = {}
        for swap in row:
            p, q = swap.place, swap.place + 1
            wanted[p], wanted[q] = _facing(cell[p], cell[q]), _facing(cell[q], cell[p])
            rotor_turns[between[gear[p], gear[q]]] = swap.sign * ROTOR_CROSSING
        turn_to(wanted)
        # Across, each bobbin waits in the other gear's notch, facing back
        # the way it came: where the other's was.
        step({}, rotor_turns)
    turn_to(dict(enumerate(start)))
    notch = {
        (g, rotor): index
        for index, (g, rotor, _, _) in enumerate(rotor_notches(radius))
    }
    facing_rotor = {}
    for name, a, k, b in placed:
        facing_rotor[a, k] = name
        if b is not None:
            facing_rotor[b, (k + HEX_SLOTS // 2) % HEX_SLOTS] = name
    threaded = tuple(notch[g, facing_rotor[g, d]] for g, d in zip(gear, start))
    return RoutedProgram(radius, tuple(lines), threaded)
