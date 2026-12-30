# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""What :func:`braidpy.apps.web.build` hands the page: the braid as plain data, the
timeline of what made it, and — for a page that tightens the yarns itself —
what tightening them needs."""

from __future__ import annotations

import math
from collections.abc import Callable, Collection, Hashable, Sequence
from contextvars import ContextVar
from typing import Any, Optional, cast

import numpy as np

from braidpy.apps.web._settings import ITERATIONS
from braidpy.apps.web._spec import Count
from braidpy.apps.web._types import (
    Clock,
    Info,
    Result,
    Spec,
    Strand,
    Tightening,
    Timeline,
)
from braidpy.utils import PALETTE

# Points along a yarn are rounded to this many decimals: a tenth of a
# thousandth of a yarn is finer than any screen.
_DECIMALS = 4

# Above this many points along a yarn, the page gets one in so many.
_MAX_POINTS = 1500

# Above this many instants, the timeline of what made a braid gets one in
# so many: smooth enough for Grow to replay, small enough to send.
_MAX_TIMES = 3000


# Set while a braid is built for a page that tightens it itself: the yarns
# are then only laid, and what tightening them needs is handed over instead.
_PAGE_TIGHTENS: ContextVar[bool] = ContextVar("page_tightens", default=False)

_TIGHTENING: ContextVar[dict[str, Any] | None] = ContextVar("tightening", default=None)


def _tightened(
    paths,
    diameter: float,
    iterations: int,
    core_radius=None,
    rigid: Sequence[Hashable] = (),
):
    """The yarns pulled taut — or, for a page that does it itself, as laid,
    with what it needs to do so noted for :func:`_result`."""
    from braidpy.geometry.take_off import Periodic, tighten_yarns, warn_if_too_coarse

    if iterations == 0:
        return paths
    if _PAGE_TIGHTENS.get():
        # web/tighten.js tightens as tighten_yarns does, and is as blind.
        warn_if_too_coarse(paths, diameter)
        formed = paths.formed()
        # Each yarn's partner past the fell end, for the page to tighten the
        # braid endless if asked: laid over a whole number of periods, every
        # braid closes on itself.
        closing = Periodic.closing(formed)
        _TIGHTENING.set(
            {
                "n_yarns": int(formed.shape[0]),
                "n": int(formed.shape[1]),
                "spacing": float(paths._level_spacing()),
                "yarn_diameter": float(diameter),
                "iterations": int(iterations),
                # tighten_yarns' own defaults.
                "step": 20.0,
                "tolerance": 1e-3,
                "hold_top": True,
                "core_radius": None if core_radius is None else float(core_radius),
                "centre": [float(paths.axis[0]), float(paths.axis[1])],
                "xy": np.round(formed[:, :, :2].reshape(-1), 9).tolist(),
                "rigid": [k in rigid for k in paths.points],
                "partner": None if closing is None else list(closing.partner),
            }
        )
        return paths
    tightened, _ = tighten_yarns(
        paths, diameter, iterations=iterations, core_radius=core_radius, rigid=rigid
    )
    return tightened


def _place_cores(paths, cores: Collection[Hashable]):
    """The cores, each standing straight in the braid where the machine
    lays it, all the way down to the fell: drawn in to the fell with the
    yarns, the cores would come closer there than the machine lays them,
    and could pass each other."""
    from dataclasses import replace

    if not cores:
        return paths
    points = dict(paths.points)
    n = paths.formed_count
    for k in cores:
        line = points[k].copy()
        line[:n, :2] = line[0, :2]
        points[k] = line
    return replace(paths, points=points)


def _with_core(trajectories, name: Hashable):
    """The strands' paths, and a core standing at their axis all along."""
    from dataclasses import replace

    center = trajectories.center()
    standing = np.tile(np.asarray(center, dtype=float), (len(trajectories.times), 1))
    return replace(trajectories, axis=center, xy={**trajectories.xy, name: standing})


def _tighten(
    paths,
    spec: Spec,
    diameter: float,
    iterations: Count = ITERATIONS,
    rigid: Sequence[Hashable] = (),
):
    return _tightened(paths, diameter, iterations.read(spec), rigid=rigid)


def recolored(result: Result, chosen: Sequence[str | None]) -> Result:
    """The same braid with the colours a page chose for its strands.

    Whatever made the braid picks the colours to start with -- a word by the
    palette, a machine by its carriers, a sinnet by its own scheme.  A page
    may then choose its own, strand by strand, and this is the one place that
    puts them on, so every way the braid is drawn gets the same ones.

    A strand the list does not reach, or whose place in it is empty, keeps the
    colour it was given.

    Args:
        result: The braid, as data for a page.
        chosen: One colour per strand, None where none was chosen.

    Returns:
        The braid, recoloured.  The same object, which the builders have only
        just made.
    """
    for strand, color in zip(result["strands"], chosen):
        if color:
            strand["colour"] = color
    return result


