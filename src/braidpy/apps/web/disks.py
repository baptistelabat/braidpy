# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Disk braids: kumihimo's own S/R moves, a mobidai braid, an Ashley solid
sinnet.  Each is laid round a ring with its rows in the order the disk
makes their crossings, so the page can show the disk and the braid in step,
and comes with its moves, for the page to make it move by move as on a
marudai."""

from __future__ import annotations

import re
from collections.abc import Callable, Hashable, Sequence
from typing import TYPE_CHECKING, Any, Optional, cast

import numpy as np

from braidpy.apps.web._info import _disk_info, _disk_unit
from braidpy.apps.web._result import (
    _hues,
    _place_cores,
    _result,
    _tightened,
    _timeline,
    _with_core,
    grouped,
    tracks_colored,
)
from braidpy.apps.web._settings import (
    CORE_COLOR,
    DISK_CORE,
    DISK_CORE_KINDS,
    DISK_ITERATIONS,
    DISK_YARN,
    OWN,
    Kumihimo,
    Mobidai,
    Shape,
    Sinnet,
)
from braidpy.apps.web._spec import (
    _moves_text,
    _numbers,
    defaults,
    parse_move_groups,
    parse_moves,
    together_in,
)
from braidpy.apps.web._types import (
    Clock,
    DiskProgram,
    DrawnLine,
    Entry,
    Example,
    Result,
    ShapeDrawing,
    Source,
    Spec,
)

if TYPE_CHECKING:
    from braidpy.making.ashley_solid_sinnet import AshleySolidSinnet


def _sinnets():
    """The catalogue of Ashley's solid sinnets, by name, read when asked."""
    from braidpy.catalogs.solid_sinnets import CATALOG

    return CATALOG


def _mobidais():
    """The catalogue of kumihimo disk (mobidai) braids, by name, read when
    asked."""
    from braidpy.catalogs.mobidai import CATALOG

    return CATALOG


def _disk_program(
    start, steps, n_slots: int, clockwise: bool, keys: Sequence[Hashable]
) -> DiskProgram:
    """What a disk does, for the page to make the braid itself, move by
    move: each strand's slot to start with, in the order of the strands
    given, and per step the strands that move, by index, and by how many
    slots."""
    index = {k: i for i, k in enumerate(keys)}
    return {
        "n_slots": int(n_slots),
        "clockwise": bool(clockwise),
        "start": [int(start[k]) for k in keys],
        "steps": [
            [[index[k], int(delta)] for k, delta in step.items() if delta]
            for step in steps
        ],
    }


# A disk braid's core, by name among its strands.
CORE_NAME = "core"


def _disk_core(spec: Spec) -> str:
    """The core asked for down the disk's middle: none, yarn or rigid."""
    core = DISK_CORE.read(spec)
    if core not in DISK_CORE_KINDS:
        raise ValueError(f"A disk's core is one of {', '.join(DISK_CORE_KINDS)}.")
    return core


def _disk_in_step(
    start,
    steps,
    n_slots: int,
    diameter: float,
    iterations: int,
    clockwise: bool,
    core: str = "none",
):
    """A disk's braid, laid round a ring with its rows made in the order
    the disk makes their crossings — as the side view of
    :class:`~braidpy.visualization.disk_animation.BraidGrowth` does — so the page can show
    the disk and the braid in step.

    A core goes down the disk's middle, as kumihimo braids round one: it
    stands on the ring's axis, the yarns drawn in round it, of yarn or
    rigid as a machine's core is (:func:`braidpy.apps.web.machines._cored`).

    Returns:
        The braid, and its clock: the disk's time at each crossing, and the
        braid's then; and the ring, without the core.
    """
    from braidpy.geometry.take_off import (
        crossing_rows,
        disk_crossing_steps,
        lay_yarns,
        ring_trajectories,
    )

    order, crossings, made_at = disk_crossing_steps(start, steps, n_slots)
    if not crossings:
        raise ValueError("These moves cross no strands: there is no braid.")
    rows = crossing_rows(order, crossings, in_turn=True)
    cores = [] if core == "none" else [CORE_NAME]
    # The core a yarn as thick as the others.
    ring = ring_trajectories(
        order,
        crossings,
        diameter,
        clockwise=clockwise,
        rows=rows,
        core_diameter=diameter if cores else 0.0,
    )
    laid = _with_core(ring, CORE_NAME) if cores else ring
    paths = lay_yarns(laid, take_off=1.5 * diameter, yarn_diameter=diameter)
    paths = _place_cores(paths, cores)
    paths = _tightened(
        paths, diameter, iterations, rigid=cores if core == "rigid" else []
    )
    clock = {
        "source": [0.0, *map(float, made_at), float(len(steps))],
        "braid": [0.0, *(r + 0.5 for r in rows), float(rows[-1] + 1)],
    }
    return paths, clock, ring


