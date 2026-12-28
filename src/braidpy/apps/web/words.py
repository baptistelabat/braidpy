# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braid words, flat or round a ring: laid as braidpy draws them, and as moves
on a ring of bobbins, for the page to make the braid move by move as on a
marudai."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, cast

from braidpy.apps.web._info import _braid_info, _unit
from braidpy.apps.web._result import (
    _result,
    _tighten,
    _timeline,
    family_colored,
    grouped,
)
from braidpy.apps.web._settings import DISK_ITERATIONS, Word
from braidpy.apps.web._spec import parse_word
from braidpy.apps.web._types import (
    BundleSection,
    DiskProgram,
    Example,
    Facts,
    Info,
    Result,
    Source,
    Spec,
    TubeSection,
)
from braidpy.apps.web.disks import _disk_in_step
from braidpy.utils import PALETTE

if TYPE_CHECKING:
    from braidpy.making.ring_program import RingProgram


def _ring_program(moves: Sequence[int], n_strands: int, mirrored: bool) -> DiskProgram:
    """Ring moves (:func:`braidpy.annulus_braid.ring_moves`) as a disk program for the page: the
    braid hanging free, as a disk braid does, and held only while the
    bobbins turn round it, twisting the yarns in.  Strand ``k`` starts in place ``k``
    round the ring, or ``n - 1 - k`` numbered the other way; each place is
    ``slots`` slots on from the last.

    A swap is three moves: the strand passing under goes most of the way
    first, the one passing over is then laid across it, and the first goes
    the rest of the way."""
    n = n_strands
    slots = 12
    at = [n - 1 - p if mirrored else p for p in range(n)]
    start = [0] * n
    for place, strand in enumerate(at):
        start[strand] = 1 + slots * place
    steps: list[list[list[int]]] = []
    for move in moves:
        index, sign = abs(move), (1 if move > 0 else -1)
        if index == n + 1:
            steps.append([[strand, sign * slots] for strand in range(n)])
            at = at[-1:] + at[:-1] if sign > 0 else at[1:] + at[:1]
            continue
        steps.append(_swapped(at, index - 1, index % n, sign, slots))
    return {
        "n_slots": n * slots,
        "clockwise": False,
        "start": start,
        "steps": steps,
        "twists": True,
        # Nothing but turns is a rope: held all the while it is laid up.
        "held": all(abs(move) == n + 1 for move in moves),
    }


def _swapped(at: list, a: int, b: int, sign: int, slots: int) -> list[list[int]]:
    """Two neighbouring places ``a`` and ``b`` swapping what they hold, as a
    disk makes it, ``slots`` slots apart; ``at`` is updated.

    Two strands cross in three moves: the strand passing under goes most of
    the way first, the one passing over (the one at ``b`` for a positive
    ``sign``) is then laid across it, and the first goes the rest of the
    way.  A strand beside an empty place just moves into it."""
    if at[a] is None or at[b] is None:
        moving = [[at[a], slots]] if at[a] is not None else []
        if at[b] is not None:
            moving = [[at[b], -slots]]
        at[a], at[b] = at[b], at[a]
        return moving
    over, under = (at[b], at[a]) if sign > 0 else (at[a], at[b])
    way = slots if under == at[a] else -slots
    most = round(0.75 * way)
    at[a], at[b] = at[b], at[a]
    return [[under, most], [over, -way], [under, way - most]]


def place_program(program: RingProgram, slots: int = 12) -> DiskProgram:
    """A ring program (:class:`braidpy.making.ring_program.RingProgram`) as a disk
    program for the page: each place ``slots`` slots on from the last, each
    swap made as :func:`_swapped` makes it, the braid hanging free.  An
    empty place holds no bobbin: a strand beside it moves into it.

    Args:
        program: The ring program.
        slots: Slots between neighbouring places.

    Returns:
        What the disk does, strands by index.
    """
    at = list(program.start)
    start = [0] * program.n_strands
    for place, strand in enumerate(at):
        if strand is not None:
            start[strand] = 1 + slots * place
    steps: list[list[list[int]]] = []
    for swap in program.swaps():
        moves = _swapped(
            at, swap.place, (swap.place + 1) % program.n_places, swap.sign, slots
        )
        if moves:
            steps.append(moves)
    return {
        "n_slots": program.n_places * slots,
        "clockwise": False,
        "start": start,
        "steps": steps,
        "twists": False,
        "held": False,
    }


