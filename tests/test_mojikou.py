# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The kumihimo disk patterns of mojikou.sakura.ne.jp, read from their file
into the disk braids' catalogue."""

from collections import Counter

from braidpy.catalogs.mobidai import CATALOG, _mojikou_cycle, mojikou
from braidpy.making.mobidai import Mobidai


def test_the_patterns_that_run_as_given_are_cataloged():
    """Thirty-three patterns run as the file gives them, each in the
    catalogue; of those whose threads it gives, three don't come round to
    where they began, as written, and are left out."""
    found = mojikou()
    assert len(found) == 33
    assert set(found) <= set(CATALOG)
    titles = {entry.title for entry in found.values()}
    assert not titles & {"10-anda gumi", "Ayasugi gumi", "24-sasanami"}


def test_a_step_repeated_is_made_so_many_times():
    """Oimatsu's steps 1 and 2 are made three times, then 3 and 4."""
    one, two = "1-8 17-24", "8-9 11-10"
    three, four = "29-4 21-29", "4-5 7-6"
    text = f"1: {one}; 2: {two} (Repeat 3 times 1 and 2); 3: {three}; 4: {four} (Repeat 3 times 3 and 4)"
    pairs = lambda s: [tuple(map(int, m.split("-"))) for m in s.split()]
    assert (
        list(_mojikou_cycle(text))
        == (pairs(one) + pairs(two)) * 3 + (pairs(three) + pairs(four)) * 3
    )


def test_the_one_pattern_with_its_colors_has_them():
    """Rikyu-arare's threads are black, red and white, as the file says."""
    braid = CATALOG["MOJIKOU_RIKYU_GUMI_ARARE"].make()
    colors = dict(braid.initial_slots)
    assert (colors[2], colors[6], colors[1]) == ("black", "red", "white")
    assert set(colors.values()) == {"black", "red", "white"}


def _fingerprint(name):
    braid = CATALOG[name].make()
    disk = Mobidai(braid.to_config())
    disk.all_steps()
    word = disk.generators
    signs = sum(1 if g > 0 else -1 for g in word)
    return braid.n_strands, len(word), signs, sorted(Counter(map(abs, word)).values())


def test_a_pattern_also_in_the_book_is_the_book_s_braid():
    """Yedo yatsu and naiki, written by both, cross alike, cycle for cycle:
    the two number the disk's slots the same way round."""
    assert _fingerprint("MOJIKOU_YEDO_YATSU_GUMI") == _fingerprint("EDO_YATSU")
    assert _fingerprint("MOJIKOU_NAIKI_GUMI") == _fingerprint("NAIKI")


def test_kongo_spirals_turn_their_two_ways_round_the_disk():
    """16-kongo's Z spiral and its S spiral, threads in pairs, cross every
    one way, each its own, and come round a slot turned, the disk turned
    one way and the other while braiding."""
    ways = {}
    for name in ("MOJIKOU_16_KONGO_Z_SPIRAL", "MOJIKOU_16_KONGO_S_SPIRAL"):
        disk = Mobidai(CATALOG[name].make().to_config())
        disk.all_steps()
        ways[name] = ({g > 0 for g in disk.generators}, disk.drift)
    assert ways["MOJIKOU_16_KONGO_Z_SPIRAL"] == ({True}, -1)
    assert ways["MOJIKOU_16_KONGO_S_SPIRAL"] == ({False}, 1)