def _cored(result: Result, core: str, keys: Sequence[Hashable], program) -> Result:
    """A disk braid's result with the moves for the page's marudai, round
    its core if it has one: the core grey, named, after the yarns, and the
    note saying so."""
    result["disk"] = program
    if core == "none":
        return result
    program["core"] = core
    for strand, key in zip(result["strands"], keys):
        if key == CORE_NAME:
            strand["name"] = "Core"
            strand["colour"] = CORE_COLOR
    kind = "rigid, it stays straight" if core == "rigid" else "of yarn, it gives way"
    result["notes"] = [
        *result["notes"],
        (
            f"Braided round a core down the disk's middle, drawn in grey: {kind}. "
            "The word is the yarns' alone."
        ),
    ]
    return result


def _kumihimo_cycles(pattern: str, n_strands: int):
    """A kumihimo pattern's disk: where its strands start, its steps and how
    many slots it has, in the order :func:`_disk_unit` takes them."""
    from braidpy.geometry.take_off import kumihimo_steps

    n_slots, start, steps = kumihimo_steps(pattern, n_strands)
    return start, steps, n_slots


def _from_kumihimo(spec: Spec) -> Result:
    """A kumihimo pattern of S and R moves, repeated so many times on so
    many strands, made on its disk, round a core if asked."""
    from braidpy.geometry.take_off import kumihimo_steps, kumihimo_trajectories

    pattern = re.sub(r"\s+", "", Kumihimo.pattern.read(spec)).upper()
    n_strands = Kumihimo.n_strands.read(spec)
    repeat = Kumihimo.repeat.read(spec)
    diameter = DISK_YARN.read(spec)
    core = _disk_core(spec)
    n_slots, start, steps = kumihimo_steps(pattern * repeat, n_strands)
    paths, clock, ring = _disk_in_step(
        start,
        steps,
        n_slots,
        diameter,
        DISK_ITERATIONS.read(spec),
        clockwise=False,
        core=core,
    )
    disk = kumihimo_trajectories(pattern * repeat, n_strands)
    if core != "none":
        disk = _with_core(disk, CORE_NAME)
    result = _result(
        f"Kumihimo {pattern} × {repeat}, {n_strands} strands",
        paths,
        diameter,
        colors=_hues(n_strands),
        info=_disk_unit(
            _disk_info(start, steps, n_slots, clockwise=False),
            lambda k: _kumihimo_cycles(pattern * k, n_strands),
            False,
            "repeat",
        ),
        timeline=_timeline(disk, list(paths.points), "disk", clock, ring),
    )
    keys = list(paths.points)
    yarns = [k for k in keys if k != CORE_NAME]
    result = _cored(
        result, core, keys, _disk_program(start, steps, n_slots, False, yarns)
    )
    result["info"]["made"] = repeat
    return result


def _from_mobidai(spec: Spec) -> Result:
    """A kumihimo disk (mobidai) braid, catalogued or your own — its slots,
    the slots its strands start in, its moves and the shift after each
    cycle — made so many cycles, round a core if asked."""
    from braidpy.catalogs.mobidai import CatalogedMobidai
    from braidpy.geometry.take_off import mobidai_steps, mobidai_trajectories
    from braidpy.making.mobidai import strand_orbits

    mobidais = _mobidais()
    name = Mobidai.name.read(spec)
    if name == OWN:
        n_slots = Mobidai.n_slots.read(spec)
        slots = _numbers(spec.get("slots", ""), "slots the strands start in")
        if len(set(slots)) < len(slots):
            raise ValueError("Two strands start in the same slot.")
        if not all(1 <= slot <= n_slots for slot in slots):
            raise ValueError(f"Slots are numbered from 1 to {n_slots}.")
        typed = parse_move_groups(str(spec.get("moves", "")))
        moves = [move for step in typed for move in step]
        if not all(1 <= p <= n_slots for move in moves for p in move):
            raise ValueError(f"Moves are between slots 1 to {n_slots}.")
        entry = CatalogedMobidai(
            name="your own disk braid",
            n_slots=n_slots,
            initial_slots=tuple(zip(slots, _hues(len(slots)))),
            moves=tuple(moves),
            n_shift_after_cycle=Mobidai.shift.read(spec),
            source="",
            together=together_in(typed),
            by_track=True,
        )
    elif name in mobidais:
        entry = mobidais[name].make()
    else:
        raise ValueError(f"No mobidai braid {name!r}: one of {sorted(mobidais)}.")
    config = entry.to_config()
    # A catalogued braid's own number of cycles, if it has one.
    cycles = Mobidai.cycles.read(
        spec, mobidais[name].cycles if name in mobidais else None
    )
    diameter = DISK_YARN.read(spec)
    core = _disk_core(spec)
    start, steps = mobidai_steps(config, cycles)
    clockwise = getattr(config, "is_clockwise", True)
    paths, clock, ring = _disk_in_step(
        start,
        steps,
        config.n_slots,
        diameter,
        DISK_ITERATIONS.read(spec),
        clockwise=clockwise,
        core=core,
    )
    # Coloured by strand, in the order the braid gives them.
    color_of = {k: color for k, (_, color) in zip(start, entry.initial_slots)}
    color_of[CORE_NAME] = CORE_COLOR
    disk = mobidai_trajectories(config, n_cycles=cycles, slot_offset=0.5)
    if core != "none":
        disk = _with_core(disk, CORE_NAME)
    result = _result(
        f"{entry.name[0].upper()}{entry.name[1:]}, {cycles} cycles",
        paths,
        diameter,
        colors=[color_of[k] for k in paths.points],
        info=_disk_unit(
            _disk_info(start, steps, config.n_slots, clockwise),
            lambda k: (*mobidai_steps(config, k), config.n_slots),
            clockwise,
        ),
        timeline=_timeline(disk, list(paths.points), "disk", clock, ring),
    )
    keys = list(paths.points)
    yarns = [k for k in keys if k != CORE_NAME]
    result = _cored(
        result,
        core,
        keys,
        _disk_program(start, steps, config.n_slots, clockwise, yarns),
    )
    result["info"]["made"] = cycles
    # The track each strand goes round the disk, the slots it goes through.
    orbit = strand_orbits(config)
    grouped(
        result,
        "Track",
        [orbit[k][0] if k in orbit else None for k in keys],
        [orbit[k][1] if k in orbit else 0 for k in keys],
    )
    # Colors nobody chose, a catalogued braid's default or a disk of your own:
    # each track in shades of one color.
    if entry.by_track:
        tracks_colored(result)
    # And the loops of the braid made, which a drifting disk spreads over
    # more of its strands than a track holds: the tracks, seen as the cycles
    # go on, exchange their places and become one.
    _loops(result, config, keys)
    return result


