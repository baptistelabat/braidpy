# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/rescale.js, the page's rescaling of a disk braid, against braidpy's
own: one implementation each side of the page's form, the page's checked
here by every ratio and on every catalogued braid against
:meth:`braidpy.catalogs.mobidai.CatalogedMobidai.rescaled`."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from braidpy.apps.web._settings import DISK_SLOTS
from braidpy.catalogs.mobidai import CATALOG, CatalogedMobidai

CASES = Path(__file__).parent / "js" / "rescale_cases.mjs"
WEB = Path(__file__).resolve().parent.parent / "web"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")


def _taken(cases, tmp_path):
    (tmp_path / "rescale.mjs").write_text((WEB / "rescale.js").read_text())
    run = subprocess.run(
        ["node", str(CASES), str(tmp_path)],
        input=json.dumps(cases),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(run.stdout)


def _every_slot(n_slots: int, shift: int) -> CatalogedMobidai:
    """A braid with a strand in every slot, turned as asked of."""
    return CatalogedMobidai(
        name="every slot",
        n_slots=n_slots,
        initial_slots=tuple((slot, "#000000") for slot in range(1, n_slots + 1)),
        moves=(),
        n_shift_after_cycle=shift,
    )


def test_the_page_rescales_as_braidpy_does_by_every_ratio(tmp_path):
    sizes = (4, 5, 8, 12, 32, 64, 96)
    cases, expected = [], []
    for from_ in sizes:
        for to in sizes:
            if to == from_:
                continue
            for slot in range(1, from_ + 1):
                moved = CatalogedMobidai(
                    name="one strand",
                    n_slots=from_,
                    initial_slots=((slot, "#000000"),),
                    moves=(),
                    n_shift_after_cycle=-7,
                ).rescaled(to)
                cases.append({"slots": [slot], "shift": -7, "from": from_, "to": to})
                expected.append(
                    {
                        "slots": [kept for kept, _ in moved.initial_slots],
                        "moves": [],
                        "shift": moved.n_shift_after_cycle,
                    }
                )
    assert _taken(cases, tmp_path) == expected


def test_every_catalogued_braid_rescales_as_the_page_would(tmp_path):
    cases, expected = [], []
    for entry in CATALOG.values():
        braid = entry.make()
        for to in DISK_SLOTS:
            if to == braid.n_slots:
                continue
            moved = braid.rescaled(to)
            cases.append(
                {
                    "slots": [slot for slot, _ in braid.initial_slots],
                    "moves": [list(move) for move in braid.moves],
                    "shift": braid.n_shift_after_cycle,
                    "from": braid.n_slots,
                    "to": to,
                }
            )
            expected.append(
                {
                    "slots": [slot for slot, _ in moved.initial_slots],
                    "moves": [list(move) for move in moved.moves],
                    "shift": moved.n_shift_after_cycle,
                }
            )
    assert cases
    assert _taken(cases, tmp_path) == expected


def test_a_disk_too_small_for_the_strands_is_refused():
    with pytest.raises(ValueError, match="too small"):
        _every_slot(32, 0).rescaled(16)
