# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The dimensioned drawing of a 32-gear machine's cardboard in the documentation
(``docs/source/lace_cardboard_32f.svg``), drawn from braidpy's own layout
(:mod:`braidpy.making.lace_planform`) so that it says what the code does:
``python docs/lace_cardboard_figure.py`` writes it, and a test checks it is
the file there."""

from __future__ import annotations

from pathlib import Path

from braidpy.making.lace_planform import (
    NUMBER_DIGIT_WIDTH_MM,
    NUMBER_HEIGHT_MM,
    CardPlanform,
    number_paths,
    strip_layouts,
)

FIGURE = Path(__file__).parent / "source" / "lace_cardboard_32f.svg"

#: Measured on a cardboard, worked out from what was measured, and chosen.
MEASURED, WORKED_OUT, CHOSEN = "#c0392b", "#d97706", "#2563eb"
GREY = "#6b7280"

# The drawing's scale in pixels to a millimetre, and its padding: whole strip,
# then the ends in detail.
WHOLE_SCALE, DETAIL_SCALE = 3.3, 13.0
PAD_X, PAD_TOP, PAD_BOTTOM = 30, 175, 120

p = CardPlanform().resolved(32)
(LAYOUT,) = strip_layouts(32, p)
W, L = float(p.width_mm or 0), float(p.length_mm or 0)
MIDDLE = W / 2
UPPER = MIDDLE - float(p.lines_apart_mm or 0) / 2
LOWER = MIDDLE + float(p.lines_apart_mm or 0) / 2
GROUPS = LAYOUT.groups
PINS = [
    L / 2 - float(p.pin_distance_mm or 0) / 2,
    L / 2 + float(p.pin_distance_mm or 0) / 2,
]
XS = [x for _, x in LAYOUT.gears]


def g(value: float) -> str:
    return f"{value:g}"


def panel(
    x0: float, x1: float, scale: float, title: str, details
) -> tuple[float, float, str]:
    """A part of the strip, from ``x0`` to ``x1`` mm, with its dimensions."""
    width = (x1 - x0) * scale + 2 * PAD_X
    height = W * scale + PAD_TOP + PAD_BOTTOM

    def X(x: float) -> float:
        return PAD_X + (x - x0) * scale

    def Y(y: float) -> float:
        return PAD_TOP + y * scale

    out = [
        (
            f'<rect x="{X(0):.1f}" y="{Y(0):.1f}" width="{L * scale:.1f}" '
            f'height="{W * scale:.1f}" fill="#f7f1e3" stroke="#000" stroke-width="1.2"/>'
        )
    ]
    for gear, x in LAYOUT.gears:
        if x0 - 5 <= x <= x1 + 5:
            y = UPPER if gear % 2 == 0 else LOWER
            out.append(
                f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{4 * scale:.1f}" '
                'fill="#fff" stroke="#000"/>'
            )
    for gx in GROUPS:
        if x0 - 5 <= gx <= x1 + 5:
            for yy in (0, MIDDLE, W):
                out.append(
                    f'<circle cx="{X(gx):.1f}" cy="{Y(yy):.1f}" r="{2.5 * scale:.1f}" '
                    'fill="#fff" stroke="#000"/>'
                )
    for px in PINS:
        if x0 - 5 <= px <= x1 + 5:
            out.append(
                f'<circle cx="{X(px):.1f}" cy="{Y(MIDDLE):.1f}" r="{4 * scale:.1f}" '
                'fill="#fff" stroke="#000"/>'
            )
    # What sticks out of the strip is hidden, the outline drawn again.
    out.append(
        f'<rect x="0" y="0" width="{width:.1f}" height="{Y(0):.1f}" fill="#fff"/>'
    )
    out.append(
        f'<rect x="0" y="{Y(W):.1f}" width="{width:.1f}" height="{height:.1f}" fill="#fff"/>'
    )
    out.append(
        f'<rect x="{X(0):.1f}" y="{Y(0):.1f}" width="{L * scale:.1f}" '
        f'height="{W * scale:.1f}" fill="none" stroke="#000" stroke-width="1.2"/>'
    )
    for d in number_paths(
        "1",
        L - 2 - NUMBER_DIGIT_WIDTH_MM,
        (W - NUMBER_HEIGHT_MM) / 2,
        NUMBER_HEIGHT_MM,
        NUMBER_DIGIT_WIDTH_MM,
    ):
        out.append(
            f'<path transform="translate({X(0):.1f} {Y(0):.1f}) scale({scale})" d="{d}" '
            f'stroke="{CHOSEN}" stroke-width="0.45" fill="none"/>'
        )

    def hdim(
        xa: float, xb: float, level: int, label: str, color: str, up: bool = True
    ) -> None:
        y = Y(0) - 20 - 24 * level if up else Y(W) + 20 + 24 * level
        out.append(
            f'<line x1="{X(xa):.1f}" y1="{y:.1f}" x2="{X(xb):.1f}" y2="{y:.1f}" '
            f'stroke="{color}" stroke-width="1.5" marker-start="url(#arrow)" marker-end="url(#arrow)"/>'
        )
        for xx in (xa, xb):
            out.append(
                f'<line x1="{X(xx):.1f}" y1="{y:.1f}" x2="{X(xx):.1f}" y2="{(Y(0) if up else Y(W)):.1f}" '
                f'stroke="{color}" stroke-width="0.6" stroke-dasharray="3 3"/>'
            )
        out.append(
            f'<text x="{(X(xa) + X(xb)) / 2:.1f}" y="{(y - 4 if up else y + 15):.1f}" '
            f'text-anchor="middle" fill="{color}" font-weight="600">{label}</text>'
        )

    def vdim(
        xx: float, ya: float, yb: float, label: str, color: str, dx: float = 6
    ) -> None:
        out.append(
            f'<line x1="{X(xx):.1f}" y1="{Y(ya):.1f}" x2="{X(xx):.1f}" y2="{Y(yb):.1f}" '
            f'stroke="{color}" stroke-width="1.5" marker-start="url(#arrow)" marker-end="url(#arrow)"/>'
        )
        out.append(
            f'<text x="{X(xx) + dx:.1f}" y="{(Y(ya) + Y(yb)) / 2 + 4:.1f}" fill="{color}" '
            f'font-weight="600">{label}</text>'
        )

    details(out, hdim, vdim, X, Y, scale)
    out.append(
        f'<text x="{PAD_X}" y="24" font-size="15" font-weight="700">{title}</text>'
    )
    return width, height, "\n".join(out)


def whole(out, hdim, vdim, X, Y, scale):
    hdim(0, L, 4, f"length {g(L)}", MEASURED)
    hdim(PINS[0], PINS[1], 3, f"pin holes {g(PINS[1] - PINS[0])} apart", MEASURED)
    hdim(
        GROUPS[0],
        GROUPS[-1],
        2,
        f"outer lacing groups {g(GROUPS[-1] - GROUPS[0])} apart, a third in the middle",
        MEASURED,
    )
    hdim(0, GROUPS[0], 1, g(GROUPS[0]), WORKED_OUT)
    hdim(GROUPS[-1], L, 1, g(L - GROUPS[-1]), WORKED_OUT)
    hdim(0, PINS[0], 0, g(PINS[0]), WORKED_OUT)
    hdim(PINS[1], L, 0, g(L - PINS[1]), WORKED_OUT)
    # The gears are numbered from the right.
    left, right = LAYOUT.gears[-1][1], LAYOUT.gears[0][1]
    gaps = sorted(XS)
    hdim(
        gaps[0],
        gaps[15],
        0,
        f"16 holes: centres {g(gaps[0])} to {g(gaps[15])}",
        MEASURED,
        up=False,
    )
    hdim(
        gaps[16],
        gaps[-1],
        0,
        f"16 holes: centres {g(gaps[16])} to {g(gaps[-1])}",
        MEASURED,
        up=False,
    )
    hdim(
        gaps[15],
        gaps[16],
        1,
        f"{g(gaps[16] - gaps[15])} centre to centre",
        MEASURED,
        up=False,
    )
    hdim(0, left - 4, 2, g(left - 4), WORKED_OUT, up=False)
    hdim(right + 4, L, 2, g(L - right - 4), WORKED_OUT, up=False)
    out.append(
        f'<text x="{X(right):.1f}" y="{Y(0) - 6:.1f}" text-anchor="middle" fill="{GREY}" font-size="12">gear 1 (A)</text>'
    )
    out.append(
        f'<text x="{X(left):.1f}" y="{Y(0) - 6:.1f}" text-anchor="middle" fill="{GREY}" font-size="12">gear 32</text>'
    )


def left_end(out, hdim, vdim, X, Y, scale):
    first = min(XS)
    nxt = sorted(XS)[1]
    hdim(0, GROUPS[0], 3, f"{g(GROUPS[0])} to the group's centre", WORKED_OUT)
    hdim(0, PINS[0], 2, f"{g(PINS[0])} to the pin's centre", WORKED_OUT)
    hdim(0, first, 1, f"{g(first)} to the first hole's centre", WORKED_OUT)
    hdim(first - 4, first + 4, 0, "hole 8", MEASURED)
    hdim(first, nxt, 0, "pitch 8", MEASURED, up=False)
    vdim(GROUPS[0] - 11, 0, W, f"width {g(W)}", MEASURED)
    out.append(
        f'<text x="{X(GROUPS[0]) + 6:.1f}" y="{Y(0) + 14:.1f}" fill="{GREY}" font-size="11">lacing 5: middle + half on each edge</text>'
    )
    out.append(
        f'<text x="{X(PINS[0]) - 2.5 * scale:.1f}" y="{Y(MIDDLE) + 4:.1f}" fill="{MEASURED}" font-size="11">pin 8</text>'
    )
    vdim(first + 28, UPPER, LOWER, "rows 8 apart", MEASURED)
    vdim(first - 24, 0, UPPER - 4, g(UPPER - 4), WORKED_OUT, dx=-30)
    out.append(
        f'<text x="{X(first) - 4 * scale:.1f}" y="{Y(UPPER) - 4 * scale - 6:.1f}" fill="{GREY}" font-size="11">top line: gears 1, 3, 5… (A, C, E…), anticlockwise</text>'
    )
    out.append(
        f'<text x="{X(first) + 8 * scale:.1f}" y="{Y(LOWER) + 4 * scale + 14:.1f}" fill="{GREY}" font-size="11">second line: gears 2, 4, 6… (B, D, F…), clockwise</text>'
    )


def middle(out, hdim, vdim, X, Y, scale):
    xs = sorted(XS)
    a, b = xs[15], xs[16]
    hdim(a, GROUPS[1], 2, g(GROUPS[1] - a), WORKED_OUT)
    hdim(GROUPS[1], b, 2, g(b - GROUPS[1]), WORKED_OUT)
    hdim(a, b, 3, f"{g(b - a)} centre to centre (3 pitches)", MEASURED)
    hdim(a + 4, b - 4, 1, f"{g(b - a - 8)} edge to edge: two holes wide", MEASURED)
    out.append(
        f'<text x="{X(GROUPS[1]) + 8:.1f}" y="{Y(MIDDLE) - 12:.1f}" fill="{GREY}" font-size="11">group, lacing holes 5</text>'
    )


def figure_svg() -> str:
    """The drawing: the whole strip, its left end and its middle, with a key."""
    panels = [
        panel(0, L, WHOLE_SCALE, "32-gear machine: the whole cardboard (mm)", whole),
        panel(0, 75, DETAIL_SCALE, "the left end", left_end),
        panel(130, 210, DETAIL_SCALE, "the middle group", middle),
    ]
    width = max(w for w, _, _ in panels)
    height = sum(h for _, h, _ in panels) + 40
    parts = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" '
            f'height="{height:.0f}" viewBox="0 0 {width:.0f} {height:.0f}" '
            'font-family="sans-serif" font-size="13">'
        ),
        (
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" '
            'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
            '<path d="M 0 0 L 10 5 L 0 10 z" fill="context-stroke"/></marker></defs>'
        ),
        '<rect width="100%" height="100%" fill="#fff"/>',
        (
            f'<text x="{PAD_X}" y="22" font-size="13">'
            f'<tspan fill="{MEASURED}">red: measured on a cardboard</tspan>'
            f'<tspan dx="24" fill="{WORKED_OUT}">orange: worked out from them</tspan>'
            f'<tspan dx="24" fill="{CHOSEN}">blue: chosen</tspan></text>'
        ),
    ]
    y = 30.0
    for w, h, body in panels:
        parts.append(
            f'<svg x="0" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}">{body}</svg>'
        )
        y += h
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    FIGURE.write_text(figure_svg())


if __name__ == "__main__":
    main()