def _loops(result: Result, config, keys) -> None:
    """The strands grouped by the loop of the braid's closure they are on:
    the cycles of the permutation of the braid of the cycles made.  The word
    numbers the strands in order round the disk from slot 1."""
    from braidpy.braid import Braid
    from braidpy.pure_braid import cycles

    word = result["info"].get("word")
    if not word:
        return
    order = sorted(range(len(config.strands)), key=lambda i: config.strands[i].position)
    ring = {strand: place for place, strand in enumerate(order)}
    found = {
        strand: (loop, place)
        for loop, slots in enumerate(
            cycles(Braid([int(g) for g in word.split()], result["info"]["n_strands"]))
        )
        for place, strand in enumerate(slots)
    }
    grouped(
        result,
        "Loop",
        [found[ring[k]][0] if k in ring and ring[k] in found else None for k in keys],
        [found[ring[k]][1] if k in ring and ring[k] in found else 0 for k in keys],
    )


def from_b3d(text: str) -> Spec:
    """A design saved by braid3d, as your own mobidai braid's description
    (:func:`~braidpy.apps.b3d.mobidai_from_b3d`): its disk, where each yarn
    starts, in its colour, a cycle's moves and how many cycles.

    Args:
        text: The ``.b3d`` file's text.

    Returns:
        The description, for the page to fill its fields with and make.

    Raises:
        ValueError: If the file holds no design, or one not read here.
    """
    from braidpy.apps.b3d import mobidai_from_b3d

    entry, cycles = mobidai_from_b3d(text, most_slots=Mobidai.n_slots.high)
    if cycles > Mobidai.cycles.high:
        raise ValueError(
            f"It repeats {cycles} times: a mobidai braid is made at most "
            f"{Mobidai.cycles.high} times."
        )
    return cast(
        Spec,
        {
            "source": "mobidai",
            "name": OWN,
            "n_slots": entry.n_slots,
            "slots": " ".join(str(slot) for slot, _ in entry.initial_slots),
            "moves": _moves_text(entry.moves, entry.together),
            "shift": 0,
            "cycles": cycles,
            "colours": ",".join(color for _, color in entry.initial_slots),
        },
    )


_CELL = re.compile(r"(-?\d+),(-?\d+)([\^vbrtl]?)")
# A diagonal grid's quarters of a square, as a link names them: below, to
# the right, above, to the left.
_QUARTERS = "brtl"


def _cells(grid: str, text: str) -> list[tuple[int, ...]]:
    """Cells as a link gives them: ``i,j`` on the square and skewed grids; ``i,jb``,
    ``i,jr``, ``i,jt`` or ``i,jl`` for the quarter of that square below,
    right of, above or left of its middle on the diagonal grid; ``i,j^``
    for the triangle pointing up from point (i, j) of the triangular grid,
    ``i,jv`` for the one pointing down beside it."""
    from braidpy.making.ashley_grid import CELL_PARTS

    cells: list[tuple[int, ...]] = []
    for i, j, which in _CELL.findall(text):
        if not CELL_PARTS[grid]:
            cells.append((int(i), int(j)))
        elif grid == "diagonal":
            cells.append((int(i), int(j), _QUARTERS.index(which or "b")))
        else:
            cells.append((int(i), int(j), int(which == "v")))
    return cells


