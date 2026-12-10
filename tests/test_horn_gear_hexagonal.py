# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Hexagonal braiding machines: six-slot gears on a grid, a programme
driving them, with or without switches."""

import math

import pytest

from braidpy import Braid
from braidpy.horn_gear.hexagonal import (
    HexagonalMachine,
    hexagonal_grid,
    hexagonal_lace,
    hexagonal_switched,
)
from braidpy.horn_gear.jacquard import JacquardProgramError
from braidpy.horn_gear.simulation import CollisionError, simulate
from braidpy.horn_gear.word import flat_word
from braidpy.machine_catalog import HEXAGONAL
from braidpy.making.hexagonal import (
    DIRECTIONS,
    HEX_SLOTS,
    cell_names,
    color_classes,
    hexagon_cells,
    switch_classes,
)

# Passes of the programme a machine is run for to be sure no two bobbins
# meet: its gears come back square in a few steps, its bobbins much later.
LONG_RUN = 60


@pytest.mark.parametrize("radius, gears, notches", [(0, 1, 0), (1, 7, 12), (2, 19, 42)])
def test_a_hexagon_has_its_gears_and_a_notch_between_each_two_neighbors(
    radius, gears, notches
):
    made, connections = hexagonal_grid(radius)
    assert len(made) == gears == len(hexagon_cells(radius))
    assert len(connections) == notches
    assert all(g.n_slots == HEX_SLOTS for g in made)
    assert list(cell_names(1).values()) == ["A1", "A2", "B1", "B2", "B3", "C1", "C2"]


def test_slot_k_faces_the_neighbor_in_direction_k_across_the_notch():
    """A notch is slot k of one gear and slot k + 3 of its neighbour, and the
    layout puts the two gears' circles touching there, on both slots."""
    machine = hexagonal_lace(2)
    layout = machine.preferred_layout()
    radius = math.dist(layout["A1"], layout["A2"]) / 2
    for contact in machine.connections:
        assert contact.slot_b0 == contact.slot_a0 + HEX_SLOTS // 2
        a, b = layout[contact.gear_a], layout[contact.gear_b]
        assert math.dist(a, b) == pytest.approx(2 * radius)
        angle = machine.slot_angle(contact.gear_a, contact.slot_a0)
        notch = (a[0] + radius * math.cos(angle), a[1] + radius * math.sin(angle))
        assert notch == pytest.approx(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    assert len(DIRECTIONS) == HEX_SLOTS


def test_no_two_neighbors_share_a_color_class():
    machine = hexagonal_lace(2)
    klass = {n: i for i, c in enumerate(color_classes(2)) for n in c}
    assert all(klass[c.gear_a] != klass[c.gear_b] for c in machine.connections)


@pytest.mark.parametrize("make", [hexagonal_lace, hexagonal_switched])
def test_a_programme_is_written_and_read_back(make):
    machine = make()
    again = HexagonalMachine(
        machine.radius, machine.program_text(), machine.switches, machine.threaded
    )
    assert again.program_text() == machine.program_text()
    assert again.default_carriers() == machine.default_carriers()


@pytest.mark.parametrize(
    "program, switches, said",
    [
        (["+.."], False, "7 gears"),
        (["+..x..."], False, "7 gears"),
        (["+...... | " + "a" * 12], False, "no switches"),
        (["+......|ab"], True, "12 notches"),
        # A1 and A2 are neighbours: without a switch they fight.
        (["++....."], False, "fight"),
        (["++....."], True, "switch must say"),
    ],
)
def test_a_programme_the_machine_cannot_run_is_refused_saying_why(
    program, switches, said
):
    with pytest.raises(JacquardProgramError, match=said):
        HexagonalMachine(1, program, switches)


def test_a_bobbin_goes_with_the_gear_that_turns_or_its_switch_s():
    """Without a switch, the notch's bobbin goes with whichever gear turns;
    with one, with the switch's gear, carried if it turns, held if not."""
    names = list(cell_names(1).values())  # A1 A2 B1 B2 B3 C1 C2
    _, connections = hexagonal_grid(1)
    k = next(
        i for i, c in enumerate(connections) if {c.gear_a, c.gear_b} == {"A1", "A2"}
    )
    contact = connections[k]
    at_a, at_b = (contact.gear_a, contact.slot_a0), (contact.gear_b, contact.slot_b0)
    turn_a1 = "".join("+" if n == "A1" else "." for n in names)
    plain = HexagonalMachine(1, [turn_a1])
    assert plain.next_position(at_b, 0) == (
        "A1",
        at_a[1] if at_a[0] == "A1" else at_b[1],
    )
    # A switch giving the bobbin to the idle A2 holds it there.
    marks = "".join(
        ("b" if contact.gear_b == "A2" else "a") if i == k else "." for i in range(12)
    )
    held = HexagonalMachine(1, [f"{turn_a1} | {marks}"], switches=True)
    a2 = at_b if at_b[0] == "A2" else at_a
    a1 = at_a if at_a[0] == "A1" else at_b
    assert held.next_position(a1, 0) == a2
    assert held.next_position(a2, 0) == a2


@pytest.mark.parametrize("name", list(HEXAGONAL))
def test_every_cataloged_machine_runs_long_and_makes_a_braid(name):
    machine = HEXAGONAL[name].make().machine()
    carriers = machine.default_carriers()
    simulate(machine, LONG_RUN * machine.contact_period(), carriers)
    word = flat_word(machine, carriers=carriers, n_steps=machine.contact_period())
    assert not Braid(word, len(carriers)).is_trivial()


def test_the_switches_route_the_bobbins_on_19_gears():
    """Set the other way in any one step, two bobbins come to one notch."""
    lines, threaded = switch_classes(2)
    for step in range(len(lines)):
        flipped = list(lines)
        turns, _, marks = flipped[step].partition("|")
        flipped[step] = turns + "|" + marks.translate(str.maketrans("ab", "ba"))
        machine = HexagonalMachine(2, flipped, True, threaded)
        with pytest.raises(CollisionError):
            simulate(
                machine, LONG_RUN * machine.contact_period(), machine.default_carriers()
            )


def test_braid_studio_makes_a_hexagonal_braid_by_its_carriers_when_asked():
    """Asked to settle it by its carriers, the page is handed what it needs
    to make the braid so, as for any machine's; otherwise not, and it is
    tightened as laid."""
    from braidpy.web import build

    spec = {"source": "hexagonal", "name": "hex_lace_7", "cycles": 1}
    assert "carriers" not in build({**spec, "settle": "sideways"}, tighten=False)
    made = build({**spec, "settle": "carriers"}, tighten=False)
    assert len(made["carriers"]["start"]) == len(made["strands"]) == 12
