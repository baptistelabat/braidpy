# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The cardboards of a Jacquard lace machine's punchcard
(braidpy.making.lace_planform)."""

import re
import xml.etree.ElementTree as ET
from itertools import pairwise

import pytest

from braidpy.catalogs.machines import LACE
from braidpy.making.lace import read_card
from braidpy.making.lace_planform import (
    A4_LANDSCAPE_MM,
    DEFAULT_WIDTH_MM,
    MACHINE_SEGMENTS,
    SHEET_MARGIN_MM,
    CardPlanform,
    card_unit,
    diagonal_fit,
    machine_segments,
    number_paths,
    planform_html,
    planform_pages,
    planform_svg,
    strip_layouts,
)

W, M = DEFAULT_WIDTH_MM, SHEET_MARGIN_MM
HOLES = "Cut 1: holes"
LINES, SIDES = "Cut 2: horizontal lines, top to bottom", "Cut 3: vertical sides, last"
SVG = "{http://www.w3.org/2000/svg}"
INKSCAPE = "{http://www.inkscape.org/namespaces/inkscape}"


def _card(n_gears: int, text: str = "A C / B / -"):
    return read_card(text, n_gears)


def _layers(svg: str) -> dict[str, ET.Element]:
    root = ET.fromstring(svg)
    return {str(g.get(f"{INKSCAPE}label")): g for g in root.iter(f"{SVG}g")}


def _holes(svg: str) -> list[tuple[float, float, float]]:
    layer = _layers(svg)[HOLES]
    return [
        (float(str(c.get("cx"))), float(str(c.get("cy"))), float(str(c.get("r"))) * 2)
        for c in layer.iter(f"{SVG}circle")
    ]


def _gear_holes(svg: str, width: float = W):
    """The gears' holes: the 8 mm holes off a strip's middle line, where the
    pin holes are."""
    return [h for h in _holes(svg) if h[2] == 8 and h[1] % width != width / 2]


def test_the_32_gear_machine_has_the_strips_it_was_measured_on():
    plan = CardPlanform().resolved(32)
    assert (plan.width_mm, plan.length_mm, plan.pin_distance_mm) == (W, 340, 293)
    assert (plan.hole_diameter_mm, plan.hole_gap_mm) == (8, 0)
    # Three groups of lacing holes: one on the middle, two 310 mm apart.
    (layout,) = strip_layouts(32, plan)
    assert layout.groups == (15.0, 170.0, 325.0)
    # Sixteen holes between each two groups, a gear's hole every 8 mm.
    assert len(layout.gears) == 32
    # The holes in the middle, 16 and 16 on one grid, two positions left empty
    # between them, the middle group between: a gap two holes wide from edge
    # to edge, 24 mm from centre to centre.
    xs = [x for _, x in layout.gears]
    # Numbered from the right: gear 0 (A) is at the right end, gear 31 at the left.
    assert (xs[0], xs[15], xs[16], xs[-1]) == (302.0, 182.0, 158.0, 38.0)


@pytest.mark.parametrize("n_gears, segments", sorted(MACHINE_SEGMENTS.items()))
def test_each_machine_of_the_table_has_its_holes_in_the_segments_it_names(
    n_gears, segments
):
    plan = CardPlanform().resolved(n_gears)
    layouts = strip_layouts(n_gears, plan)
    assert len(layouts) == len(segments)
    # The strips are laid from the left, the gears numbered from the right: the
    # table's first strip, with the first gears, is the rightmost.
    gears = [g for layout in reversed(layouts) for g, _ in layout.gears]
    assert gears == list(range(n_gears))
    for layout, strip in zip(layouts, reversed(segments)):
        # A group each end and between, the holes between each two as named.
        assert len(layout.groups) == len(strip) + 1
        # The gears are numbered from the right: the table's first segment is
        # the rightmost.
        for (first, last), holes in zip(
            zip(layout.groups, layout.groups[1:]), reversed(strip)
        ):
            between = sorted(x for _, x in layout.gears if first < x < last)
            assert len(between) == holes
            assert [round(b - a, 6) for a, b in pairwise(between)] == [8] * (holes - 1)
        # The outer groups a fixed way in from the ends.
        assert (layout.groups[0], plan.length_mm - layout.groups[-1]) == (15, 15)
    # Every hole of a strip is on one grid, the same on both sides of a group.
    for layout in layouts:
        first = layout.gears[0][1]
        assert all((x - first) % 8 == 0 for _, x in layout.gears)
        # A group between two segments is in the middle of the empty
        # positions: a hole 12 mm either side, a gap of 16 between edges.
        for group in layout.groups[1:-1]:
            near = sorted(abs(x - group) for _, x in layout.gears)[:2]
            assert near == [12, 12]


def test_a_machine_of_three_segments_has_two_groups_between_its_segments():
    # 48F 16/18/14: three segments, two positions empty between each two, and
    # the strip as much longer as 48 gears and four positions need: 52 pitches.
    plan = CardPlanform().resolved(48)
    assert plan.length_mm == 52 * 8 + 68
    assert plan.pin_distance_mm == plan.length_mm - 47
    (layout,) = strip_layouts(48, plan)
    # 16/18/14 from the right: 14, 18 and 16 holes from the left.
    assert layout.groups == (15.0, 154.0, 314.0, 469.0)


def test_a_machine_of_many_gears_has_two_strips_to_a_step_side_by_side():
    svg = planform_svg(read_card("A / B", 64))
    root = ET.fromstring(svg)
    # 64F 16/16 + 16/16: two strips of 340 mm across, a row for each step.
    assert root.get("width") == f"{680 + 2 * M:.3f}mm"
    assert root.get("height") == f"{2 * W + 2 * M:.3f}mm"
    numbers = _layers(svg)["Engrave: numbers"]
    # Each strip is numbered by its step only: 1, 1, 2, 2.
    assert len(list(numbers.iter(f"{SVG}path"))) == 4
    # The first strips are on the left, the second on the right, each numbered
    # at its outside end.
    starts = sorted(
        round(min(float(v) for v in re.findall(r"-?\d+\.\d+", str(p.get("d")))[0::2]))
        for p in numbers.iter(f"{SVG}path")
    )
    assert starts[0] == 2 and starts[-1] > 660


def test_the_first_gears_are_on_the_strip_on_the_right():
    # Gears A (1) and AG (33) turn in the one step: A on the right strip, AG on
    # the left, both strips numbered from their right.
    svg = planform_svg(read_card("A AG", 64))
    holes = _gear_holes(svg)
    assert len(holes) == 2
    (left, *_), (right, *_) = sorted(holes)
    layouts = strip_layouts(64, CardPlanform().resolved(64))
    assert round(left, 6) == round(dict(layouts[0].gears)[32], 6)
    assert round(right, 6) == round(340 + dict(layouts[1].gears)[0], 6)
    # Both are at the right end of their strips: 302 mm in.
    assert (left, right - 340) == (302.0, 302.0)


def test_a_machine_not_in_the_table_has_its_gears_shared_out_evenly():
    assert machine_segments(40) == ((20, 20),)
    assert machine_segments(50) == ((25, 25),)
    assert machine_segments(60) == ((15, 15), (15, 15))
    assert machine_segments(70) == ((17, 18), (17, 18))
    for n in (8, 16, 50, 60, 70, 100):
        assert sum(map(sum, machine_segments(n))) == n


def test_a_sheet_is_a_strip_a_step_one_under_another_from_the_top():
    svg = planform_svg(_card(32))
    root = ET.fromstring(svg)
    assert root.get("width") == f"{340 + 2 * M:.3f}mm"
    assert root.get("height") == f"{3 * W + 2 * M:.3f}mm"
    assert root.get("viewBox") == f"{-M:g} {-M:g} {340 + 2 * M:.3f} {3 * W + 2 * M:.3f}"
    assert set(_layers(svg)) == {
        HOLES,
        LINES,
        SIDES,
        "Engrave: numbers",
        "Reference: hole numbers (not cut, not engraved)",
    }


def test_both_lines_of_a_step_are_on_its_strip_one_along_each_side():
    # Step 1: gears A and C anticlockwise, none clockwise; step 2: gear B.
    holes = _gear_holes(planform_svg(_card(32)))
    first = [h for h in holes if h[1] < W]
    assert len(first) == 2
    # The anticlockwise line is along the upper side of the strip.
    assert all(y < W / 2 for _, y, _ in first)
    second = [h for h in holes if W <= h[1] < 2 * W]
    # Step 2's gear B is the clockwise line, along the lower side.
    assert len(second) == 1 and second[0][1] > W + W / 2
    (layout,) = strip_layouts(32, CardPlanform().resolved(32))
    where = dict(layout.gears)
    assert [round(x, 6) for x, _, _ in first] == [
        round(where[0], 6),
        round(where[2], 6),
    ]
    assert round(second[0][0], 6) == round(where[1], 6)


def test_each_strip_has_its_two_pin_holes_293_mm_apart_along_its_middle():
    holes = _holes(planform_svg(_card(32)))
    pins = [h for h in holes if h[2] == 8 and h[1] == W / 2 and h[0] in (23.5, 316.5)]
    assert len(pins) == 2
    assert pins[1][0] - pins[0][0] == 293


def test_the_lacing_groups_are_a_hole_on_the_middle_and_one_half_on_each_edge():
    holes = _holes(planform_svg(_card(32, "A")))
    small = [h for h in holes if h[2] == 5 and abs(h[0] - 170) < 1]
    # The middle group of a strip each side: centres at 0, 11 and 22 (the
    # sheet's edges and the strip's middle, the edge between shared).
    assert sorted(y for _, y, _ in small) == [0, W / 2, W]
    # The gears' holes keep clear of it.
    for x, y, d in holes:
        if d == 8:
            assert ((x - 170) ** 2 + (y - W / 2) ** 2) ** 0.5 > 4 + 2.5


def test_strips_spaced_apart_have_their_own_edge_holes():
    svg = planform_svg(_card(32, "A / B"), CardPlanform(spacing_mm=3))
    root = ET.fromstring(svg)
    assert root.get("height") == f"{2 * W + 3 + 2 * M:.3f}mm"
    halves = list(_layers(svg)[HOLES].iter(f"{SVG}path"))
    # Two strips, three groups, each an edge hole at each edge.
    assert len(halves) == 2 * 3 * 2


def test_strips_are_numbered_by_step_on_their_own_layer_at_one_end():
    layer = _layers(planform_svg(_card(32)))["Engrave: numbers"]
    paths = list(layer.iter(f"{SVG}path"))
    # 1 2 3: a path a digit.
    assert len(paths) == 3
    for path in paths:
        numbers = [float(v) for v in re.findall(r"-?\d+\.\d+", str(path.get("d")))]
        # In the right end, beyond the last lacing group (at 325 mm).
        assert all(325 <= x <= 340 for x in numbers[0::2])


def test_a_number_is_drawn_without_a_font():
    assert len(number_paths("8", 0, 0, 8, 4)) == 1
    assert len(number_paths("1-2", 0, 0, 8, 4)) == 3
    with pytest.raises(ValueError):
        number_paths("Z", 0, 0, 8, 4)


def test_a_card_of_the_catalog_is_cut_with_holes_for_gears_of_its_line_only():
    card = LACE["lace_plait"].make()
    svg = planform_svg(card.steps)
    plan = CardPlanform().resolved(card.n_gears)
    (layout,) = strip_layouts(card.n_gears, plan)
    centers = dict(layout.gears)
    for x, y, _ in _gear_holes(svg):
        _, inside = divmod(y, W)
        gear = min(centers, key=lambda g: abs(centers[g] - x))
        # The upper line is the anticlockwise one, of the even gears.
        assert (gear % 2 == 0) == (inside < W / 2)


@pytest.mark.parametrize(
    "settings",
    [
        {"width_mm": 6},
        {"width_mm": 0},
        {"length_mm": 100},
        {"hole_gap_mm": -1},
        {"spacing_mm": -1},
        {"lines_apart_mm": 20},
        {"segments": ((10, 10),)},
    ],
)
def test_settings_that_do_not_fit_are_refused(settings):
    with pytest.raises(ValueError):
        planform_svg(_card(32), CardPlanform(**settings))


def test_every_hole_of_both_lines_is_on_one_grid_of_a_pitch_in_both_directions():
    svg = planform_svg(read_card("A B C D E F G H", 32))
    holes = _gear_holes(svg)
    xs = sorted({round(x - holes[0][0], 6) for x, _, _ in holes})
    assert all(x % 8 == 0 for x in xs)
    # Two lines, 8 mm apart, the strip's middle between them.
    assert sorted({round(y % W, 6) for _, y, _ in holes}) == [W / 2 - 4, W / 2 + 4]
    # Neighbouring gears are on different lines, a pitch along.
    first, second = sorted(holes)[:2]
    assert (second[0] - first[0], abs(second[1] - first[1])) == (8, 8)


def test_the_pin_holes_are_as_wide_as_the_gears_holes():
    assert CardPlanform().pin_diameter_mm == CardPlanform().hole_diameter_mm == 8


def _number_xs(svg: str) -> list[float]:
    layer = _layers(svg)["Engrave: numbers"]
    return [
        float(v)
        for path in layer.iter(f"{SVG}path")
        for v in re.findall(r"-?\d+\.\d+", str(path.get("d")))[0::2]
    ]


def test_a_single_strip_is_numbered_at_its_right_end_unless_asked():
    assert min(_number_xs(planform_svg(_card(32)))) > 320
    assert (
        max(_number_xs(planform_svg(_card(32), CardPlanform(number_side="left")))) < 20
    )


def test_two_strips_to_a_step_are_numbered_at_the_outside_ends():
    xs = _number_xs(planform_svg(read_card("A", 64)))
    # The left strip's at its left end, the right strip's at its right end.
    assert any(x < 20 for x in xs) and any(x > 660 for x in xs)
    assert not any(20 < x < 660 for x in xs)
    # Asked, both at the right ends of their strips.
    both = _number_xs(
        planform_svg(read_card("A", 64), CardPlanform(number_side="right"))
    )
    assert not any(x < 320 for x in both) and any(325 < x < 340 for x in both)


def test_a_number_at_neither_end_is_refused():
    with pytest.raises(ValueError):
        planform_svg(_card(32), CardPlanform(number_side="middle"))


def test_a_strip_is_21_mm_wide_whatever_the_machine_unless_asked():
    assert DEFAULT_WIDTH_MM == 21
    assert CardPlanform().resolved(32).width_mm == 21
    assert CardPlanform().resolved(48).width_mm == 21
    assert CardPlanform(width_mm=25).resolved(32).width_mm == 25


def test_pages_to_print_cut_the_strips_in_pages_of_a_sheet_at_true_size():
    steps = _card(32, "A C / B / - / A / B / C / A B")
    pages = planform_pages(steps)
    # A4 landscape, 12 mm blank: 8 strips of 21 mm fit down a page, 273 mm
    # along it: a 340 mm strip is two pages along.
    assert len(pages) == 2
    for page in pages:
        root = ET.fromstring(page)
        assert root.get("width") == "297mm" and root.get("height") == "210mm"
        assert root.get("viewBox") == "0 0 297 210"
    assert "Page 1 of 2" in pages[0] and "part 2 of 2" in pages[1]
    # Each says where to join the other, and has a scale bar of 100 mm.
    assert "join with the page after" in pages[0]
    assert "join with the page before" in pages[1]
    assert all("100 mm: measure it" in page for page in pages)


def test_more_strips_than_a_page_holds_go_on_more_pages():
    steps = _card(32, " / ".join("ABCDEFGHIJKL"))
    assert len(planform_pages(steps)) == 4


def test_a_strip_is_printed_at_a_page_to_itself_on_the_diagonal():
    steps = _card(32, "A C / B / - / A")
    pages = planform_pages(steps, diagonal=True)
    assert len(pages) == 4
    for k, page in enumerate(pages):
        assert f"Page {k + 1} of 4: strip {k + 1}" in page
        # The strip is turned about a third of a right angle, and its plain
        # ends cut, never as far as its outer lacing groups.
        assert "rotate(33." in page or "rotate(34." in page


def test_the_diagonal_keeps_the_pin_holes_and_lacing_holes_on_the_page():
    plan = CardPlanform().resolved(32)
    angle, longest = diagonal_fit(297 - 12, 210 - 12, plan.width_mm)
    assert 33 < angle < 34 and 327 < longest < 328
    crop = (340 - longest) / 2
    # Only the plain ends are left off: less than the outer group's edge
    # (12.5 mm from the end), so less than the pin hole's (19.5 mm).
    assert crop < 12.5
    # With wide margins it would cut into the groups: refused.
    with pytest.raises(ValueError):
        planform_pages(_card(32), margin_mm=14, diagonal=True)
    # And a machine of two strips a step is not printed so.
    with pytest.raises(ValueError):
        planform_pages(read_card("A", 64), diagonal=True)


def test_the_pages_are_a_web_page_to_print_with_how_to():
    html = planform_html(_card(32))
    assert html.startswith("<!doctype html>")
    assert "@page { size: 297mm 210mm; margin: 0 }" in html
    assert html.count('<section class="page">') == 2
    assert "Actual size" in html and "100 mm long" in html
    assert A4_LANDSCAPE_MM == (297.0, 210.0)
    assert "on the diagonal" in planform_html(_card(32), diagonal=True)


def test_gears_are_numbered_from_the_right_the_first_on_the_upper_line():
    # Gears A (1) and B (2) turn: A anticlockwise, on the upper line, B
    # clockwise on the lower, A the rightmost of all the gears.
    svg = planform_svg(read_card("A B", 32))
    a, b = sorted(_gear_holes(svg), key=lambda h: -h[0])
    assert (a[0], a[1]) == (302.0, W / 2 - 4)
    assert (b[0], b[1]) == (294.0, W / 2 + 4)
    # And the last gear, AF (32), is the leftmost, on the lower line.
    svg = planform_svg(read_card("AF", 32))
    (last,) = _gear_holes(svg)
    assert (last[0], last[1]) == (38.0, W / 2 + 4)


def test_every_place_is_numbered_on_a_layer_that_is_neither_cut_nor_engraved():
    svg = planform_svg(read_card("A B AF", 32))
    layer = _layers(svg)["Reference: hole numbers (not cut, not engraved)"]
    texts = [str(t.text) for t in layer.iter(f"{SVG}text")]
    # Every gear's place, punched or not: 32 numbers, 1 to 32.
    assert sorted(texts, key=int) == [str(k) for k in range(1, 33)]
    # Where the card punches nothing, a fine dotted circle marks the place:
    # one for each of the 29 places not punched (A, B and AF are the 3).
    dotted = [c for c in layer.iter(f"{SVG}circle")]
    assert len(dotted) == 32 - len(_gear_holes(svg)) == 29
    assert all(c.get("stroke-dasharray") and c.get("fill") == "none" for c in dotted)
    # Nothing to cut or engrave in it: no path, and a fine line, not the cut's.
    assert not list(layer.iter(f"{SVG}path"))
    assert layer.get("stroke") == "none"


def test_a_card_that_repeats_is_cut_as_its_smallest_unit_only():
    unit = _card(32, "A C / B / -")
    card = unit * 3
    assert len(card_unit(card)) == 3
    once, thrice = planform_svg(unit), planform_svg(card)
    assert once == thrice
    assert ET.fromstring(thrice).get("height") == f"{3 * W + 2 * M:.3f}mm"
    # Printed too: a page for each step of the unit only.
    assert len(planform_pages(card, diagonal=True)) == 3
    # A card that repeats nothing shorter is cut whole.
    assert card_unit(_card(32, "A / B / A")) == [
        (tuple(a), tuple(c)) for a, c in _card(32, "A / B / A")
    ]
    # And a card of one step, or one step repeated, is one strip.
    assert len(card_unit(_card(32, "A / A / A"))) == 1


def _paths(svg: str, label: str) -> list[ET.Element]:
    return list(_layers(svg)[label].iter(f"{SVG}path"))


def test_the_horizontal_lines_are_cut_from_the_top_down_the_sides_last():
    svg = planform_svg(_card(32, "A / B / C"))
    lines = [str(p.get("d")) for p in _paths(svg, LINES)]
    # The top of the sheet, then the line between each two strips, then the
    # foot: four, each end to end, in that order.
    assert lines == [f"M 0.000 {k * W:.3f} H 340.000" for k in range(4)]
    sides = [(p.get("id"), str(p.get("d"))) for p in _paths(svg, SIDES)]
    # Then the sides, a strip after another from the top, left then right.
    assert [i for i, _ in sides] == [
        f"side-{n}-1-{end}" for n in (1, 2, 3) for end in ("left", "right")
    ]
    assert sides[0][1] == f"M 0.000 0.000 V {W:.3f}"
    assert sides[1][1] == f"M 340.000 0.000 V {W:.3f}"
    # Nothing round the whole sheet: no path is a closed contour.
    assert not any(
        "Z" in str(p.get("d")) for p in _paths(svg, LINES) + _paths(svg, SIDES)
    )


def test_two_strips_a_step_share_a_line_and_the_side_between_them_once():
    svg = planform_svg(read_card("A", 64))
    lines = [str(p.get("d")) for p in _paths(svg, LINES)]
    # The strips touch: a line of the whole width, 680 mm, at the top and foot.
    assert lines == ["M 0.000 0.000 H 680.000", f"M 0.000 {W:.3f} H 680.000"]
    xs = [float(str(p.get("d")).split()[1]) for p in _paths(svg, SIDES)]
    assert sorted(xs) == [0, 340, 680]


def test_strips_spaced_apart_have_their_own_lines_and_sides():
    svg = planform_svg(_card(32, "A / B"), CardPlanform(spacing_mm=3))
    assert len(_paths(svg, LINES)) == 4 and len(_paths(svg, SIDES)) == 4


def test_the_holes_are_made_before_the_lines_then_the_sides_and_numbers_first():
    svg = planform_svg(_card(32))
    order = [str(g.get(f"{INKSCAPE}label")) for g in ET.fromstring(svg).iter(f"{SVG}g")]
    assert order[:4] == ["Engrave: numbers", HOLES, LINES, SIDES]


def test_the_page_has_a_margin_so_that_the_edge_is_not_cut_half_by_a_browser():
    root = ET.fromstring(planform_svg(_card(32)))
    x, y, w, h = (float(v) for v in str(root.get("viewBox")).split())
    assert (x, y) == (-M, -M) and w == 340 + 2 * M
    # The page's size in millimetres is the view box's: true scale.
    assert root.get("width") == f"{w:.3f}mm" and root.get("height") == f"{h:.3f}mm"


def test_the_positions_left_empty_at_a_group_are_a_setting_of_two_by_default():
    assert CardPlanform().empty_positions == 2
    wide = CardPlanform(empty_positions=4).resolved(32)
    (layout,) = strip_layouts(32, wide)
    gears = dict(layout.gears)
    # Between the 16th and 17th gear: 4 positions, a gap of 5 pitches centre to
    # centre of the gears either side (4 empty, 8 mm each).
    assert abs(gears[15] - gears[16]) == pytest.approx(5 * 8)
    # The default is the measured 3 pitches.
    (usual,) = strip_layouts(32, CardPlanform().resolved(32))
    assert abs(dict(usual.gears)[15] - dict(usual.gears)[16]) == pytest.approx(3 * 8)
    with pytest.raises(ValueError):
        planform_svg(_card(32), CardPlanform(empty_positions=0))
