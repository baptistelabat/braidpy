# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The cardboards of a Jacquard lace machine's punchcard, to cut.

A step of the card is two lines over the gears (:mod:`braidpy.making.lace`):
the gears to turn anticlockwise, then those to turn clockwise.  Each line is
one strip of cardboard, ``A`` for the anticlockwise line and ``B`` for the
clockwise one, numbered by its step: ``3A``, ``3B``.  A gear turning
anticlockwise is an even one and one turning clockwise an odd one, so a
strip has holes for every other gear only.

A strip is ``width_mm`` across and ``length_mm`` long, its gears along its
length, a ``hole_diameter_mm`` hole where the gear turns, a gear every
``hole_diameter_mm + hole_gap_mm``; the two pin holes that hold it on the
machine are ``pin_distance_mm`` apart, centred.  The strips are linked in a
chain by groups of three small holes, one on the strip's middle and one on
each edge, half on the neighbouring strip, so that strips side by side make
whole holes: ``lacing_positions_mm`` along the strip from its middle.

The defaults are those of a 32-gear machine; for another number of gears the
strip is as much longer, and the pins as much further apart, as the gears
are wider (:meth:`CardPlanform.resolved`).

The sheet is an SVG in millimetres, to be opened in Inkscape at true size
and cut with a laser: the cuts in one layer, in red, and the numbers in
another, in blue, to engrave rather than cut.  The numbers are drawn as
lines, whatever fonts the machine has.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Optional

__all__ = [
    "REFERENCE_GEARS",
    "CardPlanform",
    "number_paths",
    "planform_svg",
]

#: The machine the defaults are measured on: gears round its ring.
REFERENCE_GEARS = 32

#: On that machine, the distance between a strip's two pin holes, and the
#: strip's length, in millimetres.
REFERENCE_PIN_DISTANCE_MM = 387.0
REFERENCE_LENGTH_MM = 440.0

#: The groups that link the strips are this far in from a strip's ends:
#: 405 mm apart either side of the middle on the 32-gear machine, with
#: another group on the middle.
LACING_MARGIN_MM = (REFERENCE_LENGTH_MM - 405.0) / 2

#: A number is engraved this far in from the strip's end, as high as it is
#: free there (before the first lacing group).
NUMBER_TOP_MM = 3.0
NUMBER_HEIGHT_MM = 8.0
#: Its digits are at most this wide, and the room between them a fifth of
#: that; a strip's width less its margins is shared out if they would not fit.
NUMBER_DIGIT_WIDTH_MM = 5.0
NUMBER_MARGIN_MM = 2.0
NUMBER_SPACING = 0.5

#: The colors of the layers: cut in red, engrave in blue, as laser cutters
#: expect them.
CUT_COLOR = "#ff0000"
ENGRAVE_COLOR = "#0000ff"
#: A hairline, in millimetres.
LINE_WIDTH_MM = 0.1

#: Segments of a seven-segment character, as named from the top: a top, b
#: upper right, c lower right, d bottom, e lower left, f upper left, g
#: middle.
_SEGMENTS = {
    "0": "abcdef",
    "1": "bc",
    "2": "abdeg",
    "3": "abcdg",
    "4": "bcfg",
    "5": "acdfg",
    "6": "acdefg",
    "7": "abc",
    "8": "abcdefg",
    "9": "abcdfg",
    "A": "abcefg",
    "B": "cdefg",
}
#: Each segment's two ends, in a character one unit wide and two high.
_ENDS = {
    "a": ((0, 0), (1, 0)),
    "b": ((1, 0), (1, 1)),
    "c": ((1, 1), (1, 2)),
    "d": ((0, 2), (1, 2)),
    "e": ((0, 1), (0, 2)),
    "f": ((0, 0), (0, 1)),
    "g": ((0, 1), (1, 1)),
}


#: The lengths of a planform that must be above zero, named as they are said.
_LENGTHS = {
    "width_mm": "strip's width",
    "hole_diameter_mm": "gear's hole",
    "pin_distance_mm": "distance between the pin holes",
    "length_mm": "strip's length",
    "pin_diameter_mm": "pin hole",
    "lacing_diameter_mm": "lacing hole",
}


