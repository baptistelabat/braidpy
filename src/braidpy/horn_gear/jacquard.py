# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""
horn_gear/jacquard.py
=====================

Jacquard lace machine: a braiding machine whose gears are driven one by one
from a punched programme instead of being geared together.

An ordinary braiding machine turns every gear on every step, so its braid is
fixed by the wiring of the machine.  A Jacquard machine reads, at each step of
its programme, a **two-line binary mask** over the gears:

- the first line says which gears take a half turn **trigonometrically** (CCW),
- the second line says which take a half turn **clockwise**.

A gear's *direction* belongs to the gear and never changes; the mask only says
whether it is allowed to turn this step.

What makes this machine different is its geometry.  Its gear circles
**interpenetrate** rather than merely touching, and a slot is the notch cut
where two of them overlap — so a slot belongs to *both* gears at once, and a
bobbin sitting in one is swept out by whichever of the pair turns.  That is
what lets a gear turn while its neighbour stands still, which a machine of
tangent gears cannot do.

It also means two neighbouring gears must never turn together: they would both
reach for the bobbin in the notch they share.  Hence the two lines, driven one
after the other — neighbours alternate direction round a ring, so each line on
its own only ever turns gears that do not touch.  A programme that breaks this
is rejected when the machine is built.

Because the programme decides where every bobbin goes, a bobbin's path need
not come back on itself: there are no closed tracks here and no period, and
:func:`~braidpy.horn_gear.tracks.compute_tracks` and its relatives say so
rather than inventing one.  Thread the machine with :func:`notch_positions`
and simulate the programme instead.

Layout, drawing and collision detection are shared with any other machine and
need no special case: the only things that differ are how far each gear has
turned by a given step and where a bobbin goes next, both of which the base
class already asks itself through
:meth:`~braidpy.horn_gear.model.BraidingMachine.rotation` and
:meth:`~braidpy.horn_gear.model.BraidingMachine.next_position`.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from math import gcd, lcm
from typing import Optional

import networkx as nx

from .model import Axial, BraidingMachine, Connection, HornGear

# One line of a mask: a bit per gear, as "1011", (1, 0, 1, 1) or (True, ...).
MaskLine = str | Sequence[int | bool]

# One programmed step: (trigonometric line, clockwise line).
ProgramStep = tuple[MaskLine, MaskLine]


class JacquardProgramError(ValueError):
    """Raised when a programme cannot be run on this machine."""


def _parse_line(line: MaskLine, n_gears: int, where: str) -> tuple[bool, ...]:
    """Turn one mask line into a tuple of flags, one per gear."""
    if isinstance(line, str):
        stripped = line.strip().replace(" ", "")
        if any(ch not in "01" for ch in stripped):
            raise JacquardProgramError(
                f"{where}: mask line {line!r} may only contain 0 and 1."
            )
        bits: tuple[bool, ...] = tuple(ch == "1" for ch in stripped)
    else:
        bits = tuple(bool(b) for b in line)

    if len(bits) != n_gears:
        raise JacquardProgramError(
            f"{where}: mask line has {len(bits)} bits but the machine has "
            f"{n_gears} gears."
        )
    return bits


def notch_positions(machine: BraidingMachine) -> dict[int, tuple[str, int]]:
    """One bobbin in every notch — the usual way a lace machine is threaded.

    A notch is shared by the two gears whose circles cut it, so there is one
    bobbin position per contact, not per slot.  Filling them all is safe by
    construction: no two bobbins can land in the same notch.

    Args:
        machine: The machine to thread.

    Returns:
        Dict mapping carrier_id → (gear_name, slot), one entry per contact.
    """
    return {
        index: (conn.gear_a, conn.slot_a0)
        for index, conn in enumerate(machine.connections)
    }


#: One step of a programme, as :class:`ProgrammedMachine` runs it: the gears
#: that turn, each by a slot, +1 anticlockwise or −1 clockwise; and, for a
#: machine with switches, which gear takes the bobbin in each notch named
#: (by its contact's index), None for a machine without.
ProgramPhase = tuple[Mapping[str, int], Optional[Mapping[int, str]]]