def _ring_steps(program: DiskProgram):
    """A ring program (:func:`_ring_program`) as a disk's start and steps,
    as :func:`braidpy.geometry.take_off.disk_crossing_steps` takes them: strands by
    index, a turn of every bobbin one step, other moves one at a time."""
    start = dict(enumerate(program["start"]))
    n = len(start)
    steps: list[dict[int, int]] = []
    for step in program["steps"]:
        if len(step) == n and len({delta for _, delta in step}) == 1:
            steps.append({k: delta for k, delta in step})
        else:
            steps.extend({k: delta} for k, delta in step)
    return start, steps


def _word_round_ring(
    word: Sequence[int], n_strands: int, diameter: float, iterations: int
):
    """A ring word's braid, its flat word, laid round a ring, as a disk
    braid is: each crossing two neighbours swapping places, none rolled
    into a turn of the bobbins — a turn on a disk crosses nothing, and the
    twist it stands for would be lost.  Read back round the ring, it is the
    word.

    Returns:
        The braid, and its timeline, the ring seen from above."""
    from braidpy.geometry.take_off import disk_trajectories

    program = _ring_program(word, n_strands, False)
    start, steps = _ring_steps(program)
    n_slots = program["n_slots"]
    paths, clock, ring = _disk_in_step(
        start, steps, n_slots, diameter, iterations, clockwise=True
    )
    disk = disk_trajectories(start, steps, n_slots, clockwise=True)
    return paths, _timeline(disk, list(paths.points), "disk", clock, ring)


def _in_order(program: DiskProgram, keys: Sequence[Any]) -> DiskProgram:
    """A ring program, its strands numbered 0, 1, … renumbered in the
    order ``keys`` gives them, as the braid's strands are."""
    index = {int(k): i for i, k in enumerate(keys)}
    if all(index[k] == k for k in index):
        return program
    start = [0] * len(keys)
    for k, slot in enumerate(program["start"]):
        start[index[k]] = slot
    steps = [[[index[k], delta] for k, delta in step] for step in program["steps"]]
    return cast(DiskProgram, {**program, "start": start, "steps": steps})


def _shortened(text: str, most: int = 32) -> str:
    """A long word cut short for a title."""
    text = " ".join(text.split())
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0] + " …"


def _read_word(spec: Spec) -> tuple[list[int], int, list[int] | None]:
    """A word as the form gives it, made as many times as asked: its
    crossings in a row, its strands, and round a ring, its moves.

    Raises:
        ValueError: If it cannot be made so.
    """
    from braidpy.annulus_braid import solid_word
    from braidpy.band_canonical_form import artin_from_band
    from braidpy.braidword import parse_band_word

    layout = Word.layout.read(spec)
    if layout not in Word.layouts:
        raise ValueError("Strands are in a row, round a ring, or in band letters.")
    # In band letters, any two strands crossing behind those between
    # (braidpy.band_canonical_form): the same braid, in Artin's letters.
    word = (
        artin_from_band(parse_band_word(Word.word.read(spec)))
        if layout == "band"
        else parse_word(Word.word.read(spec))
    )
    if not word:
        raise ValueError("Give a braid word, for example 1 -2.")
    repeat = Word.repeat.read(spec)
    top = max(abs(g) for g in word)
    moves = None
    if layout == "ring":
        # Round a ring, the greatest move is taken for the seam's crossing.
        n_strands = Word.n_strands.read(spec, default=max(top, 2))
        if top > n_strands + 1:
            raise ValueError(
                f"On a ring of {n_strands} strands, moves go up to "
                f"{n_strands + 1}, a turn."
            )
        moves = word * repeat
        word = solid_word(moves, n_strands)
        if not word:
            raise ValueError("That ring word crosses nothing once laid flat.")
    else:
        needed = top + 1
        n_strands = Word.n_strands.read(spec, default=needed)
        if n_strands < needed:
            raise ValueError(f"σ{needed - 1} needs at least {needed} strands.")
        word = word * repeat
    if len(word) > Word.most_crossings:
        raise ValueError(
            f"That is over {Word.most_crossings} crossings: repeat it fewer times."
        )
    return word, n_strands, moves


def _word_title(spec: Spec) -> str:
    """A word's title, as the page shows it."""
    layout = Word.layout.read(spec)
    repeat = Word.repeat.read(spec)
    return (
        {"ring": "Ring word ", "band": "Band word "}.get(layout, "Braid word ")
        + _shortened(Word.word.read(spec))
        + (f", {repeat} times" if repeat > 1 else "")
    )


