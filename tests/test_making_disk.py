# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid as moves on a kumihimo disk: braidpy.making.disk, read back as
braidpy reads any mobidai."""

import pytest

from braidpy import Braid
from braidpy.catalogs.braids import word_examples
from braidpy.making.disk import disk_braid, disk_moves


def _words():
    for example in word_examples():
        if example.get("layout") == "ring":
            continue
        word = tuple(int(g) for g in example["word"].split()) * example["repeat"]
        yield example["title"], Braid(word, example["n_strands"])


def test_every_catalog_word_is_made_on_the_disk():
    """On a disk with room for it: a strand wants two slots, with room
    either side, so the 32-slot disk of the shops holds fifteen strands and
    a wider braid needs a wider disk."""
    for title, braid in _words():
        slots = max(32, 2 * braid.n_strands + 2)
        assert disk_braid(disk_moves(braid, slots)) == braid, title


def test_a_crossing_is_three_moves_and_only_the_first_crosses():
    """σ₁ on three strands, two slots apart from slot 3: the right strand
    over the left into slot 2, the left into slot 5, the right into 3."""
    moves = disk_moves(Braid((1,), 3))
    assert moves.slots == (3, 5, 7)
    assert moves.moves == ((5, 2), (3, 5), (2, 3))
    assert moves.text() == "5>2, 3>5, 2>3"
    assert disk_braid(moves) == Braid((1,), 3)
    left_over = disk_moves(Braid((-1,), 3))
    assert left_over.moves == ((3, 6), (5, 3), (6, 5))
    assert disk_braid(left_over) == Braid((-1,), 3)


def test_braid_studio_makes_the_disk_s_moves():
    from braidpy.apps.web import build

    plait = Braid((1, -2) * 3, 3)
    made = build({**disk_moves(plait).spec(), "iterations": 0}, tighten=False)
    assert Braid(tuple(int(g) for g in made["info"]["word"].split()), 3) == plait


def test_a_disk_too_small_is_refused():
    with pytest.raises(ValueError, match="34 slots"):
        disk_moves(Braid((1,) * 3, 16))


def test_two_strands_far_apart_cross_in_three_moves():
    """a_41, strands 4 and 1 crossing in front of 2 and 3: strand 4 lifted
    over them all into slot 2, strand 1 into its place, strand 4 into 3 —
    three moves, where in crossings of neighbours it is five, fifteen
    moves."""
    from braidpy.band_canonical_form import artin_from_band

    braid = Braid(tuple(artin_from_band([(4, 1)])), 4)
    moves = disk_moves(braid)
    assert moves.moves == ((9, 2), (3, 9), (2, 3))
    assert disk_braid(moves) == braid


def test_a_disk_braid_takes_fewer_moves_in_band_letters():
    """Kongo gumi, shortened: 81 crossings, 243 moves a crossing at a time,
    are 43 band letters, 129 moves kept apart, 83 drifting; a random word
    never takes more than three moves a crossing."""
    import random

    from braidpy.apps.web import build
    from braidpy.apps.web.making import _unit

    info = build(
        {"source": "mobidai", "name": "KONGO_8", "iterations": 0}, tighten=False
    )["info"]
    unit = _unit(info)[0].shortened()
    moves = disk_moves(unit)
    assert len(moves.moves) == 83 < 3 * len(unit.generators)
    assert disk_braid(moves) == unit
    rng = random.Random(5)
    for _ in range(100):
        n = rng.randint(2, 9)
        word = tuple(rng.choice((-1, 1)) * rng.randint(1, n - 1) for _ in range(20))
        moves = disk_moves(Braid(word, n))
        assert len(moves.moves) <= 3 * len(word)
        assert disk_braid(moves) == Braid(word, n)


def test_drifting_a_crossing_is_a_move_and_all_slide_back_at_the_end():
    """σ₁² on two strands spread round the disk, at 9 and 25: the right one
    over the left into slot 8, the one now right over it into 7; then each
    slid back, crossing nothing — four moves where kept apart takes six."""
    braid = Braid((1, 1), 2)
    moves = disk_moves(braid)
    assert moves.slots == (9, 25)
    assert moves.moves == ((25, 8), (9, 7), (8, 25), (7, 9))
    assert disk_braid(moves) == braid


def test_a_wide_braid_on_a_wide_disk_takes_fewer_than_three_moves_a_crossing():
    """Twenty-eight strands on a disk of 64 slots, the shop's 32 halved:
    made, and read back, in fewer moves than three a crossing."""
    import random

    rng = random.Random(28)
    word = tuple(rng.choice((-1, 1)) * rng.randint(1, 27) for _ in range(80))
    braid = Braid(word, 28)
    moves = disk_moves(braid, 64)
    assert disk_braid(moves) == braid
    assert len(moves.moves) < 3 * len(word)
