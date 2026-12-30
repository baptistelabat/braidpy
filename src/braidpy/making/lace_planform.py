# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The cardboards of a Jacquard lace machine's punchcard, to cut.

A step of the card is two lines over the gears (:mod:`braidpy.making.lace`):
the gears to turn anticlockwise, then those to turn clockwise.  Both lines
are on one cardboard, a strip for the step, numbered by it: the holes of the
anticlockwise line along its upper side, those of the clockwise line along
its lower side, each over the gear it turns.  A gear turning anticlockwise
is an even one and one turning clockwise an odd one, so each line has the
holes of every other gear, the two lines' holes between each other.

A strip is ``width_mm`` across, its gears along its length from the left,
a ``hole_diameter_mm`` hole where the gear turns, a gear every
``hole_diameter_mm + hole_gap_mm``.  The strips are linked in a chain by
groups of three small holes, one on the strip's middle and one on each edge,
half on the neighbouring strip, so that strips one above the other make
whole holes.  A group stands near each end, and others between: the gears'
holes are in **segments** between the groups, so many to each
(:data:`MACHINE_SEGMENTS`: ``32F 16/16`` is two segments of 16 holes, three
groups; ``48F 16/18/14`` three segments, four groups).  The holes of a strip
are all on one grid a pitch apart, two positions left empty between two
segments, the group between them in the middle: a gap two holes wide from one
hole's edge to the next's.  The outer groups are a fixed way in from the strip's ends, which
are as far from the nearest hole as the 32-gear machine's.  A machine of many gears has two strips
to a step, side by side, ``64F 16/16 + 16/16``: each carries half the gears, the
first half on the right strip, the gears being numbered from the right.
Two pin holes, ``pin_distance_mm`` apart, hold a strip on the machine.

The sheet is an SVG in millimetres, to be opened in Inkscape at true size
and cut with a laser: the strips one under another from the top, the cuts in
two layers, in red, and the numbers in another, in blue, to engrave rather
than cut.  The numbers are drawn as lines, whatever fonts the machine has.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Optional

from braidpy.pure_braid import repeating_unit

__all__ = [
    "A4_LANDSCAPE_MM",
    "DEFAULT_WIDTH_MM",
    "MACHINE_SEGMENTS",
    "CardPlanform",
    "StripLayout",
    "card_unit",
    "diagonal_fit",
    "machine_segments",
    "number_paths",
    "planform_html",
    "planform_pages",
    "planform_svg",
    "strip_layouts",
]

#: The gears' holes of each strip, in segments between the groups of lacing
#: holes, as the machines are made: per machine, by its gears, each strip's
#: holes in each segment.  Another machine has them shared out evenly, two
#: segments to a strip, two strips if it has more gears than
#: :data:`MOST_GEARS_ONE_STRIP`.
MACHINE_SEGMENTS: dict[int, tuple[tuple[int, ...], ...]] = {
    32: ((16, 16),),
    36: ((18, 18),),
    40: ((20, 20),),
    44: ((22, 22),),
    48: ((16, 18, 14),),
    52: ((16, 18, 18),),
    56: ((18, 20, 18),),
    64: ((16, 16), (16, 16)),
    72: ((18, 18), (18, 18)),
    76: ((18, 20), (18, 20)),
    80: ((20, 20), (20, 20)),
    88: ((22, 22), (22, 22)),
}
#: A strip's width, in millimetres: it depends on the cardboard used, not on the
#: machine, so one for all (a setting).
DEFAULT_WIDTH_MM = 21.0

#: The most gears a machine not in the table has on one strip.
MOST_GEARS_ONE_STRIP = 56

#: Measured on a 32-gear machine's cardboard: its length, the distance between
#: its two pin holes and between its two outer groups of lacing holes, in
#: millimetres.
REFERENCE_LENGTH_MM = 340.0
REFERENCE_PIN_DISTANCE_MM = 293.0
REFERENCE_GROUPS_APART_MM = 310.0
#: That machine's gears: 16 holes of 8 mm in each of its two segments, the
#: holes all on one grid a pitch apart, with two grid positions left empty
#: between the segments, the group of lacing holes between them: a gap two
#: holes wide from the edge of one hole to the edge of the next.
REFERENCE_SEGMENT_HOLES = 16
REFERENCE_PITCH_MM = 8.0
REFERENCE_SEGMENTS = 2
EMPTY_POSITIONS_PER_GROUP = 2
#: From the strip's end to the nearest hole's edge: what is left of the length
#: once the holes and the empty positions are on it, shared between the ends.
END_MARGIN_MM = (
    REFERENCE_LENGTH_MM
    - (
        REFERENCE_SEGMENTS * REFERENCE_SEGMENT_HOLES
        + EMPTY_POSITIONS_PER_GROUP * (REFERENCE_SEGMENTS - 1)
    )
    * REFERENCE_PITCH_MM
) / 2

#: The first and last groups are this far in from a strip's ends, and the pin
#: holes this far.
LACING_END_MARGIN_MM = (REFERENCE_LENGTH_MM - REFERENCE_GROUPS_APART_MM) / 2
PIN_END_MARGIN_MM = (REFERENCE_LENGTH_MM - REFERENCE_PIN_DISTANCE_MM) / 2

#: A number is engraved this far in from the strip's end, as high as that
#: and no nearer a lacing group than this room.
NUMBER_LEFT_MM = 2.0
NUMBER_HEIGHT_MM = 8.0
NUMBER_ROOM_MM = 1.0
#: Its digits are at most this wide, and the room between them half that;
#: less if they would not fit before the first lacing group.
NUMBER_DIGIT_WIDTH_MM = 5.0
NUMBER_SPACING = 0.5