def _cell_text(grid: str, cell: tuple[int, ...]) -> str:
    """A cell as :func:`_cells` reads it."""
    which = {"diagonal": _QUARTERS, "triangle": "^v"}.get(grid, "")
    return f"{cell[0]},{cell[1]}" + (which[cell[2]] if which else "")


def _beside(
    grid: str, cells: list[tuple[int, ...]], room: int = 1
) -> list[tuple[int, ...]]:
    """The cells within so many rings of these, not among them: those a
    shape can grow by.  The first ring is the cells sharing a side with the
    shape; each next ring those sharing a side with the one before."""
    from braidpy.making.ashley_grid import CELL_PARTS, _cell_points

    def sides(cell):
        points = _cell_points(grid, cell)
        return {frozenset(side) for side in zip(points, points[1:] + points[:1])}

    parts: list[tuple[int, ...]] = [(part,) for part in CELL_PARTS[grid]] or [()]
    taken = set(cells)
    ring = list(cells)
    offered: set[tuple[int, ...]] = set()
    for _ in range(room):
        edges = set().union(*(sides(cell) for cell in ring))
        near = {
            (cell[0] + di, cell[1] + dj, *which)
            for cell in ring
            for di in (-1, 0, 1)
            for dj in (-1, 0, 1)
            for which in parts
        }
        ring = [cell for cell in near - taken - offered if sides(cell) & edges]
        offered.update(ring)
    return sorted(offered)


def _clickable(grid: str, cells: list[tuple[int, ...]], cell: tuple[int, ...]) -> bool:
    """Whether the shape is still one, its cells meeting by their sides,
    with this cell taken off it or added."""
    from braidpy.making.ashley_grid import grid_outline

    toggled = set(cells) ^ {cell}
    try:
        grid_outline(grid, sorted(toggled))
    except ValueError:
        return False
    return True


def _from_shape(spec: Spec) -> Result:
    """A sinnet from the shape it is to take, as Ashley draws it
    (:func:`braidpy.making.ashley.sinnet_from_shape`), drawn as he draws
    it, its grid's cells beside, to change the shape by."""
    sinnet, drawing, called = _shape_sinnet(spec)
    result = _sinnet_result(sinnet, spec, Shape.cycles.read(spec), called, drawing)
    result["ashley_shape"] = drawing
    return result


def _track_plan_timeline(drawing: ShapeDrawing, disk, keys, clock, n_moves: int):
    """A sinnet from a shape seen from above as its track plan: each strand
    its bobbin going round the shape's tracks
    (:func:`braidpy.making.track_plan.bobbin_trajectories`), a move a unit
    of time; the tracks in their colours, the spaces numbered, the shape's
    outline under them; and the clock of the braid laid from its disk
    (:func:`_disk_in_step`), its disk's steps told in moves, the slides
    after a move taking none."""
    from braidpy.geometry.take_off import StrandTrajectories
    from braidpy.making.track_plan import bobbin_trajectories, track_paths

    places = bobbin_trajectories(drawing, n_moves, _TRACK_PLAN_SUBSTEPS)
    order = sorted(keys, key=lambda k: int(k))
    traj = StrandTrajectories(
        times=np.arange(len(places)) / _TRACK_PLAN_SUBSTEPS,
        xy={k: places[:, i] for i, k in enumerate(order)},
        outlines=tuple(
            np.asarray([*loop, loop[0]], dtype=float)
            for loop in [drawing["outline"], *drawing["holes"]]
        ),
        axis=tuple(np.mean(np.asarray(drawing["spaces"], dtype=float), axis=0)),
        slots=tuple(
            (float(x), float(y), str(k + 1))
            for k, (x, y) in enumerate(drawing["spaces"])
        ),
    )
    # How many moves are made before each of the disk's steps.
    before = np.cumsum([0, *(" → " in label for label in disk.labels)])

    def in_moves(t: float) -> float:
        step = min(int(t), len(disk.labels) - 1)
        moving = " → " in disk.labels[step]
        return float(before[step] + (min(t - step, 1.0) if moving else 0.0))

    told: Clock = {
        "source": [in_moves(t) for t in clock["source"]],
        "braid": clock["braid"],
    }
    # Its tracks as a machine's are, with no turns of a gear to arrow.
    tracks: list[tuple[str, Any, Any, list[str]]] = [
        (drawing["track_colors"][track - 1], points, np.zeros((0, 5)), [])
        for track, points in sorted(track_paths(drawing).items())
    ]
    return _timeline(traj, keys, "machine", told, tracks=tracks)


