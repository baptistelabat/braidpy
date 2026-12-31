# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A kumihimo disk's or an Ashley sinnet's moves, on a page to read or print.

A page has a title and, for each move, a small picture of the ring before it
(the strand that moves marked, an arrow to where it goes) and a sentence
saying what to do: *the strand in slot 5 goes to slot 9, clockwise, over the
strands in slots 6 and 8*.  A kumihimo disk's moves are told by slots
(:func:`disk_legends`), a sinnet's by spaces (:func:`sinnet_legends`), both
into :class:`MoveLegend`\\ s that :func:`moves_html` lays out, so the two look
alike.
"""

from __future__ import annotations

import html
import math
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass
from typing import Optional

__all__ = ["MoveLegend", "disk_legends", "moves_html", "sinnet_legends"]

# The ring's picture, in the picture's own units.
RING_SIZE = 164.0
RING_RADIUS = 52.0
# A slot's dot, for a ring of this many slots or fewer, else the smaller.
BIG_DOT = 6.0
SMALL_DOT = 3.0
MOST_SLOTS_BIG = 16
# An empty slot or space.
EMPTY_COLOR = "#e4e4e4"
# A space holding strands, drawn as a disk with their number in it.
SPACE_COLOR = "#9db4cf"
SPACE_RADIUS = 11.0
# The move's mark and arrow.
MARK_COLOR = "#d6336c"
MARK_WIDTH = 1.6
ARROW_HEAD = 5.0
# A strand's colour, where the page is not told.
STRAND_COLOR = "#4c6ef5"
# Legends in a row of the page, and the page's width.
CARD_WIDTH_MM = 62
PAGE_FONT = "sans-serif"


@dataclass(frozen=True)
class MoveLegend:
    """A move: its words and the ring before it.

    Attributes:
        text: What to do, in a sentence.
        fills: Per position of the ring (a slot or a space), the colour of
            what is in it, None where empty.
        labels: Per position, a short text drawn in it, or ``""``.
        source: The position the move starts from (0-based), or None.
        target: The position it goes to (0-based), or None.
    """

    text: str
    fills: tuple[Optional[str], ...]
    labels: tuple[str, ...]
    source: Optional[int] = None
    target: Optional[int] = None


def _ring_point(k: int, n: int, clockwise: bool, radius: float = RING_RADIUS):
    """Position ``k`` (0-based) of ``n`` round a ring, the first at the top;
    ``clockwise`` is whether numbers go round clockwise on the page."""
    turn = 2 * math.pi * k / n * (1 if clockwise else -1)
    c = RING_SIZE / 2
    return c + radius * math.sin(turn), c - radius * math.cos(turn)


def _names(slots: Sequence[int]) -> str:
    """Slot numbers in words: ``5``, ``5 and 7``, ``5, 7 and 9``."""
    words = [str(s) for s in slots]
    if len(words) <= 1:
        return "".join(words)
    return ", ".join(words[:-1]) + " and " + words[-1]


def disk_legends(
    start: Mapping[Hashable, int],
    steps: Sequence[Mapping[Hashable, int]],
    n_slots: int,
    clockwise: bool = True,
    colors: Optional[Mapping[Hashable, str]] = None,
    after: str = "",
) -> list[MoveLegend]:
    """A kumihimo disk's moves, one legend a step.

    A strand moves the short way round, lifted over those it passes.  Moves
    in one step are made together; a step that moves every strand the same
    number of slots is the disk turned.

    Args:
        start: Each strand's slot, 1-based.
        steps: Per step, the strands that move and by how many slots, as
            :func:`braidpy.geometry.take_off.mobidai_steps` gives them: a
            positive number goes on to the next slot number.
        n_slots: Slots round the disk.
        clockwise: Whether slot numbers go round clockwise, seen from above.
        colors: Each strand's colour; one colour for all if None.
        after: What to do once the moves are made, to make them again, if
            anything: a last legend, with the disk as the moves leave it.

    Returns:
        The legends.
    """
    where = dict(start)
    way = ("clockwise", "anticlockwise")[not clockwise]
    back = ("anticlockwise", "clockwise")[not clockwise]
    out: list[MoveLegend] = []
    for step in steps:
        fills = _slot_fills(where, n_slots, colors)
        labels = ("",) * n_slots
        if len(step) == len(where) > 1 and len(set(step.values())) == 1:
            by = next(iter(step.values()))
            side = way if by > 0 else back
            text = f"Turn the disk {abs(by)} slot{'s' if abs(by) != 1 else ''} {side}."
            out.append(MoveLegend(text, fills, labels))
            where = {k: (s - 1 + by) % n_slots + 1 for k, s in where.items()}
            continue
        parts: list[str] = []
        first: Optional[tuple[int, int]] = None
        occupied = set(where.values())
        for strand, by in step.items():
            source = where[strand]
            target = (source - 1 + by) % n_slots + 1
            sign = 1 if by > 0 else -1
            between = [(source - 1 + sign * i) % n_slots + 1 for i in range(1, abs(by))]
            over = [s for s in between if s in occupied]
            side = way if by > 0 else back
            said = f"the strand in slot {source} goes to slot {target}, {side}"
            said += (
                f", over the strand{'s' if len(over) > 1 else ''} in "
                f"slot{'s' if len(over) > 1 else ''} {_names(over)}"
                if over
                else ", passing no strand"
            )
            parts.append(said)
            if first is None:
                first = (source - 1, target - 1)
        for strand, by in step.items():
            where[strand] = (where[strand] - 1 + by) % n_slots + 1
        text = parts[0] if len(parts) == 1 else "At the same time: " + "; ".join(parts)
        out.append(
            MoveLegend(
                text[0].upper() + text[1:] + ".",
                fills,
                labels,
                *(first or (None, None)),
            )
        )
    if after:
        out.append(
            MoveLegend(after, _slot_fills(where, n_slots, colors), ("",) * n_slots)
        )
    return out


def _slot_fills(
    where: Mapping[Hashable, int],
    n_slots: int,
    colors: Optional[Mapping[Hashable, str]],
) -> tuple[Optional[str], ...]:
    """Per slot (0-based), the colour of the strand in it, or None."""
    fills: list[Optional[str]] = [None] * n_slots
    for strand, slot in where.items():
        fills[slot - 1] = (colors or {}).get(strand, STRAND_COLOR)
    return tuple(fills)


def sinnet_legends(
    counts: Sequence[int],
    moves: Sequence[tuple[int, int]],
    all_right: bool = False,
) -> list[MoveLegend]:
    """An Ashley sinnet's moves, one legend a move.

    A strand leaves an odd space from its right-hand end, going on
    anticlockwise, and an even space from its left-hand end, going on
    clockwise — anticlockwise too when ``all_right`` — over every strand it
    passes (:class:`~braidpy.making.ashley_solid_sinnet.AshleySolidSinnet`).

    Args:
        counts: Strands in each space, from space 1.
        moves: The moves, each from a space to another, 1-based.
        all_right: Every strand is led anticlockwise.

    Returns:
        The legends.
    """
    n = len(counts)
    here = list(counts)
    out: list[MoveLegend] = []
    for source, target in moves:
        goes_right = all_right or source % 2 == 1
        step = 1 if goes_right else -1
        between = []
        k = (source - 1 + step) % n
        while k != target - 1:
            between.append(k + 1)
            k = (k + step) % n
        passed = sum(here[s - 1] for s in between)
        end = "right-hand" if source % 2 == 1 or all_right else "left-hand"
        side = "anticlockwise" if goes_right else "clockwise"
        over = (
            f", over the {passed} strand{'s' if passed != 1 else ''} in "
            f"space{'s' if len(between) > 1 else ''} {_names(between)}"
            if passed
            else ", passing no strand"
        )
        text = (
            f"The {end} strand of space {source} goes to space {target}, {side}{over}."
        )
        fills = tuple(SPACE_COLOR if c else None for c in here)
        out.append(
            MoveLegend(
                text,
                fills,
                tuple(str(c) if c else "" for c in here),
                source - 1,
                target - 1,
            )
        )
        here[source - 1] -= 1
        here[target - 1] += 1
    return out


def _ring_svg(legend: MoveLegend, clockwise: bool, spaces: bool) -> str:
    """The ring before a move, as an SVG."""
    n = len(legend.fills)
    dot = SPACE_RADIUS if spaces else BIG_DOT if n <= MOST_SLOTS_BIG else SMALL_DOT
    parts = [
        f'<svg viewBox="0 0 {RING_SIZE:g} {RING_SIZE:g}" role="img" '
        + f'aria-label="{html.escape(legend.text)}">'
    ]
    for k, (fill, label) in enumerate(zip(legend.fills, legend.labels)):
        x, y = _ring_point(k, n, clockwise)
        marked = k == legend.source
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{dot:g}" '
            f'fill="{fill or EMPTY_COLOR}" '
            f'stroke="{MARK_COLOR if marked else "#888"}" '
            f'stroke-width="{MARK_WIDTH if marked else 0.5}"/>'
        )
        if label:
            parts.append(
                f'<text x="{x:.2f}" y="{y + 3:.2f}" font-size="9" '
                f'text-anchor="middle" font-family="{PAGE_FONT}">'
                f"{html.escape(label)}</text>"
            )
        if not spaces and (k == legend.source or k == legend.target or n <= 8):
            tx, ty = _ring_point(k, n, clockwise, RING_RADIUS + 3 * dot)
            parts.append(
                f'<text x="{tx:.2f}" y="{ty + 3:.2f}" font-size="8" '
                f'text-anchor="middle" fill="#555" font-family="{PAGE_FONT}">'
                f"{k + 1}</text>"
            )
    if legend.source is not None and legend.target is not None:
        x0, y0 = _ring_point(legend.source, n, clockwise)
        x1, y1 = _ring_point(legend.target, n, clockwise)
        length = math.hypot(x1 - x0, y1 - y0) or 1.0
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        # The arrow stops at the target's rim, its head there.
        ex, ey = x1 - ux * dot, y1 - uy * dot
        parts.append(
            f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{ex:.2f}" y2="{ey:.2f}" '
            f'stroke="{MARK_COLOR}" stroke-width="{MARK_WIDTH}"/>'
        )
        hx, hy = ex - ux * ARROW_HEAD, ey - uy * ARROW_HEAD
        px, py = -uy * ARROW_HEAD / 2, ux * ARROW_HEAD / 2
        parts.append(
            f'<polygon points="{ex:.2f},{ey:.2f} {hx + px:.2f},{hy + py:.2f} '
            f'{hx - px:.2f},{hy - py:.2f}" fill="{MARK_COLOR}"/>'
        )
    parts.append("</svg>")
    return "".join(parts)


def moves_html(
    title: str,
    legends: Sequence[MoveLegend],
    intro: str = "",
    clockwise: bool = True,
    spaces: bool = False,
) -> str:
    """The moves as one web page: a title, and a card for each move with its
    number, the ring before it and its legend.  Open it in a browser to read
    or print.

    Args:
        title: The page's title.
        legends: The moves (:func:`disk_legends`, :func:`sinnet_legends`).
        intro: A line under the title, say how the moves are numbered.
        clockwise: Whether the ring's positions are numbered clockwise on the
            page, as the disk is seen from above.
        spaces: Whether the positions are a sinnet's spaces, not a disk's
            slots.

    Returns:
        The HTML.
    """
    name = html.escape(title)
    cards = "\n".join(
        '<figure class="move">'
        f"<figcaption><b>Move {i}</b> of {len(legends)}</figcaption>"
        f"{_ring_svg(legend, clockwise, spaces)}"
        f"<p>{html.escape(legend.text)}</p></figure>"
        for i, legend in enumerate(legends, start=1)
    )
    return (
        '<!doctype html>\n<html><head><meta charset="utf-8">'
        f"<title>{name}</title>\n<style>\n"
        f"body {{ font-family: {PAGE_FONT}; margin: 1.5em }}\n"
        ".moves { display: flex; flex-wrap: wrap; gap: 1em }\n"
        f".move {{ margin: 0; width: {CARD_WIDTH_MM}mm; break-inside: avoid; "
        "border: 1px solid #ccc; padding: 0.5em }\n"
        ".move svg { width: 100%; height: auto }\n"
        ".move p { margin: 0.3em 0 0; font-size: 0.95em }\n"
        "</style></head><body>\n"
        f"<h1>{name}</h1>\n"
        + (f"<p>{html.escape(intro)}</p>\n" if intro else "")
        + f'<div class="moves">\n{cards}\n</div>\n</body></html>\n'
    )