#: A sheet of A4 paper, landscape: its width and height, in millimetres.
A4_LANDSCAPE_MM = (297.0, 210.0)
#: What a printer leaves unprinted at a sheet's edge is at most this much (a
#: Brother printer's is about 4 to 6 mm): the strips are drawn within it, with
#: room to say which page it is and to check the scale.
PRINT_MARGIN_MM = 12.0
#: On the diagonal a strip is printed alone on its page, the page's printable
#: area is as large as the printer allows, so a smaller margin.
DIAGONAL_MARGIN_MM = 6.0
#: The steps in degrees to look for the angle a strip fits at best.
ANGLE_STEP_DEG = 0.05

#: Where two pages meet along a strip they have this much in common, to match
#: them by.
PAGE_OVERLAP_MM = 10.0
#: The scale bar on each page, as long as a ruler's: to check it was printed at
#: its true size.
SCALE_BAR_MM = 100.0
#: Lines to print are this thick, millimetres: thicker than a hairline, which
#: a printer may not draw.
PRINT_LINE_MM = 0.25
PRINT_COLOR = "#000000"
PRINT_NOTE_COLOR = "#666666"

#: The colors of the layers: cut in red, engrave in blue, as laser cutters
#: expect them.
CUT_COLOR = "#ff0000"
ENGRAVE_COLOR = "#0000ff"
#: The layer of the holes' numbers, a reference for whoever cuts: not cut, not
#: engraved.
LABEL_COLOR = "#00a000"
LABEL_SIZE_MM = 3.5
#: Where the card does not punch a gear's hole, the place is marked all the
#: same, by a fine dotted circle of the hole's size and a finer number: the
#: dash and the gap of the dots, the number's size, in millimetres.
UNPUNCHED_DASH_MM = (0.3, 0.5)
UNPUNCHED_LABEL_SIZE_MM = 2.2
#: A hairline, in millimetres.
LINE_WIDTH_MM = 0.1
#: The sheet's page is this much larger than the cardboards all round, so that
#: the outline on its edge is whole in a viewer that clips to the page (a
#: browser), not half out of it; coordinates are the cardboards' own.
SHEET_MARGIN_MM = 1.0
#: Two coordinates this close, in millimetres, are one.
EPSILON_MM = 1e-6

#: The numbers are engraved in a single-stroke font (Hershey's), each digit a
#: line the laser follows, not an outline to fill.
NUMBER_FONT = "futural"
#: What a number may be made of.
NUMBER_CHARACTERS = "0123456789-"

#: The lengths of a planform that must be above zero, named as they are said.
_LENGTHS = {
    "width_mm": "strip's width",
    "hole_diameter_mm": "gear's hole",
    "pin_distance_mm": "distance between the pin holes",
    "length_mm": "strip's length",
    "pin_diameter_mm": "pin hole",
    "lacing_diameter_mm": "lacing hole",
}