def shape_drawing(spec: Spec) -> ShapeDrawing:
    """A sinnet from a shape, drawn as Ashley draws it, without its braid:
    for Braid Studio to show at once, before the yarns are laid, which takes
    many times longer.

    Args:
        spec: Braid Studio's description of the shape (:class:`Shape`).

    Returns:
        The drawing, as :func:`braidpy.apps.web.build` gives it as ``ashley_shape``.
    """
    return _shape_sinnet(spec)[1]


def _shape_sinnet(spec: Spec) -> tuple[AshleySolidSinnet, ShapeDrawing, str]:
    """A sinnet from the shape asked for, named for it; Ashley's drawing of
    it; and how the page calls it, the shape started from or your own."""
    import dataclasses

    from braidpy.making.ashley import (
        corner_spaces,
        shape_diagram,
        shape_tracks,
        sinnet_from_shape,
        sinnet_spec,
    )
    from braidpy.making.ashley_grid import (
        GRID_SYMMETRIES,
        cell_images,
        cell_outline,
        grid_halfway,
        grid_lines,
        grid_outline,
        grid_shape,
        shape_center,
    )
    from braidpy.making.track_plan import track_color

    grid = Shape.grid.read(spec)
    if grid not in Shape.grids:
        raise ValueError(f"No grid {grid!r}: one of {sorted(Shape.grids)}.")
    name = Shape.shape.read(spec)
    if name not in Shape.shapes[grid]:
        raise ValueError(
            f"No shape {name!r} on that grid: one of {sorted(Shape.shapes[grid])}."
        )
    cells = grid_shape(grid, name, Shape.size.read(spec), Shape.height.read(spec))
    if Shape.cells.read(spec).strip():
        cells = _cells(grid, Shape.cells.read(spec))
    outline, *holes = grid_outline(grid, cells)
    across = grid_lines(grid)
    halfway = grid_halfway(grid)
    lines, joins, bights = shape_diagram(outline, holes, across, halfway)
    direction = Shape.direction.read(spec)
    if direction not in Shape.directions:
        raise ValueError(
            f"No direction {direction!r}: one of {sorted(Shape.directions)}."
        )
    turned = sorted(set(_numbers(Shape.turned.read(spec) or "0", "tracks")) - {0})
    # A space named holds a strand more from the start; named with a minus,
    # a strand less, down to none.
    extra = [0] * len(bights)
    for named in re.findall(r"-?\d+", Shape.extra.read(spec)):
        space = abs(int(named))
        if not 1 <= space <= len(bights):
            raise ValueError(f"Spaces are numbered 1 to {len(bights)}.")
        extra[space - 1] += -1 if named.startswith("-") else 1
    for space in corner_spaces(outline, holes, across, halfway):
        extra[space - 1] += Shape.corners.read(spec)
    sinnet = sinnet_from_shape(
        outline,
        extra=extra,
        turned=turned,
        order=Shape.order.read(spec),
        all_right=direction == "anticlockwise",
        holes=holes,
        across=across,
        halfway=halfway,
    )
    emptied = [k + 1 for k, n in enumerate(sinnet.initial_counts_per_space) if n < 0]
    if emptied:
        raise ValueError(f"Space {emptied[0]} has no strand left to take off.")
    if sinnet.n_strands > Shape.most_strands:
        raise ValueError(f"That is over {Shape.most_strands} strands.")
    track_of = {
        k: number
        for number, track in enumerate(shape_tracks(sinnet.moves), start=1)
        for k in track
    }
    # Each move along a line joining its two spaces; two lines may join the
    # same two, as across an oblong, either taking either move.
    free = list(range(len(lines)))
    drawn: list[DrawnLine] = []
    for k, (a, b) in enumerate(sinnet.moves):
        line = next(i for i in free if sorted(joins[i]) == sorted((a, b)))
        free.remove(line)
        ends = lines[line].ends if joins[line][0] == a else lines[line].ends[::-1]
        drawn.append(
            {
                "start": list(ends[0]),
                "end": list(ends[1]),
                "track": track_of[k],
                "source": a,
                "target": b,
            }
        )
    beside = _beside(grid, cells, Shape.room.read(spec))
    first_ring = set(_beside(grid, cells))
    images = cell_images(grid, cells, [*sorted(set(cells)), *beside])
    drawing: ShapeDrawing = {
        "outline": [list(corner) for corner in outline],
        "holes": [[list(corner) for corner in hole] for hole in holes],
        "lines": drawn,
        "spaces": [list(bight) for bight in bights],
        "counts": list(sinnet.initial_counts_per_space),
        "tracks": len(set(track_of.values())),
        "track_colors": [
            track_color(k, len(set(track_of.values())))
            for k in range(len(set(track_of.values())))
        ],
        # The same sinnet as your own on Ashley's stand, as many cycles.
        "stand": sinnet_spec(sinnet, cycles=Shape.cycles.read(spec)),
        "cells": [
            {
                "name": _cell_text(grid, cell),
                "points": [list(p) for p in cell_outline(grid, cell)],
                "in": taken,
                # Checked alone only for the cells to add or take off by a
                # click; further cells are for painting, many at once.
                "clickable": (
                    _clickable(grid, cells, cell)
                    if taken or cell in first_ring
                    else True
                ),
                "images": {
                    name: _cell_text(grid, image)
                    for name, image in images[cell].items()
                },
            }
            for taken, group in (
                (True, sorted(set(cells))),
                (False, beside),
            )
            for cell in group
        ],
        "symmetries": list(GRID_SYMMETRIES[grid]),
        "center": list(shape_center(grid, cells)),
    }
    # Called as the shape started from, or the shape's own cells.
    own = bool(Shape.cells.read(spec).strip())
    title = Shape.shapes[grid][name]
    noun = (
        None if own else title[0].lower() + title[1:] if title[1:2].islower() else title
    )
    named = dataclasses.replace(sinnet, shape=noun)
    called = "Your own shape," if own else "From a shape,"
    return named, drawing, called


