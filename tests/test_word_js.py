# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/word.js reads a braid word in steps, or in band letters, as
braidpy.braidword does, and writes them back as a word it reads the same."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from braidpy.braidword import parse_band_word, parse_process

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "word_cases.mjs"

TEXTS = [
    "",
    "1 -2 1",
    "1, -2; 1.",
    "(1 3) -2 1",
    "(1 -3)(2) 4",
    "s1 s2^-1 σ3^(-1) σ₁σ₂⁻¹",
    "aBa",
    "+2 -12",
    "(1 (3))",
    "1 3)",
    "(1 3",
    "1 0",
    "1 x",
]


def test_the_page_reads_a_word_in_steps_as_braidpy_does(tmp_path):
    path = tmp_path / "texts.json"
    path.write_text(json.dumps(TEXTS))
    out = subprocess.run(
        ["node", str(CASES), str(path)], capture_output=True, text=True, check=True
    )
    for text, read in zip(TEXTS, json.loads(out.stdout), strict=True):
        try:
            steps = parse_process(text)
        except ValueError:
            assert "error" in read, text
            continue
        expected = [list(s) if isinstance(s, tuple) else s for s in steps]
        assert read["steps"] == expected, text
        # Written back, a step of one crossing loses its parentheses.
        assert read["again"] == [
            s[0] if isinstance(s, list) and len(s) == 1 else s for s in expected
        ], text


BAND_TEXTS = [
    "",
    "4:1 2:1 1:3",
    "4:1, 2:3; 1:2",
    " 10:2 ",
    "4:4",
    "0:2",
    "4-1",
    "4:1:2",
    "a:b",
]


def test_the_page_reads_a_band_word_as_braidpy_does(tmp_path):
    path = tmp_path / "texts.json"
    path.write_text(json.dumps(BAND_TEXTS))
    out = subprocess.run(
        ["node", str(CASES), str(path), "band"],
        capture_output=True,
        text=True,
        check=True,
    )
    for text, read in zip(BAND_TEXTS, json.loads(out.stdout), strict=True):
        try:
            letters = parse_band_word(text)
        except ValueError:
            assert "error" in read, text
            continue
        expected = [list(letter) for letter in letters]
        assert read["steps"] == expected, text
        assert read["again"] == expected, text
