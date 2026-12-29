# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The cardboards of a Jacquard lace machine's punchcard
(braidpy.making.lace_planform)."""

import re
import xml.etree.ElementTree as ET

import pytest

from braidpy.catalogs.machines import LACE
from braidpy.making.lace import read_card
from braidpy.making.lace_planform import (
    REFERENCE_GEARS,
    REFERENCE_LENGTH_MM,
    REFERENCE_PIN_DISTANCE_MM,
    CardPlanform,
    number_paths,
    planform_svg,
)

SVG = "{http://www.w3.org/2000/svg}"
INKSCAPE = "{http://www.inkscape.org/namespaces/inkscape}"


def _card(n_gears: int, text: str = "A C / B / -"):
    return read_card(text, n_gears)


def _layers(svg: str) -> dict[str, ET.Element]:
    root = ET.fromstring(svg)
    return {str(g.get(f"{INKSCAPE}label")): g for g in root.iter(f"{SVG}g")}


def _holes(svg: str) -> list[tuple[float, float, float]]:
    layer = _layers(svg)["Cut: holes"]
    return [
        (float(str(c.get("cx"))), float(str(c.get("cy"))), float(str(c.get("r"))) * 2)
        for c in layer.iter(f"{SVG}circle")
    ]


def test_the_32_gear_machine_has_the_strips_it_was_measured_on():
    plan = CardPlanform().resolved(REFERENCE_GEARS)
    assert (plan.width_mm, plan.length_mm, plan.pin_distance_mm) == (22, 440, 387)
    assert (plan.hole_diameter_mm, plan.hole_gap_mm) == (8, 0)
    # Three groups of lacing holes: one on the middle, two 405 mm apart.
    assert plan.lacing_positions_mm == (-202.5, 0.0, 202.5)


@pytest.mark.parametrize("n_gears", [8, 16, 36, 72])
def test_another_machine_is_as_much_longer_as_its_gears_are_wider(n_gears):
    plan = CardPlanform().resolved(n_gears)
    more = (n_gears - REFERENCE_GEARS) * 8
    assert plan.length_mm == REFERENCE_LENGTH_MM + more
    assert plan.pin_distance_mm == REFERENCE_PIN_DISTANCE_MM + more
    # The groups stay as far from the ends.
    assert plan.lacing_positions_mm[2] == plan.length_mm / 2 - 17.5


def test_a_sheet_is_a_strip_for_each_line_of_each_step_side_by_side():
    svg = planform_svg(_card(32))
    root = ET.fromstring(svg)
    assert root.get("width") == f"{3 * 2 * 22:.3f}mm"
    assert root.get("height") == "440.000mm"
    assert root.get("viewBox") == "0 0 132.000 440.000"
    assert set(_layers(svg)) == {"Cut: holes", "Cut: outlines", "Engrave: numbers"}


def test_the_gears_holes_are_where_the_card_is_punched_every_other_one_a_line():
    card = _card(32)  # step 1: gears A and C anticlockwise
    holes = [h for h in _holes(planform_svg(card)) if h[2] == 8]
    first = [h for h in holes if h[0] < 22]
    # Strip 1A: the gears A and C, gear k at 8 mm a gear about the middle.
    assert [round(y, 6) for _, y, _ in first] == [96.0, 112.0]
    assert all(x == 11 for x, _, _ in first)
    # Strip 1B has the clockwise gears, none on this step; 2A none, 2B gear B.
    second = [h for h in holes if 22 <= h[0] < 44]
    assert second == []
    assert [round(y, 6) for x, y, _ in holes if 44 <= x < 66] == []
    assert [round(y, 6) for x, y, _ in holes if 66 <= x < 88] == [104.0]


def test_each_strip_has_its_two_pin_holes_387_mm_apart():
    holes = _holes(planform_svg(_card(32)))
    pins = [h for h in holes if h[0] == 11 and h[2] == 5 and h[1] in (26.5, 413.5)]
    assert len(pins) == 2
    assert pins[1][1] - pins[0][1] == 387


def test_the_lacing_groups_are_a_hole_on_the_middle_and_one_half_on_each_edge():
    holes = _holes(planform_svg(_card(32, "A")))
    small = [h for h in holes if h[2] == 5 and abs(h[1] - 220) < 1]
    # The middle group of strip 1A, 1B: centres at 0, 11, 22, 33, 44 (the
    # sheet's edges and the strip's middles; the edge between shared).
    assert sorted(x for x, _, _ in small) == [0, 11, 22, 33, 44]


def test_strips_spaced_apart_have_their_own_edge_holes():
    svg = planform_svg(_card(32, "A"), CardPlanform(spacing_mm=3))
    root = ET.fromstring(svg)
    assert root.get("width") == f"{2 * 22 + 3:.3f}mm"
    halves = [p for p in _layers(svg)["Cut: holes"].iter(f"{SVG}path")]
    # Two strips, three groups, each an edge hole at each edge.
    assert len(halves) == 2 * 3 * 2


def test_strips_are_numbered_by_step_on_their_own_layer():
    layer = _layers(planform_svg(_card(32)))["Engrave: numbers"]
    paths = list(layer.iter(f"{SVG}path"))
    # 1A 1B 2A 2B 3A 3B: A has six segments, B five, a digit one has two.
    one, a, b, two, three = 2, 6, 5, 5, 5
    assert len(paths) == (one + a) + (one + b) + (two + a) + (two + b) + (three + a) + (
        three + b
    )
    # Every line is inside the strip it is on, in the top of it.
    for path in paths:
        numbers = [float(v) for v in re.findall(r"-?\d+\.\d+", path.get("d"))]
        assert all(0 <= y <= 12 for y in numbers[1::2])


def test_a_number_is_drawn_without_a_font():
    assert len(number_paths("8", 0, 0, 8, 4)) == 7
    with pytest.raises(ValueError):
        number_paths("Z", 0, 0, 8, 4)


def test_a_card_of_the_catalog_is_cut_with_holes_for_gears_of_its_line_only():
    card = LACE["lace_plait"].make()
    svg = planform_svg(card.steps)
    holes = [h for h in _holes(svg) if h[2] == 8]
    pitch = 8
    middle = CardPlanform().resolved(card.n_gears).length_mm / 2
    for x, y, _ in holes:
        strip = int(x // 22)
        gear = round((y - middle) / pitch + (card.n_gears - 1) / 2)
        # Even strips are the anticlockwise line, with even gears.
        assert gear % 2 == strip % 2


@pytest.mark.parametrize(
    "settings",
    [
        {"width_mm": 6},
        {"width_mm": 0},
        {"length_mm": 100},
        {"hole_gap_mm": -1},
        {"spacing_mm": -1},
    ],
)
def test_settings_that_do_not_fit_are_refused(settings):
    with pytest.raises(ValueError):
        planform_svg(_card(32), CardPlanform(**settings))