@dataclass(frozen=True)
class CardPlanform:
    """How the cardboards are cut, in millimetres.  A length left None is
    worked out for the machine's gears (:meth:`resolved`).

    Attributes:
        width_mm: A strip's width.
        hole_diameter_mm: A gear's hole.
        hole_gap_mm: Between the holes of neighbouring gears, though a strip
            has the holes of every other gear only.
        pin_distance_mm: Between the two pin holes, None for the machine's.
        length_mm: A strip's length, None for the machine's.
        pin_diameter_mm: A pin hole.
        lacing_diameter_mm: A hole of a group that links the strips.
        lacing_positions_mm: Where the groups are, from the strip's middle:
            None for the machine's: one on the middle and one near each end.
        spacing_mm: Between strips on the sheet; none, side by side.
    """

    width_mm: float = 22.0
    hole_diameter_mm: float = 8.0
    hole_gap_mm: float = 0.0
    pin_distance_mm: Optional[float] = None
    length_mm: Optional[float] = None
    pin_diameter_mm: float = 5.0
    lacing_diameter_mm: float = 5.0
    lacing_positions_mm: Optional[tuple[float, ...]] = None
    spacing_mm: float = 0.0

    @property
    def pitch_mm(self) -> float:
        """From one gear's hole to the next gear's."""
        return self.hole_diameter_mm + self.hole_gap_mm

    def resolved(self, n_gears: int) -> CardPlanform:
        """The settings with every length left out worked out for a machine
        of ``n_gears``: longer than the 32-gear machine's by the gears more,
        each a pitch wide.

        Raises:
            ValueError: If a length is not positive, or the holes of the
                gears do not fit between the pins.
        """
        more = (n_gears - REFERENCE_GEARS) * self.pitch_mm
        pins = self.pin_distance_mm
        pins = REFERENCE_PIN_DISTANCE_MM + more if pins is None else pins
        length = self.length_mm
        length = REFERENCE_LENGTH_MM + more if length is None else length
        positions = self.lacing_positions_mm
        if positions is None:
            end = length / 2 - LACING_MARGIN_MM
            positions = (-end, 0.0, end)
        made = replace(
            self,
            pin_distance_mm=pins,
            length_mm=length,
            lacing_positions_mm=tuple(positions),
        )
        for name, label in _LENGTHS.items():
            if getattr(made, name) <= 0:
                raise ValueError(
                    f"The {label} comes out at {getattr(made, name):g} mm: it must "
                    "be above zero."
                )
        if self.hole_gap_mm < 0 or self.spacing_mm < 0:
            raise ValueError("A gap or a spacing is zero or more.")
        if made.hole_diameter_mm > made.width_mm:
            raise ValueError("A gear's hole is wider than the strip.")
        gears = (n_gears - 1) * self.pitch_mm + self.hole_diameter_mm
        if gears > length:
            raise ValueError(
                f"The {n_gears} gears' holes need {gears:g} mm: the strip is "
                f"{length:g} mm long."
            )
        return made


def number_paths(
    text: str, x: float, y: float, height: float, width: float
) -> list[str]:
    """A number, as lines to engrave: seven-segment characters, so that no
    font is needed.

    Args:
        text: The characters, digits and ``A`` or ``B``.
        x: The left of the first character, in the drawing's units.
        y: The top of the characters.
        height: How high they are.
        width: How wide each is, the room between them half as much again.

    Returns:
        A path's data for each segment, in the units given.
    """
    paths = []
    scale_x, scale_y = width, height / 2
    for k, char in enumerate(text):
        if char not in _SEGMENTS:
            raise ValueError(f"No character {char!r}: digits, A and B.")
        left = x + k * width * (1 + NUMBER_SPACING)
        for segment in _SEGMENTS[char]:
            (x0, y0), (x1, y1) = _ENDS[segment]
            paths.append(
                f"M {left + x0 * scale_x:.3f} {y + y0 * scale_y:.3f} "
                f"L {left + x1 * scale_x:.3f} {y + y1 * scale_y:.3f}"
            )
    return paths


def _digit_width(characters: int, strip_width: float) -> float:
    """How wide each character of a number is on a strip: its most, less if
    the number would not fit."""
    room = strip_width - 2 * NUMBER_MARGIN_MM
    return min(
        NUMBER_DIGIT_WIDTH_MM,
        room / (characters * (1 + NUMBER_SPACING) - NUMBER_SPACING),
    )


def _circle(cx: float, cy: float, diameter: float) -> str:
    return f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{diameter / 2:.3f}"/>'


def _half_circle(x: float, cy: float, diameter: float, inwards: int) -> str:
    """A half hole on a strip's edge, at ``x``, open to the side ``inwards``
    (+1 to the right, -1 to the left)."""
    r = diameter / 2
    sweep = 1 if inwards > 0 else 0
    return (
        f'<path d="M {x:.3f} {cy - r:.3f} '
        f'A {r:.3f} {r:.3f} 0 0 {sweep} {x:.3f} {cy + r:.3f} Z"/>'
    )