def machine_segments(n_gears: int) -> tuple[tuple[int, ...], ...]:
    """The holes of each strip in each segment, for a machine of ``n_gears``:
    the table's (:data:`MACHINE_SEGMENTS`), else shared out evenly.

    Raises:
        ValueError: If the gears are fewer than two.
    """
    if n_gears in MACHINE_SEGMENTS:
        return MACHINE_SEGMENTS[n_gears]
    if n_gears < 2:
        raise ValueError("A machine has two gears or more.")
    strips = 1 if n_gears <= MOST_GEARS_ONE_STRIP else 2
    result = []
    left = n_gears
    for k in range(strips):
        each = left // (strips - k)
        result.append((each // 2, each - each // 2))
        left -= each
    return tuple(result)


@dataclass(frozen=True)
class CardPlanform:
    """How the cardboards are cut, in millimetres.  A length or the
    segments left None are worked out for the machine's gears
    (:meth:`resolved`).

    Attributes:
        width_mm: A strip's width, None for the default
            (:data:`DEFAULT_WIDTH_MM`).
        hole_diameter_mm: A gear's hole.
        hole_gap_mm: Between the holes of neighbouring gears, though a line
            has the holes of every other gear only.
        segments: Each strip's holes in each segment between the groups of
            lacing holes; None for the machine's (:data:`MACHINE_SEGMENTS`).
        length_mm: A strip's length, None for as long as its segments make
            it: the groups' margins from its ends and between.
        pin_distance_mm: Between the two pin holes, None for a margin from
            each end.
        pin_diameter_mm: A pin hole.
        lacing_diameter_mm: A hole of a group that links the strips.
        lines_apart_mm: Between the two lines of holes, across the strip,
            None for the pitch along it: the holes are on one grid.
        empty_positions: Positions of the grid left empty between two segments,
            for the group of lacing holes there (a gap of that many holes
            from edge to edge).
        number_side: Which end of a strip its number is at, "left" or "right";
            None for the outer one: the right for a single strip, and for
            two strips side by side the left of the first and the right of
            the second.
        spacing_mm: Between strips on the sheet; none, one against the next.
    """

    width_mm: Optional[float] = None
    hole_diameter_mm: float = 8.0
    hole_gap_mm: float = 0.0
    segments: Optional[tuple[tuple[int, ...], ...]] = None
    length_mm: Optional[float] = None
    pin_distance_mm: Optional[float] = None
    pin_diameter_mm: float = 8.0
    lacing_diameter_mm: float = 5.0
    lines_apart_mm: Optional[float] = None
    empty_positions: int = EMPTY_POSITIONS_PER_GROUP
    number_side: Optional[str] = None
    spacing_mm: float = 0.0

    @property
    def pitch_mm(self) -> float:
        """From one gear's hole to the next gear's."""
        return self.hole_diameter_mm + self.hole_gap_mm

    def block_mm(self, strip: Sequence[int]) -> float:
        """How long a strip's holes are, from the first position to the last,
        with positions left empty between two segments for the group of
        lacing holes there."""
        empty = self.empty_positions * (len(strip) - 1)
        return (sum(strip) + empty) * self.pitch_mm

    def resolved(self, n_gears: int) -> CardPlanform:
        """The settings with every one left out worked out for a machine of
        ``n_gears``.

        Raises:
            ValueError: If a length is not positive, or the segments do not
                hold the machine's gears.
        """
        segments = self.segments or machine_segments(n_gears)
        held = sum(map(sum, segments))
        if held != n_gears or min(map(min, segments)) < 1:
            raise ValueError(
                f"The segments hold {held} holes: the machine has {n_gears} gears."
            )
        natural = max(self.block_mm(strip) + 2 * END_MARGIN_MM for strip in segments)
        length = natural if self.length_mm is None else self.length_mm
        pins = length - 2 * PIN_END_MARGIN_MM
        pins = pins if self.pin_distance_mm is None else self.pin_distance_mm
        # The two lines of holes are a pitch apart across the strip, as the
        # gears' holes are along it: all on one grid.
        apart = self.pitch_mm if self.lines_apart_mm is None else self.lines_apart_mm
        width = self.width_mm
        width = DEFAULT_WIDTH_MM if width is None else width
        made = replace(
            self,
            width_mm=width,
            segments=tuple(tuple(strip) for strip in segments),
            length_mm=length,
            pin_distance_mm=pins,
            lines_apart_mm=apart,
        )
        for name, label in _LENGTHS.items():
            if getattr(made, name) <= 0:
                raise ValueError(
                    f"The {label} comes out at {getattr(made, name):g} mm: it must "
                    "be above zero."
                )
        if self.empty_positions < 1:
            raise ValueError("A group of lacing holes has one position empty or more.")
        if self.number_side not in (None, "left", "right"):
            raise ValueError("A number is at the left or the right.")
        if min(self.hole_gap_mm, self.spacing_mm, apart) < 0:
            raise ValueError("A gap or a spacing is zero or more.")
        if made.hole_diameter_mm > width:
            raise ValueError("A gear's hole is wider than the strip.")
        if apart > width - made.hole_diameter_mm:
            raise ValueError("The two lines of holes do not fit across the strip.")
        if length < natural:
            raise ValueError(
                f"The holes and groups need {natural:g} mm: the strip is "
                f"{length:g} mm long."
            )
        return made


@dataclass(frozen=True)
class StripLayout:
    """Where the holes of a strip are along it, in millimetres from its left
    end.

    Attributes:
        groups: Each group of lacing holes.
        gears: Each gear on the strip, by its number from 0, and where its
            hole is.
    """

    groups: tuple[float, ...]
    gears: tuple[tuple[int, float], ...]


def strip_layouts(n_gears: int, planform: CardPlanform) -> list[StripLayout]:
    """The strips a step is cut as: where the groups and the gears' holes are
    on each, the strip's groups and holes together in its middle.  Gears are
    numbered from the right end of a strip to the left, and from the right
    strip to the left on a machine of two strips to a step, so the gear 0
    (``A``) is the rightmost: its line is the upper one, the anticlockwise gears
    ``A``, ``C``… above and the clockwise ``B``, ``D``… below.  The planform is
    worked out (:meth:`CardPlanform.resolved`).
    """
    assert planform.segments is not None and planform.length_mm is not None
    pitch, length = planform.pitch_mm, planform.length_mm
    layouts = []
    gear = 0
    for strip in planform.segments:
        # The holes in the middle of the strip, all on one grid, positions
        # empty between two segments: a group of lacing holes is there.
        x = (length - planform.block_mm(strip)) / 2 + pitch / 2
        groups = [LACING_END_MARGIN_MM]
        gears = []
        for k, holes in enumerate(strip):
            for _ in range(holes):
                gears.append((gear, x))
                gear += 1
                x += pitch
            if k < len(strip) - 1:
                # The group is between the empty positions.
                groups.append(x + (planform.empty_positions - 1) * pitch / 2)
                x += planform.empty_positions * pitch
        groups.append(length - LACING_END_MARGIN_MM)
        # The gears are numbered from the right end of the strip to the left:
        # the first segment of the table is at the right.
        groups = sorted(length - g for g in groups)
        gears = [(gear, length - x) for gear, x in gears]
        layouts.append(StripLayout(tuple(groups), tuple(gears)))
    # The strips are in the order they are laid on the sheet, from the left:
    # the gears are numbered from the right, so the table's first strip, with
    # the first gears, is the rightmost.
    return layouts[::-1]


@functools.cache
def _digit_box() -> tuple[float, float, float, float]:
    """The font's digit ``0``, as the others are sized by: its left, right, top
    and bottom, in the font's own units."""
    points = [p for line in _font().lines_for_text("0") for p in line]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), max(xs), min(ys), max(ys)


def _font():
    """The single-stroke font numbers are engraved in."""
    from HersheyFonts import HersheyFonts

    font = HersheyFonts()
    font.load_default_font(NUMBER_FONT)
    return font


def number_paths(
    text: str, x: float, y: float, height: float, width: float
) -> list[str]:
    """A number, as lines to engrave: each digit a stroke of a single-stroke
    font, so that the laser draws it as a line.

    Args:
        text: The digits, with dashes.
        x: The left of the first digit, in the drawing's units.
        y: The top of the digits.
        height: How high they are.
        width: How wide each is, the room between them half as much again.

    Returns:
        A path's data for each character, in the units given.
    """
    left, right, top, bottom = _digit_box()
    font = _font()
    paths = []
    for k, char in enumerate(text):
        if char not in NUMBER_CHARACTERS:
            raise ValueError(f"No character {char!r}: digits and dashes.")
        # Each character is as wide as a digit, or narrower to fit its cell.
        segments = list(font.lines_for_text(char))
        low = min(p[0] for line in segments for p in line)
        high = max(p[0] for line in segments for p in line)
        scale_x = width / max(right - left, high - low)
        scale_y = height / (bottom - top)
        cell = x + k * width * (1 + NUMBER_SPACING)
        # Centred in its cell.
        origin = cell + width / 2 - (low + high) / 2 * scale_x
        data: list[str] = []
        end = None
        for start, stop in segments:
            # A stroke goes on from where the last ended.
            if start != end:
                data.append(
                    f"M {origin + start[0] * scale_x:.3f} "
                    f"{y + (start[1] - top) * scale_y:.3f}"
                )
            data.append(
                f"L {origin + stop[0] * scale_x:.3f} "
                f"{y + (stop[1] - top) * scale_y:.3f}"
            )
            end = stop
        paths.append(" ".join(data))
    return paths


def _digit_width(characters: int, room: float) -> float:
    """How wide each digit of a number is: its most, less if the number
    would not fit in ``room``."""
    return min(
        NUMBER_DIGIT_WIDTH_MM,
        room / (characters * (1 + NUMBER_SPACING) - NUMBER_SPACING),
    )


def _horizontal_lines(
    segments: Sequence[tuple[float, float, float]],
) -> list[str]:
    """The lines along the strips, as paths to cut from the top of the sheet
    to its foot: a line is one path, from end to end, where the strips on it
    touch; the same line of two strips (above one, under the other) once."""
    runs: list[list[float]] = []
    for y, x0, x1 in sorted(set(segments)):
        if (
            runs
            and abs(runs[-1][0] - y) < EPSILON_MM
            and runs[-1][2] >= x0 - EPSILON_MM
        ):
            runs[-1][2] = max(runs[-1][2], x1)
        else:
            runs.append([y, x0, x1])
    return [
        f'<path id="line-{k}" d="M {x0:.3f} {y:.3f} H {x1:.3f}"/>'
        for k, (y, x0, x1) in enumerate(runs, start=1)
    ]


def _vertical_sides(
    sides: Sequence[tuple[float, float, float, str]],
) -> list[str]:
    """The strips' short sides, to cut last, a path to each strip's side: the
    strips from the top down, each from its left side to its right; a side two
    strips share once."""
    seen: set[tuple[float, float, float]] = set()
    paths = []
    for x, y0, y1, name in sorted(sides, key=lambda s: (s[1], s[0])):
        if (x, y0, y1) in seen:
            continue
        seen.add((x, y0, y1))
        paths.append(f'<path id="side-{name}" d="M {x:.3f} {y0:.3f} V {y1:.3f}"/>')
    return paths


def _circle(cx: float, cy: float, diameter: float) -> str:
    return f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{diameter / 2:.3f}"/>'


def _label(
    cx: float, cy: float, gear: int, punched: bool = True, diameter: float = 0.0
) -> str:
    """A hole's number, in it; where the card does not punch it, the place of
    the hole of this ``diameter``, a fine dotted circle (in the layer's
    color) with a finer number."""
    size = LABEL_SIZE_MM if punched else UNPUNCHED_LABEL_SIZE_MM
    text = (
        f'<text x="{cx:.3f}" y="{cy + size * 0.35:.3f}" font-size="{size:g}" '
        f'text-anchor="middle" font-family="sans-serif">{gear + 1}</text>'
    )
    if punched:
        return text
    dash = " ".join(f"{d:g}" for d in UNPUNCHED_DASH_MM)
    return (
        f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{diameter / 2:.3f}" fill="none" '
        f'stroke="currentColor" stroke-width="{LINE_WIDTH_MM:g}" '
        f'stroke-dasharray="{dash}"/>\n  {text}'
    )


def _half_circle(cx: float, y: float, diameter: float, inwards: int) -> str:
    """A half hole on a strip's edge, at height ``y``, open to the side
    ``inwards`` (+1 down the sheet, -1 up)."""
    r = diameter / 2
    sweep = 0 if inwards > 0 else 1
    return (
        f'<path d="M {cx - r:.3f} {y:.3f} '
        f'A {r:.3f} {r:.3f} 0 0 {sweep} {cx + r:.3f} {y:.3f} Z"/>'
    )


def _label_layer(body: Sequence[str]) -> str:
    return (
        '<g id="labels" inkscape:groupmode="layer" '
        'inkscape:label="Reference: hole numbers (not cut, not engraved)" '
        f'fill="{LABEL_COLOR}" color="{LABEL_COLOR}" stroke="none">\n  '
        + "\n  ".join(body)
        + "\n</g>"
    )


def _layer(name: str, label: str, color: str, body: Sequence[str]) -> str:
    return (
        f'<g id="{name}" inkscape:groupmode="layer" inkscape:label="{label}" '
        f'fill="none" stroke="{color}" stroke-width="{LINE_WIDTH_MM}">\n  '
        + "\n  ".join(body)
        + "\n</g>"
    )


def card_unit(
    steps: Sequence[tuple[Sequence[bool], Sequence[bool]]],
) -> list[tuple[tuple[bool, ...], tuple[bool, ...]]]:
    """The steps of a card that, repeated, make it: the machine goes round and
    round its cardboards, so a card that repeats is cut once, as its smallest
    unit.

    Args:
        steps: The card, per step its two lines.

    Returns:
        The unit: the card itself if it repeats nothing shorter.
    """
    keyed = [(tuple(a), tuple(c)) for a, c in steps]
    return keyed[: len(repeating_unit(keyed))]


@dataclass(frozen=True)
class _Sheet:
    """The drawing of the cardboards, in millimetres: the shapes of each layer,
    the sheet's size and the distance from one row of strips to the next."""

    holes: list[str]
    lines: list[str]
    sides: list[str]
    numbers: list[str]
    labels: list[str]
    width: float
    height: float
    step: float
    rows: int

    @property
    def outlines(self) -> list[str]:
        """Every cut that is not a hole, in the order to make them: the
        lines along the strips, then their sides."""
        return [*self.lines, *self.sides]


def _sheet(
    steps: Sequence[tuple[Sequence[bool], Sequence[bool]]],
    planform: Optional[CardPlanform],
) -> _Sheet:
    """The cardboards of a punchcard drawn: see :func:`planform_svg`."""
    steps = card_unit(steps)
    n_gears = len(steps[0][0])
    p = (planform or CardPlanform()).resolved(n_gears)
    assert p.length_mm is not None and p.pin_distance_mm is not None
    assert p.lines_apart_mm is not None
    assert p.width_mm is not None
    width, length = p.width_mm, p.length_mm
    layouts = strip_layouts(n_gears, p)
    # A step a row, its strips side by side across it, the first on the left.
    cards = [
        (
            str(number),
            anticlockwise,
            clockwise,
            layout,
            row,
            column,
        )
        for row, (number, (anticlockwise, clockwise)) in enumerate(
            enumerate(steps, start=1)
        )
        for column, (part, layout) in enumerate(enumerate(layouts, start=1))
    ]
    step = width + p.spacing_mm
    across = length + p.spacing_mm
    height = len(steps) * step - p.spacing_mm
    sheet = len(layouts) * across - p.spacing_mm
    holes: list[str] = []
    numbers: list[str] = []
    labels: list[str] = []
    # The strips' long edges and short sides, cut apart (see _sheet's end).
    long_edges: list[tuple[float, float, float]] = []
    short_sides: list[tuple[float, float, float, str]] = []
    for name, anticlockwise, clockwise, layout, row, column in cards:
        top = row * step
        left = column * across
        cy = top + width / 2
        above, below = cy - p.lines_apart_mm / 2, cy + p.lines_apart_mm / 2
        for gear, x in layout.gears:
            # Odd gears (A, C…, even from 0) turn anticlockwise and have the
            # upper line, the others the lower; every gear's place is
            # numbered, punched or not.
            line, punched = (
                (above, anticlockwise[gear])
                if gear % 2 == 0
                else (below, clockwise[gear])
            )
            if punched:
                holes.append(_circle(left + x, line, p.hole_diameter_mm))
            labels.append(
                _label(left + x, line, gear, bool(punched), p.hole_diameter_mm)
            )
        for sign in (-1, 1):
            pin = left + length / 2 + sign * p.pin_distance_mm / 2
            holes.append(_circle(pin, cy, p.pin_diameter_mm))
        for x in layout.groups:
            holes.append(_circle(left + x, cy, p.lacing_diameter_mm))
            if p.spacing_mm > 0:
                holes.append(_half_circle(left + x, top, p.lacing_diameter_mm, 1))
                holes.append(
                    _half_circle(left + x, top + width, p.lacing_diameter_mm, -1)
                )
            else:
                # One against the next, a hole is shared: made once, by the
                # strip under it, and by the last row for the sheet's end.
                holes.append(_circle(left + x, top, p.lacing_diameter_mm))
                if row == len(steps) - 1:
                    holes.append(_circle(left + x, top + width, p.lacing_diameter_mm))
        long_edges += [(top, left, left + length), (top + width, left, left + length)]
        label = f"{name}-{column + 1}"
        short_sides += [
            (left, top, top + width, f"{label}-left"),
            (left + length, top, top + width, f"{label}-right"),
        ]
        # The number sits beyond the group at the end it is at, as far as
        # there is room.
        right = (
            p.number_side == "right" if p.number_side else column == len(layouts) - 1
        )
        end = length - layout.groups[-1] if right else layout.groups[0]
        free = end - p.lacing_diameter_mm / 2 - NUMBER_LEFT_MM
        digit = _digit_width(len(name), free - NUMBER_ROOM_MM)
        text_width = digit * (len(name) * (1 + NUMBER_SPACING) - NUMBER_SPACING)
        start = length - NUMBER_LEFT_MM - text_width if right else NUMBER_LEFT_MM
        numbers.extend(
            f'<path d="{d}"/>'
            for d in number_paths(
                name,
                left + start,
                top + (width - NUMBER_HEIGHT_MM) / 2,
                NUMBER_HEIGHT_MM,
                digit,
            )
        )
    return _Sheet(
        holes,
        _horizontal_lines(long_edges),
        _vertical_sides(short_sides),
        numbers,
        labels,
        sheet,
        height,
        step,
        len(steps),
    )


def planform_svg(
    steps: Sequence[tuple[Sequence[bool], Sequence[bool]]],
    planform: Optional[CardPlanform] = None,
) -> str:
    """The cardboards of a punchcard, as one sheet to cut.  A card that repeats
    is cut as its smallest repeating unit only (:func:`card_unit`): the
    machine goes round and round its cardboards.

    Args:
        steps: The card, per step its two lines: per gear, whether it turns
            anticlockwise, then clockwise
            (:attr:`braidpy.making.lace.LaceCard.steps`).
        planform: How they are cut.

    Returns:
        An SVG, in millimetres, with layers in the order to make them:
        ``Engrave: numbers``, ``Cut 1: holes`` (before a strip can move),
        ``Cut 2: horizontal lines`` (along the strips, from the top of the
        sheet to its foot), ``Cut 3: vertical sides`` (the strips' short
        sides, last, so that no strip falls before) and, to read the sheet by
        and neither cut nor engrave, ``Reference: hole numbers``: each gear's
        number, punched or not.  A row for each step,
        numbered from 1, one under another from the top, its strip across it,
        the gears along its length from the left: two strips for a machine
        of many gears, side by side, each numbered by its step; its anticlockwise line of holes along its
        upper side, its clockwise line along its lower.

    Raises:
        ValueError: If a setting does not fit the machine
            (:meth:`CardPlanform.resolved`).
    """
    sheet = _sheet(steps, planform)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
        f'width="{sheet.width + 2 * SHEET_MARGIN_MM:.3f}mm" '
        f'height="{sheet.height + 2 * SHEET_MARGIN_MM:.3f}mm" '
        f'viewBox="{-SHEET_MARGIN_MM:g} {-SHEET_MARGIN_MM:g} '
        f'{sheet.width + 2 * SHEET_MARGIN_MM:.3f} {sheet.height + 2 * SHEET_MARGIN_MM:.3f}">\n'
        + "\n".join(
            [
                _layer("numbers", "Engrave: numbers", ENGRAVE_COLOR, sheet.numbers),
                _layer("holes", "Cut 1: holes", CUT_COLOR, sheet.holes),
                _layer(
                    "lines",
                    "Cut 2: horizontal lines, top to bottom",
                    CUT_COLOR,
                    sheet.lines,
                ),
                _layer(
                    "sides",
                    "Cut 3: vertical sides, last",
                    CUT_COLOR,
                    sheet.sides,
                ),
                _label_layer(sheet.labels),
            ]
        )
        + "\n</svg>\n"
    )