def _from_sinnet(spec: Spec) -> Result:
    """An Ashley solid sinnet, catalogued or your own — the strands in each
    space and its moves — made on its disk so many cycles, with the shape it
    is made from, if a shape makes it (:func:`_shape_of`)."""
    sinnet, name, called, cycles = _sinnet_asked(spec)
    result = _sinnet_result(sinnet, spec, cycles, called)
    shaped = _shape_of(sinnet, name, cycles)
    if shaped is not None:
        result["shape_of"] = shaped
    return result


def _sinnet_asked(spec: Spec) -> tuple[AshleySolidSinnet, str, str, int]:
    """The sinnet asked for, catalogued or your own; its name, how the page
    calls it, and how many cycles it is made."""
    from braidpy.making.ashley_solid_sinnet import AshleySolidSinnet

    sinnets = _sinnets()
    name = Sinnet.name.read(spec)
    if name == OWN:
        counts = _numbers(spec.get("counts", ""), "strands in each space")
        if len(counts) < 2 or min(counts) < 0 or sum(counts) < 2:
            raise ValueError("Give two spaces or more, holding two strands or more.")
        if sum(counts) > Sinnet.most_strands:
            raise ValueError(f"That is over {Sinnet.most_strands} strands.")
        moves = parse_moves(str(spec.get("moves", "")))
        if not all(1 <= p <= len(counts) for move in moves for p in move):
            raise ValueError(f"Moves are between spaces 1 to {len(counts)}.")
        sinnet = AshleySolidSinnet(counts, moves)
    elif name in sinnets:
        sinnet = sinnets[name].make()
    else:
        raise ValueError(f"No sinnet {name!r}: one of {sorted(sinnets)}.")
    called = "Your own" if name == OWN else f"ABOK #{name.split('_')[1]},"
    # A catalogued sinnet's own number of cycles, if it has one.
    own = sinnets[name].cycles if name in sinnets else None
    return sinnet, name, called, Sinnet.cycles.read(spec, own)


def shape_of(spec: Spec) -> Spec | None:
    """The shape a sinnet asked for is made from, from its moves alone,
    without making it: for Braid Studio to offer at once, before the yarns
    are laid (:func:`_shape_of`).

    Args:
        spec: Braid Studio's description of the sinnet (:class:`Sinnet`).

    Returns:
        The shape, as Braid Studio asks for it; None if no shape makes it.
    """
    sinnet, name, _, cycles = _sinnet_asked(spec)
    return _shape_of(sinnet, name, cycles)


def _shape_of(sinnet, name: str, cycles: int) -> Spec | None:
    """The shape a sinnet is made from, as Braid Studio asks for it, if it
    has one: the book's that a shape draws as the catalogue gives it
    (:data:`braidpy.catalogs.solid_sinnets.DRAWN`); else the first shape on
    a grid drawn on the principle of its moves
    (:func:`braidpy.making.ashley_grid.shapes_from_moves`), with as many strands
    more or less in its spaces as the sinnet has, kept if that shape's
    sinnet is this one, move for move, in either order of the moves
    (``Shape.orders``).  None if no shape makes it."""
    from braidpy.catalogs.solid_sinnets import DRAWN
    from braidpy.making.ashley_grid import shapes_from_moves

    if name in DRAWN:
        drawn = {k: v for k, v in DRAWN[name].items() if k != "makes"}
        return cast(Spec, {"source": "shape", **drawn, "cycles": cycles})
    for found in shapes_from_moves(sinnet.moves):
        if found.grid is None or not found.same_lines:
            continue
        own = list(found.sinnet.initial_counts_per_space)
        wanted = list(sinnet.initial_counts_per_space)
        if len(own) != len(wanted):
            continue
        extra = [
            str(space if more > 0 else -space)
            for space, (have, want) in enumerate(zip(own, wanted), start=1)
            for more in [want - have]
            for _ in range(abs(more))
        ]
        for order in Shape.orders:
            spec = cast(
                Spec,
                {
                    "source": "shape",
                    "grid": found.grid,
                    "shape": found.shape,
                    "size": found.size,
                    "height": found.height,
                    **({"order": order} if order != Shape.order.default else {}),
                    **({"direction": "anticlockwise"} if sinnet.all_right else {}),
                    **({"extra": " ".join(extra)} if extra else {}),
                    "cycles": cycles,
                },
            )
            try:
                made, _, _ = _shape_sinnet(spec)
            except ValueError:
                continue
            if (
                list(made.moves) == list(sinnet.moves)
                and list(made.initial_counts_per_space) == wanted
            ):
                return spec
    return None