def _layer(name: str, label: str, color: str, body: Sequence[str]) -> str:
    return (
        f'<g id="{name}" inkscape:groupmode="layer" inkscape:label="{label}" '
        f'fill="none" stroke="{color}" stroke-width="{LINE_WIDTH_MM}">\n  '
        + "\n  ".join(body)
        + "\n</g>"
    )


def planform_svg(
    steps: Sequence[tuple[Sequence[bool], Sequence[bool]]],
    planform: Optional[CardPlanform] = None,
) -> str:
    """The cardboards of a punchcard, as one sheet to cut.

    Args:
        steps: The card, per step its two lines: per gear, whether it turns
            anticlockwise, then clockwise
            (:attr:`braidpy.making.lace.LaceCard.steps`).
        planform: How they are cut.

    Returns:
        An SVG, in millimetres, with three layers: ``Cut: holes``,
        ``Cut: outlines`` and ``Engrave: numbers``.  Strips are numbered
        from 1 by step, ``A`` the anticlockwise line and ``B`` the
        clockwise, side by side in that order, the gears along their
        length from the top.

    Raises:
        ValueError: If a setting does not fit the machine
            (:meth:`CardPlanform.resolved`).
    """
    n_gears = len(steps[0][0])
    p = (planform or CardPlanform()).resolved(n_gears)
    assert p.length_mm is not None and p.pin_distance_mm is not None
    assert p.lacing_positions_mm is not None
    width, length = p.width_mm, p.length_mm
    strips = [
        (f"{number}{letter}", line)
        for number, step in enumerate(steps, start=1)
        for letter, line in zip("AB", step)
    ]
    step = width + p.spacing_mm
    sheet = len(strips) * step - p.spacing_mm
    middle = length / 2
    holes: list[str] = []
    outlines: list[str] = []
    numbers: list[str] = []
    for k, (name, line) in enumerate(strips):
        left = k * step
        cx = left + width / 2
        for gear, punched in enumerate(line):
            if punched:
                y = middle + (gear - (n_gears - 1) / 2) * p.pitch_mm
                holes.append(_circle(cx, y, p.hole_diameter_mm))
        for sign in (-1, 1):
            holes.append(
                _circle(cx, middle + sign * p.pin_distance_mm / 2, p.pin_diameter_mm)
            )
        for at in p.lacing_positions_mm:
            holes.append(_circle(cx, middle + at, p.lacing_diameter_mm))
            if p.spacing_mm > 0:
                holes.append(_half_circle(left, middle + at, p.lacing_diameter_mm, 1))
                holes.append(
                    _half_circle(left + width, middle + at, p.lacing_diameter_mm, -1)
                )
            else:
                # Side by side, a hole is shared: made once, by the strip on
                # its right, and by the last strip for the sheet's end.
                holes.append(_circle(left, middle + at, p.lacing_diameter_mm))
                if k == len(strips) - 1:
                    holes.append(
                        _circle(left + width, middle + at, p.lacing_diameter_mm)
                    )
        if p.spacing_mm > 0:
            outlines.append(
                f'<rect x="{left:.3f}" y="0" width="{width:.3f}" '
                f'height="{length:.3f}"/>'
            )
        digit = _digit_width(len(name), width)
        text_width = len(name) * digit * (1 + NUMBER_SPACING) - digit * NUMBER_SPACING
        numbers.extend(
            f'<path d="{d}"/>'
            for d in number_paths(
                name,
                left + (width - text_width) / 2,
                NUMBER_TOP_MM,
                NUMBER_HEIGHT_MM,
                digit,
            )
        )
    if p.spacing_mm == 0:
        # One outline for the sheet, the cuts between strips made once.
        outlines.append(f'<path d="M 0 0 H {sheet:.3f} V {length:.3f} H 0 Z"/>')
        outlines.extend(
            f'<path d="M {k * step:.3f} 0 V {length:.3f}"/>'
            for k in range(1, len(strips))
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
        f'width="{sheet:.3f}mm" height="{length:.3f}mm" '
        f'viewBox="0 0 {sheet:.3f} {length:.3f}">\n'
        + "\n".join(
            [
                _layer("holes", "Cut: holes", CUT_COLOR, holes),
                _layer("outlines", "Cut: outlines", CUT_COLOR, outlines),
                _layer("numbers", "Engrave: numbers", ENGRAVE_COLOR, numbers),
            ]
        )
        + "\n</svg>\n"
    )