class ProgrammedMachine(BraidingMachine):
    """A braiding machine whose gears are driven one by one, step by step,
    and whose bobbins sit in **notches**, each cut where two gears' circles
    meet, so that it belongs to both: the Jacquard lace machine
    (:class:`JacquardLaceMachine`) and the hexagonal machines
    (:mod:`~braidpy.horn_gear.hexagonal`).

    A step turns some of the gears a slot each, either way. A bobbin in a
    notch goes with one of its two gears: the one its notch's **switch**
    gives it to, on a machine with switches; on one without, whichever of
    the two turns. It ends the step on that gear's slot, carried round if
    the gear turns, held where it is if not. Without a switch two gears
    sharing a notch may not turn in one step: they would both reach for its
    bobbin. A bobbin in a slot of one gear only goes with that gear.

    Args:
        gears: The horn gears.
        connections: The notches, one per contact of two gears.
        phases: The programme, one :data:`ProgramPhase` a step.
        axials: Optional cords the braid forms around.
        threaded: The notches a bobbin is put in, by contact; every one if
            None.

    Raises:
        JacquardProgramError: If the programme is empty, names a gear or a
            notch the machine does not have, turns a gear by other than a
            slot, gives a notch's bobbin to a gear that does not cut it, or
            turns two gears that share a notch together with no switch set
            there to say which takes its bobbin.
    """

    #: The circles overlap, and a slot is the notch they cut between them.
    gears_interpenetrate: bool = True

    #: Bobbins go where the programme sends them, so their paths need not
    #: close and the machine has no tracks or period to compute.
    has_fixed_tracks: bool = False

    def __init__(
        self,
        gears: list[HornGear],
        connections: list[Connection],
        phases: Sequence[ProgramPhase],
        axials: Iterable[Axial] = (),
        threaded: Optional[Sequence[int]] = None,
    ) -> None:
        super().__init__(gears, connections, axials)
        #: The notches threaded, by contact; every one if None.
        self.threaded = None if threaded is None else tuple(threaded)
        if not phases:
            raise JacquardProgramError("A programmed machine needs a programme.")
        #: Each notch's contact by the two gears that cut it.
        self._notch = {
            frozenset((c.gear_a, c.gear_b)): k for k, c in enumerate(self.connections)
        }
        self._phases: list[dict[str, int]] = []
        self._switches: list[dict[int, str] | None] = []
        for index, (turns, switches) in enumerate(phases):
            turning = {name: int(turn) for name, turn in turns.items() if turn}
            for name, turn in turning.items():
                if name not in self.gears:
                    raise JacquardProgramError(f"step {index}: no gear {name!r}.")
                if turn not in (1, -1):
                    raise JacquardProgramError(
                        f"step {index}: gear {name!r} turns {turn} slots; a step "
                        "turns a gear one slot, either way."
                    )
            given = None if switches is None else dict(switches)
            for k, taker in (given or {}).items():
                if not 0 <= k < len(self.connections):
                    raise JacquardProgramError(f"step {index}: no notch {k}.")
                contact = self.connections[k]
                if taker not in (contact.gear_a, contact.gear_b):
                    raise JacquardProgramError(
                        f"step {index}: notch {k} is cut by {contact.gear_a!r} "
                        f"and {contact.gear_b!r}, not {taker!r}."
                    )
            for k, contact in enumerate(self.connections):
                a, b = contact.gear_a, contact.gear_b
                if a in turning and b in turning and k not in (given or {}):
                    raise JacquardProgramError(
                        f"step {index}: '{a}' and '{b}' turn together, but "
                        "they share a notch and would fight over the bobbin "
                        "in it"
                        + (
                            ""
                            if given is None
                            else ": its switch must say which takes it"
                        )
                        + "."
                    )
            self._phases.append(turning)
            self._switches.append(given)

        # Turns per gear over one pass, and after each step within it, so
        # rotation() is O(1) rather than a walk from t=0.
        names = list(self.gears)
        running = dict.fromkeys(names, 0)
        self._prefix: list[dict[str, int]] = [dict(running)]
        for turning in self._phases:
            for name, turn in turning.items():
                running[name] += turn
            self._prefix.append(dict(running))
        self._per_cycle = running

    # ── How the gears are driven ──────────────────────────────────────────

    def turning_gears(self, step: int) -> frozenset[str]:
        """Gears turning in the step running from ``step`` to ``step + 1``."""
        return frozenset(self._phases[step % len(self._phases)])

    def riding_position(
        self, pos: tuple[str, int], time: int, frac: float = 0.0
    ) -> tuple[str, int]:
        """Which gear carries a bobbin through this step — which may not be its own.

        A bobbin in a notch is carried by the gear it goes with, which is
        the one it *ends* the step on.  Drawing it on its own idle gear
        instead would leave it still for the whole step and then jump it
        across to the neighbour.  So it is :meth:`next_position`.
        """
        return self.next_position(pos, time)

    def default_carriers(self) -> dict[int, tuple[str, int]]:
        """Thread one bobbin into every notch, or into those threaded."""
        notches = notch_positions(self)
        if self.threaded is None:
            return notches
        return {k: notches[place] for k, place in enumerate(self.threaded)}

    def next_position(self, pos: tuple[str, int], time: int) -> tuple[str, int]:
        """Where a bobbin goes during the step from ``time`` to ``time + 1``.

        In a notch, the notch's contact read as it stands now, before any
        gear moves, the bobbin goes with its switch's gear or else the gear
        that turns, and ends on that gear's slot; in a slot of one gear, it
        stays on it.

        Args:
            pos: Current (gear_name, slot_index).
            time: Step being taken.

        Returns:
            The (gear_name, slot_index) the bobbin occupies afterwards.
        """
        gear_name, slot = pos
        neighbor = self.neighbor_at_slot(gear_name, slot, time)
        if neighbor is None:
            return pos
        turning = self._phases[time % len(self._phases)]
        switches = self._switches[time % len(self._phases)]
        taker = None
        if switches is not None:
            taker = switches.get(self._notch[frozenset((gear_name, neighbor[0]))])
        if taker is None:
            taker = neighbor[0] if neighbor[0] in turning else gear_name
        return pos if taker == gear_name else neighbor

    def rotation(self, gear_name: str, time: int) -> int:
        """Signed slots turned through after ``time`` simulation steps."""
        cycles, rest = divmod(time, len(self._phases))
        return cycles * self._per_cycle[gear_name] + self._prefix[rest][gear_name]

    def contact_period(self) -> int:
        """Steps until the programme restarts *and* every gear is back square.

        The programme repeats every ``steps_per_pass`` steps, but a gear only
        looks the same again once its accumulated turns are a whole number of
        revolutions, so the true period is a multiple of the programme length.
        """
        multiple = 1
        for name, gear in self.gears.items():
            net = self.rotation(name, self.steps_per_pass) % gear.n_slots
            if net:
                multiple = lcm(multiple, gear.n_slots // gcd(net, gear.n_slots))
        return multiple * self.steps_per_pass

    @property
    def steps_per_pass(self) -> int:
        """Simulation steps in one pass of the programme."""
        return len(self._phases)


class JacquardLaceMachine(ProgrammedMachine):
    """A braiding machine whose gears are driven individually by a programme.

    Args:
        gears: The horn gears.  Lace machines use 2-slot gears, but any slot
            count works.
        connections: Contacts between gears, as for any machine.
        program: One entry per programmed step, each a
            ``(trigonometric_line, clockwise_line)`` pair.  A line is a bit per
            gear, in the order the gears were given — ``"1010"``, ``(1, 0, 1, 0)``
            or a tuple of bools.
        axials: Optional cords the braid forms around.

    Raises:
        JacquardProgramError: If the programme is empty, a line is the wrong
            length, a line enables a gear that turns the other way, or a line
            turns two neighbouring gears at once.
    """

    def __init__(
        self,
        gears: list[HornGear],
        connections: list[Connection],
        program: Sequence[ProgramStep],
        axials: Iterable[Axial] = (),
        threaded: Optional[Sequence[int]] = None,
    ) -> None:
        if not program:
            raise JacquardProgramError("A Jacquard machine needs a programme.")
        # The gears and their contacts first, for the checks below.
        BraidingMachine.__init__(self, gears, connections, axials)
        names = list(self.gears)
        self.program: list[tuple[tuple[bool, ...], tuple[bool, ...]]] = []
        phases: list[ProgramPhase] = []

        for index, entry in enumerate(program):
            if len(entry) != 2:
                raise JacquardProgramError(
                    f"step {index}: expected a (trigonometric, clockwise) pair, "
                    f"got {len(entry)} lines."
                )
            ccw = _parse_line(entry[0], len(names), f"step {index} trigonometric")
            cw = _parse_line(entry[1], len(names), f"step {index} clockwise")

            # A gear turns the way it is built to turn; a line may only enable
            # the gears that already turn that way.
            for line, wanted, label in (
                (ccw, 1, "trigonometric"),
                (cw, -1, "clockwise"),
            ):
                for name, on in zip(names, line):
                    if on and self.gears[name].direction != wanted:
                        raise JacquardProgramError(
                            f"step {index}: the {label} line enables gear "
                            f"'{name}', which turns the other way."
                        )

            self.program.append((ccw, cw))
            # The two lines are driven one after the other, so each is a phase
            # of its own.  Within a phase no two enabled gears may touch, or
            # they would fight over the notch they share.
            for line, label in ((ccw, "trigonometric"), (cw, "clockwise")):
                enabled = frozenset(n for n, on in zip(names, line) if on)
                for a, b in self.graph.edges():
                    if a in enabled and b in enabled:
                        raise JacquardProgramError(
                            f"step {index}: the {label} line turns '{a}' and "
                            f"'{b}' together, but they share a notch and would "
                            f"fight over the bobbin in it."
                        )
                turns = {n: self.gears[n].direction for n in enabled}
                phases.append((turns, None))

        super().__init__(gears, connections, phases, axials, threaded)

    # ── How the gears are driven ──────────────────────────────────────────

    def program_rows(self) -> list[tuple[str, tuple[bool, ...]]]:
        """The programme as punchcard rows, two per punched step."""
        rows: list[tuple[str, tuple[bool, ...]]] = []
        for ccw, cw in self.program:
            rows.append(("trigonometric", ccw))
            rows.append(("clockwise", cw))
        return rows

    def preferred_layout(
        self, scale: float = 1.0
    ) -> dict[str, tuple[float, float]] | None:
        """Place a ring so every notch lands exactly on a slot.

        The generic layout sets gear circles *tangent*, which is right for a
        braiding machine but wrong here: these circles have to overlap for
        there to be a notch at all.  For a ring of ``n`` gears of 2 slots the
        geometry is forced, and worth deriving rather than approximating.

        A gear's two notches are cut where its circle crosses each neighbour's,
        and being 2-slot they must come out diametrically opposite — so the
        gear's centre is the midpoint of the two notches.  Putting the centres
        on a circle of radius ``R`` and working that condition through gives::

            r = R * tan(pi / n)

        which is larger than the ``R * sin(pi / n)`` half-spacing that would
        make them touch, so the circles interpenetrate exactly as they should.

        Returns None — deferring to the generic layout — for anything that is
        not a ring of equal 2-slot gears.

        Args:
            scale: Overall scale factor for gear radii.

        Returns:
            Gear name → (x, y), or None.
        """
        from .layout import _gear_radius

        n = len(self.gears)
        if n < 3 or any(gear.n_slots != 2 for gear in self.gears.values()):
            return None
        if any(degree != 2 for _, degree in self.graph.degree()):
            return None

        cycles = nx.cycle_basis(self.graph)
        if len(cycles) != 1 or len(cycles[0]) != n:
            return None

        radius = _gear_radius(2, scale)
        ring_radius = radius / math.tan(math.pi / n)
        return {
            name: (
                ring_radius * math.cos(2 * math.pi * i / n),
                ring_radius * math.sin(2 * math.pi * i / n),
            )
            for i, name in enumerate(cycles[0])
        }


def jacquard_lace_ring(
    n_gears: int = 6,
    program: Optional[Sequence[ProgramStep]] = None,
    n_slots: int = 2,
    threaded: Optional[Sequence[int]] = None,
) -> JacquardLaceMachine:
    """A tubular Jacquard lace machine: 2-slot gears in a ring.

    Layout::

        [A] - [B] - [C] - [D] - [E] - [F] - back to [A]

    Each gear carries two slots, one at each of its two contacts, so a half
    turn swaps which neighbour each of its carriers faces.  Gears alternate
    direction round the ring, which is why ``n_gears`` must be even — meshing
    gears have to turn opposite ways.

    With no programme given, every gear is enabled on every step, which drives
    the machine exactly like an ordinary tubular braider and is the useful
    baseline to compare a real programme against.

    Args:
        n_gears: Number of gears in the ring; must be even and at least 4.
        program: Punched steps; defaults to one step with everything enabled.
        n_slots: Slots per gear.  Lace machines use 2.
        threaded: The notches a bobbin is put in, notch ``k`` between gears
            ``k`` and ``k + 1``; every notch if None.

    Returns:
        JacquardLaceMachine for a ring of gears.

    Raises:
        ValueError: If ``n_gears`` is odd or smaller than 4.
    """
    if n_gears < 4 or n_gears % 2:
        raise ValueError(
            f"A ring needs an even number of at least 4 gears, got {n_gears}. "
            "Neighbouring gears mesh, so they must turn opposite ways."
        )

    from braidpy.making.lace import gear_name

    names = [gear_name(i) for i in range(n_gears)]
    gears = [
        HornGear(name, n_slots, direction=+1 if i % 2 == 0 else -1)
        for i, name in enumerate(names)
    ]
    # Slot 0 of each gear faces the next gear round the ring, slot 1 the previous.
    connections = [
        Connection(
            names[i],
            names[(i + 1) % n_gears],
            slot_a0=0,
            slot_b0=n_slots - 1,
            name=f"{names[i]}-{names[(i + 1) % n_gears]}",
        )
        for i in range(n_gears)
    ]

    if program is None:
        # Every gear enabled: the trigonometric line drives the CCW gears and
        # the clockwise line the CW ones.  Neighbours alternate direction, so
        # neither line ever turns two touching gears together.
        ccw = "".join("1" if i % 2 == 0 else "0" for i in range(n_gears))
        cw = "".join("0" if i % 2 == 0 else "1" for i in range(n_gears))
        program = [(ccw, cw)]

    return JacquardLaceMachine(gears, connections, program, threaded=threaded)