def _tiles(whole: float, tile: float, overlap: float) -> list[float]:
    """Where tiles of ``tile`` begin to cover ``whole``, each overlapping the
    last by ``overlap``."""
    starts = [0.0]
    while starts[-1] + tile < whole - 1e-9:
        starts.append(starts[-1] + tile - overlap)
    return starts


def planform_pages(
    steps: Sequence[tuple[Sequence[bool], Sequence[bool]]],
    planform: Optional[CardPlanform] = None,
    page_mm: tuple[float, float] = A4_LANDSCAPE_MM,
    margin_mm: Optional[float] = None,
    overlap_mm: float = PAGE_OVERLAP_MM,
    diagonal: bool = False,
) -> list[str]:
    """The cardboards of a punchcard on sheets of paper to print, at true size.

    A strip is longer than a sheet is wide, so the sheet of cardboards is cut
    in pages: as many rows of strips to a page as fit, never through a strip,
    and along them as many pages as it takes, each overlapping the last by
    ``overlap_mm``, where a dashed line shows where to join.  Each page says
    which it is, and has a scale bar to measure the print by.

    With ``diagonal``, each strip is alone on its page, set at the angle a
    sheet's diagonal makes (:func:`diagonal_fit`), so that it is not cut in
    pages: the plain ends of the strip beyond its outer groups of lacing
    holes may be left off, never the holes, the groups or the pin holes.

    Args:
        steps: The card (:func:`planform_svg`).
        planform: How the cardboards are cut.
        page_mm: The paper's width and height.
        margin_mm: Left blank all round, for the printer's own margin: 12 mm,
            or 6 on the diagonal, where the room is needed.
        overlap_mm: What two pages have in common.
        diagonal: Whether each strip is on a page of its own, on the diagonal.

    Returns:
        An SVG for each page, in millimetres, page after page along the
        first row of strips, then the next rows.

    Raises:
        ValueError: If the paper is too small for a strip's row or the margin
            and overlap leave no room.
    """
    sheet = _sheet(steps, planform)
    page_w, page_h = page_mm
    if margin_mm is None:
        margin_mm = DIAGONAL_MARGIN_MM if diagonal else PRINT_MARGIN_MM
    room_w, room_h = page_w - 2 * margin_mm, page_h - 2 * margin_mm
    if diagonal:
        return _diagonal_pages(steps, planform, sheet, page_mm, margin_mm)
    if room_w <= overlap_mm or room_h < sheet.step:
        raise ValueError("The paper is too small for a strip with these margins.")
    rows_per_page = int(room_h // sheet.step)
    columns = _tiles(sheet.width, room_w, overlap_mm)
    n_rows = int(-(-sheet.height // sheet.step))
    row_groups = [
        (first, min(first + rows_per_page, n_rows))
        for first in range(0, n_rows, rows_per_page)
    ]
    layers = "\n".join(
        [
            _print_layer("holes", sheet.holes),
            _print_layer("outlines", sheet.outlines),
            _print_layer("numbers", sheet.numbers, PRINT_NOTE_COLOR),
            _print_labels(sheet.labels),
        ]
    )
    total = len(row_groups) * len(columns)
    pages = []
    for g, (first, last) in enumerate(row_groups):
        y0 = first * sheet.step
        shown_h = min((last - first) * sheet.step, sheet.height - y0)
        for c, x0 in enumerate(columns):
            shown_w = min(room_w, sheet.width - x0)
            number = g * len(columns) + c + 1
            clip = f"clip{number}"
            marks = _print_marks(
                margin_mm, shown_w, shown_h, c, len(columns), overlap_mm, page_w, page_h
            )
            label = (
                f"Page {number} of {total}: strips {first + 1} to {last}, "
                f"part {c + 1} of {len(columns)}"
            )
            pages.append(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_w:g}mm" '
                f'height="{page_h:g}mm" viewBox="0 0 {page_w:g} {page_h:g}" '
                'font-family="sans-serif">\n'
                f'<clipPath id="{clip}"><rect x="{margin_mm:g}" y="{margin_mm:g}" '
                f'width="{shown_w:.3f}" height="{shown_h:.3f}"/></clipPath>\n'
                f'<g clip-path="url(#{clip})"><g transform="translate('
                f'{margin_mm - x0:.3f} {margin_mm - y0:.3f})">\n{layers}\n</g></g>\n'
                f"{marks}\n"
                f'<text x="{margin_mm:g}" y="{margin_mm / 2 + 1:g}" font-size="3.5" '
                f'fill="{PRINT_NOTE_COLOR}">{label}</text>\n'
                f"{_scale_bar(margin_mm, page_h)}\n"
                "</svg>"
            )
    return pages


def diagonal_fit(room_w: float, room_h: float, strip_w: float) -> tuple[float, float]:
    """How long a strip can be on a rectangle of paper, set at an angle: the
    angle in degrees and the most length, of a strip ``strip_w`` across.
    A strip of length ``l`` at angle ``t`` takes ``l cos t + w sin t`` across
    and ``l sin t + w cos t`` down."""
    best_length, best_angle = 0.0, 0.0
    angle = ANGLE_STEP_DEG
    while angle < 90:
        c, s_ = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        length = min((room_w - strip_w * s_) / c, (room_h - strip_w * c) / s_)
        if length > best_length:
            best_length, best_angle = length, angle
        angle += ANGLE_STEP_DEG
    return best_angle, best_length


def _diagonal_pages(steps, planform, sheet, page_mm, margin):
    """A page for each strip, on the diagonal (see :func:`planform_pages`)."""
    p = (planform or CardPlanform()).resolved(len(steps[0][0]))
    assert p.width_mm is not None and p.length_mm is not None
    (layout,) = (
        strip_layouts(len(steps[0][0]), p) if len(p.segments or ()) == 1 else (None,)
    )
    if layout is None:
        raise ValueError(
            "Only a machine with one strip to a step is printed on the diagonal."
        )
    page_w, page_h = page_mm
    room_w, room_h = page_w - 2 * margin, page_h - 2 * margin
    width, length = p.width_mm, p.length_mm
    angle, fits = diagonal_fit(room_w, room_h, width)
    if fits <= 0:
        raise ValueError("The paper is too small for a strip on the diagonal.")
    kept = min(length, fits)
    crop = (length - kept) / 2
    # Never into a group of lacing holes (or what is beyond it, the pins).
    most = layout.groups[0] - p.lacing_diameter_mm / 2
    if crop > most:
        raise ValueError(
            f"On the diagonal a strip is cut {crop:.1f} mm short at each end with "
            f"these margins, past its lacing holes ({most:.1f} mm): use smaller margins."
        )
    c, s_ = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    across, down = kept * c + width * s_, kept * s_ + width * c
    tx = margin + (room_w - across) / 2 + width * s_
    ty = margin + (room_h - down) / 2
    layers = "\n".join(
        [
            _print_layer("holes", sheet.holes),
            _print_layer("outlines", sheet.outlines),
            _print_labels(sheet.labels),
        ]
    )
    pages = []
    for row in range(sheet.rows):
        top = row * sheet.step
        label = f"Page {row + 1} of {sheet.rows}: strip {row + 1}"
        # The strip's number, drawn beside it, since the end it is at is left off.
        pages.append(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_w:g}mm" '
            f'height="{page_h:g}mm" viewBox="0 0 {page_w:g} {page_h:g}" '
            'font-family="sans-serif">\n'
            f'<clipPath id="strip{row}"><rect x="{crop:.3f}" y="{top:.3f}" '
            f'width="{kept:.3f}" height="{width:.3f}"/></clipPath>\n'
            f'<g clip-path="url(#strip{row})" transform="translate({tx:.3f} '
            f'{ty:.3f}) rotate({angle:.3f}) translate({-crop:.3f} {-top:.3f})">\n'
            f"{layers}\n</g>\n"
            f'<text x="{page_w - margin:g}" y="{margin + 8:g}" font-size="16" '
            f'text-anchor="end" fill="{PRINT_COLOR}">{row + 1}</text>\n'
            f'<text x="{page_w - margin:g}" y="{margin + 14:g}" font-size="3.5" '
            f'text-anchor="end" fill="{PRINT_NOTE_COLOR}">{label}</text>\n'
            f"{_scale_bar(margin, page_h, low=True)}\n</svg>"
        )
    return pages


def _print_labels(body: Sequence[str]) -> str:
    """The holes' numbers on a page to print, in grey."""
    return (
        f'<g id="labels" fill="{PRINT_NOTE_COLOR}" color="{PRINT_NOTE_COLOR}" '
        'stroke="none">\n  ' + "\n  ".join(body) + "\n</g>"
    )


def _print_layer(name: str, body: Sequence[str], color: str = PRINT_COLOR) -> str:
    return (
        f'<g id="{name}" fill="none" stroke="{color}" '
        f'stroke-width="{PRINT_LINE_MM}">\n  ' + "\n  ".join(body) + "\n</g>"
    )


def _print_marks(
    margin: float,
    shown_w: float,
    shown_h: float,
    column: int,
    columns: int,
    overlap: float,
    page_w: float,
    page_h: float,
) -> str:
    """Corner marks round what the page shows, and where it joins the next
    and the last page along the strips: a dashed line in the middle of what
    they have in common."""
    left, top = margin, margin
    right, bottom = margin + shown_w, margin + shown_h
    corners = []
    for x, dx in ((left, -1), (right, 1)):
        for y, dy in ((top, -1), (bottom, 1)):
            corners.append(
                f'<path d="M {x + dx * 4:g} {y:g} H {x + dx * 1:g} M {x:g} '
                f'{y + dy * 4:g} V {y + dy * 1:g}" stroke="{PRINT_NOTE_COLOR}" '
                f'stroke-width="{PRINT_LINE_MM}" fill="none"/>'
            )
    joins = []
    if column > 0:
        x = left + overlap / 2
        joins.append((x, "join with the page before", "start"))
    if column < columns - 1:
        x = right - overlap / 2
        joins.append((x, "join with the page after", "end"))
    for x, text, anchor in joins:
        joins_svg = (
            f'<path d="M {x:g} {top:g} V {bottom:g}" stroke="{PRINT_NOTE_COLOR}" '
            f'stroke-width="{PRINT_LINE_MM}" stroke-dasharray="2 2" fill="none"/>'
            f'<text x="{x + (1 if anchor == "start" else -1):g}" y="{bottom + 4:g}" '
            f'font-size="3" text-anchor="{anchor}" fill="{PRINT_NOTE_COLOR}">{text}</text>'
        )
        corners.append(joins_svg)
    return "\n".join(corners)


def _scale_bar(margin: float, page_h: float, low: bool = False) -> str:
    """A bar as long as a ruler's, to measure the print by: in the margin,
    or, ``low``, just inside the page's foot."""
    y = page_h - margin - 4 if low else page_h - margin / 2 + 1
    return (
        f'<path d="M {margin:g} {y - 1.5:g} V {y + 1.5:g} M {margin:g} {y:g} H '
        f"{margin + SCALE_BAR_MM:g} M {margin + SCALE_BAR_MM:g} {y - 1.5:g} V "
        f'{y + 1.5:g}" stroke="{PRINT_COLOR}" stroke-width="{PRINT_LINE_MM}" '
        f'fill="none"/><text x="{margin + SCALE_BAR_MM + 2:g}" y="{y + 1:g}" '
        f'font-size="3.5" fill="{PRINT_COLOR}">{SCALE_BAR_MM:g} mm: measure it, '
        f"printed at 100%</text>"
    )


def planform_html(
    steps: Sequence[tuple[Sequence[bool], Sequence[bool]]],
    planform: Optional[CardPlanform] = None,
    page_mm: tuple[float, float] = A4_LANDSCAPE_MM,
    margin_mm: Optional[float] = None,
    overlap_mm: float = PAGE_OVERLAP_MM,
    diagonal: bool = False,
) -> str:
    """The cardboards on pages to print (:func:`planform_pages`), as one web
    page to open in a browser and print from, each sheet of paper a page of
    it, with how to print it at true size.

    Returns:
        The HTML.
    """
    pages = planform_pages(steps, planform, page_mm, margin_mm, overlap_mm, diagonal)
    w, h = page_mm
    sheets = "\n".join(f'<section class="page">\n{p}\n</section>' for p in pages)
    return (
        '<!doctype html>\n<html><head><meta charset="utf-8">'
        "<title>Cardboards to print</title>\n<style>\n"
        f"@page {{ size: {w:g}mm {h:g}mm; margin: 0 }}\n"
        "body { margin: 0; background: #ddd; font-family: sans-serif }\n"
        ".help { max-width: 40em; margin: 1em auto; padding: 1em; background: #fff }\n"
        f".page {{ width: {w:g}mm; height: {h:g}mm; margin: 1em auto; "
        "background: #fff; break-after: page }\n"
        ".page svg { display: block }\n"
        "@media print { body { background: #fff } .help { display: none } "
        ".page { margin: 0 } }\n"
        "</style></head><body>\n"
        '<div class="help"><h1>Cardboards to print</h1>'
        f"<p>{len(pages)} page{'s' if len(pages) != 1 else ''} of paper, "
        f"{w:g} by {h:g} mm (A4, landscape). Print them at <b>100%</b>: "
        "choose Actual size, not Fit to page, with no margins and no headers "
        "or footers. Then measure the bar at the foot of a page: it must be "
        f"{SCALE_BAR_MM:g} mm long. Where a strip goes on to the next page, "
        "lay the two pages over each other along the dashed line and join "
        "them."
        + (
            " Each strip is on a page of its own, on the diagonal, its "
            "plain ends left off."
            if diagonal
            else ""
        )
        + "</p></div>\n"
        + sheets
        + "\n</body></html>\n"
    )
