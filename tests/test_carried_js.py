# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/carried.js against braidpy.making.carried, the reference.

- The same algorithm: given the same numbers from the maths library
  (``tests/js_maths.py``), both make the very same braid, bead for bead.
- The same braid: each with its own maths library, which differ in the last
  place, the braid made crosses alike.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from js_maths import rounded_math

from braidpy.catalogs.machines import CATALOG

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "carried_cases.js"

# Settlings a step, as braidpy.making.carried makes them; and steps of the plait
# for its first crossings to be taken off.
SUBSTEPS = 60
STEPS = 12


def _job(steps, substeps):
    from braidpy.making.carried import carriers_job

    return carriers_job(CATALOG["flat_3"].make(), steps, substeps=substeps)


def _js(case, tmp_path, job):
    path = tmp_path / "job.json"
    path.write_text(json.dumps(job))
    out = subprocess.run(
        ["node", str(CASES), case, str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(out.stdout)


@pytest.mark.slow
def test_the_page_makes_it_as_braidpy_does_bead_for_bead(tmp_path, monkeypatch):
    """A whole step of the flat plait: the same beads to the last digit,
    the same made, the same deepest press."""
    from braidpy.geometry import form, rope
    from braidpy.making import carried

    for module in (rope, form, carried):
        monkeypatch.setattr(module, "math", rounded_math())
    job = _job(1, SUBSTEPS)
    js = _js("rounded", tmp_path, job)
    py = carried.make(job)
    assert py["made"] == js["made"]
    assert py["deepest"] == js["deepest"]
    assert py["deepest_at"] == js["deepest_at"]
    assert py["yarns"] == js["yarns"]


@pytest.mark.slow
def test_the_page_makes_the_plait_the_machine_lays(tmp_path):
    """With its own maths, the page's plait, read above the ring, crosses as
    the braid laid off the machine does, crossing for crossing."""
    import numpy as np
    from test_carried import _crossings

    from braidpy.making.carried import RADIUS
    from braidpy.making.horn_gear import yarn_paths

    job = _job(STEPS, SUBSTEPS)
    js = _js("plain", tmp_path, job)
    height = job["ring"]["height"] + 2 * RADIUS
    yarns = [np.asarray(y).reshape(-1, 3) for y in js["yarns"]]
    made = _crossings([y[y[:, 2] > height] for y in yarns])
    laid = _crossings(
        [
            np.asarray(p)
            for p in yarn_paths(CATALOG["flat_3"].make(), n_steps=STEPS).points.values()
        ]
    )
    assert len(made) >= STEPS // 2
    assert made == laid[: len(made)]


def _read_whole(yarns, start, end, angle, n=40000):
    """The braid the whole yarns make, seen from the direction ``angle``
    across the deck: each yarn closed up from its carrier's start to its
    tie and on down to its carrier's eye, neighbours across swapping,
    signed by which passes nearer, as flat_word signs them."""
    import numpy as np

    closed = []
    for k, flat in enumerate(yarns):
        y = np.asarray(flat, float).reshape(-1, 3)
        y[:, 2] = np.minimum.accumulate(y[:, 2])
        top = [start[k][0], start[k][1], 2 * y[0, 2]]
        closed.append(np.vstack([top, y, [end[k][0], end[k][1], 0.0]]))
    c, s = np.cos(angle), np.sin(angle)
    zs = np.linspace(
        min(y[:, 2].max() for y in closed), max(y[:, 2].min() for y in closed), n
    )
    across = np.column_stack(
        [np.interp(zs, y[::-1, 2], c * y[::-1, 0] + s * y[::-1, 1]) for y in closed]
    )
    depth = np.column_stack(
        [np.interp(zs, y[::-1, 2], -s * y[::-1, 0] + c * y[::-1, 1]) for y in closed]
    )
    order = sorted(range(len(closed)), key=lambda k: across[0, k])
    word = []
    for t in range(1, n):
        swapped = True
        while swapped:
            swapped = False
            for j in range(len(order) - 1):
                a, b = order[j], order[j + 1]
                if across[t, a] > across[t, b]:
                    word.append((j + 1) * (1 if depth[t, a] > depth[t, b] else -1))
                    order[j], order[j + 1] = b, a
                    swapped = True
    return word


def _invariants(word, n):
    """What two braids alike share, whichever way they are read: the
    permutation's cycles, the exponent sum and the Burau polynomial mod a
    few primes."""
    from braidpy import Braid
    from braidpy.properties import burau_polynomial_mod
    from braidpy.pure_braid import cycles

    b = Braid(tuple(word), n)
    return (
        sorted(len(c) for c in cycles(b)),
        sum(1 if g > 0 else -1 for g in word),
        [burau_polynomial_mod(b, t) for t in (2, 3, 7)],
    )


@pytest.mark.slow
@pytest.mark.parametrize("name", ["flat_9", "multiband_band_0"])
def test_carriers_far_apart_make_their_machines_braid(tmp_path, name):
    """Carriers across a wide deck, whose yarns' straight runs come near
    each other, and near the yarns just over the runs, as their carriers go
    round: the nine-carrier flat machine, and a band of ten carriers.  They
    press on each other, the yarns pass through none, and the whole yarns,
    from where they were gathered, read from two directions, make the
    machine's own braid."""
    from braidpy.making.carried import carriers_job
    from braidpy.making.horn_gear.simulation import state_period
    from braidpy.making.horn_gear.word import flat_word

    machine = CATALOG[name].make()
    steps = state_period(machine)
    job = carriers_job(machine, steps)
    js = _js("plain", tmp_path, job)
    want = _invariants(flat_word(machine, n_steps=steps), len(js["yarns"]))
    for angle in (0.1, 1.3):
        word = _read_whole(js["yarns"], job["eyes"][0], job["eyes"][-1], angle)
        assert _invariants(word, len(js["yarns"])) == want


@pytest.mark.slow
def test_a_hexagonal_machines_carriers_make_their_braid(tmp_path):
    """A hexagonal machine's bobbins cross a whole grid, their yarns' runs
    sweeping past each other under the ring.  The whole yarns, from where
    they were gathered down to the carriers' eyes, are the carriers' own
    braid, their eyes moving round each other on the deck: the very braid,
    read from two directions."""
    import numpy as np

    from braidpy import Braid
    from braidpy.apps.web._settings import Carried
    from braidpy.catalogs.machines import HEXAGONAL
    from braidpy.making.carried import carriers_job

    machine = HEXAGONAL["hex_lace_7"].make().machine()
    job = carriers_job(machine, Carried.most_steps)
    js = _js("plain", tmp_path, job)
    eyes = np.asarray(job["eyes"], float)
    n = len(js["yarns"])
    # The carriers' eyes as strands, a moment a unit down: their braid.
    moving = [
        np.column_stack([eyes[:, k], len(eyes) - np.arange(len(eyes))]).ravel()
        for k in range(n)
    ]
    for angle in (0.1, 1.3):
        made = _read_whole(js["yarns"], eyes[0], eyes[-1], angle)
        own = _read_whole(moving, eyes[0], eyes[-1], angle)
        assert Braid(tuple(made), n) == Braid(tuple(own), n)
