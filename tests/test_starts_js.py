# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/starts.js, where a braid's strands start edited on the drawing: a
strand started in another slot, put in, taken out, with its moves.

The edits are only text, as "Undo move" is, but a strand's moves follow
it from slot to slot, which is braidpy's to say: each is run on every
braid of the mobidai catalogue, and checked against the strands followed
through the moves here, and against braidpy making what comes out.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from braidpy.catalogs.mobidai import CATALOG, CatalogedMobidai
from braidpy.making.mobidai import Mobidai

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "starts_cases.mjs"


def _ran(cases, tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(cases))
    out = subprocess.run(
        ["node", str(CASES), str(path)], capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


def _followed(slots, moves):
    """Each strand's slots, the first where it starts, then where each of
    its moves takes it: the strands followed through the moves."""
    where = {slot: i for i, slot in enumerate(slots)}
    path = [[slot] for slot in slots]
    for source, target in moves:
        strand = where.pop(source)
        where[target] = strand
        path[strand].append(target)
    return path


def _made(braid, slots, moves):
    """What braidpy makes of a braid started in those slots, with those
    moves: every move made, each from a strand's slot to an empty one."""
    given = CatalogedMobidai(
        name="edited",
        n_slots=braid.n_slots,
        initial_slots=tuple((slot, "red") for slot in slots),
        moves=tuple(tuple(move) for move in moves),
        n_shift_after_cycle=braid.n_shift_after_cycle,
    )
    disk = Mobidai(given.to_config())
    disk.all_steps()
    return disk


def _braids():
    return {name: entry.make() for name, entry in CATALOG.items()}


def _untouched(braid):
    """A slot no strand starts in and no move comes from or goes to, on a
    disk that is not turned between cycles: turned, every slot comes to be
    one a strand is in."""
    if braid.n_shift_after_cycle:
        return None
    used = {slot for slot, _ in braid.initial_slots}
    used |= {slot for move in braid.moves for slot in move}
    return next((s for s in range(1, braid.n_slots + 1) if s not in used), None)


def _starts(braid):
    return [slot for slot, _ in braid.initial_slots]


def test_a_strand_started_elsewhere_makes_the_same_moves_from_there(tmp_path):
    cases, wanted = [], []
    for braid in _braids().values():
        free = _untouched(braid)
        if free is None:
            continue
        slots, moves = _starts(braid), [list(m) for m in braid.moves]
        for strand, slot in enumerate(slots):
            cases.append({"op": "startMoved", "args": [slots, moves, slot, free]})
            wanted.append((braid, strand, free))
    assert len(cases) > 50, "too few braids with a slot to spare"
    for (braid, strand, free), got in zip(wanted, _ran(cases, tmp_path), strict=True):
        slots, moves = _starts(braid), [list(m) for m in braid.moves]
        before = _followed(slots, moves)
        after = _followed(got["slots"], got["moves"])
        # The strand begins in the slot, and goes where it went; the others do
        # what they did.
        assert got["slots"][strand] == free
        assert after[strand] == [free, *before[strand][1:]]
        assert [p for i, p in enumerate(after) if i != strand] == [
            p for i, p in enumerate(before) if i != strand
        ]
        assert len(got["moves"]) == len(moves)
        _made(braid, got["slots"], got["moves"])


def test_a_strand_started_elsewhere_and_back_is_where_it_was(tmp_path):
    cases, braids = [], []
    for braid in _braids().values():
        free = _untouched(braid)
        if free is None:
            continue
        slots, moves = _starts(braid), [list(m) for m in braid.moves]
        cases.append({"op": "startMoved", "args": [slots, moves, slots[0], free]})
        braids.append((braid, slots, moves))
    out = _ran(cases, tmp_path)
    back = _ran(
        [
            {"op": "startMoved", "args": [got["slots"], got["moves"], free, slots[0]]}
            for got, (braid, slots, _) in zip(out, braids, strict=True)
            for free in [got["slots"][0]]
        ],
        tmp_path,
    )
    for got, (_, slots, moves) in zip(back, braids, strict=True):
        assert got == {"slots": slots, "moves": moves}


def test_a_strand_taken_out_takes_its_moves_and_leaves_the_others(tmp_path):
    cases, wanted = [], []
    for braid in _braids().values():
        slots, moves = _starts(braid), [list(m) for m in braid.moves]
        for strand, slot in enumerate(slots):
            cases.append({"op": "startRemoved", "args": [slots, moves, slot]})
            wanted.append((braid, strand))
    assert len(cases) > 100
    for (braid, strand), got in zip(wanted, _ran(cases, tmp_path), strict=True):
        slots, moves = _starts(braid), [list(m) for m in braid.moves]
        before = _followed(slots, moves)
        after = _followed(got["slots"], got["moves"])
        others = [p for i, p in enumerate(before) if i != strand]
        assert after == others
        assert len(got["moves"]) == len(moves) - (len(before[strand]) - 1)
        if got["slots"]:
            _made(braid, got["slots"], got["moves"])


def test_a_strand_put_in_a_slot_nothing_touches_is_one_more(tmp_path):
    cases, wanted = [], []
    for braid in _braids().values():
        free = _untouched(braid)
        if free is None:
            continue
        slots = _starts(braid)
        cases.append({"op": "startAdded", "args": [slots, free]})
        wanted.append((braid, [*slots, free]))
    for (braid, expected), got in zip(wanted, _ran(cases, tmp_path), strict=True):
        assert got == expected
        _made(braid, got, [list(m) for m in braid.moves])


def test_a_sinnets_spaces_hold_one_more_or_one_fewer_strand(tmp_path):
    cases = [
        {"op": "spaceAdded", "args": [[2, 1, 3], 2]},
        {"op": "spaceTaken", "args": [[2, 1, 3], 3]},
        {"op": "spaceTaken", "args": [[2, 0, 3], 2]},
        {"op": "spaceMoved", "args": [[2, 1, 3], 1, 3]},
        {"op": "spaceMoved", "args": [[2, 0, 3], 2, 1]},
    ]
    assert _ran(cases, tmp_path) == [
        [2, 2, 3],
        [2, 1, 2],
        [2, 0, 3],
        [1, 1, 4],
        [3, 0, 3],
    ]
