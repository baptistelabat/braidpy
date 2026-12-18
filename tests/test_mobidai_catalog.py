# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The braids transcribed from the Delage-Calvet book.

Transcribed data is data that can be mistyped, and a slot number out by one
shows up as a braid that cannot be made.  Running each cataloged braid is
therefore the check that matters: it exercises every slot and every move.
"""

import pytest

from braidpy.catalogs.mobidai import CATALOG
from braidpy.making.mobidai import Mobidai


@pytest.mark.parametrize("name", sorted(CATALOG))
def test_every_cataloged_braid_can_actually_be_made(name):
    """The disk accepts the threading and every move in the cycle.

    A mistyped slot shows up here as a collision or an invalid slot, which is
    the whole reason for running them rather than only storing them.
    """
    braid = CATALOG[name].make()
    disk = Mobidai(braid.to_config())
    disk.all_steps()
    assert len(disk.generators) > 0, "a braid with no crossings is not a braid"


@pytest.mark.parametrize("name", sorted(CATALOG))
def test_every_strand_keeps_its_slot_to_itself(name):
    """No two strands start in the same place."""
    braid = CATALOG[name].make()
    slots = [slot for slot, _ in braid.initial_slots]
    assert len(set(slots)) == len(slots)
    assert braid.n_strands == len(braid.initial_slots)


def test_all_four_braids_from_the_book_are_reachable():
    """They were not: the module rebound the same two names four times.

    Only the last braid survived import, so three of the four could not be
    used at all.  This is the test that would have caught it.
    """
    book = [e.make() for e in CATALOG.values() if "Delage-Calvet" in e.reference]
    assert sorted(braid.n_strands for braid in book) == [7, 8, 12, 16]


def test_the_braid_that_needs_a_turn_between_cycles_records_it():
    """One braid is a cycle of moves *plus* a rotation, and says so."""
    seven = next(b for b in (e.make() for e in CATALOG.values()) if b.n_strands == 7)
    assert seven.n_slots == 8
    assert seven.n_shift_after_cycle == -3


@pytest.mark.parametrize("name", sorted(CATALOG))
def test_a_cataloged_braid_gives_a_word_braidpy_understands(name):
    from braidpy.braid import Braid

    braid = CATALOG[name].make()
    disk = Mobidai(braid.to_config())
    disk.all_steps()
    word = disk.generators
    assert all(1 <= abs(generator) <= braid.n_strands - 1 for generator in word)
    assert Braid(tuple(word), n_strands=braid.n_strands).format()


@pytest.mark.parametrize("name", sorted(CATALOG))
def test_every_cycle_is_made_from_where_the_last_left_off(name):
    """Cycle after cycle, every move finds a strand to move.

    Most of these braids leave the strands a slot round from where they
    began, and the braider makes the next cycle from there.  Repeating the
    moves from the same slots instead finds them empty by the second cycle,
    and the braid stops being made.
    """
    braid = CATALOG[name].make()
    disk = Mobidai(braid.to_config())
    disk.all_steps()
    per_cycle = len(disk.braid_word)
    for _ in range(5):
        disk.all_steps()
    assert len(disk.braid_word) == 6 * per_cycle


# The braids Richard Buenger shared in the Kumihimo group, as the Braid Studio
# links in issues #111 to #114 give them: slots, moves and colours.
SHARED = {
    "HIRA_NAIKI": (
        "31 2 4 5 8 9 12 13 16 17 20 21 24 25 28 29",
        (
            "17>32, 16>1, 2>16, 31>17, 1>2, 32>31, 28>3, 12>19, 4>7, 20>23, 3>4,"
            " 19>20, 8>12, 24>28, 7>8, 23>24, 29>26, 13>10, 25>22, 26>25, 9>6,"
            " 10>9, 5>29, 6>5, 21>13, 22>21"
        ),
        (
            "#e41a1c,#ffffff,#ffffff,#ffffff,#ffffff,#ffffff,#ffffff,#e41a1c,"
            "#e41a1c,#ffffff,#ffffff,#ffffff,#ffffff,#ffffff,#ffffff,#e41a1c"
        ),
    ),
    "EDO_YATSU": (
        "32 1 17 16 25 24 8 9",
        (
            "32>7, 8>15, 16>23, 24>32, 7>8, 15>16, 23>24, 1>26, 25>18, 17>10,"
            " 9>1, 26>25, 18>17, 10>9"
        ),
        None,
    ),
    "NAIKI": (
        "32 1 4 5 12 13 17 16 20 21 25 24 28 29 8 9",
        (
            "32>3, 4>7, 8>11, 12>15, 16>19, 20>23, 24>27, 28>32, 3>4, 7>8, 11>12,"
            " 15>16, 19>20, 23>24, 27>28, 1>30, 29>26, 25>22, 21>18, 17>14, 13>10,"
            " 9>6, 5>1, 30>29, 26>25, 22>21, 18>17, 14>13, 10>9, 6>5"
        ),
        None,
    ),
    "UNERI_MARU_GENJI": (
        "31 2 3 5 6 8 9 11 12 14 15 18 19 21 22 24 25 27 28 30",
        (
            "19>32, 14>1, 3>16, 30>17, 22>4, 6>20, 21>22, 20>21, 5>6, 4>5, 25>7,"
            " 9>23, 24>25, 23>24, 8>9, 7>8, 28>10, 12>26, 27>28, 26>27, 11>12,"
            " 10>11, 15>14, 16>15, 18>19, 17>18, 2>3, 1>2, 31>30, 32>31"
        ),
        (
            "#66c2a5,#4daf4a,#ffffff,#ffffff,#ffffff,#ffffff,#ffffff,#ffffff,"
            "#377eb8,#555555,#555555,#377eb8,#ffffff,#ffffff,#ffffff,#ffffff,"
            "#ffffff,#ffffff,#4daf4a,#66c2a5"
        ),
    ),
    "HAYATOMO_GENJI": (
        "2 3 5 6 8 9 11 12 14 15 18 19 21 22 24 25 27 28 30 31",
        (
            "14>1, 19>32, 3>16, 30>17, 27>4, 11>20, 5>7, 21>23, 24>27, 8>11,  "
            "28>26, 12>10, 23>24, 7>8, 25>23, 9>7, 6>28, 22>12, 2>3, 1>2, 31>30,  "
            "32>31, 4>5, 7>6, 10>9, 15>14, 16>15, 18>19, 17>18, 20>21, 23>22,  "
            "26>25"
        ),
        (
            "#ff4d00,#33ff00,#e78ac3,#e78ac3,#e78ac3,#e78ac3,#e78ac3,#e78ac3,"
            "#33ff00,#ff4d00,#ff4d00,#33ff00,#e78ac3,#e78ac3,#e78ac3,#e78ac3,"
            "#e78ac3,#e78ac3,#33ff00,#ff4d00"
        ),
    ),
}


@pytest.mark.parametrize("name", sorted(SHARED))
def test_a_shared_braid_is_the_braid_its_link_makes(name):
    """Picked from the catalog, each braid is the braid made from its link:
    the same strands, laid the same way, in the same colours."""
    from braidpy.apps.web import build

    slots, moves, colors = SHARED[name]
    link = {"source": "mobidai", "name": "custom", "slots": slots, "moves": moves}
    link |= {"n_slots": 32, "shift": 0, "cycles": 2}
    if colors:
        link["colours"] = colors
    shared = build(link, tighten=False)
    cataloged = build({"source": "mobidai", "name": name, "cycles": 2}, tighten=False)
    assert [s["colour"] for s in cataloged["strands"]] == [
        s["colour"] for s in shared["strands"]
    ]
    assert [s["points"] for s in cataloged["strands"]] == [
        s["points"] for s in shared["strands"]
    ]


def test_edo_yatsu_is_not_ashleys_8_strand_square():
    """Edo yatsu and ABOK #3070, both of 8 strands, agree on their loops,
    writhe and linking numbers, and their Alexander polynomials both vanish;
    but the Burau polynomials of their braids differ, so they are not the
    same braid however written, and are not listed as each other's."""
    from braidpy.apps.topology_catalog import braid_of
    from braidpy.apps.web import build
    from braidpy.braid_pattern import alike

    def braid(spec):
        return braid_of(build({**spec, "cycles": 1}, tighten=False)["info"])

    edo = braid({"source": "mobidai", "name": "EDO_YATSU"})
    ashley = braid({"source": "sinnet", "name": "abok_3070"})
    assert not alike(edo, ashley)
