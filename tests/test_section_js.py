# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/section.js: how wide a braid is across, what a marudai's or a disk's
hole must let through, on yarns laid out here."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "section_cases.mjs"


def _widest(tmp_path, strands, diameter):
    path = tmp_path / "strands.json"
    path.write_text(json.dumps({"strands": strands, "diameter": diameter}))
    out = subprocess.run(
        ["node", str(CASES), str(path)], capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


def _helix(center, radius, turn, n=60, height=10.0):
    """A yarn round ``center`` at ``radius``, starting ``turn`` round."""
    t = np.linspace(0, 1, n)
    angle = turn + 2 * np.pi * t
    return {
        "points": np.column_stack(
            [
                center[0] + radius * np.cos(angle),
                center[1] + radius * np.sin(angle),
                height * t,
            ]
        ).tolist()
    }


def test_a_round_braid_is_as_wide_as_its_yarns_ring_and_a_yarn(tmp_path):
    """Twelve yarns round a ring of radius 2: across, edge to edge, its
    diameter and a yarn's, whichever height it is cut at — a little less,
    each yarn being cut between its points, on a chord of its turn."""
    strands = [_helix((0, 0), 2.0, 2 * np.pi * k / 12) for k in range(12)]
    widest = _widest(tmp_path, strands, 0.5)
    assert widest["across"] == pytest.approx(4.5, abs=0.01)
    assert widest["yarns"] == pytest.approx(9.0, abs=0.02)


def test_a_flat_band_is_as_wide_as_its_row(tmp_path):
    """Eight yarns in a row a yarn apart, going straight up: seven yarns
    between the outer two's middles, and their halves outside."""
    strands = [
        {"points": [[float(k), 0.0, 0.0], [float(k), 0.0, 5.0]]} for k in range(8)
    ]
    widest = _widest(tmp_path, strands, 1.0)
    assert widest == {"across": 8.0, "yarns": 8.0}


def test_one_yarn_or_none_overlapping_has_no_width(tmp_path):
    assert _widest(tmp_path, [_helix((0, 0), 1.0, 0.0)], 0.5) is None
    apart = [
        {"points": [[0.0, 0.0, 0.0], [0.0, 0.0, 1.0]]},
        {"points": [[3.0, 0.0, 2.0], [3.0, 0.0, 3.0]]},
    ]
    assert _widest(tmp_path, apart, 0.5) is None
