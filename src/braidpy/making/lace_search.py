# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.


"""A braid as a punchcard, searched for: :func:`lace_card`, and :func:`ring_card`
for a braid round a core.

How the card is found, and what the machine does with it, is in
:mod:`braidpy.making.lace`; this is the search: each number of gears and each
way of placing the strands tried, then a few hundred seeded tries more
(:class:`~braidpy.making.lace.CardSearch`), the card of fewest steps kept."""

from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Optional

from braidpy.braid import Braid
from braidpy.making.lace import (
    CARD_SEARCH,
    FEWEST_GEARS,
    MOST_GEARS_PER_STRAND,
    CardSearch,
    LaceCard,
    _gear_sign,
    _tries,
)
from braidpy.making.ring_program import RingProgram, Swap, _packed


def lace_card(
    braid: Braid, n_gears: Optional[int] = None, search: CardSearch = CARD_SEARCH
) -> LaceCard:
    """A braid as a lace machine's punchcard of as few steps as are found;
    see the module.

    Args:
        braid: The braid.
        n_gears: Gears round the ring: even, at least ``FEWEST_GEARS``, and
            more than the strands, a notch being spare.  If None, each
            number from the fewest that do to ``MOST_GEARS_PER_STRAND`` a
            strand is tried.
        search: How the card is searched for.

    Returns:
        The card.  :func:`lace_braid` reads back the same braid, exactly.

    Raises:
        ValueError: If ``n_gears`` cannot hold the strands with a notch to
            spare, or is odd or below ``FEWEST_GEARS``.
    """
    n = braid.n_strands
    fewest = max(FEWEST_GEARS, n + 1 + (n + 1) % 2)
    if n_gears is not None and (
        n_gears < FEWEST_GEARS or n_gears % 2 or n_gears < n + 1
    ):
        raise ValueError(
            f"A lace ring needs an even number of at least {FEWEST_GEARS} "
            f"gears, and a notch to spare: {n} strands cannot go on {n_gears}."
        )
    tried = (
        [n_gears]
        if n_gears is not None
        else list(range(fewest, max(fewest, MOST_GEARS_PER_STRAND * n) + 1, 2))
    )
    word = [int(g) for g in braid.generators]
    # Each number of gears and each way of placing the strands, the moves
    # as they come: (steps, gears, start, swaps).
    starts = {gears: _starts(n, gears) for gears in tried}
    # As many as the budget allows, every so many of each gear count's.
    allowed = max(len(tried), search.tried_crossings // max(1, len(word)))
    every = -(-sum(map(len, starts.values())) // allowed)
    found = [
        _tried(word, gears, start)
        for gears in tried
        for start in starts[gears][::every]
    ]
    found.sort(key=lambda tried_: tried_[:2])
    best = found[0]
    # Then the search, on the gears of the best cards so far: the crossings
    # in other orders, where they commute; the strands begun anywhere; and
    # a crossing sometimes at another gear than the nearest.  Seeded, so a
    # braid always has the same card.
    gears_tried = list(dict.fromkeys(tried_[1] for tried_ in found))[: search.gears]
    rng = random.Random(search.seed)
    runs = _tries(search.runs, search.crossings, len(word))
    for run in range(runs):
        gears = gears_tried[run % len(gears_tried)]
        order = _reordered(word, rng) if rng.random() < search.reordered else word
        start = (
            tuple(sorted(rng.sample(range(gears), n)))
            if rng.random() < search.anywhere
            else rng.choice(_starts(n, gears))
        )
        trial = _tried(order, gears, start, rng, search.next_nearest)
        best = min(best, trial, key=lambda t: t[:2])
    _, gears, start, swaps = best
    return _card(gears, start, swaps)


def ring_card(
    moves: Sequence[int],
    n_strands: int,
    n_gears: Optional[int] = None,
    search: CardSearch = CARD_SEARCH,
) -> LaceCard:
    """A braid round a core, as a ring word, as a lace machine's punchcard:
    a tube made as a tube.

    :func:`lace_card` keeps its strands off the ring's seam, as a braid
    word's are in a row, and so makes a flat braid curled up; here they go
    round, across the seam as a tube's do.  A ring word's moves
    (:mod:`braidpy.annulus_braid`) say which two neighbours round the ring
    cross, with which sign, and how far round each strand ends; the
    crossings are made as :func:`lace_card` makes them — the two strands
    brought through the empty notches between and beside them to a gear
    turning the way of the sign, the strands beside pushed along if hemmed
    in — but round the ring, and every strand then walks to where it ends,
    as many times round the ring as the word takes it.  A pass of the card
    need not bring a strand home: the notches threaded are the same, each
    perhaps holding another strand, so the card runs round and round.

    The same starts and the same seeded search are tried as for
    :func:`lace_card`, a crossing always at the nearest gear of its sign.

    Args:
        moves: Crossings ``±1`` to ``±n_strands``, turns ``±(n_strands + 1)``.
        n_strands: The strands round the ring.
        n_gears: Gears round the ring, even and at least ``FEWEST_GEARS``;
            each number from the fewest that hold the strands to
            ``MOST_GEARS_PER_STRAND`` a strand if None.
        search: How the card is searched for.

    Returns:
        The card: made, its braid round the ring's core is the word's
        (:func:`~braidpy.annulus_braid.cored_word`).

    Raises:
        ValueError: If no card is found: the strands fill the ring, and its
            gears do not turn the ways the crossings want.
    """
    n = n_strands
    fewest = max(FEWEST_GEARS, n + n % 2)
    tried = (
        [n_gears]
        if n_gears is not None
        else list(range(fewest, max(fewest, MOST_GEARS_PER_STRAND * n) + 1, 2))
    )
    crossings, ends = _ring_crossings(moves, n)
    found = [
        trial
        for gears in tried
        for start in _starts(n, gears)
        if (trial := _ring_tried(crossings, ends, gears, start)) is not None
    ]
    if not found:
        raise ValueError(f"No lace card of {tried} gears makes this ring word.")
    best = min(found, key=lambda trial: trial[:2])
    gears_tried = list(
        dict.fromkeys(trial[1] for trial in sorted(found, key=lambda t: t[:2]))
    )
    gears_tried = gears_tried[: search.gears]
    rng = random.Random(search.seed)
    for _ in range(_tries(search.runs, search.crossings, len(crossings))):
        gears = rng.choice(gears_tried)
        order = (
            _ring_reordered(crossings, rng)
            if rng.random() < search.reordered
            else crossings
        )
        start = (
            tuple(sorted(rng.sample(range(gears), n)))
            if rng.random() < search.anywhere
            else rng.choice(_starts(n, gears))
        )
        trial = _ring_tried(order, ends, gears, start)
        if trial is not None:
            best = min(best, trial, key=lambda t: t[:2])
    _, gears, start, swaps = best
    return _card(gears, start, swaps)


# A crossing of two neighbours round a ring: the strand first clockwise,
# the one next to it, and the sign.
_RingCrossing = tuple[int, int, int]


def _ring_crossings(
    moves: Sequence[int], n: int
) -> tuple[list[_RingCrossing], list[int]]:
    """A ring word's crossings, each its two strands — the second the next
    clockwise — and sign; and where each strand ends, as a slot counted on
    round the ring: ``n`` more for each time round."""
    ranked = list(range(n))
    ends = list(range(n))
    crossings: list[_RingCrossing] = []
    for move in moves:
        index, sign = abs(move), (1 if move > 0 else -1)
        if index == n + 1:
            ranked = [ranked[-1]] + ranked[:-1] if sign > 0 else ranked[1:] + ranked[:1]
            ends = [slot + sign for slot in ends]
            continue
        low, high = (index - 1, index) if index < n else (n - 1, 0)
        first, second = ranked[low], ranked[high]
        crossings.append((first, second, sign))
        ends[first] += 1
        ends[second] -= 1
        ranked[low], ranked[high] = second, first
    return crossings, ends


def _ring_reordered(
    crossings: Sequence[_RingCrossing], rng: random.Random
) -> list[_RingCrossing]:
    """The crossings in a random order that keeps the braid: each strand's
    crossings in their order, crossings of other strands moved past them."""
    later: list[list[int]] = [[] for _ in crossings]
    waiting = [0] * len(crossings)
    last: dict[int, int] = {}
    for k, (first, second, _) in enumerate(crossings):
        for strand in {first, second} & last.keys():
            later[last[strand]].append(k)
            waiting[k] += 1
        last[first] = last[second] = k
    ready = [k for k in range(len(crossings)) if not waiting[k]]
    order = []
    while ready:
        k = ready.pop(rng.randrange(len(ready)))
        order.append(crossings[k])
        for after in later[k]:
            waiting[after] -= 1
            if not waiting[after]:
                ready.append(after)
    return order


def _ring_tried(
    crossings: Sequence[_RingCrossing],
    ends: Sequence[int],
    gears: int,
    start: Sequence[int],
) -> tuple[int, int, tuple[int, ...], list[Swap]] | None:
    """A ring word's moves on ``gears`` gears from ``start``, and how many
    steps they take once packed; None if a crossing cannot be made."""
    n = len(start)
    moves = _RingMoves(gears, start)
    for first, second, sign in crossings:
        if not moves.cross(first, second, sign):
            return None
    if not moves.home([start[slot % n] + gears * (slot // n) for slot in ends]):
        return None
    return len(_packed(gears, moves.swaps)), gears, tuple(start), moves.swaps


class _RingMoves:
    """The swaps that make a ring word's crossings on a lace ring
    (:func:`ring_card`): as :class:`_Moves` makes a word's, but round the
    ring, a strand's notch counted on past the seam — ``gears`` more for
    each time round — so that how far round each goes is kept."""

    def __init__(self, gears: int, start: Sequence[int]) -> None:
        """Strands in these notches, in order, round a ring of so many
        gears; no swap made yet."""
        self.gears = gears
        self.at = list(start)
        self.held: list[int | None] = [None] * gears
        for strand, notch in enumerate(start):
            self.held[notch] = strand
        self.swaps: list[Swap] = []

    def _empty(self, notch: int) -> bool:
        """Whether a notch, counted on past the seam, holds no strand."""
        return self.held[notch % self.gears] is None

    def _step(self, strand: int, way: int) -> None:
        """A strand moved a notch, ``way`` (-1 or +1), into an empty one."""
        here = self.at[strand]
        place = (here if way > 0 else here - 1) % self.gears
        self.swaps.append(Swap(place, _gear_sign(place + 1)))
        self.held[here % self.gears] = None
        self.held[(here + way) % self.gears] = strand
        self.at[strand] += way

    def _walk(self, strand: int, to: int) -> None:
        """A strand moved notch by notch to ``to``, through empty notches."""
        while self.at[strand] != to:
            self._step(strand, 1 if to > self.at[strand] else -1)

    def _after(self, first: int, second: int) -> int:
        """Where ``second`` is, counted on from ``first`` round the ring: the
        first notch it is in clockwise after ``first``'s."""
        gap = (self.at[second] - self.at[first]) % self.gears
        return self.at[first] + gap

    def _places(self, x: int, y: int, sign: int) -> list[int]:
        """As :meth:`_Moves._places`, round the ring."""
        low, high = x, y
        while self._empty(low - 1):
            low -= 1
        while self._empty(high + 1):
            high += 1
        return [p for p in range(low, high) if _gear_sign(p + 1) == sign]

    def _room(self, notch: int, way: int) -> int:
        """The nearest empty notch from ``notch`` on, ``way``: round the
        ring there is always one, a notch being spare."""
        while not self._empty(notch):
            notch += way
        return notch

    def cross(self, first: int, second: int, sign: int) -> bool:
        """Two neighbours, ``second`` the next clockwise, brought to a gear
        turning the way of ``sign`` and crossed; False if they cannot be:
        the strands fill the ring."""
        x, y = self.at[first], self._after(first, second)
        places = self._places(x, y, sign)
        if not places:
            if all(strand is not None for strand in self.held):
                return False
            # Hemmed in: the strands beside pushed away, the fewer the
            # better.  Round the ring the room is reached before the other
            # of the two: it is not where either is.
            beside = {-1: x - 1, 1: y + 1}
            rooms = {way: self._room(notch, way) for way, notch in beside.items()}
            way = min(rooms, key=lambda w: abs(rooms[w] - beside[w]))
            for place in range(rooms[way] - way, beside[way] - way, -way):
                strand = self.held[place % self.gears]
                assert strand is not None
                self._step(strand, way)
            x, y = self.at[first], self._after(first, second)
            places = self._places(x, y, sign)
        place = min(places, key=lambda p: abs(x - p) + abs(y - p - 1))
        # Where the second is counted from, back to its own count.
        back = self.at[second] - y
        if place < x:
            self._walk(first, place)
            self._walk(second, place + 1 + back)
        else:
            self._walk(second, place + 1 + back)
            self._walk(first, place)
        notch = place % self.gears
        self.swaps.append(Swap(notch, sign))
        self.held[notch], self.held[(notch + 1) % self.gears] = second, first
        self.at[first] += 1
        self.at[second] -= 1
        return True

    def home(self, ends: Sequence[int]) -> bool:
        """Every strand walked to where it ends, notch counted on as
        :attr:`at` is: a strand moved whenever the notch it moves into is
        empty.  Their order round the ring is the ends', so none waits on
        one waiting on it, but on a ring they fill none can move: False if
        so, and they must."""
        moved = True
        while moved:
            moved = False
            for strand, end in enumerate(ends):
                way = (end > self.at[strand]) - (end < self.at[strand])
                if way and self._empty(self.at[strand] + way):
                    self._step(strand, way)
                    moved = True
        return self.at == list(ends)


def _starts(n: int, gears: int) -> list[tuple[int, ...]]:
    """Where the strands may begin, in order: packed together from each
    notch; a notch spare beside each, from the first notch or the second;
    and spread evenly over the ring, or over part of it, from either end.  Which suits a braid's signs best
    depends on where its crossings fall on gears of either way: shifted a
    notch, the plait's are every one its gear's."""
    starts = [tuple(range(offset, offset + n)) for offset in range(gears - n + 1)]
    starts += [
        tuple(offset + 2 * k for k in range(n))
        for offset in (0, 1)
        if offset + 2 * (n - 1) < gears
    ]
    # Spread evenly over every width the ring holds, from either end: a
    # ring of more gears than a braid needs holds what a smaller one does.
    starts += [
        tuple(offset + k * width // n for k in range(n))
        for width in range(n, gears + 1)
        for offset in {0, gears - width}
    ]
    return sorted(set(starts))


def _reordered(word: Sequence[int], rng: random.Random) -> list[int]:
    """The word's crossings in a random order that keeps the braid: a
    crossing only moved past crossings of strands apart from its own,
    which commute with it."""
    later: list[list[int]] = [[] for _ in word]
    waiting = [0] * len(word)
    last: dict[int, int] = {}
    for k, g in enumerate(word):
        for place in {abs(g) - 1, abs(g), abs(g) + 1} & last.keys():
            later[last[place]].append(k)
            waiting[k] += 1
        last[abs(g)] = k
    ready = [k for k in range(len(word)) if not waiting[k]]
    order = []
    while ready:
        k = ready.pop(rng.randrange(len(ready)))
        order.append(word[k])
        for after in later[k]:
            waiting[after] -= 1
            if not waiting[after]:
                ready.append(after)
    return order


def _tried(
    word: Sequence[int],
    gears: int,
    start: tuple[int, ...],
    rng: Optional[random.Random] = None,
    next_nearest: float = 0.0,
) -> tuple[int, int, tuple[int, ...], list[Swap]]:
    """A word's moves on ``gears`` gears from ``start``, and how many steps
    they take once packed: the nearest gear for each crossing, or with
    ``rng`` the next nearest ``next_nearest`` of the time."""
    moves = _Moves(gears, start, rng, next_nearest)
    for g in word:
        moves.cross(abs(g) - 1, 1 if g > 0 else -1)
    moves.home()
    return len(_packed(gears, moves.swaps)), gears, start, moves.swaps


def _card(gears: int, start: Sequence[int], swaps: Sequence[Swap]) -> LaceCard:
    """The card of these moves on ``gears`` gears, the strands beginning in
    the notches ``start``, in order (:func:`lace_card`)."""
    bobbins: list[int | None] = [None] * gears
    for k, notch in enumerate(start):
        bobbins[notch] = k
    # A braid of no crossing is a step turning no gear: a card has a step.
    rows = _packed(gears, swaps) or ((),)
    program = RingProgram(gears, tuple(bobbins), rows)
    steps = []
    for row in program.rows:
        turning = {(swap.place + 1) % gears for swap in row}
        ccw = tuple(g in turning and g % 2 == 0 for g in range(gears))
        cw = tuple(g in turning and g % 2 == 1 for g in range(gears))
        steps.append((ccw, cw))
    return LaceCard(gears, tuple(steps), tuple(bobbins), program)


class _Moves:
    """The swaps that make a word on a lace ring, worked out crossing by
    crossing (:func:`lace_card`): the strands in notches ``start``, in
    order, kept so; each gear's turn a swap of the sign it turns.  With
    ``rng``, a crossing is made at the next nearest gear of its sign
    ``next_nearest`` of the time, and a tie broken at random."""

    def __init__(
        self,
        gears: int,
        start: Sequence[int],
        rng: Optional[random.Random] = None,
        next_nearest: float = 0.0,
    ) -> None:
        """Strands in these notches, in order, round a ring of so many
        gears, in the order of the word from the left; no swap made yet."""
        self.gears = gears
        self.rng = rng
        self.next_nearest = next_nearest
        self.start = list(start)
        self.held: list[int | None] = [None] * gears
        for k, notch in enumerate(start):
            self.held[notch] = k
        self.notch = list(start)
        # The strand at each position of the word, from the left.
        self.order = list(range(len(start)))
        self.swaps: list[Swap] = []

    def _turn(self, place: int) -> None:
        """Gear ``place + 1`` turns, its notches swapping what they hold."""
        self.swaps.append(Swap(place, _gear_sign(place + 1)))
        held = self.held
        held[place], held[place + 1] = held[place + 1], held[place]
        for notch in (place, place + 1):
            strand = held[notch]
            if strand is not None:
                self.notch[strand] = notch

    def _walk(self, strand: int, to: int) -> None:
        """A strand moved notch by notch to ``to``, through empty ones."""
        while self.notch[strand] != to:
            here = self.notch[strand]
            self._turn(here if to > here else here - 1)

    def _room(self, notch: int, way: int) -> int | None:
        """The nearest empty notch from ``notch`` on, ``way`` (-1 or +1);
        None if the ring's end comes first."""
        while 0 <= notch < self.gears and self.held[notch] is not None:
            notch += way
        return notch if 0 <= notch < self.gears else None

    def _push(self, notch: int, way: int, room: int) -> None:
        """The strands from ``notch`` to the empty notch ``room``, ``way``
        (-1 or +1), each moved one notch along, so that ``notch`` is
        empty."""
        for place in range(room - way, notch - way, -way):
            strand = self.held[place]
            assert strand is not None
            self._walk(strand, place + way)

    def cross(self, position: int, sign: int) -> None:
        """The strands at ``position`` and the next, in the word's order,
        brought to a gear turning the way of ``sign``, and crossed."""
        left, right = self.order[position], self.order[position + 1]
        x, y = self.notch[left], self.notch[right]
        places = self._places(x, y, sign)
        if not places:
            # Hemmed in: the strands beside pushed away, the fewer the better.
            beside = {-1: x - 1, 1: y + 1}
            rooms = {
                way: room
                for way, notch in beside.items()
                if (room := self._room(notch, way)) is not None
            }
            way = min(
                rooms,
                key=lambda w: (
                    abs(rooms[w] - beside[w]),
                    self.rng and self.rng.random(),
                ),
            )
            self._push(beside[way], way, rooms[way])
            places = self._places(x, y, sign)
        places.sort(key=lambda p: abs(x - p) + abs(y - p - 1))
        nearer = (
            self.rng is None
            or len(places) < 2
            or self.rng.random() >= self.next_nearest
        )
        place = places[0] if nearer else places[1]
        # The one moving outwards first, into the room it leaves the other.
        if place < x:
            self._walk(left, place)
            self._walk(right, place + 1)
        else:
            self._walk(right, place + 1)
            self._walk(left, place)
        self.swaps.append(Swap(place, sign))
        held = self.held
        held[place], held[place + 1] = held[place + 1], held[place]
        self.notch[left], self.notch[right] = place + 1, place
        self.order[position], self.order[position + 1] = right, left

    def _places(self, x: int, y: int, sign: int) -> list[int]:
        """Where two neighbouring strands, in notches ``x`` and ``y``, can be
        crossed with ``sign``: the notches ``p`` and ``p + 1`` within the
        empty ones round them, gear ``p + 1`` turning the way of ``sign``."""
        low, high = x, y
        while low > 0 and self.held[low - 1] is None:
            low -= 1
        while high < self.gears - 1 and self.held[high + 1] is None:
            high += 1
        return [p for p in range(low, high) if _gear_sign(p + 1) == sign]

    def home(self) -> None:
        """Every strand back to a notch it began in, the leftmost strand to
        the leftmost: those moving left from the left, those moving right
        from the right, so none is in another's way."""
        for k, strand in enumerate(self.order):
            if self.start[k] < self.notch[strand]:
                self._walk(strand, self.start[k])
        for k in reversed(range(len(self.order))):
            strand = self.order[k]
            if self.start[k] > self.notch[strand]:
                self._walk(strand, self.start[k])