def grouped(
    result: Result,
    kind: str,
    groups: Sequence[int | None],
    places: Optional[Sequence[int]] = None,
) -> Result:
    """The braid with its strands put into groups of a kind: the strands of
    one track, one cycle, one bundle, which a page may colour together.  A
    braid may be grouped in several kinds.

    Args:
        result: The braid, as data for a page.
        kind: What a group is, as a page names it: "Track", "Cycle",
            "Bundle".
        groups: One group number per strand, counted from 0, None for a
            strand in none (a core).
        places: Each strand's place in its group, in the order its strands
            follow each other along it, a track's or a loop's; the strands'
            own order where none is given.

    Returns:
        The same braid: each strand with its ``group`` and its ``place`` in
        it, by kind, and the result's ``groupings`` naming the groups of each
        kind, "Track 1", "Track 2".
    """
    for i, (strand, group) in enumerate(zip(result["strands"], groups)):
        if group is not None:
            strand.setdefault("group", {})[kind] = group
            strand.setdefault("place", {})[kind] = (
                places[i] if places is not None else i
            )
    most = max((g for g in groups if g is not None), default=-1)
    result.setdefault("groupings", []).append(
        {"name": kind, "groups": [f"{kind} {g + 1}" for g in range(most + 1)]}
    )
    return result


def grouped_by_cycles(
    result: Result,
    kind: str,
    braid: Any,
    keys: Sequence[Hashable],
    strand_of: Callable[[Any], int | None] = int,
) -> Result:
    """The braid's strands put into groups by the cycles of a braid's
    permutation: one group a cycle, each strand's place in it the order it
    follows round (:func:`~braidpy.pure_braid.cycles`).

    Args:
        result: The braid, as data for a page.
        kind: What a group is, as a page names it: "Track", "Loop".
        braid: The braid whose permutation is cycled; its strands are numbered
            from 0.
        keys: The result's strands, in order.
        strand_of: Each key's number in ``braid``, or None for one that is in
            none (a core).  The key as a whole number if not given.

    Returns:
        The same braid, grouped (:func:`grouped`).
    """
    from braidpy.pure_braid import cycles

    found = {
        strand: (loop, place)
        for loop, slots in enumerate(cycles(braid))
        for place, strand in enumerate(slots)
    }
    numbers = [strand_of(k) for k in keys]
    at = [None if n is None else found.get(n) for n in numbers]
    return grouped(
        result,
        kind,
        [None if hit is None else hit[0] for hit in at],
        [0 if hit is None else hit[1] for hit in at],
    )


def tracks_colored(result: Result) -> Result:
    """The braid with its strands in shades of one colour a track, lighter and
    darker in turn along it: what the page's *Shades of each group's color*
    scheme does (``web/schemes.js``), as the braid is first made, where the
    tracks tell something: several of them, one of several strands.  Where
    every strand is alone on its track, or all go round one, shades of one
    colour would only tell the strands apart worse, and the colours stay.

    Args:
        result: The braid, grouped by "Track" (:func:`grouped`).

    Returns:
        The same braid, recoloured or not.
    """
    from braidpy.utils import bundle_colors

    strands = result["strands"]
    members: dict[int, list[int]] = {}
    for i, strand in enumerate(strands):
        group = strand.get("group", {}).get("Track")
        if group is not None:
            members.setdefault(group, []).append(i)
    if len(members) < 2 or len(members) == sum(map(len, members.values())):
        return result
    ordered = sorted(members)
    shades = bundle_colors([len(members[g]) for g in ordered])
    at = 0
    for group in ordered:
        for i in sorted(
            members[group], key=lambda i: (strands[i]["place"]["Track"], i)
        ):
            strands[i]["colour"] = shades[at]
            at += 1
    return result


def _result(
    title: str,
    paths,
    diameter: float,
    colors: Optional[Sequence[str]] = None,
    names: Optional[Sequence[str]] = None,
    info: Optional[Info] = None,
    notes: Sequence[str] = (),
    timeline: Optional[Timeline] = None,
) -> Result:
    """Everything the page draws, as plain data."""
    n = paths.formed_count
    keys: list[Hashable] = list(paths.points)
    stride = max(1, math.ceil(n / _MAX_POINTS))
    center = np.array([paths.axis[0], paths.axis[1], 0.0])
    chosen = list(range(0, n, stride))
    if chosen[-1] != n - 1:
        chosen.append(n - 1)
    strands: list[Strand] = []
    for i, key in enumerate(keys):
        points = np.asarray(paths.points[key], dtype=float)[chosen] - center
        if not np.all(np.isfinite(points)):
            raise ValueError("The braid could not be laid: its yarns ran off.")
        color = colors[i % len(colors)] if colors else PALETTE[i % len(PALETTE)]
        name = names[i] if names else f"Strand {key}"
        strands.append(
            {
                "name": name,
                "colour": color,
                "points": np.round(points, _DECIMALS).tolist(),
            }
        )
    out_info: Info = {"n_strands": len(keys)}
    out_info.update(info or {})
    tightening = _TIGHTENING.get()
    if tightening is None:
        try:
            out_info["closest_approach"] = round(
                float(paths.closest_approach(include_fell=False)), _DECIMALS
            )
        except Exception:  # noqa: BLE001, S110 — an estimate only; never worth failing the braid over
            pass
    result: Result = {
        "title": title,
        "strands": strands,
        # When each point was laid, in the source's time: the same for
        # every yarn, since they are laid together.
        "times": np.round(np.asarray(paths.times)[chosen], _DECIMALS).tolist(),
        "yarn_diameter": diameter,
        "info": out_info,
        "notes": list(notes),
    }
    if timeline is not None:
        result["timeline"] = timeline
    if tightening is not None:
        # The axis taken off the strands' points is the tightening's centre.
        result["tighten"] = cast(Tightening, {**tightening, "chosen": chosen})
    return result


