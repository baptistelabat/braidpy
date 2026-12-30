# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid as a punchcard for the Jacquard lace machine.

braidpy's lace machine (:func:`~braidpy.making.horn_gear.jacquard.jacquard_lace_ring`)
is a ring of 2-slot gears.  A bobbin sits in a **notch**, cut where two
neighbouring gears overlap — notch ``k`` between gears ``k`` and ``k + 1`` —
and a gear's half turn swaps the bobbins of its two notches: gear ``g``,
notches ``g - 1`` and ``g``.  The notches are a ring of places, and a half
turn a swap of neighbours (:class:`~braidpy.making.ring_program.RingProgram`).

A gear always turns the same way, and neighbours turn opposite ways, so
which bobbin passes over is fixed by where the crossing is made: a gear
turning anticlockwise (an even one) makes a positive crossing, one turning
clockwise a negative one.  A braid word does not care: its crossings may
come with any signs, anywhere.  So the ring has notches to spare, and
before each crossing its two strands are brought, through the empty
notches between and beside them, to two notches whose gear turns the way
of the crossing's sign, crossing nobody; only those two move, and only if
they must.  Where both are hemmed in, the strands beside are pushed along
towards the nearest empty notch.  The strands keep their order and keep off
the ring's seam, as the strands of a word do (:mod:`braidpy.making.ring_program`);
and they end in the notches they began in, since a punchcard is run round
and round.

Spare notches cost gears but save steps: with one, every strand between a
pair and the spare notch must move for each sign that does not suit; with
one beside each strand, only the pair does.  Where the strands begin
matters as much: begun a notch along, the plait's crossings all fall on
gears of their signs.  So the strands are tried packed together from every
notch, spread a notch apart and spread evenly (:func:`~braidpy.making.lace_search._starts`), on as many
gears as are given or on each number from the fewest to
``MOST_GEARS_PER_STRAND`` a strand; then searched, a few hundred tries
seeded: the crossings in other orders where they commute
(:func:`~braidpy.making.lace_search._reordered`), the strands begun anywhere, a crossing at times at
the next nearest gear of its sign.  The card of fewest steps is kept, of
fewest gears if two tie.  A word shortened first
(:meth:`braidpy.braid.Braid.shortened`) has fewer crossings to make, and so
fewer moves: Braid Studio shortens it so.

A step of the card is two lines over the gears, as the machine reads it:
the gears to turn anticlockwise, then those to turn clockwise.  The swaps
of a ring program's row share no notch, so their gears never touch, and a
row is a step: each swap is made in the first step after the last that
used either of its notches, so that moves of strands apart are made at
once.

