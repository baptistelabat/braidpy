# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Hexagonal braiding machines: six-slot gears on a grid, a programme
driving them, with or without a two-slot rotor at each switch."""

import math

import pytest

from braidpy import Braid
from braidpy.catalogs.machines import HEXAGONAL
from braidpy.making.hexagonal import (
    DIRECTIONS,
    HEX_SLOTS,
    cell_names,
    color_classes,
    hexagon_cells,
    rotor_notches,
    rotor_program,
    rotors,
)
from braidpy.making.horn_gear.hexagonal import (
    HexagonalMachine,
    hexagonal_grid,
    hexagonal_lace,
    hexagonal_switched,
)
from braidpy.making.horn_gear.jacquard import JacquardProgramError
from braidpy.making.horn_gear.layout import gear_radii
from braidpy.making.horn_gear.simulation import simulate
from braidpy.making.horn_gear.word import flat_word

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
    layout puts the two gears' circles cutting each other there, on both
    slots."""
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
        (["+...... | " + "+" * 30], False, "no switches"),
        (["+......|++"], True, "30 rotors"),
        (["+......|" + "a" * 30], True, "30 rotors"),
        # A1 and A2 are neighbours: without switches they fight.
        (["++....."], False, "fight"),
        # A1 and the rotor between it and A2 meet.
        (["+...... | +" + "." * 29], True, "fight"),
    ],
)
def test_a_programme_the_machine_cannot_run_is_refused_saying_why(
    program, switches, said
):
    with pytest.raises(JacquardProgramError, match=said):
        HexagonalMachine(1, program, switches)


def test_a_bobbin_goes_with_the_gear_that_turns():
    """Without switches, a notch's bobbin goes with whichever of its two
    gears turns, and stays put if neither does."""
    names = list(cell_names(1).values())  # A1 A2 B1 B2 B3 C1 C2
    _, connections = hexagonal_grid(1)
    contact = next(c for c in connections if {c.gear_a, c.gear_b} == {"A1", "A2"})
    at_a1 = next(
        (g, s)
        for g, s in (
            (contact.gear_a, contact.slot_a0),
            (contact.gear_b, contact.slot_b0),
        )
        if g == "A1"
    )
    turn_a1 = "".join("+" if n == "A1" else "." for n in names)
    turn_b3 = "".join("+" if n == "B3" else "." for n in names)
    assert HexagonalMachine(1, [turn_a1]).next_position(at_a1, 0)[0] == "A1"
    assert HexagonalMachine(1, [turn_b3]).next_position(at_a1, 0) == at_a1


@pytest.mark.parametrize(
    "radius, n_rotors, notches", [(1, 30, 42), (2, 72, 114), (3, 132, 222)]
)
def test_a_rotor_stands_at_each_switch(radius, n_rotors, notches):
    """A rotor between each two neighbours and on each slot of the edge:
    seven gears have thirty, as RWTH Aachen's and Herzog's machine; each
    notch is a gear's and a rotor's, two to a rotor between neighbours."""
    made, connections = hexagonal_grid(radius, switches=True)
    assert len(rotors(radius)) == n_rotors == len(made) - len(hexagon_cells(radius))
    assert len(connections) == len(rotor_notches(radius)) == notches
    between = sum(1 for _, _, _, other in rotors(radius) if other is not None)
    assert notches == 2 * between + (n_rotors - between)