def _word_info(
    word: list[int], n_strands: int, moves: list[int] | None, repeat: int
) -> Info:
    """What is known of a word made as many times as asked, before its yarns
    are laid: as :func:`_braid_info` has it, and of its unit and, round a
    ring, its moves."""
    from braidpy.annulus_braid import solid_word
    from braidpy.pure_braid import repeating_unit

    info = _braid_info(word, n_strands)
    once = (
        solid_word(moves[: len(moves) // repeat], n_strands)
        if moves is not None
        else word[: len(word) // repeat]
    )
    _unit(info, once, n_strands, "repeat")
    if moves is not None:
        info["annular_word"] = " ".join(str(g) for g in moves)
        # Made round a core, as a tube: the word typed, made over and over.
        unit = repeating_unit(moves)
        info["ring_unit"] = " ".join(str(g) for g in unit)
        info["ring_strands"] = n_strands
        info["ring_repeats"] = len(moves) // len(unit)
    return info


# The longest word whose repeating unit is looked for, to group its strands.
_MOST_UNIT_LETTERS = 5000


def _word_facts(spec: Spec) -> Facts:
    """A word's title and what is known of it, its yarns not laid."""
    word, n_strands, moves = _read_word(spec)
    repeat = Word.repeat.read(spec)
    info = _word_info(word, n_strands, moves, repeat)
    info["n_strands"] = n_strands
    info["made"] = repeat
    return {"title": _word_title(spec), "info": info}


def _from_word(spec: Spec) -> Result:
    from braidpy.annulus_braid import ring_moves
    from braidpy.braid import Braid
    from braidpy.geometry.take_off import braid_word_trajectories, lay_yarns
    from braidpy.pure_braid import cycles, repeating_unit

    word, n_strands, moves = _read_word(spec)
    ring = moves is not None
    repeat = Word.repeat.read(spec)
    diameter = Word.yarn_diameter.read(spec)
    samples = (
        Word.samples
        if len(word) <= Word.samples_up_to
        else max(
            Word.fewest_samples, round(Word.samples * Word.samples_up_to / len(word))
        )
    )
    # However it is settled, a ring word is laid round a ring, as from a
    # disk, and a braid word in a line, as from a flat machine, its yarns
    # on their fell ring, the size of the braid.
    if ring:
        paths, timeline = _word_round_ring(
            word, n_strands, diameter, DISK_ITERATIONS.read(spec)
        )
    else:
        trajectories = braid_word_trajectories(
            Braid(word, n_strands), samples_per_crossing=samples
        )
        paths = lay_yarns(trajectories, yarn_diameter=diameter)
        paths = _tighten(paths, spec, diameter)
        timeline = _timeline(trajectories, list(paths.points), "line")
    keys = list(paths.points)
    info = _word_info(word, n_strands, moves, repeat)
    result = _result(
        _word_title(spec),
        paths,
        diameter,
        colors=[PALETTE[int(k) % len(PALETTE)] for k in keys],
        names=[f"Strand {k}" for k in keys],
        info=info,
        timeline=timeline,
    )
    # Made move by move round a ring: a ring word as it is written, a braid
    # word rolled onto the ring.
    if moves is not None:
        program = _ring_program(moves, n_strands, False)
    else:
        rolled, mirrored = ring_moves(word, n_strands)
        program = _ring_program(rolled, n_strands, mirrored)
    result["disk"] = _in_order(program, keys)
    result["info"]["made"] = repeat
    if not ring:
        # A word's tracks, as a machine's are found in its word: the strands
        # that go round one another when its repeating unit is made, the
        # cycles of the unit's permutation.  A word that repeats nothing is
        # its own unit; a pure unit leaves every strand alone on its track.
        unit = repeating_unit(word) if len(word) <= _MOST_UNIT_LETTERS else word
        found = {
            strand: (loop, place)
            for loop, slots in enumerate(cycles(Braid(unit, n_strands)))
            for place, strand in enumerate(slots)
        }
        grouped(
            result,
            "Track",
            [found[int(k)][0] if int(k) in found else None for k in keys],
            [found[int(k)][1] if int(k) in found else 0 for k in keys],
        )
        # Tracks tell something where there are several, one of them of
        # several strands: each in shades of one colour, along it (what the
        # page's "Shades of each group's color" does).  Where every strand is
        # alone on its track, or all go round one, the palette stays, a
        # colour each.
        tracks = [loop for loop, _ in found.values()]
        if 1 < len(set(tracks)) < len(tracks):
            family_colored(result, "Track")
        # And the loops of the closure of the whole word, which a pure word
        # leaves one strand to.
        loops = {
            strand: (loop, place)
            for loop, slots in enumerate(cycles(Braid(word, n_strands)))
            for place, strand in enumerate(slots)
        }
        grouped(
            result,
            "Loop",
            [loops[int(k)][0] if int(k) in loops else None for k in keys],
            [loops[int(k)][1] if int(k) in loops else 0 for k in keys],
        )
    return result


def _as_row(spec: Spec) -> tuple[list[int], int]:
    """A braid word, in whichever layout it is written, as a word in a row
    of Artin's letters, and its strands, the same braid once: a band word
    spelled out, each crossing and its undoing side by side taken out
    (:func:`~braidpy.shortening.free_reduced`); a ring word laid flat, its
    hole filled (:func:`~braidpy.annulus_braid.solid_word`)."""
    from braidpy.annulus_braid import solid_word
    from braidpy.band_canonical_form import artin_from_band
    from braidpy.braidword import parse_band_word
    from braidpy.shortening import free_reduced

    layout = Word.layout.read(spec)
    text = Word.word.read(spec)
    if layout == "band":
        word = list(free_reduced(artin_from_band(parse_band_word(text))))
    else:
        word = parse_word(text)
    if not word:
        raise ValueError("Give a braid word, for example 1 -2.")
    top = max(abs(g) for g in word)
    if layout == "ring":
        n_strands = Word.n_strands.read(spec, default=max(top, 2))
        return list(solid_word(word, n_strands)), n_strands
    return word, Word.n_strands.read(spec, default=top + 1)


def _written(word: Sequence[int], layout: str) -> str:
    """A word in a row of Artin's letters written in a layout, the same
    braid: as it is, in a row or round a ring, where no crossing is of the
    seam's; or read as band letters as it stands, never longer
    (:func:`~braidpy.band_canonical_form.band_letters`)."""
    from braidpy.band_canonical_form import band_letters, band_text

    if layout == "band":
        return band_text(band_letters(list(word)))
    return " ".join(str(g) for g in word)


def rewritten(spec: Spec, how: str, after: Sequence[int] | None = None) -> Spec:
    """A braid word, in a row, round a ring or in band letters, rewritten in
    place, as the page's buttons by the word ask: the description with its
    word, and its repeats, changed.  Each is worked on the braid, and the
    braid written back in the word's own layout (:func:`_as_row`,
    :func:`_written`); the word's own letters are kept where the rewrite is
    of them, repeated or cut to the unit it repeats.

    Args:
        spec: The braid word's description, as :func:`braidpy.apps.web.build`
            takes it.
        how: A layout, ``"row"``, ``"ring"`` or ``"band"``: the same braid
            written in that layout instead.  Or one of ``Word.rewrites``,
            each for the layouts it names: ``"mirror"``, the braid's mirror
            image across its length (the word read backwards, each crossing
            the other way: :meth:`~braidpy.braid.Braid.inverse`);
            ``"flip"``, across its width, the strands taken right to left
            (:meth:`~braidpy.braid.Braid.flip`); ``"turn"``, turned half a
            turn about its length, seen from behind
            (:meth:`~braidpy.braid.Braid.turn_around`); ``"handles"``, its
            handles taken away
            (:func:`~braidpy.handles_reduction.dehornoy_reduce_core`);
            ``"normal"``, its left normal form, written out: Garside's in a
            row (:func:`~braidpy.garside_canonical_form.normal_form_word`),
            Birman, Ko and Lee's in band letters
            (:meth:`~braidpy.braid.Braid.band_word`); ``"pure"``, written
            out as many times as it takes for every strand to come home,
            the repeats kept (:func:`~braidpy.pure_braid.closing_repeats`);
            ``"unit"``, cut to the unit it repeats, repeated as many times
            more: the word's own (:func:`~braidpy.pure_braid.repeating_unit`),
            or the braid's root repeated most
            (:func:`~braidpy.conjugacy.largest_root`), however the word is
            written, if that is repeated more.

        after: For ``"tube"``, the strands of the tube shown last, if the word
            is its rewriting: the next is shown (:func:`tube_section`).

    Returns:
        The description, its ``word``, ``n_strands`` and ``repeat`` those of
        the rewritten braid, and its ``layout`` the one asked for.

    Raises:
        ValueError: If the rewrite is not offered for the word's layout, or
            nothing is left of it, or it would be repeated more than the
            page allows, or it is pure already.
    """
    from braidpy.band_canonical_form import band_text
    from braidpy.braid import Braid
    from braidpy.conjugacy import SuperSummitSetTooLarge, largest_root
    from braidpy.garside_canonical_form import artin_left_normal_form, normal_form_word
    from braidpy.handles_reduction import HandleReductionMode, dehornoy_reduce_core
    from braidpy.pure_braid import closing_repeats, repeating_unit

    layout = Word.layout.read(spec)
    if layout not in Word.layouts:
        raise ValueError("Strands are in a row, round a ring, or in band letters.")
    word, n_strands = _as_row(spec)
    braid = Braid(word, n_strands)
    repeat = Word.repeat.read(spec)
    if how in Word.layouts:
        # The same braid in another layout: its repeats are those of the
        # word as written, the same braid again each time.
        return {
            **spec,
            "word": _written(word, how),
            "n_strands": n_strands,
            "layout": how,
        }
    if how not in Word.rewrites:
        raise ValueError(
            f"A braid word is rewritten one of {', '.join(Word.rewrites)}, or "
            f"written {', '.join(Word.layouts)}."
        )
    if layout not in Word.rewrites[how]:
        raise ValueError(f"A word {_LAYOUT_SAID[layout]} is not rewritten so.")
    # The word's own letters: band letters, ring moves or crossings.
    letters = Word.word.read(spec).split()
    text: str | None = None
    if how == "mirror":
        new = list(braid.inverse().generators)
    elif how == "flip":
        new = list(braid.flip().generators)
    elif how == "turn":
        new = list(braid.turn_around().generators)
    elif how == "handles":
        new = list(dehornoy_reduce_core(word, HandleReductionMode.FULL).generators)
    elif how == "normal":
        if layout == "band":
            new = word
            text = band_text(braid.band_word())
        else:
            new = normal_form_word(artin_left_normal_form(word, n_strands), n_strands)
    elif how == "tube":
        new = [int(g) for g in tube_section(spec, after)["word"].split()]
    elif how == "bundles":
        new = [int(g) for g in bundle_section(spec)["word"].split()]
    elif how == "pure":
        # The word itself made pure, written out as many times as that
        # takes; the braid made repeats it as often as before.
        times = closing_repeats(braid, limit=Word.repeat.high)
        if times is None:
            raise ValueError(
                f"Its strands come home only after over {Word.repeat.high} repeats."
            )
        if times == 1:
            raise ValueError("It is pure already: every strand comes home.")
        new = word * times
        text = " ".join(letters * times)
    else:
        # The unit as the word repeats it, letter by letter, or else the
        # braid's own root repeated more times (conjugacy.largest_root),
        # however the word is written: a normal form, handles and all.
        unit = repeating_unit(letters)
        times = len(letters) // len(unit)
        new, text = word, " ".join(unit)
        try:
            root, most = largest_root(braid, limit=Word.root_search)
        except SuperSummitSetTooLarge:
            root, most = braid, 1
        if most > times:
            new, times, text = [int(g) for g in root.generators], most, None
        repeat *= times
    if not new:
        raise ValueError("Nothing is left of the word: it is the trivial braid.")
    if not 1 <= repeat <= Word.repeat.high:
        raise ValueError(f"That would be repeated over {Word.repeat.high} times.")
    return {
        **spec,
        "word": text if text is not None else _written(new, layout),
        "n_strands": n_strands,
        "repeat": repeat,
    }


def tube_section(spec: Spec, after: Sequence[int] | None = None) -> TubeSection:
    """A braid word written to show one of its tubes: the braid, which keeps a
    round curve once read from another start, as ``c · y · c⁻¹``: the same
    braid, with a stretch ``y`` where the curve is round
    (:meth:`~braidpy.round_curves.RoundCurve.tube_form`).  A braid may have
    several tubes (:func:`~braidpy.round_curves.round_tubes`): each is shown
    in turn, the next after the one shown last, until there are no more.

    Args:
        spec: The braid word's description, as :func:`braidpy.apps.web.build`
            takes it.
        after: The strands, by where each starts from 0, of the tube shown
            last, if the word is its rewriting; None to start from the
            first.

    Returns:
        The word, where the curve is round in it, and which tube of how many.

    Raises:
        ValueError: If the braid keeps no round curve, or it cannot be found
            in reasonable time, or the word would be too long, or every
            tube has been shown.
    """
    from braidpy.apps.web._settings import MOST_BRAIDS_CLASSIFIED, MOST_TUBE_CROSSINGS
    from braidpy.braid import Braid
    from braidpy.conjugacy import SuperSummitSetTooLarge
    from braidpy.round_curves import round_tubes

    word, n_strands = _as_row(spec)
    braid = Braid(word, n_strands)
    try:
        tubes = round_tubes(braid, limit=MOST_BRAIDS_CLASSIFIED)
    except SuperSummitSetTooLarge as error:
        raise ValueError(
            "There is too much to look through to find its tubes."
        ) from error
    if not tubes:
        raise ValueError("It keeps no round curve: no strands run together as a tube.")
    shown = [curve.tube() for curve in tubes]
    at = shown.index(sorted(after)) + 1 if after and sorted(after) in shown else 0
    if at >= len(tubes):
        raise ValueError(f"Every tube is shown: {len(tubes)} of {len(tubes)}.")
    curve = tubes[at]
    tube_word, (start, end) = curve.tube_form()
    if len(tube_word) > MOST_TUBE_CROSSINGS:
        raise ValueError(
            f"Written to show a tube it would have {len(tube_word)} crossings,"
            f" over {MOST_TUBE_CROSSINGS}."
        )
    return {
        "word": " ".join(str(g) for g in tube_word),
        "n": n_strands,
        "rows": [start, end],
        "first": curve.first,
        "last": curve.last,
        "strands": curve.tube(),
        "number": at + 1,
        "of": len(tubes),
    }


def bundle_section(spec: Spec) -> BundleSection:
    """A braid word written to show its bundles: a braid that is a cable, once
    read from another start (:func:`~braidpy.cabling.find_cabling`), as
    ``start · cable · start⁻¹``: the same braid, its bundles side by side in
    the stretch ``cable``.

    Args:
        spec: The braid word's description, as :func:`braidpy.apps.web.build`
            takes it.

    Returns:
        The word, where ``cable`` is in it, and the bundles' sizes.

    Raises:
        ValueError: If no bundles are found, or it cannot be told in reasonable
            time, or the word would be too long.
    """
    from braidpy.apps.web._settings import MOST_BRAIDS_CLASSIFIED, MOST_TUBE_CROSSINGS
    from braidpy.braid import Braid
    from braidpy.cabling import cable, find_cabling
    from braidpy.conjugacy import SuperSummitSetTooLarge

    word, n_strands = _as_row(spec)
    try:
        found = find_cabling(
            Braid(word, n_strands), conjugates=True, limit=MOST_BRAIDS_CLASSIFIED
        )
    except SuperSummitSetTooLarge as error:
        raise ValueError(
            "There is too much to look through to find its bundles."
        ) from error
    if found is None or all(size == 1 for size in found.sizes):
        raise ValueError("No strands lie together as bundles in it.")
    start = [int(g) for g in (found.start.generators if found.start else ())]
    back = [-g for g in reversed(start)]
    # The outer braid as short as it is found: a crossing and its inverse is none.
    made = [int(g) for g in cable(found.outer.shortened(), found.inner).generators]
    shown = start + made + back
    if len(shown) > MOST_TUBE_CROSSINGS:
        raise ValueError(
            f"Written to show its bundles it would have {len(shown)} crossings,"
            f" over {MOST_TUBE_CROSSINGS}."
        )
    return {
        "word": " ".join(str(g) for g in shown),
        "n": n_strands,
        "rows": [len(start), len(start) + len(made)],
        "sizes": list(found.sizes),
    }


# How the page says a layout, in an error.
_LAYOUT_SAID = {"row": "in a row", "ring": "round a ring", "band": "in band letters"}


def _word_entry() -> Source:
    from braidpy.catalogs.braids import word_examples

    return {
        "title": "Braid word",
        "defaults": dict(Word.starts),
        "examples": cast(list[Example], word_examples()),
        "rewrites": {how: list(layouts) for how, layouts in Word.rewrites.items()},
    }


SOURCES: dict[str, tuple[Callable[[], Source], Callable[[Spec], Result]]] = {
    "word": (_word_entry, _from_word)
}