:func:`lace_braid` reads the braid back off the machine: the punchcard is
run (:func:`~braidpy.making.horn_gear.simulation.simulate`), after each step each
bobbin is found in its notch, and each gear that turned swapped the two —
the machine's own motion, with each crossing the sign of the gear's turn.
"""

from __future__ import annotations

import math
import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from braidpy.braid import Braid
from braidpy.making.ring_program import RingProgram, Swap

Position = tuple[str, int]

__all__ = [
    "CARD_SEARCH",
    "CONJUGATE_SEARCH",
    "MOST_GEARS_PER_STRAND",
    "CardSearch",
    "ConjugateSearch",
    "LaceCard",
    "card_conjugate",
    "card_from_program",
    "card_names",
    "gear_name",
    "gear_number",
    "lace_braid",
    "punchcard_text",
    "read_card",
    "repeat_floor",
    "ring_braid",
    "step_floor",
]

# Letters to name gears with, A to Z (gear_name), and how a card by gear
# names writes a step that turns no gear (card_names).
LETTERS = 26
STILL = "-"
# The most gears a card is tried on, for each strand: a notch spare beside
# every strand, so that only a crossing's two strands ever move.
MOST_GEARS_PER_STRAND = 2
# The fewest gears a lace ring has: two pairs, each turning its own way.
FEWEST_GEARS = 4


@dataclass(frozen=True)
class CardSearch:
    """How :func:`~braidpy.making.lace_search.lace_card` searches for a card of fewer steps: first each
    way of beginning the strands on each number of gears, then tries of
    the crossings in other orders, the strands begun anywhere, a crossing
    at times at the next nearest gear of its sign.  Seeded, so that a braid
    always has the same card.

    Args:
        tried_crossings: Crossings made at most in trying each way of
            beginning the strands: every so many ways, if they are more.
        runs: Tries at most, after.
        crossings: Crossings made at most in those tries: together, a
            second or two in a browser.
        gears: How many numbers of gears are tried, those of the best cards
            found before.
        reordered: How often a try takes the crossings in another order.
        anywhere: How often a try begins the strands anywhere.
        next_nearest: How often a crossing goes to the next nearest gear of
            its sign.
        seed: The tries' seed.
    """

    tried_crossings: int = 100_000
    runs: int = 300
    crossings: int = 30_000
    gears: int = 3
    reordered: float = 0.7
    anywhere: float = 0.3
    next_nearest: float = 0.2
    seed: int = 0


@dataclass(frozen=True)
class ConjugateSearch:
    """How :func:`card_conjugate` searches for a conjugate of fewer steps:
    rewrites tried, each kept if it lowers the floor a repeat, or now and
    then if it raises it, the more rarely as the search cools.  Seeded.

    Args:
        tries: Rewrites tried at most, a hundredth of a second each on the
            book's sinnets.
        crossings: Crossings counted at most, each try counting three
            times the word's: a second or two in a browser.
        warm: The temperature it begins at, in steps of the floor.
        cooling: What the temperature is multiplied by, each try.
        cold: The temperature it cools to, and no further.
        seed: The tries' seed.
    """

    tries: int = 3000
    crossings: int = 300_000
    warm: float = 1.0
    cooling: float = 0.999
    cold: float = 0.05
    seed: int = 0


# The searches as Braid Studio makes them.
CARD_SEARCH = CardSearch()
CONJUGATE_SEARCH = ConjugateSearch()


@dataclass(frozen=True)
class LaceCard:
    """A punchcard for the lace machine, and how to thread it.

    Args:
        n_gears: Gears round the ring.
        steps: Per step, the two lines of the card: per gear, whether it
            turns anticlockwise, then whether it turns clockwise.
        bobbins: The strand in each notch to begin with, or None.
        program: The same as a ring program, places being notches.
    """

    n_gears: int
    steps: tuple[tuple[tuple[bool, ...], tuple[bool, ...]], ...]
    bobbins: tuple[int | None, ...]
    program: RingProgram

    def machine(self):
        """The lace machine, its gears driven by this card.

        Returns:
            A :class:`~braidpy.making.horn_gear.jacquard.JacquardLaceMachine`.
        """
        from braidpy.making.horn_gear.jacquard import jacquard_lace_ring

        return jacquard_lace_ring(
            self.n_gears, list(self.steps), threaded=self.threaded()
        )

    def threaded(self) -> list[int]:
        """The notches threaded, strand after strand."""
        where = {k: place for place, k in enumerate(self.bobbins) if k is not None}
        return [where[k] for k in sorted(where)]

    def threading(self) -> dict[int, tuple[str, int]]:
        """Where each strand's bobbin goes, as the machine numbers its slots.

        Returns:
            Strand → (gear, slot) of its notch.
        """
        from braidpy.making.horn_gear.jacquard import notch_positions

        notches = notch_positions(self.machine())
        return {
            k: notches[place] for place, k in enumerate(self.bobbins) if k is not None
        }

    def notches(self) -> list[str]:
        """The notches to put a bobbin in, named by the two gears that cut
        each — "A-B" — as the lace ring names its contacts; worked out
        without building the machine, which needs networkx.

        Returns:
            The notches threaded, strand after strand.
        """
        where = {k: place for place, k in enumerate(self.bobbins) if k is not None}
        return [
            f"{gear_name(where[k])}-{gear_name((where[k] + 1) % self.n_gears)}"
            for k in sorted(where)
        ]

    def text(self) -> str:
        """The card as it is punched: see :func:`punchcard_text`."""
        return punchcard_text(self.steps)

    def spec(self, cycles: int = 1) -> dict[str, Any]:
        """The card as Braid Studio makes your own lace machine
        (:func:`braidpy.apps.web.build`): its gears, the card as typed and the
        bobbins in their notches.

        Args:
            cycles: Passes of the card.

        Returns:
            The description, as the page writes it in its address.
        """
        return {
            "source": "lace",
            "name": "custom",
            "n_gears": self.n_gears,
            "card": card_names(self.steps),
            "carriers": " ".join(self.notches()),
            "cycles": cycles,
        }


def card_digits(steps: Sequence[tuple[Sequence[bool], Sequence[bool]]]) -> str:
    """A lace machine's card as it is typed into Braid Studio: a step a line,
    the gears turning anticlockwise, then those turning clockwise, a 0 or 1 a
    gear.

    Args:
        steps: Per step, whether each gear turns anticlockwise, then
            clockwise.

    Returns:
        The card.
    """
    return "\n".join(
        " ".join("".join("1" if on else "0" for on in line) for line in step)
        for step in steps
    )


def gear_name(gear: int) -> str:
    """A lace ring's gear by name, as its card and its notches name it: A
    to Z, then AA, AB… as a spreadsheet names its columns.

    Args:
        gear: The gear, from 0.

    Returns:
        Its name.
    """
    name = ""
    gear += 1
    while gear:
        gear, letter = divmod(gear - 1, LETTERS)
        name = chr(ord("A") + letter) + name
    return name


def gear_number(name: str) -> int:
    """The gear a name names (:func:`gear_name`), from 0, whatever its case.

    Args:
        name: The name.

    Returns:
        The gear.

    Raises:
        ValueError: If the name is not letters.
    """
    if not re.fullmatch(r"[A-Za-z]+", name):
        raise ValueError(f"{name!r} is not a gear: gears are named A, B… Z, AA, AB…")
    gear = 0
    for letter in name.upper():
        gear = gear * LETTERS + ord(letter) - ord("A") + 1
    return gear - 1


def card_names(steps: Sequence[tuple[Sequence[bool], Sequence[bool]]]) -> str:
    """A lace machine's card by the gears each step turns, as a link writes
    it and Braid Studio takes it: a step after another, ``/`` between, its
    gears by name, ``-`` for none.  A gear always turns its own way, so the
    names say which line of the step each is on: A, C, E… anticlockwise,
    first; B, D, F… clockwise, after.  Far shorter than its digits
    (:func:`card_digits`), mostly 0.

    Args:
        steps: Per step, whether each gear turns anticlockwise, then
            clockwise.

    Returns:
        The card.
    """
    return " / ".join(
        " ".join(gear_name(g) for g in range(len(ccw)) if ccw[g] or cw[g]) or STILL
        for ccw, cw in steps
    )


def read_card(
    text: str, n_gears: int
) -> list[tuple[tuple[bool, ...], tuple[bool, ...]]]:
    """A card as it is typed: by the gears each step turns
    (:func:`card_names`), or as digits (:func:`card_digits`), groups of 0
    and 1, a digit a gear, taken two by two — the gears turning
    anticlockwise, then clockwise — however the steps are laid out on lines.

    Args:
        text: The card.
        n_gears: Gears round the ring.

    Returns:
        Per step, whether each gear turns anticlockwise, then clockwise.

    Raises:
        ValueError: If a group is not of 0 and 1, a digit a gear, or the
            groups do not make whole steps; or a gear named is not on the
            ring.
    """
    groups = re.findall(r"\S+", text)
    if groups and not all(re.fullmatch(r"[01]+", group) for group in groups):
        return _read_names(text, n_gears)
    for group in groups:
        if len(group) != n_gears:
            raise ValueError(
                f"{group!r} has {len(group)} digits: give one for each of the "
                f"{n_gears} gears."
            )
    if not groups:
        raise ValueError(
            "Give the card: per step, the gears turning anticlockwise, then clockwise."
        )
    if len(groups) % 2:
        raise ValueError(
            "A step is two groups: the gears turning anticlockwise, then those "
            "turning clockwise."
        )
    return [
        (tuple(c == "1" for c in groups[k]), tuple(c == "1" for c in groups[k + 1]))
        for k in range(0, len(groups), 2)
    ]


def _read_names(
    text: str, n_gears: int
) -> list[tuple[tuple[bool, ...], tuple[bool, ...]]]:
    """A card by the gears each step turns (:func:`read_card`)."""
    steps = []
    for step in text.strip().strip("/").split("/"):
        turning = set()
        for name in step.split():
            if name == STILL:
                continue
            gear = gear_number(name)
            if gear >= n_gears:
                raise ValueError(f"No gear {name} on a ring of {n_gears} gears.")
            turning.add(gear)
        steps.append(
            (
                tuple(g in turning and g % 2 == 0 for g in range(n_gears)),
                tuple(g in turning and g % 2 == 1 for g in range(n_gears)),
            )
        )
    return steps


def punchcard_text(steps: Sequence[tuple[Sequence[bool], Sequence[bool]]]) -> str:
    """A lace machine's card as it is punched and as the machine's animation
    draws it (:func:`~braidpy.making.horn_gear.visualization.animate`): a column
    per gear, ● punched and ○ not, two lines per step read downwards — the
    anticlockwise line ↺, then the clockwise line ↻, half a punch to its
    right, as it is driven half a step later.

    Args:
        steps: Per step, whether each gear turns anticlockwise, then
            clockwise.

    Returns:
        The card, the gears named along the top (:func:`gear_name`), a
        column as wide as the longest name: AA and on, past 26 gears.
    """
    n_gears = len(steps[0][0])
    names = [gear_name(g) for g in range(n_gears)]
    column = max(map(len, names))
    width = len(str(len(steps) - 1))
    # The clockwise line half a column to the right.
    half = " " * ((column + 1) // 2)

    def row(marks: Sequence[str]) -> str:
        return " ".join(mark.ljust(column) for mark in marks).rstrip()

    def punched(line: Sequence[bool]) -> str:
        return row(["●" if on else "○" for on in line])

    lines = [f"{'':>{width}}    {row(names)}"]
    for number, (ccw, cw) in enumerate(steps):
        lines.append(f"{number:>{width}} ↺  {punched(ccw)}")
        lines.append(f"{'':>{width}} ↻  {half}{punched(cw)}")
    return "\n".join(lines)


def _gear_sign(gear: int) -> int:
    """The sign of the crossings a gear makes: + anticlockwise (even)."""
    return 1 if gear % 2 == 0 else -1


def _tries(most: int, crossings: int, per_try: int) -> int:
    """How many tries a search makes: at most ``most``, and no more than
    ``crossings`` made or counted in all, ``per_try`` in each."""
    return min(most, crossings // max(1, per_try))


def card_from_program(program: RingProgram) -> LaceCard:
    """A ring program as a lace machine's punchcard, without a braid word
    between: the step back from :func:`card_program`.  A row of swaps is a
    step, each swap the turn of the gear between its two notches.

    A gear turns one way only (:func:`card_program`), so the program must
    already ask for it: a swap of two strands has the sign of the gear it
    falls on, + at an even one, - at an odd.  A swap with an empty place
    crosses nothing and may have either.  A program that asks otherwise
    needs its strands routed through the empty notches first, which is what
    :func:`~braidpy.making.lace_search.lace_card` searches for, from the braid.

    Args:
        program: The ring program, its places the notches.

    Returns:
        The card, its strands threaded where the program starts them.

    Raises:
        ValueError: If the gears are odd in number or fewer than
            ``FEWEST_GEARS``, or a swap of two strands has the sign of the
            other kind of gear.
    """
    gears = program.n_places
    if gears < FEWEST_GEARS or gears % 2:
        raise ValueError(
            f"A lace ring needs an even number of at least {FEWEST_GEARS} "
            f"gears: the program has {gears} places."
        )
    held = list(program.start)
    for number, row in enumerate(program.rows):
        for swap in row:
            right = (swap.place + 1) % gears
            gear = right
            if (
                held[swap.place] is not None
                and held[right] is not None
                and swap.sign != _gear_sign(gear)
            ):
                way = "anticlockwise" if _gear_sign(gear) > 0 else "clockwise"
                raise ValueError(
                    f"Row {number}: the swap of places {swap.place} and "
                    f"{right} is on gear {gear_name(gear)}, which turns "
                    f"{way}: a sign of {_gear_sign(gear):+d}, not "
                    f"{swap.sign:+d}."
                )
            held[swap.place], held[right] = held[right], held[swap.place]
    steps = []
    for row in program.rows or ((),):
        turning = {(swap.place + 1) % gears for swap in row}
        steps.append(
            (
                tuple(g in turning and g % 2 == 0 for g in range(gears)),
                tuple(g in turning and g % 2 == 1 for g in range(gears)),
            )
        )
    return LaceCard(gears, tuple(steps), program.start, program)


def card_program(
    n_gears: int,
    steps: Sequence[tuple[Sequence[bool], Sequence[bool]]],
    threaded: Optional[Sequence[int]] = None,
) -> RingProgram:
    """A punchcard run on its ring, as neighbours swapping places: what the
    machine does, worked out without building it.

    Gear ``g`` turning swaps the bobbins of notches ``g - 1`` and ``g``, the
    crossing the sign of its turn: + anticlockwise (an even gear), - clockwise
    (an odd one).  A step's anticlockwise line turns first, then its
    clockwise line, as the machine reads them: a row each.

    Args:
        n_gears: Gears round the ring.
        steps: Per step, whether each gear turns anticlockwise, then
            clockwise.
        threaded: The notch of each strand's bobbin, strand after strand;
            every notch if None.

    Returns:
        The ring program, notches being its places.

    Raises:
        ValueError: If a gear is asked to turn the way it does not.
    """
    if threaded is None:
        threaded = range(n_gears)
    start: list[int | None] = [None] * n_gears
    for k, notch in enumerate(threaded):
        start[notch] = k
    rows: list[tuple[Swap, ...]] = []
    for number, step in enumerate(steps):
        for line, parity in zip(step, (0, 1)):
            turning = [g for g, on in enumerate(line) if on]
            wrong = [g for g in turning if g % 2 != parity]
            if wrong:
                way = "anticlockwise" if parity == 0 else "clockwise"
                raise ValueError(
                    f"Step {number}: gears {wrong} cannot turn {way}; "
                    "A, C, E... turn anticlockwise, B, D, F... clockwise."
                )
            rows.append(tuple(Swap((g - 1) % n_gears, _gear_sign(g)) for g in turning))
    return RingProgram(n_gears, tuple(start), tuple(rows))


def _finishes(word: Sequence[int], n_strands: int) -> list[int]:
    """The earliest step each crossing of a word can be made at on a lace
    ring (:func:`step_floor`)."""
    order = list(range(n_strands))
    last: list[int | None] = [None] * n_strands
    went = [0] * n_strands
    finish = [0] * len(word)
    for k, g in enumerate(word):
        i = abs(g) - 1
        earliest = 0
        for strand, way in ((order[i], 1), (order[i + 1], -1)):
            j = last[strand]
            if j is not None:
                # The same way again, with the same sign: a notch to move.
                again = went[strand] == way and (word[j] > 0) == (g > 0)
                earliest = max(earliest, finish[j] + again)
        finish[k] = earliest + 1
        for strand, way in ((order[i], 1), (order[i + 1], -1)):
            last[strand], went[strand] = k, way
        order[i], order[i + 1] = order[i + 1], order[i]
    return finish


def step_floor(word: Sequence[int], n_strands: int) -> int:
    """The fewest steps any card for a word can take, on any lace ring: no
    fewer than its longest chain of crossings each waiting for the last,
    a crossing waiting a step more when a strand of it crossed last the
    same way with the same sign.  Neighbouring gears turn opposite ways,
    so its two gears are of the same way, a notch apart: it must move a
    notch between.  On the small braids of the catalogue, the fewest steps
    there are, found by trying every turn of every gear, are this or a
    few more.

    Args:
        word: The crossings, ``i`` for ``σᵢ`` and ``-i`` for ``σᵢ⁻¹``.
        n_strands: The strands.

    Returns:
        The floor, in steps.
    """
    return max(_finishes(word, n_strands), default=0)


def repeat_floor(word: Sequence[int], n_strands: int) -> int:
    """The fewest steps a repeat of a word can take on a card run round and
    round (:func:`step_floor`), once the repeats follow one another: what
    a third repeat adds to two.  It does not depend on where the word is
    cut: every rotation of a word has the same.

    Args:
        word: The crossings of one repeat.
        n_strands: The strands.

    Returns:
        The floor, in steps a repeat.
    """
    word = list(word)
    finish = _finishes(word * 3, n_strands)
    return max(finish, default=0) - max(finish[: 2 * len(word)], default=0)


def card_conjugate(braid: Braid, search: ConjugateSearch = CONJUGATE_SEARCH) -> Braid:
    """A conjugate of a braid whose repeats a lace card makes in fewer
    steps: the same braid, once repeated, seen another way.

    The word is read round, as a card runs it, and rewritten by the braid
    relations (:mod:`braidpy.shortening`), wherever the word is cut:
    crossings of strands apart swapped, three crossings of three strands
    made the other way round.  Reading it from elsewhere conjugates it, and
    a relation keeps it, so each word met is a conjugate.  A rewrite that
    lowers the floor a repeat (:func:`repeat_floor`) is kept, one that
    raises it now and then, less and less often, so as to cross what does
    not change it.  Seeded, so a braid always has the same conjugate.  The
    book's sinnets, written as cascades of one strand crossing many, come
    out with a floor a third of theirs or less.

    Args:
        braid: The braid.
        search: How the conjugate is searched for.

    Returns:
        The conjugate of lowest floor found: the braid if none is lower.
    """
    from braidpy.shortening import rewrites

    n = braid.n_strands
    current = tuple(int(g) for g in braid.generators)
    floor = repeat_floor(current, n)
    best = (floor, current)
    rng = random.Random(search.seed)
    warmth = search.warm
    # Each try counts three repeats of the word (repeat_floor).
    budget = _tries(search.tries, search.crossings, 3 * len(current))
    for _ in range(budget if len(current) > 2 else 0):
        cut = rng.randrange(len(current))
        found = list(rewrites(current[cut:] + current[:cut]))
        if not found:
            continue
        candidate = rng.choice(found)
        lower = repeat_floor(candidate, n)
        if lower <= floor or rng.random() < math.exp((floor - lower) / warmth):
            current, floor = candidate, lower
            if floor < best[0]:
                best = (floor, current)
        warmth = max(search.cold, warmth * search.cooling)
    return Braid(best[1], n)


def lace_braid(card: LaceCard) -> Braid:
    """The braid a punchcard makes on the lace machine, read off the
    machine itself (:func:`ring_braid`), threaded as the card says.

    Args:
        card: The card, and its threading.

    Returns:
        The braid.
    """
    return ring_braid(card.machine(), card.threading())


def ring_braid(machine, threading: Optional[Mapping[int, Position]] = None) -> Braid:
    """The braid one pass of a lace machine's card makes, read off the
    machine itself: the card run, each bobbin found in its notch after each
    step, and the two bobbins of each gear that turned swapped — with the
    sign of that gear's turn, + anticlockwise.

    Args:
        machine: A lace ring
            (:func:`~braidpy.making.horn_gear.jacquard.jacquard_lace_ring`).
        threading: Each bobbin's place at the start, as (gear, slot); the
            machine's own threading if None.  Bobbins are the braid's
            strands, numbered in the order they are given.

    Returns:
        The braid.

    Raises:
        RuntimeError: If a bobbin is found anywhere but where the card's
            gears should have taken it.
    """
    from braidpy.making.horn_gear.layout import (
        carrier_radius,
        carrier_xy,
        compute_layout,
        slot_angles,
    )
    from braidpy.making.horn_gear.simulation import simulate

    threading = dict(machine.default_carriers() if threading is None else threading)
    strand = {k: number for number, k in enumerate(threading)}
    names = list(machine.gears)
    gears = len(names)
    sign = [machine.gears[name].direction for name in names]
    layout = compute_layout(machine)
    angles = slot_angles(machine, layout)
    riding = {name: carrier_radius(machine, layout, name) for name in names}
    notch_xy = [
        carrier_xy(machine, layout, angles, riding, place, 0)
        for place in _notches(machine)
    ]
    # A step of the card is two of the machine's: one per line.
    history = simulate(machine, 2 * len(machine.program), threading)

    def held(state) -> list[int | None]:
        here: list[int | None] = [None] * gears
        for carrier in state.carriers:
            x, y = carrier_xy(
                machine, layout, angles, riding, carrier.position, state.time
            )
            notch = min(
                range(gears),
                key=lambda k: math.hypot(notch_xy[k][0] - x, notch_xy[k][1] - y),
            )
            here[notch] = strand[carrier.carrier_id]
        return here

    rows = []
    before = held(history[0])
    for number, step in enumerate(machine.program):
        # The two lines are driven one after the other: a gear of the second
        # may take a bobbin the first has just brought.  Bobbins are found
        # only after the whole step, where they sit exactly in their notches.
        expected = list(before)
        for line in step:
            turned = [g for g in range(gears) if line[g]]
            if not turned:
                continue
            rows.append(tuple(Swap((g - 1) % gears, sign[g]) for g in turned))
            for g in turned:
                left, right = (g - 1) % gears, g
                expected[left], expected[right] = expected[right], expected[left]
        after = held(history[2 * (number + 1)])
        if expected != after:
            raise RuntimeError(
                f"Step {number}: the bobbins are in {after}, not {expected}."
            )
        before = after
    return RingProgram(gears, tuple(held(history[0])), tuple(rows)).braid()


def _notches(machine) -> list[tuple[str, int]]:
    """A lace machine's notches, as (gear, slot), in the order of their
    contacts."""
    from braidpy.making.horn_gear.jacquard import notch_positions

    notches = notch_positions(machine)
    return [notches[k] for k in sorted(notches)]


# The search for a card moved to braidpy.making.lace_search: its old names
# keep answering, warning, for this release and the next (braidpy._renamed).
from braidpy._renamed import moved_globals

__getattr__ = moved_globals(
    __name__, "braidpy.making.lace_search", ["lace_card", "ring_card"]
)
