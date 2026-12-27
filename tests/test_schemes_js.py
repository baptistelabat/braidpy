# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/schemes.js, the colour schemes of Braid Studio's strands: the shades
of a group's colour are braidpy's (:func:`braidpy.utils.bundle_colors`), as
a cable's bundles and a multiband machine's bands are coloured, and the rest
tell strands apart as they are said to."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from braidpy.utils import PALETTE, bundle_colors, shaded

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "schemes_cases.mjs"


def _ran(cases, tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(cases))
    out = subprocess.run(
        ["node", str(CASES), str(path)], capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


SIZES = [[2, 2, 2], [1], [5, 3], [12, 1, 4], [9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9]]


def test_shades_are_braidpys(tmp_path):
    cases = [
        {"op": "shaded", "args": [c, s]}
        for c in PALETTE
        for s in (-0.6, -0.28, 0.28, 0.5)
    ]
    got = _ran(cases, tmp_path)
    assert got == [shaded(c, s) for c in PALETTE for s in (-0.6, -0.28, 0.28, 0.5)]


def test_the_family_scheme_is_the_bundles_colors(tmp_path):
    cases = [{"op": "bundleColors", "args": [sizes]} for sizes in SIZES]
    assert _ran(cases, tmp_path) == [bundle_colors(sizes) for sizes in SIZES]
    # By strand: the groups of the strands, bundle after bundle.
    groups = [g for g, size in enumerate(SIZES[2]) for _ in range(size)]
    (made,) = _ran([{"op": "colorsFor", "args": ["family", groups]}], tmp_path)
    assert made == bundle_colors(SIZES[2])


def test_the_family_scheme_follows_the_places_along_a_group(tmp_path):
    # Two groups of three, the strands of each given in another order than
    # along it: the shades go along it, dark to light by the order of places.
    groups = [0, 0, 0, 1, 1, 1]
    places = [2, 0, 1, 0, 1, 2]
    (by_place,) = _ran(
        [{"op": "colorsFor", "args": ["family", groups, 1, places]}], tmp_path
    )
    expected = bundle_colors([3, 3])
    assert by_place == [expected[2], expected[0], expected[1], *expected[3:]]


def test_a_pattern_may_repeat_with_each_period_that_fits_every_group(tmp_path):
    cases = [
        {"op": "periods", "args": [[0, 0, 1, 1]]},
        {"op": "periods", "args": [[0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1]]},
        {"op": "periods", "args": [[0, 0, 0, 1, 1, 1, 1]]},
        {"op": "periods", "args": [[0, 0, 0, 0, 1, 1]]},
        {"op": "periods", "args": [[0, 1, 2]]},
        {"op": "periods", "args": [[None, 0, 0, 0, 0]]},
    ]
    assert _ran(cases, tmp_path) == [[2], [2, 3, 6], [], [2], [], [2, 4]]


def test_a_pattern_runs_dark_to_light_along_each_group_and_comes_round(tmp_path):
    groups = [0] * 6
    places = [5, 4, 3, 2, 1, 0]
    two, three = _ran(
        [
            {"op": "colorsFor", "args": ["pattern:2", groups, 1, places]},
            {"op": "colorsFor", "args": ["pattern:3", groups, 1, places]},
        ],
        tmp_path,
    )
    # By place along the group, not in the strands' own order.
    along = lambda colors: [c for _, c in sorted(zip(places, colors))]
    dark, light = along(two)[0], along(two)[1]
    assert along(two) == [dark, light] * 3
    assert dark != light
    first, middle, last = along(three)[:3]
    assert along(three) == [first, middle, last] * 2
    assert len({first, middle, last}) == 3
    assert middle == PALETTE[0]


def test_each_scheme_colors_as_it_says(tmp_path):
    groups = [0, 0, 1, 1, 1, 2, None]
    names = ["group", "pattern:2", "random", "rainbow"]
    cases = [{"op": "colorsFor", "args": [name, groups, 7]} for name in names]
    by_group, alternate, random, rainbow = _ran(cases, tmp_path)
    # One colour of the palette for each group, none for a strand in none.
    assert by_group == [*[PALETTE[g] for g in groups[:-1]], None]
    # Light and dark in turn within a group; a strand in none is left.
    assert alternate[0] != alternate[1] and alternate[2] != alternate[3]
    assert alternate[2] == alternate[4] and alternate[-1] is None
    # Random and rainbow tell every strand apart, a core left as it was.
    for scheme in (random, rainbow):
        assert scheme[-1] is None
        assert len(set(scheme[:-1])) == len(groups) - 1
    # The same draw twice is the same colours; another seed is not.
    again, other = _ran(
        [
            {"op": "colorsFor", "args": ["random", groups, 7]},
            {"op": "colorsFor", "args": ["random", groups, 8]},
        ],
        tmp_path,
    )
    assert again == random
    assert other != random
