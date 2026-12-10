# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braids whose strands follow tracks, found as primes are.

Two families of ``docs/source/why_no_closed_form.md`` §3.0, as braid words:

- A braid is **uniform** when every strand does what its neighbour did a
  fraction of a period before: one curve at ``n`` even phases.  As a word,
  over a period it is ``αⁿ`` for a braid ``α`` that takes the strands round
  all ``n`` slots in one cycle (:func:`~braidpy.pure_braid.cycles`).  Each
  strand goes through the ``n`` pieces of ``α`` in turn, one piece behind
  the strand before it; and any such ``α`` can be laid as one closed curve,
  each strand drawing the piece of it ``α`` gives it.  The laid rope,
  ``(σ₁σ₂…σₙ₋₁)ⁿ``, and the plait, ``(σ₁σ₂⁻¹)³``, are uniform.
- A braid is **one track** when its strands all follow one closed path, as
  carriers do round a single track of a braiding machine, but not
  necessarily evenly spaced along it.  Spaced on a grid of ``N`` even phases
  (a machine's carriers always are: it moves in steps), its strands are
  ``n`` of the ``N`` strands of a uniform braid ``αᴺ``, the others taken out
  (:meth:`~braidpy.braid.Braid.without_strand`).  Uniform is one track with
  every phase taken.

Both widen the same way, as a machine does (:class:`Track`):

- **Several tracks**, each of as many phases: ``α``'s strands go round
  ``k`` cycles of ``m`` slots, and over a period the braid is ``αᵐ``.  A
  square braider is two tracks, its carriers going opposite ways; the
  catalogue's rectangular braids are two tracks of seven and of ten.
- **Cores**, strands that ``α`` brings back to their own slot: a machine's
  core yarns, which the tracks go round.  As a word, a core is any strand
  the unit brings home, whether or not it stands still in between.

Both bound the period from below, whatever the width (§3.0): two strands
following one curve pass the same point of it, the second later by the
phases between them, so the nearest two on one track of ``m`` phases, ``g``
apart, need ``g·P/m`` of height there to keep a diameter ``d`` apart, and
``P ≥ m·d/g`` (:meth:`Track.minimum_period`).  Uniform, ``g = 1`` and ``m =
n``: ``P ≥ n·d``, as :func:`braidpy.symmetric_braid.minimum_period` says for
the plait.  The bound is never reached; :meth:`Track.laid_period` measures
the period one way of laying the braid needs, which brackets the true one
from above.

A braid is uniform, as braidpy compares braids, exactly when its repeating
unit takes the strands round one cycle (:func:`uniform_root`): a pattern
(:class:`~braidpy.braid_pattern.BraidPattern`) keeps the cycles of its unit,
and a power of a permutation is one cycle only if the permutation is.  So
uniform braids are told from their word, with no search, and so are their
tracks and cores (:func:`uniform_track`).  The same cord written by another
unit, ``(σ₁²σ₂)²`` for ``(σ₁σ₂)³``, is a pattern of its own, not uniform;
:func:`find_track` finds it uniform all the same, as a braid made over and
over, by looking for an ``α`` whose power it is (:func:`uniform_power`).

One-track braids are not told from their word: taking strands out of
``αᴺ`` leaves a braid whose word shows neither ``α`` nor the phases.  So,
as primes are, they are searched for, the shortest ``α`` first
(:func:`one_track_braids`, from :func:`uniform_braids`), and a braid is
recognized by finding it among them (:func:`find_track`).  The search is
complete up to the crossings and phases it is given: a braid not found may
still be one, with a longer ``α`` or more phases.  It keeps only the words
that can still take the strands round the cycles asked for: each crossing
joins two cycles or splits one, so a word ``r`` crossings short of its end
whose cycles are more than ``r`` from those wanted is dropped at once.

Words are compared once their crossings that cancel are taken out, round
the word too (:func:`_cancelled`): a pattern's unit is read off its word, so
``σ₁⁻¹σ₁σ₁σ₁`` and ``σ₁σ₁`` would otherwise be told apart.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cache
from typing import Optional

from braidpy.braid import Braid
from braidpy.braid_pattern import BraidPattern
from braidpy.pure_braid import cycles, repeating_unit
from braidpy.shortening import free_reduced

__all__ = [
    "Track",
    "find_track",
    "is_uniform",
    "one_track_braids",
    "uniform_braids",
    "uniform_power",
    "uniform_root",
    "uniform_track",
]

#: How far apart neighbouring slots are laid, in diameters, when
#: :meth:`Track.laid_period` lays a braid: one diameter would have
#: neighbours that hold their slots touching all along.
LAID_SPACING = 1.5

#: How far off the axis a crossing strand rides, in diameters: the two of a
#: crossing pass at twice this, so it is half a diameter and some.
LAID_AMPLITUDE = 0.75

#: Points sampled along each crossing of a laid braid to measure its
#: clearance: the measurement converges from above as it grows.
LAID_SAMPLES = 24

#: How far a segment of a laid braid is stretched, in diameters, before
#: giving up: past a few, a crossing that still touches does so at one
#: height, which stretching cannot help.
LAID_MOST_RISE = 64

#: How close to the touching period :meth:`Track.laid_period` comes, as a
#: fraction of it.
LAID_TOLERANCE = 1e-3


@dataclass(frozen=True)
class Track:
    """A braid as strands following tracks: some of the even phases of a
    uniform braid, its cores kept.

    Args:
        root: ``α``: its strands that move go round ``n_tracks`` cycles of
            as many slots, ``n_phases`` slots in all; any it brings back to
            their own slot are cores.
        n_phases: ``N``: how many even phases the tracks are divided into
            in all, the moving strands of the uniform braid.
        phases: The phases the braid's strands are at, from 0, in the order
            the strands follow each other round the tracks: track ``j``'s
            phases are ``j·m`` to ``(j + 1)·m − 1``, for ``m`` phases a
            track.  All of them for a uniform braid.
        n_tracks: How many tracks.
    """

    root: Braid
    n_phases: int
    phases: tuple[int, ...]
    n_tracks: int = 1

    def __post_init__(self) -> None:
        moving = _moving_cycles(self.root)
        if (
            len(moving) != self.n_tracks
            or sum(len(c) for c in moving) != self.n_phases
            or len({len(c) for c in moving}) != 1
        ):
            raise ValueError(
                f"α takes its strands round cycles of {[len(c) for c in moving]} "
                f"slots, not {self.n_tracks} of {self.n_phases} phases in all."
            )

    @property
    def per_track(self) -> int:
        """``m``: the phases of each track."""
        return self.n_phases // self.n_tracks

    @property
    def cores(self) -> tuple[int, ...]:
        """The slots of the strands ``α`` brings back to their own slot."""
        return tuple(c[0] for c in cycles(self.root) if len(c) == 1)

    @property
    def uniform(self) -> bool:
        """Whether every phase is taken: the strands evenly spaced."""
        return len(self.phases) == self.n_phases

    @property
    def gaps(self) -> tuple[int, ...]:
        """How many phases each strand is behind the one before it on its
        track; a strand alone on its track a whole track behind itself."""
        m = self.per_track
        gaps = []
        for track in range(self.n_tracks):
            mine = [p for p in self.phases if p // m == track]
            gaps += [
                (mine[(k + 1) % len(mine)] - mine[k]) % m or m for k in range(len(mine))
            ]
        return tuple(gaps)

    def braid(self) -> Braid:
        """The braid over one period: ``αᵐ``, the strands at the phases not
        taken taken out."""
        return _kept(self.root, self.phases)

    def minimum_period(self, diameter: float) -> float:
        """The shortest period a braid of strands following these tracks can
        have, ``m·d/g`` for the smallest gap ``g`` (see the module).  Not
        reached: at it the nearest two strands would have to be nowhere
        else near each other, which takes an infinite width.

        Args:
            diameter: How thick the strands are, in whatever unit: the
                period is in it too.

        Returns:
            The bound.
        """
        return self.per_track * diameter / min(self.gaps)

    def laid_period(self, diameter: float) -> float:
        """The shortest period at which the braid, laid crossing by crossing
        (:func:`~braidpy.parametric_strand.strand_paths`, its slots
        :data:`LAID_SPACING` diameters apart, a crossing strand riding
        :data:`LAID_AMPLITUDE` off the axis), keeps its strands a diameter
        apart (:func:`~braidpy.parametric_braid.closest_approach`).

        A measured number where :meth:`minimum_period` is a bound: the true
        shortest period lies between the two, the laying here being one way
        and not the best.

        Args:
            diameter: How thick the strands are, in whatever unit: the
                period is in it too.

        Returns:
            The period, found to :data:`LAID_TOLERANCE` of itself.

        Raises:
            ValueError: If no stretch clears, the strands of a crossing
                touching at one height.
        """
        from braidpy.parametric_braid import closest_approach
        from braidpy.parametric_strand import strand_paths

        braid = _cancelled(self.braid())
        paths = strand_paths(
            braid,
            spacing=LAID_SPACING * diameter,
            amplitude=LAID_AMPLITUDE * diameter,
            layered=True,
        )
        segments = paths[0].length
        samples = LAID_SAMPLES * segments

        def clear(rise: float) -> bool:
            risen = [_Risen(path, rise) for path in paths]
            return closest_approach(risen, n_samples=samples, span=0.5) >= diameter

        # Rising a diameter a segment, strands that cross are a diameter
        # apart at least where they pass; doubling from there finds a period
        # that clears, and halving the difference the one that just does.
        low, high = 0.0, diameter
        while not clear(high):
            if high > LAID_MOST_RISE * diameter:
                raise ValueError(
                    "Two strands crossing come nearer than a diameter at one "
                    "height, however far the braid is stretched: the slots "
                    "are too close or the crossing too flat."
                )
            low, high = high, 2 * high
        while high - low > LAID_TOLERANCE * high:
            middle = (low + high) / 2
            low, high = (low, middle) if clear(middle) else (middle, high)
        return high * segments


@dataclass(frozen=True)
class _Risen:
    """A laid strand stretched along its axis: ``rise`` a segment."""

    path: object
    rise: float

    @property
    def length(self) -> float:
        return self.path.length * self.rise  # type: ignore[attr-defined]

    def position(self, z: float) -> tuple[float, float, float]:
        x, y, _ = self.path.position(z / self.rise)  # type: ignore[attr-defined]
        return x, y, z


def _moving_cycles(braid: Braid) -> list[list[int]]:
    """The cycles of more than one slot: the tracks, cores left out."""
    return [c for c in cycles(braid) if len(c) > 1]


def _phase_slots(root: Braid) -> list[int]:
    """The slot each phase starts in: phase ``j·m + k`` is where ``α`` takes
    the first strand of track ``j`` after ``k`` pieces."""
    return [slot for cycle in _moving_cycles(root) for slot in cycle]


def _kept(root: Braid, phases: Sequence[int]) -> Braid:
    n = root.n_strands
    moving = _moving_cycles(root)
    whole = Braid(tuple(root.generators) * len(moving[0]), n)
    slots = _phase_slots(root)
    taken = set(phases)
    gone = sorted(
        (slot for k, slot in enumerate(slots) if k not in taken), reverse=True
    )
    for slot in gone:
        whole = whole.without_strand(slot + 1)
    return whole


def _cancelled(braid: Braid) -> Braid:
    """The braid with every crossing followed at once by its inverse taken
    out, the word's last and first crossings too (a conjugate: the same
    pattern)."""
    word = list(free_reduced(braid.generators))
    while len(word) > 1 and word[0] == -word[-1]:
        word = word[1:-1]
    return Braid(tuple(word), braid.n_strands)


def _unit(braid: Braid) -> Braid:
    """The braid's repeating unit, its cancelling crossings taken out."""
    unit = _cancelled(Braid(tuple(repeating_unit(braid.generators)), braid.n_strands))
    return Braid(tuple(repeating_unit(unit.generators)), braid.n_strands)


def uniform_track(braid: Braid) -> Track | None:
    """The braid as evenly spaced strands on tracks round its cores, read
    off its word: its repeating unit, its cancelling crossings taken out, if
    the strands that unit moves go round cycles all of one length.

    Args:
        braid: The braid.

    Returns:
        The tracks, every phase taken; None if the unit moves no strand,
        moves them round cycles of different lengths, or makes braids side
        by side (:func:`_joined`).
    """
    unit = _unit(braid)
    moving = _moving_cycles(unit)
    if (
        not unit.generators
        or not moving
        or len({len(c) for c in moving}) != 1
        or not _joined(unit)
    ):
        return None
    n_phases = sum(len(c) for c in moving)
    return Track(unit, n_phases, tuple(range(n_phases)), len(moving))


def uniform_root(braid: Braid) -> Braid | None:
    """``α`` such that the braid, made over and over, is ``αⁿ`` made over
    and over: its repeating unit, its cancelling crossings taken out, if
    that takes the strands round one cycle.

    Args:
        braid: The braid.

    Returns:
        ``α``, or None if the braid is not uniform.
    """
    track = uniform_track(braid)
    if track is None or track.n_tracks != 1 or track.cores:
        return None
    return track.root


def is_uniform(braid: Braid) -> bool:
    """Whether every strand does what its neighbour did a fraction of a
    period before (:func:`uniform_root`).

    Args:
        braid: The braid.

    Returns:
        True if it is uniform.
    """
    return uniform_root(braid) is not None


def _cycle_count(slots: list[int]) -> int:
    seen = [False] * len(slots)
    count = 0
    for start in range(len(slots)):
        if not seen[start]:
            count += 1
            k = start
            while not seen[k]:
                seen[k] = True
                k = slots[k]
    return count


def _words(
    n_strands: int, length: int, n_cycles: Optional[int] = None
) -> Iterator[tuple[int, ...]]:
    """Every cyclically reduced word of that length, once per rotation and
    turn of the disk: the first of those, in order.  Given ``n_cycles``,
    only words whose permutation can still have that many cycles: each
    crossing changes their number by one, so a word ``r`` crossings short of
    its end and more than ``r`` cycles from it is not grown further."""
    letters = [g for i in range(1, n_strands) for g in (i, -i)]

    def flipped(word: tuple[int, ...]) -> tuple[int, ...]:
        # Conjugating by the half twist Δ swaps σᵢ and σₙ₋ᵢ.
        return tuple((n_strands - abs(g)) * (1 if g > 0 else -1) for g in word)

    # Which strand is in each slot: a crossing swaps two, so the cycles of
    # the word so far are those of this arrangement.
    slots = list(range(n_strands))

    def grow(word: list[int]) -> Iterator[tuple[int, ...]]:
        if n_cycles is not None and abs(_cycle_count(slots) - n_cycles) > (
            length - len(word)
        ):
            return
        if len(word) == length:
            if word[0] != -word[-1]:
                w = tuple(word)
                rotations = [w[k:] + w[:k] for k in range(length)]
                rotations += [flipped(r) for r in rotations]
                if w == min(rotations, key=_order):
                    yield w
            return
        for g in letters:
            if not word or g != -word[-1]:
                i = abs(g)
                slots[i - 1], slots[i] = slots[i], slots[i - 1]
                word.append(g)
                yield from grow(word)
                word.pop()
                slots[i - 1], slots[i] = slots[i], slots[i - 1]

    yield from grow([])


def _order(word: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    """Words in the order to list them: σ₁ before σ₁⁻¹ before σ₂."""
    return tuple((abs(g), g < 0) for g in word)


def _rotation_forms(word: tuple[int, ...], n_strands: int) -> set[tuple[object, ...]]:
    """The braids a word's rotations are, each by its normal form
    (:func:`~braidpy.garside_canonical_form.artin_left_normal_form`): two
    words sharing one are conjugate."""
    from braidpy.garside_canonical_form import artin_left_normal_form

    return {
        artin_left_normal_form(word[k:] + word[:k], n_strands) for k in range(len(word))
    }


def _joined(braid: Braid) -> bool:
    """Whether the braid's cycles, tracks and cores, are all joined by
    crossings between them: one braid, not braids side by side, and no
    strand left aside as a core nothing goes round."""
    loops = cycles(braid)
    if len(loops) == 1:
        return True
    loop_of = {slot: k for k, loop in enumerate(loops) for slot in loop}
    joined = {0}
    strands = list(range(braid.n_strands))  # the strand in each slot
    links = []
    for g in braid.generators:
        i = abs(g)
        links.append((loop_of[strands[i - 1]], loop_of[strands[i]]))
        strands[i - 1], strands[i] = strands[i], strands[i - 1]
    grown = True
    while grown:
        grown = False
        for a, b in links:
            if (a in joined) != (b in joined):
                joined |= {a, b}
                grown = True
    return len(joined) == len(loops)


def _shape(n_strands: int, n_tracks: int, n_cores: int) -> tuple[int, ...]:
    """The cycle lengths, longest first, of an ``α`` of that many tracks
    and cores."""
    moving = n_strands - n_cores
    if n_tracks < 1 or n_cores < 0 or moving < 2 * n_tracks or moving % n_tracks:
        raise ValueError(
            f"{n_strands} strands make no {n_tracks} tracks round {n_cores} cores: "
            "each track needs as many strands, two at least."
        )
    return (moving // n_tracks,) * n_tracks + (1,) * n_cores


@cache
def uniform_braids(
    n_strands: int, max_crossings: int, n_tracks: int = 1, n_cores: int = 0
) -> tuple[Braid, ...]:
    """Every uniform braid on ``n_strands`` whose ``α`` has at most
    ``max_crossings`` crossings, one per pattern, as its ``α``: the
    shortest found, the first in order.

    ``α`` takes the strands round one cycle, so it has at least
    ``n_strands − 1`` crossings.  Its tracks and cores are joined by
    crossings between them (:func:`_joined`): ``σ₁σ₃`` is two braids side by
    side, not one of two tracks, and a core nothing crosses is no core.  The
    words grow as ``(2n − 3)`` to the
    power of the crossings, less those that cannot make one cycle: four
    strands and seven crossings take seconds, five strands and six some
    twenty seconds.

    Args:
        n_strands: How many strands, cores too.
        max_crossings: The most crossings in ``α``.
        n_tracks: How many tracks ``α`` takes its moving strands round, as
            many to each.
        n_cores: How many strands ``α`` brings back to their own slot.

    Returns:
        Each ``α``, by crossings, then in order.
    """
    shape = _shape(n_strands, n_tracks, n_cores)
    n_cycles = len(shape)
    found: dict[BraidPattern, Braid] = {}
    seen: set[tuple[object, ...]] = set()
    for length in range(max(1, n_strands - n_cycles), max_crossings + 1):
        for word in _words(n_strands, length, n_cycles):
            alpha = Braid(word, n_strands)
            # Judged by its unit, as its pattern is: (σ₁σ₂σ₃)² goes round two
            # cycles, and is σ₁σ₂σ₃, one track, made twice.
            unit = Braid(tuple(repeating_unit(word)), n_strands)
            if tuple(sorted(map(len, cycles(unit)), reverse=True)) != shape:
                continue
            if not _joined(unit):
                continue
            # A word that is its own repeating unit, a rotation of which is a
            # braid met already in such a word, is a conjugate of it: the same
            # pattern, with no search to say so.  Not a word repeating a
            # shorter one, whose pattern is its unit's: (σ₁σ₂⁻¹)² and its
            # conjugate σ₁²σ₂σ₁⁻¹σ₂⁻² are two patterns.
            if repeating_unit(word) == list(word):
                forms = _rotation_forms(word, n_strands)
                if not seen.isdisjoint(forms):
                    continue
                seen.update(forms)
            found.setdefault(alpha.pattern(), alpha)
    return tuple(found.values())


def _spacings(n_phases: int, n_strands: int) -> Iterator[tuple[int, ...]]:
    """The ways to take ``n_strands`` of ``n_phases`` even phases, once per
    turn round the track: phase 0 taken, the gaps the first of their
    rotations."""

    def grow(gaps: list[int], left: int) -> Iterator[tuple[int, ...]]:
        if len(gaps) == n_strands:
            if left == 0:
                g = tuple(gaps)
                if g == min(g[k:] + g[:k] for k in range(n_strands)):
                    yield g
            return
        for gap in range(1, left - (n_strands - len(gaps) - 1) + 1):
            gaps.append(gap)
            yield from grow(gaps, left - gap)
            gaps.pop()

    yield from grow([], n_phases)


def _phase_sets(
    n_phases: int, n_tracks: int, n_taken: int
) -> Iterator[tuple[int, ...]]:
    """The phases to take: on one track, once per turn round it
    (:func:`_spacings`); on several, every way that leaves no track empty,
    the first track's phase 0 taken."""
    if n_tracks == 1:
        for gaps in _spacings(n_phases, n_taken):
            yield tuple(sum(gaps[:k]) for k in range(n_taken))
        return
    m = n_phases // n_tracks
    for rest in itertools.combinations(range(1, n_phases), n_taken - 1):
        phases = (0, *rest)
        if len({p // m for p in phases}) == n_tracks:
            yield phases


@cache
def one_track_braids(
    n_strands: int,
    max_phases: int,
    max_crossings: int,
    n_tracks: int = 1,
    n_cores: int = 0,
) -> tuple[Track, ...]:
    """Every braid of ``n_strands`` following one track of at most
    ``max_phases`` even phases, whose uniform braid's ``α`` has at most
    ``max_crossings`` crossings, one per pattern, in the order found: by
    phases, then by crossings, so the uniform braids of up to
    ``max_crossings`` crossings first.

    Taking strands out can leave a braid of no crossings at all, left out,
    or one found already with fewer phases: each pattern is listed once, as
    first found, and one found uniform as uniform, by its own ``α``
    (:func:`uniform_track`), however many crossings that has.

    Args:
        n_strands: How many strands, cores too.
        max_phases: The most phases ``N``, at least the moving strands.
        max_crossings: The most crossings in ``α``.
        n_tracks: How many tracks, of as many phases each; a strand on
            each at least.
        n_cores: How many cores.

    Returns:
        Each braid, as its :class:`Track`.
    """
    moving = n_strands - n_cores
    found: dict[BraidPattern, Track] = {}
    for n_phases in range(moving, max_phases + 1):
        if n_phases % n_tracks or n_phases < 2 * n_tracks:
            continue
        phase_sets = list(_phase_sets(n_phases, n_tracks, moving))
        for root in uniform_braids(
            n_phases + n_cores, max_crossings, n_tracks, n_cores
        ):
            for phases in phase_sets:
                track = Track(root, n_phases, phases, n_tracks)
                braid = _cancelled(track.braid())
                if not braid.generators or braid.is_trivial():
                    continue
                even = uniform_track(braid)
                if even is not None and (even.n_tracks, len(even.cores)) == (
                    n_tracks,
                    n_cores,
                ):
                    track = even
                found.setdefault(braid.pattern(), track)
    return tuple(found.values())


def _power_counts(braid: Braid) -> tuple[int, int]:
    """Two counts a power of a pure braid multiplies, conjugating keeps:
    its crossings' signs summed, and its linking numbers' sizes summed."""
    from braidpy.linking import linking_matrix

    return braid.writhe(), int(abs(linking_matrix(braid)).sum())


def uniform_power(braid: Braid, max_crossings: int) -> Track | None:
    """The braid, made over and over, as a uniform one, if it is a power of
    an ``αⁿ`` from :func:`uniform_braids`: the same braid as ``αⁿᵗ`` read
    from another starting point (:func:`~braidpy.conjugacy.are_conjugate`),
    every strand home.

    For a braid whose unit tells it already (:func:`uniform_root`), and for
    one written by another unit: ``(σ₁²σ₂)²`` is ``(σ₁σ₂)³``.  Every strand
    home, both are pure, and a braid's roots are unique up to conjugacy
    (González-Meneses), so its power ``t`` is read off what powers multiply
    (:func:`_power_counts`); where neither tells it, ``t`` is 1.

    Args:
        braid: The braid.
        max_crossings: The most crossings in ``α`` to look among.

    Returns:
        Its track, every phase taken; None if it is none of those searched.
    """
    from braidpy.conjugacy import SuperSummitSetTooLarge, are_conjugate
    from braidpy.similarity import home

    root = uniform_root(braid)
    n = braid.n_strands
    if root is not None:
        return Track(root, n, tuple(range(n)))
    whole = _cancelled(home(braid)[1])
    if not whole.generators:
        return None
    counts = _power_counts(whole)
    for alpha in uniform_braids(n, max_crossings):
        power = Braid(tuple(alpha.generators) * n, n)
        theirs = _power_counts(power)
        times: set[int] = set()
        fits = True
        for mine_count, their_count in zip(counts, theirs):
            if their_count == 0:
                fits = fits and mine_count == 0
            elif mine_count % their_count or mine_count // their_count <= 0:
                fits = False
            else:
                times.add(mine_count // their_count)
        if not fits or len(times) > 1:
            continue
        times_over = times.pop() if times else 1
        try:
            if are_conjugate(whole, Braid(tuple(power.generators) * times_over, n)):
                return Track(alpha, n, tuple(range(n)))
        except SuperSummitSetTooLarge:
            continue
    return None


def find_track(
    braid: Braid,
    max_crossings: int,
    max_phases: Optional[int] = None,
    n_tracks: int = 1,
    n_cores: int = 0,
) -> Track | None:
    """The braid as strands following tracks, if it is one of
    :func:`one_track_braids`: the same pattern
    (:class:`~braidpy.braid_pattern.BraidPattern`), proven, or, where the
    proof would be too long, nothing measured telling them apart.  Read off
    its word if it is uniform (:func:`uniform_track`), and a uniform braid
    written by another unit is found too (:func:`uniform_power`).

    Args:
        braid: The braid.
        max_crossings: The most crossings in ``α`` to look among.
        max_phases: The most phases; by default as many as the moving
            strands, which finds only uniform braids.
        n_tracks: How many tracks.
        n_cores: How many cores.

    Returns:
        Its track, or None if it is none of those searched.
    """
    n = braid.n_strands
    even = uniform_track(braid)
    if even is not None and (even.n_tracks, len(even.cores)) == (n_tracks, n_cores):
        return even
    if (n_tracks, n_cores) == (1, 0) and max_crossings:
        power = uniform_power(braid, max_crossings)
        if power is not None:
            return power
    mine = _cancelled(braid).pattern()
    for track in one_track_braids(
        n, max_phases or n - n_cores, max_crossings, n_tracks, n_cores
    ):
        theirs = _cancelled(track.braid()).pattern()
        if mine == theirs:  # fingerprints first, the search only if they agree
            return track
    return None
