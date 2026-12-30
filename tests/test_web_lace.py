# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Jacquard lace machines for the web page: made by their punchcard,
loaded by hand, turned by the handle."""

import pytest

from braidpy import Braid
from braidpy.apps.web import build, catalog, machine_geometry, machine_turned
from braidpy.catalogs.braids import CATALOG as BRAIDS
from braidpy.catalogs.machines import LACE
from braidpy.making.horn_gear.jacquard import jacquard_lace_ring
from braidpy.making.lace import punchcard_text, ring_braid
from braidpy.pure_braid import repeating_unit


@pytest.mark.parametrize("name", list(LACE))
def test_every_lace_machine_is_made_and_its_word_read(name):
    result = build({"source": "lace", "name": name, "cycles": 2, "iterations": 0})
    machine = LACE[name].make().machine()
    assert len(result["strands"]) == len(machine.default_carriers())
    assert result["info"]["made"] == 2
    assert result["info"]["word"]
    assert punchcard_text(machine.program) in "\n".join(result["notes"])


@pytest.mark.parametrize(
    ("name", "braid"),
    [
        ("lace_dutch", "inverted_flat3"),
        ("lace_plait", "flat3"),
        ("lace_weave3", "weave3"),
        ("lace_sinnet4", "abok_2974"),
        ("lace_square4", "square4"),
        ("lace_flat6", "regular_flat6"),
    ],
)
def test_a_card_makes_its_catalog_braid(name, braid):
    """A pass of the card is a repeat of the braid it was punched for."""
    made = BRAIDS[braid].make()
    unit = Braid(
        tuple(repeating_unit([int(g) for g in made.generators])), made.n_strands
    )
    word = build({"source": "lace", "name": name, "iterations": 0})["info"]["word"]
    assert Braid(tuple(int(g) for g in word.split()), made.n_strands) == unit


def test_the_lace_machines_are_a_source_of_their_own():
    listed = catalog()
    assert [e["name"] for e in listed["lace"]["entries"]] == [*LACE, "custom"]
    assert not set(LACE) & {e["name"] for e in listed["machine"]["entries"]}


def test_a_lace_machine_is_drawn_and_turned_by_hand():
    shape = machine_geometry("lace_plait")
    assert len(shape["gears"]) == 4
    # Threaded a notch along, every crossing on a gear of its sign.
    assert shape["loading"] == [["B", 0], ["C", 0], ["D", 0]]
    turned = machine_turned("lace_plait", shape["loading"], 4)
    assert turned["time"] == 4 and turned["met"] == []


def test_a_lace_machine_threaded_by_hand():
    """Two bobbins, the third notch left empty: a braid of two strands."""
    result = build({"source": "lace", "name": "lace_plait", "carriers": "A:0 C:0"})
    assert len(result["strands"]) == 2


def test_bobbins_in_one_notch_cannot_be_braided():
    """A:0 and B:1 are the same notch, seen from either gear."""
    with pytest.raises(ValueError, match="meet as soon as the machine turns"):
        build({"source": "lace", "name": "lace_plait", "carriers": "A:0 B:1"})


def test_a_ring_with_every_gear_turning_is_read_line_by_line():
    """Both lines of a step turn neighbouring gears: the second takes the
    bobbins the first brought, and the reading follows them."""
    machine = jacquard_lace_ring(6)
    braid = ring_braid(machine)
    assert braid.n_strands == 6 and braid.generators


def test_a_ring_threaded_in_some_notches():
    machine = jacquard_lace_ring(6, threaded=[0, 2, 4])
    assert machine.default_carriers() == {0: ("A", 0), 1: ("C", 0), 2: ("E", 0)}


@pytest.mark.parametrize(
    "entry", catalog()["lace"]["entries"][:-1], ids=lambda e: e["name"]
)
def test_a_cataloged_card_typed_in_as_your_own_is_the_same_braid(entry):
    """Each cataloged machine shows its gears and card, ready to change:
    as they are, they make the same braid."""
    machine = LACE[entry["name"]].make().machine()
    threading = " ".join(f"{g}:{s}" for g, s in machine.default_carriers().values())
    own = {"source": "lace", "name": "custom", "carriers": threading, "iterations": 0}
    made = build({**own, **entry["pattern"]})
    cataloged = build({"source": "lace", "name": entry["name"], "iterations": 0})
    assert made["info"]["word"] == cataloged["info"]["word"]


def test_your_own_card_is_offered_last():
    assert catalog()["lace"]["entries"][-1] == {
        "name": "custom",
        "title": "Your own card…",
    }


@pytest.mark.parametrize(
    ("n_gears", "card", "message"),
    [
        (5, "10000 01000", "even number"),
        (4, "1000", "two groups"),
        (4, "10x0 0000", "not a gear"),
        (4, "A C / E", "No gear E"),
        (4, "100 010", "one for each of the 4 gears"),
        (4, "0100 0000", "turns the other way"),
        (4, "", "Give the card"),
    ],
)
def test_a_card_that_cannot_drive_the_machine_says_why(n_gears, card, message):
    with pytest.raises(ValueError, match=message):
        build({"source": "lace", "name": "custom", "n_gears": n_gears, "card": card})


def test_your_own_lace_machine_is_drawn_and_turned_by_hand():
    """The page asks for it by its gears and card, as for a cataloged one."""
    name = "lace:6:101010 010101"
    shape = machine_geometry(name)
    assert len(shape["gears"]) == 6 and len(shape["loading"]) == 6
    assert machine_turned(name, shape["loading"], 2)["time"] == 2


def test_bobbins_can_be_named_by_their_notch():
    """ "A-B" is the notch gears A and B cut, as the card names it: the same
    bobbin as giving its gear and slot."""
    from braidpy.making.horn_gear.jacquard import notch_positions

    card = [("1000", "0000"), ("0000", "0100")]
    at = notch_positions(jacquard_lace_ring(4, card))
    spec = {
        "source": "lace",
        "name": "custom",
        "n_gears": 4,
        "card": "1000 0000 0000 0100",
        "cycles": 1,
        "iterations": 0,
    }
    named = build({**spec, "carriers": "A-B C-D"}, tighten=False)
    slots = " ".join(f"{g}:{s}" for g, s in (at[0], at[2]))
    given = build({**spec, "carriers": slots}, tighten=False)
    assert len(named["strands"]) == 2
    assert named["info"]["word"] == given["info"]["word"]


def test_a_notch_named_twice_is_refused():
    with pytest.raises(ValueError, match="same notch"):
        build(
            {
                "source": "lace",
                "name": "custom",
                "n_gears": 4,
                "card": "1000 0000",
                "carriers": "A-B A-B",
                "cycles": 1,
            },
            tighten=False,
        )


@pytest.mark.parametrize("name", list(LACE))
def test_a_lace_machine_made_on_a_marudai_is_the_braid_of_its_card(name):
    """Made on a marudai, the braid is read off the card, not the machine:
    the same word, and a disk program that reads back the card run twice."""
    from braidpy.annulus_braid import solid_word
    from braidpy.apps.web.words import _ring_steps
    from braidpy.geometry.take_off import disk_annular_word

    spec = {"source": "lace", "name": name, "cycles": 2, "iterations": 0}
    machine = build(spec, tighten=False)
    disk = build({**spec, "settle": "marudai"}, tighten=False)
    assert disk["info"]["word"] == machine["info"]["word"]
    assert disk["timeline"]["kind"] == "disk"
    twice = [int(g) for g in machine["info"]["word"].split()] * 2
    for made in (machine, disk):
        start, steps = _ring_steps(made["disk"])
        annular, n = disk_annular_word(
            start, steps, made["disk"]["n_slots"], clockwise=True
        )
        assert list(solid_word(annular, n)) == twice


def test_a_lace_machine_on_a_marudai_loads_nothing_the_machine_needs():
    """Worked out from its card: neither the machine's code nor networkx is
    imported, as the page would otherwise load them in the browser."""
    import subprocess
    import sys

    script = (
        "import sys; from braidpy.apps.web import build; "
        "build({'source': 'lace', 'name': 'custom', 'n_gears': 6, "
        "'card': '101010 010101', 'carriers': 'A-B C:0 E:1', 'cycles': 2, "
        "'settle': 'marudai', 'iterations': 0}, tighten=False); "
        "print('networkx' in sys.modules, "
        "any(m.startswith('braidpy.making.horn_gear') for m in sys.modules))"
    )
    out = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    )
    assert out.stdout.split() == ["False", "False"]


def test_bobbins_on_a_marudai_go_in_the_notches_named():
    """By notch, A-B, or as gear:slot: slot 0 faces the next gear round the
    ring, slot 1 the previous."""
    made = build(
        {
            "source": "lace",
            "name": "custom",
            "n_gears": 6,
            "card": "101010 010101",
            "carriers": "C:0 A-B E:1",
            "cycles": 1,
            "settle": "marudai",
            "iterations": 0,
        },
        tighten=False,
    )
    # Yarn i of the braid is the bobbin it names; the disk lists them alike.
    notch = {
        int(strand["name"].split()[-1]): (slot - 1) // 12
        for strand, slot in zip(made["strands"], made["disk"]["start"])
    }
    assert notch == {0: 2, 1: 0, 2: 3}


def test_your_own_lace_ring_may_have_as_many_gears_as_the_largest_machines():
    """48 gears and more, as lace machines have: a ring of 48, every gear
    turning once, builds; one of 74 is refused."""
    # One step: the anticlockwise gears A, C, E… turning, then none.
    card = "".join("1" if g % 2 == 0 else "0" for g in range(48)) + " " + "0" * 48
    result = build(
        {
            "source": "lace",
            "name": "custom",
            "n_gears": 48,
            "card": card,
            "cycles": 1,
            "iterations": 0,
        }
    )
    assert len(result["strands"]) == 48
    with pytest.raises(ValueError):
        build(
            {
                "source": "lace",
                "name": "custom",
                "n_gears": 74,
                "card": card,
                "cycles": 1,
            }
        )


def test_a_card_by_gear_names_is_the_card_in_digits():
    """The gears each step turns, a step after another: the same machine as
    the card in 0 and 1."""
    digits = build(
        {
            "source": "lace",
            "name": "custom",
            "n_gears": 4,
            "card": "1000 0100 0010 0001",
            "iterations": 0,
        }
    )
    names = build(
        {
            "source": "lace",
            "name": "custom",
            "n_gears": 4,
            "card": "A B / C D",
            "iterations": 0,
        }
    )
    assert names["info"]["word"] == digits["info"]["word"]


def test_bobbins_are_named_by_gears_past_z():
    """On a ring of 30 gears, notch Z-AA and gear AB's first slot."""
    from braidpy.apps.web.lace_machines import _lace_threading

    assert _lace_threading("Z-AA AB:0 AD-A", 30) == [25, 27, 29]


