# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/movetext.js, the moves typed on Braid Studio and the steps they make,
those in a parenthesis together: it reads them as braidpy does
(:func:`braidpy.apps.web._spec.parse_move_groups`), and writes them back as
braidpy writes them (``_moves_text``)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from braidpy.apps.web._spec import _moves_text, parse_move_groups, together_in

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "move_text_cases.mjs"

TEXTS = [
    "1>15, 17>31, 25>7, 9>23",
    "1>15, (17>31, 25>7), 9>23",
    "(1>15, 17>31), (25>7, 9>23)",
    "(1, 15) (17, 31)",
    "(1 15 17 31)",
    "1->15; 17->31\n(25->7, 9->23)",
    "(1>2, 3>4, 5>6)",
]


def test_the_page_reads_moves_as_braidpy_does(tmp_path):
    path = tmp_path / "texts.json"
    path.write_text(json.dumps(TEXTS))
    out = subprocess.run(
        ["node", str(CASES), str(path)], capture_output=True, text=True, check=True
    )
    for text, read in zip(TEXTS, json.loads(out.stdout), strict=True):
        steps = parse_move_groups(text)
        assert read["steps"] == [[list(move) for move in step] for step in steps], text
        moves = [move for step in steps for move in step]
        assert read["written"] == _moves_text(moves, together_in(steps)), text