def _sinnet_result(
    sinnet,
    spec: Spec,
    cycles: int,
    called: str,
    drawing: Optional[ShapeDrawing] = None,
) -> Result:
    """A sinnet made on its disk, so many cycles, called so.  From a shape,
    its ``drawing``: laid as on its disk, the braid being the sinnet's, but
    seen from above as its track plan (:func:`_track_plan_timeline`); made on
    a marudai from the same moves as the sinnet from its moves is."""
    from braidpy.geometry.take_off import disk_trajectories
    from braidpy.making.ashley_solid_sinnet import strand_colors, strand_tracks

    diameter = DISK_YARN.read(spec)
    disk = sinnet.disk(cycles)
    paths, clock, ring = _disk_in_step(
        disk.start,
        disk.steps,
        disk.n_slots,
        diameter,
        DISK_ITERATIONS.read(spec),
        clockwise=False,
    )
    seen = disk_trajectories(
        disk.start,
        disk.steps,
        disk.n_slots,
        clockwise=False,
        slot_offset=disk.slot_offset,
        slot_names={
            disk.middle_slot(space): str(space) for space in range(1, disk.n_spaces + 1)
        },
    )
    seen = _with_sectors(seen, disk)
    notes = []
    counts = list(sinnet.initial_counts_per_space)
    for source, target in sinnet.moves:
        counts[source - 1] -= 1
        counts[target - 1] += 1
    if counts != list(sinnet.initial_counts_per_space):
        notes.append(
            "Its moves do not bring every space back to its count after a "
            "cycle: the catalogue's moves may be mistranscribed."
        )
    info = _disk_info(disk.start, disk.steps, disk.n_slots, clockwise=False)

    def worked(k: int):
        made = sinnet.disk(k)
        return made.start, made.steps, made.n_slots

    # Cycles that do not come back to the counts they started from do not
    # repeat: there is no saying when they are pure.
    if not notes:
        _disk_unit(info, worked, False)
    if sinnet.shape:
        info["expected_shape"] = sinnet.shape
    result = _result(
        f"{called} {sinnet.n_strands}-strand {sinnet.shape or 'sinnet'}, "
        f"{cycles} cycles",
        paths,
        diameter,
        colors=[strand_colors(sinnet.n_strands)[int(k) - 1] for k in paths.points],
        info=info,
        notes=notes,
        timeline=(
            _timeline(seen, list(paths.points), "disk", clock, ring)
            if drawing is None
            else _track_plan_timeline(
                drawing, disk, list(paths.points), clock, cycles * len(sinnet.moves)
            )
        ),
    )
    # Made on a marudai from the same moves, whether the sinnet is seen as a
    # disk or, from a shape, as its track plan.
    result["disk"] = _disk_program(
        disk.start, disk.steps, disk.n_slots, False, list(paths.points)
    )
    result["info"]["made"] = cycles
    # The track each strand goes round: the curve of the moves that take it.
    on = strand_tracks(sinnet)
    grouped(
        result,
        "Track",
        [on[int(k)][0] if int(k) in on else None for k in paths.points],
        [on[int(k)][1] if int(k) in on else 0 for k in paths.points],
    )
    tracks_colored(result)
    return result


def _with_sectors(seen, disk):
    """A sinnet's disk as the book draws it: its spaces as sectors, a line
    from the middle to the rim half a slot before each space's first."""
    import dataclasses

    from braidpy.geometry.take_off import _disk_point

    lines = tuple(
        _disk_point(
            np.full(2, (space - 1) * disk.slots_per_space + 0.5),
            np.array([0.0, 1.0]),
            disk.n_slots,
            False,
            disk.slot_offset,
        )
        for space in range(1, disk.n_spaces + 1)
    )
    return dataclasses.replace(seen, outlines=seen.outlines + lines)


def _kumihimo_entry() -> Source:
    """What Braid Studio offers for a kumihimo pattern: its title and
    defaults."""
    return {
        "title": "Kumihimo (S/R moves)",
        "defaults": defaults(*Kumihimo.shown),
    }