def _timeline(
    trajectories,
    keys: Sequence[Hashable],
    kind: str,
    clock: Optional[Clock] = None,
    ring=None,
    tracks: Sequence[tuple[str, Any, Any, list[str]]] = (),
    possible: bool = False,
) -> Timeline:
    """What made the braid, seen from above, over time: for the page to
    animate in step with the braid.

    Args:
        trajectories: The carriers' paths.
        keys: The strands, in the order the braid gives them.
        kind: ``disk`` — strands drawn as spokes to the middle — or
            ``machine``, or ``line``.
        clock: The source's time at some instants, and the braid's then;
            the same times if None.
        ring: For a disk, the strands round the ring the braid was laid
            from: the braid then hangs from the disk turned so each strand
            at the fell is nearest its carrier — see
            :meth:`~braidpy.visualization.disk_animation.BraidGrowth.turn_at` — and how
            far it is turned is given at each instant, as ``turn``.
        tracks: For a machine, its tracks, each a colour, its points and
            its arcs round the gears (:func:`braidpy.apps.web.machines.tracks`),
            in the trajectories' plane.
        possible: Whether those are only the paths its carriers may take, a
            machine driven by a programme having no tracks of its own.
    """
    times = np.asarray(trajectories.times, dtype=float)
    stride = max(1, math.ceil(len(times) / _MAX_TIMES))
    chosen = list(range(0, len(times), stride))
    if chosen[-1] != len(times) - 1:
        chosen.append(len(times) - 1)
    cx, cy = trajectories.center()
    shift = np.array([cx, cy])

    def plane(points) -> list[list[float]]:
        return np.round(np.asarray(points, dtype=float) - shift, 3).tolist()

    strands = [plane(trajectories.xy[k][chosen]) for k in keys]
    outlines = [
        plane(outline[:: max(1, len(outline) // 400)])
        for outline in trajectories.outlines
    ]
    reach = max(
        float(np.max(np.hypot(*(np.asarray(p) - shift).T)))
        for p in [*trajectories.xy.values(), *trajectories.outlines]
    )
    if clock is None:
        clock = {
            "source": [float(times[0]), float(times[-1])],
            "braid": [float(times[0]), float(times[-1])],
        }
    turn = None
    if ring is not None:
        rows = np.interp(times[chosen], clock["source"], clock["braid"])
        pull = np.zeros(len(chosen), dtype=complex)
        # A core, on the axis, pulls the braid no way round.
        for k in (k for k in keys if k in ring.xy):
            at = np.asarray(trajectories.xy[k][chosen], dtype=float) - shift
            on = np.asarray(ring.xy[k], dtype=float)
            x = np.interp(rows, ring.times, on[:, 0])
            y = np.interp(rows, ring.times, on[:, 1])
            carrier = at[:, 0] + 1j * at[:, 1]
            fell = x + 1j * y
            pull += (
                carrier
                / np.maximum(np.abs(carrier), 1e-12)
                * np.conj(fell / np.maximum(np.abs(fell), 1e-12))
            )
        turn = np.round(np.unwrap(np.angle(pull)), 4).tolist()
    timeline: Timeline = {
        "kind": kind,
        "times": np.round(times[chosen], _DECIMALS).tolist(),
        "strands": strands,
        "outlines": outlines,
        "slots": [
            [round(x - cx, 3), round(y - cy, 3), name]
            for x, y, name in trajectories.slots
        ],
        "reach": round(reach, 3),
        "clock": clock,
    }
    if turn is not None:
        timeline["turn"] = turn
    if tracks:
        timeline["tracks"] = [
            {
                "colour": color,
                "points": plane(points),
                # Each arc's centre moved as the points are, its radius and
                # angles as they are.
                "turns": [
                    [*np.round([cx - shift[0], cy - shift[1]], 3).tolist()]
                    + np.round([r, start, end], 4).tolist()
                    for cx, cy, r, start, end in turns
                ],
                "turn_colours": turn_colors,
            }
            for color, points, turns, turn_colors in tracks
        ]
        if possible:
            timeline["tracks_possible"] = True
    return timeline


def _hues(n: int) -> list[str]:
    from braidpy.making.ashley_solid_sinnet import strand_colors

    return strand_colors(n)