def test_a_rotor_stands_between_its_gears_cutting_their_circles():
    """Drawn halfway between the two gears it meets, its circle and theirs
    overlap, as a lace machine's gears do."""
    machine = hexagonal_switched(1)
    layout = machine.preferred_layout()
    radii = gear_radii(machine)
    for name, first, _, other in rotors(1):
        if other is None:
            continue
        a, b, here = layout[first], layout[other], layout[name]
        assert here == pytest.approx(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
        assert math.dist(a, here) < radii[first] + radii[name]


def test_a_rotor_s_half_turn_takes_a_bobbin_across():
    """With switches neighbours turn together; a rotor's half turn takes the
    bobbin in its notch with one gear to its notch with the other."""
    names = list(cell_names(1).values())
    machine = HexagonalMachine(1, ["+" * len(names)], switches=True)
    rotor = machine.rotors[0]
    _, first, _, other = rotors(1)[0]
    at_first = next(
        (c.gear_a, c.slot_a0)
        for c in machine.connections
        if c.gear_b == rotor and c.gear_a == first
    )
    half_turn = "." * len(names) + " | +" + "." * (len(machine.rotors) - 1)
    turning = HexagonalMachine(1, [half_turn], switches=True)
    there = turning.next_position(at_first, 0)
    assert there[0] == rotor
    assert turning.neighbor_at_slot(*there, 1)[0] == other


@pytest.mark.parametrize("name", list(HEXAGONAL))
def test_every_cataloged_machine_runs_long_and_makes_a_braid(name):
    machine = HEXAGONAL[name].make().machine()
    carriers = machine.default_carriers()
    simulate(machine, LONG_RUN * machine.contact_period(), carriers)
    word = flat_word(machine, carriers=carriers, n_steps=machine.contact_period())
    assert not Braid(word, len(carriers)).is_trivial()


def test_the_rotor_programme_s_bobbins_travel_and_the_others_would_not():
    """Each bobbin the example programme threads crosses five gears or more;
    one in any other notch of a rotor between neighbours stays on its gear."""
    lines, threaded = rotor_program(2)
    other = {name: o for name, _, _, o in rotors(2)}
    between = [
        k
        for k, (_, rotor, _, _) in enumerate(rotor_notches(2))
        if other[rotor] is not None
    ]
    machine = HexagonalMachine(2, lines, True, between)
    carriers = machine.default_carriers()
    history = simulate(machine, LONG_RUN * machine.contact_period(), carriers)
    gears = set(machine.grid_gears)
    crossed: dict[int, set[str]] = {k: set() for k in carriers}
    for state in history:
        for carrier in state.carriers:
            gear = carrier.gear
            if gear not in gears:
                gear = machine.neighbor_at_slot(gear, carrier.slot, state.time)[0]
            crossed[carrier.carrier_id].add(gear)
    for k, notch in enumerate(between):
        assert (len(crossed[k]) >= 5) == (notch in threaded), notch


def test_braid_studio_draws_the_rotors_among_the_gears():
    """With switches, the machine Braid Studio draws has its thirty rotors,
    two-slot and smaller, beside its seven gears; without, none."""
    from braidpy.apps.web.machines import machine_geometry

    drawn = machine_geometry("hex_switched_7")["gears"]
    assert sorted(g["slots"] for g in drawn) == [2] * 30 + [6] * 7
    small = max(g["radius"] for g in drawn if g["slots"] == 2)
    assert small < min(g["radius"] for g in drawn if g["slots"] == 6)
    assert {g["slots"] for g in machine_geometry("hex_lace_7")["gears"]} == {6}


def test_a_hexagonal_braid_can_be_made_by_its_carriers():
    """Asked so, braidpy hands the page what it makes the braid from by its
    carriers, over the steps the page makes (tests/test_carried_js.py makes
    it); not asked, nothing."""
    from braidpy.apps.web import build
    from braidpy.apps.web._settings import Carried

    spec = {"source": "hexagonal", "name": "hex_lace_7", "cycles": 2}
    job = build({**spec, "settle": "carriers"}, tighten=False)["carriers"]
    assert len(job["eyes"]) == Carried.most_steps * job["substeps"] + 1
    assert len(job["eyes"][0]) == len(job["start"]) == 12
    assert "carriers" not in build(spec, tighten=False)


def test_routed_programmes_read_one_after_the_other():
    """Seen along the grid's rows, notches lie level, one behind the other,
    and bobbins passing level were read as crossing or not by a hair: two
    programmes run one after the other read as anything but the braids of
    each, one after the other.  Seen off the rows, they do."""
    from braidpy import Braid
    from braidpy.making.horn_gear import hexagonal_routed
    from braidpy.making.horn_gear.word import flat_word

    def made(gens, angle=None):
        machine = hexagonal_routed(Braid(gens, 14))
        word = flat_word(machine, n_steps=machine.steps_per_pass, angle=angle)
        return Braid(tuple(word), 14)

    both, first, then = (-10, -9, -5), (-10,), (-9, -5)
    assert made(both) == made(first) * made(then)
    assert made(both, 0.0) != made(first, 0.0) * made(then, 0.0)


@pytest.mark.parametrize(
    "gens, n",
    [((1,), 2), ((-1,), 2), ((1, 1, 1), 3), ((1, -2), 3), ((1, -2, 3, -1, 2), 4)],
)
def test_a_braid_routed_on_a_hexagonal_machine_is_made_by_it(gens, n):
    """Routed across the grid, a bobbin to a gear, the machine makes the
    braid it was routed from: the same braid, its strands in another row,
    proven; no two bobbins meet."""
    from braidpy import Braid
    from braidpy.conjugacy import are_conjugate
    from braidpy.making.horn_gear import hexagonal_routed
    from braidpy.making.horn_gear.simulation import simulate
    from braidpy.making.horn_gear.word import flat_word

    braid = Braid(gens, n)
    machine = hexagonal_routed(braid)
    assert machine.radius == 1 and machine.switches
    simulate(machine, machine.steps_per_pass, machine.default_carriers())
    made = Braid(tuple(flat_word(machine, n_steps=machine.steps_per_pass)), n)
    assert are_conjugate(made, braid)


@pytest.mark.parametrize("name", ["rectangular14", "rectangular20"])
def test_the_rectangular_braids_routed_make_their_pattern(name):
    """The rectangular braids, two tracks of seven and of ten, need more than
    one ring of carriers: routed on 19 and on 37 gears, the machine makes
    their pattern, as the ways of making a braid check it."""
    from braidpy import Braid
    from braidpy.braid_pattern import alike
    from braidpy.catalogs.braids import CATALOG
    from braidpy.making.horn_gear import hexagonal_routed
    from braidpy.making.horn_gear.simulation import simulate
    from braidpy.making.horn_gear.word import flat_word

    braid = CATALOG[name].make()
    machine = hexagonal_routed(braid)
    simulate(machine, machine.steps_per_pass, machine.default_carriers())
    made = Braid(
        tuple(flat_word(machine, n_steps=machine.steps_per_pass)), braid.n_strands
    )
    assert alike(made, braid)


def test_a_grid_too_small_for_the_strands_says_so():
    from itertools import pairwise

    from braidpy import Braid
    from braidpy.making.hexagonal import routed_program, snake_cells

    with pytest.raises(ValueError, match="too few for 8 strands"):
        routed_program(Braid((1,), 8), radius=1)
    line = snake_cells(2)
    assert len(line) == 19 and all(
        (b[0] - a[0], b[1] - a[1]) in {(1, 0), (-1, 0), (0, -1), (1, -1)}
        for a, b in pairwise(line)
    )


# A turn of the view too small to bring two notches level, in radians.
NUDGE = 0.01


@pytest.mark.parametrize("name", sorted(HEXAGONAL))
def test_a_hexagonal_machine_is_seen_off_its_grids_rows(name):
    """Seen along the grid's rows, notches lie level, one behind the other,
    and bobbins passing level are read as crossing or not by a hair: the
    view turned a hair either way reads another braid.  Seen from its own
    direction, off the rows, the braid is the same however it is nudged."""
    from braidpy.making.horn_gear.hexagonal import VIEW_ANGLE

    machine = HEXAGONAL[name].make().machine()
    n = len(machine.default_carriers())
    steps = machine.contact_period()

    def seen(angle):
        return Braid(tuple(flat_word(machine, n_steps=steps, angle=angle)), n)

    assert machine.view_angle == VIEW_ANGLE
    assert seen(None) == seen(VIEW_ANGLE - NUDGE) == seen(VIEW_ANGLE + NUDGE)
    assert not seen(-NUDGE) == seen(0.0) == seen(NUDGE)


def test_a_ring_program_routes_without_a_word():
    """routed_from_program is routed_program's own step, and refuses a program
    that is not a row (strands elsewhere, or across the seam)."""
    from braidpy.making.hexagonal import routed_from_program, routed_program
    from braidpy.making.ring_program import RingProgram, Swap, from_braid

    braid = Braid((1, -2, 3, 1, -2), 4)
    assert routed_from_program(from_braid(braid)) == routed_program(braid)
    # Strands begun from place 1, or going across the seam: not a row.
    with pytest.raises(ValueError, match="row"):
        routed_from_program(from_braid(braid, n_places=6, offset=1))
    seam = RingProgram(4, (0, 1, 2, 3), ((Swap(3, 1),),))
    with pytest.raises(ValueError, match="row"):
        routed_from_program(seam)
    # A row with empty places after it is still a row.
    spare = from_braid(braid, n_places=7)
    assert routed_from_program(spare) == routed_program(braid)
