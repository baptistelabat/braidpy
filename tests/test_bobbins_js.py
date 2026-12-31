# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/bobbins.js puts a shape's bobbins where braidpy.making.track_plan,
its port, does: at every moment of every move, round shapes on each grid,
with strands added and taken off."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from braidpy.apps.web import shape_drawing
from braidpy.making.track_plan import bobbins_at

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "bobbins_cases.mjs"

SHAPES = [
    {"grid": "triangle", "shape": "triangle", "size": 3},
    {"grid": "square", "shape": "oblong", "size": 3, "height": 4},
    {"grid": "diagonal", "shape": "square", "size": 2},
    {"grid": "skew", "shape": "L", "size": 4, "height": 2, "extra": "1 1 -3"},
    {"grid": "square", "shape": "frame", "size": 5, "height": 2},
]
# Moments: before the first move, part way through moves, a whole round on.
SHOWN = [0, 0.25, 0.5, 1, 1.7, 3.999, 7.5]


def test_the_page_puts_the_bobbins_where_braidpy_does(tmp_path):
    shapes = [shape_drawing({"source": "shape", **spec}) for spec in SHAPES]
    cases = [
        (shape, shown)
        for shape in shapes
        for shown in [*SHOWN, len(shape["lines"]) + 0.5]
    ]
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(cases))
    out = subprocess.run(
        ["node", str(CASES), str(path)], capture_output=True, text=True, check=True
    )
    for (shape, shown), placed in zip(cases, json.loads(out.stdout), strict=True):
        ours = bobbins_at(shape, shown)
        assert [p is None for p in placed] == [p is None for p in ours]
        np.testing.assert_allclose(
            [p for p in placed if p is not None],
            [p for p in ours if p is not None],
            atol=1e-12,
        )