def test_a_tubular_braid_on_32_gears_round_a_core_and_as_its_flat_word():
    """The same tubular braid of 12 two ways: the tube's shortest stretch,
    round a core, and its flat braid word; the second takes more steps."""
    listed = {e["name"]: e for e in catalog()["lace"]["entries"]}
    round_, flat = listed["lace_tubular_12_round"], listed["lace_tubular_12_flat"]
    assert round_["pattern"]["n_gears"] == flat["pattern"]["n_gears"] == 32
    assert round_["defaults"] == {"cycles": 12, "core": "yarn"}
    assert flat["defaults"] == {"cycles": 6}
    steps = {n: len(LACE[n].make().steps) for n in listed if "tubular_12" in n}
    assert steps["lace_tubular_12_round"] < steps["lace_tubular_12_flat"]


@pytest.mark.slow
@pytest.mark.parametrize(
    ("name", "flat"), [("lace_tubular_12_round", False), ("lace_tubular_12_flat", True)]
)
def test_the_stored_tubular_cards_are_what_is_made(name, flat):
    """The catalogue keeps these cards as text, so that listing it loads no
    machine; they must be what the searches make."""
    from braidpy.catalogs.machines import _tubular_card_made

    stored = LACE[name].make()
    made = _tubular_card_made("tubular_12", 32, flat=flat)()
    assert stored == made