def _mobidai_entry() -> Source:
    """What Braid Studio offers for a kumihimo disk braid: the catalogued
    ones, each with what it is made of, to show and change, and its own
    cycles; and your own."""
    entries: list[Entry] = [
        {
            "name": key,
            "title": cataloged.title,
            "pattern": {
                "n_slots": braid.n_slots,
                "slots": " ".join(str(slot) for slot, _ in braid.initial_slots),
                "moves": _moves_text(braid.moves, braid.together),
                "shift": braid.n_shift_after_cycle,
            },
        }
        for key, cataloged in _mobidais().items()
        for braid in [cataloged.make()]
    ]
    for entry, cataloged in zip(entries, _mobidais().values()):
        if cataloged.cycles:
            entry["defaults"] = {"cycles": cataloged.cycles}
    return {
        "title": "Kumihimo disk (mobidai)",
        "defaults": defaults(*Mobidai.shown),
        "entries": entries + [{"name": OWN, "title": "Your own moves…"}],
    }


def _sinnet_entry() -> Source:
    """What Braid Studio offers for an Ashley solid sinnet: the catalogued
    ones, each with its shape, the strands in its spaces and its moves, to
    show and change, and its own cycles; and your own."""
    entries: list[Entry] = [
        {
            "name": name,
            "title": cataloged.title,
            "shape": sinnet.shape,
            "pattern": {
                "counts": " ".join(str(c) for c in sinnet.initial_counts_per_space),
                "moves": _moves_text(sinnet.moves),
            },
        }
        for name, cataloged in _sinnets().items()
        for sinnet in [cataloged.make()]
    ]
    for entry, cataloged in zip(entries, _sinnets().values()):
        if cataloged.cycles:
            entry["defaults"] = {"cycles": cataloged.cycles}
    return {
        "title": "Ashley solid sinnet",
        "defaults": defaults(*Sinnet.shown),
        "entries": entries + [{"name": OWN, "title": "Your own moves…"}],
    }


def _shape_entry() -> Source:
    """What Braid Studio offers for a sinnet from a shape: the grids, the
    shapes on each, the orders of the moves, and the braids made so, grid
    by grid (:func:`_shape_examples`)."""
    return {
        "title": "Ashley's method, from a shape",
        "defaults": defaults(*Shape.shown),
        "grids": dict(Shape.grids),
        "shapes": {grid: dict(shapes) for grid, shapes in Shape.shapes.items()},
        "orders": dict(Shape.orders),
        "directions": dict(Shape.directions),
        "examples": _shape_examples(),
        "grouped_by": Shape.grouped_by,
    }


def _shape_examples() -> list[Example]:
    """The braids a sinnet from a shape offers, grid by grid
    (``Shape.grids``): on each, first, a single cell (``Shape.one_cell``),
    then the book's that a shape draws
    (:data:`braidpy.catalogs.solid_sinnets.DRAWN`), named as the catalogue
    names them, then braidpy's own (``Shape.examples``).  A braid of the
    book's drawing a single cell is that grid's first, as it is."""
    from braidpy.catalogs.solid_sinnets import DRAWN

    sinnets = _sinnets()
    book: dict[tuple, Example] = {}
    for name, drawn in DRAWN.items():
        made = {k: v for k, v in drawn.items() if k != "makes"}
        key = tuple(sorted(made.items()))
        if key in book:
            # Two of the book's made alike, as #3057 and #3058: one braid.
            first, rest = book[key]["title"].split(",", 1)
            book[key]["title"] = f"{first} and #{name.split('_')[1]},{rest}"
            continue
        title = sinnets[name].title
        book[key] = cast(
            Example,
            {"title": title if drawn["makes"] else f"The lines of {title}", **made},
        )
    offered = list(book.values()) + cast(list[Example], Shape.examples)
    grouped: list[Example] = []
    for grid in Shape.grids:
        on_grid = [e for e in offered if e["grid"] == grid]
        one = cast(Example, {"grid": grid, **Shape.one_cell[grid]})
        single = _cells_in(one)
        same = [e for e in on_grid if _cells_in(e) == single]
        grouped += same[:1] or [one]
        grouped += [e for e in on_grid if e not in same[:1]]
    return grouped


def _cells_in(example: Example) -> set[str]:
    """The cells a braid offered draws, by name."""
    shown = {k: v for k, v in example.items() if k not in ("title", "cycles")}
    spec = cast(Spec, {"source": "shape", **shown})
    return {c["name"] for c in shape_drawing(spec)["cells"] if c["in"]}


# A sinnet from a shape seen from above: its bobbins' places a move.
_TRACK_PLAN_SUBSTEPS = 16


# Each source: its catalogue entry, and what builds it.
SOURCES: dict[str, tuple[Callable[[], Source], Callable[[Spec], Result]]] = {
    "kumihimo": (_kumihimo_entry, _from_kumihimo),
    "mobidai": (_mobidai_entry, _from_mobidai),
    "sinnet": (_sinnet_entry, _from_sinnet),
    "shape": (_shape_entry, _from_shape),
}
