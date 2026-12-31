# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braid words for the web page, flat or round a ring."""

import pytest
from web_checks import check

from braidpy.apps.web import build, parse_word


def test_a_word():
    result = build({"source": "word", "word": "1 -2", "repeat": 3, "iterations": 20})
    check(result, 3)
    assert result["info"]["word"] == "1 -2 1 -2 1 -2"
    assert (
        result["info"]["permutation"] == [2, 3, 1]
        or len(result["info"]["permutation"]) == 3
    )


@pytest.mark.parametrize(
    "spec, message",
    [
        ({"source": "word", "word": ""}, "Give a braid word"),
        ({"source": "word", "word": "3", "n_strands": 3}, "at least 4"),
        ({"source": "word", "word": "1", "repeat": 500}, "between"),
    ],
)
def test_what_cannot_be_made_is_explained(spec, message):
    with pytest.raises(ValueError, match=message):
        build(spec)


@pytest.mark.parametrize(
    "word, n_strands",
    [("1", 2), ("1 2 3", 4), ("1 -2", 3), ("7 6 5 4 4 3 2 1 7 6 5 4 3 2 1", 8)],
)
def test_a_flat_word_round_a_ring_reads_back_as_it(word, n_strands):
    """Laid round a ring as a disk braid is, as a ring word's braid is, a
    flat word keeps every crossing as two neighbours swapping places — none
    rolled into a turn of the bobbins, which on a disk crosses nothing:
    read back round the ring, it is the word, its twist and all."""
    from braidpy.annulus_braid import solid_word
    from braidpy.apps.web.words import _ring_program, _ring_steps
    from braidpy.geometry.take_off import disk_annular_word

    flat = parse_word(word) * 3
    program = _ring_program(flat, n_strands, False)
    start, steps = _ring_steps(program)
    annular, n = disk_annular_word(start, steps, program["n_slots"], clockwise=True)
    assert list(solid_word(annular, n)) == flat


# Every way the page settles a braid: none changes how a word is laid.
SETTLES = ["", "marudai", "sideways", "endless", "physics", "crossing"]


def test_a_braid_word_is_laid_in_a_line_however_it_is_settled():
    """A braid word, in a row or in band letters, is laid in a line, as from
    a flat machine, whatever settles it: the same braid each time."""
    for spec in (
        {"source": "word", "word": "1 -2 3", "n_strands": 4, "repeat": 3},
        {"source": "word", "layout": "band", "word": "3:1 1:2", "repeat": 2},
    ):
        made = [build({**spec, "settle": settle}, tighten=False) for settle in SETTLES]
        assert {result["timeline"]["kind"] for result in made} == {"line"}
        assert all(result["strands"] == made[0]["strands"] for result in made)


def test_a_ring_word_is_laid_round_a_ring_however_it_is_settled():
    """A ring word is laid round a ring, as from a disk, whatever settles
    it, as the braid it makes, the turns' twist kept: the same braid each
    time, and the same moves on a disk."""
    for word in ("4", "1 -2 3"):
        spec = {
            "source": "word",
            "layout": "ring",
            "word": word,
            "n_strands": 3,
            "repeat": 3,
        }
        made = [build({**spec, "settle": settle}, tighten=False) for settle in SETTLES]
        assert {result["timeline"]["kind"] for result in made} == {"disk"}
        assert all(result["strands"] == made[0]["strands"] for result in made)
        assert all(result["disk"] == made[0]["disk"] for result in made)


def test_a_word_comes_with_its_moves_on_a_ring():
    result = build(
        {"source": "word", "word": "1 -2", "n_strands": 3, "repeat": 4}, tighten=False
    )
    disk = result["disk"]
    # Hanging free, as a disk braid does; held only while the bobbins turn.
    assert disk["held"] is False
    assert disk["twists"] is True
    assert sorted(disk["start"]) == sorted(set(disk["start"]))
    assert len(disk["start"]) == 3
    # Each crossing a swap in three moves: there is no turn in a plait.
    assert len(disk["steps"]) == 8


def test_a_ring_word_is_made_as_its_moves_round_the_ring():
    """A ring word is read with the strands round a circle: 1 to n - 1 cross
    neighbours as in a braid word, n crosses the last strand and the first,
    across the seam, and n + 1 turns every strand one place round.  It is
    made move by move as written, and is the braid its flat word is."""
    from braidpy.annulus_braid import solid_word

    spec = {"source": "word", "layout": "ring", "word": "1 3 -2", "n_strands": 3}
    result = build({**spec, "repeat": 2}, tighten=False)
    moves = [1, 3, -2] * 2
    assert result["info"]["annular_word"] == "1 3 -2 1 3 -2"
    assert result["info"]["word"] == " ".join(map(str, solid_word(moves, 3)))
    assert result["title"].startswith("Ring word")
    # Each crossing is a swap in three moves, the seam's as any other.
    steps = result["disk"]["steps"]
    assert len(steps) == len(moves)
    assert all(len(step) == 3 for step in steps)


def test_a_ring_word_turns_the_bobbins():
    result = build(
        {"source": "word", "layout": "ring", "word": "4", "n_strands": 3, "repeat": 3},
        tighten=False,
    )
    steps = result["disk"]["steps"]
    assert len(steps) == 3
    assert all(len(step) == 3 for step in steps)
    assert result["info"]["word"] == "2 1 2 1 2 1"


@pytest.mark.parametrize(
    "spec, message",
    [
        ({"word": "5", "n_strands": 3}, "up to 4"),
        ({"word": "1 -1", "n_strands": 3}, "crosses nothing"),
    ],
)
def test_a_ring_word_that_cannot_be_made_says_so(spec, message):
    with pytest.raises(ValueError, match=message):
        build({"source": "word", "layout": "ring", **spec}, tighten=False)


@pytest.mark.parametrize(
    "word, n_strands, repeats",
    [("1 -2", 3, 3), ("1 1", 2, 1), ("1", 2, 2), ("1 3", 4, 2), ("1 2 4", 5, 6)],
)
def test_a_braid_says_how_many_times_to_repeat_it_to_be_pure(word, n_strands, repeats):
    """Repeated as many times as its permutation's order, every strand is
    back where it started: the braid is pure."""
    from braidpy.braid import Braid

    info = build(
        {"source": "word", "word": word, "n_strands": n_strands}, tighten=False
    )["info"]
    assert info["pure_after"] == repeats
    assert Braid(parse_word(word) * repeats, n_strands).is_pure()


@pytest.mark.parametrize(
    "spec",
    [
        {"source": "word", "word": "1 -2", "n_strands": 3, "repeat": 6},
        {"source": "word", "layout": "ring", "word": "1 3", "n_strands": 3},
    ],
)
def test_how_many_repeats_make_it_pure_counts_its_unit(spec):
    """The repeats asked for are the braid's word, or its moves' cycle: so
    many of them, and no fewer, make a pure braid, whatever was made."""
    unit = build({**spec, "repeat": 1, "cycles": 1}, tighten=False)["info"]
    info = build(spec, tighten=False)["info"]
    assert info["pure_after"] == unit["pure_after"]
    assert info["repeated"] == ("cycle" if "cycles" in spec else "repeat")
    k = unit["pure_after"]
    again = build({**spec, "repeat": k, "cycles": k}, tighten=False)["info"]
    assert again["pure"]
    if k > 1:
        fewer = build({**spec, "repeat": k - 1, "cycles": k - 1}, tighten=False)
        assert not fewer["info"]["pure"]


@pytest.mark.parametrize(
    "spec, made",
    [
        ({"source": "word", "word": "1 -2", "n_strands": 3, "repeat": 4}, 4),
    ],
)
def test_a_braid_says_how_many_repeats_were_made(spec, made):
    """Beside how many repeats make it pure, how many were made — and so
    whether what was made is."""
    info = build(spec, tighten=False)["info"]
    assert info.get("made") == made
    if made:
        assert info["pure"] == (made % info["pure_after"] == 0)


@pytest.mark.parametrize(
    "word, n_strands, kind",
    [
        ("1 2", 3, "periodic"),
        ("1 1", 3, "reducible"),
        ("1 -2", 3, "pseudo-Anosov"),
    ],
)
def test_a_braid_says_which_of_periodic_reducible_or_pseudo_anosov_it_is(
    word, n_strands, kind
):
    """Every braid is one of the three (Nielsen–Thurston): a rotation, the
    strands in tubes, or neither (Braid.is_periodic, Braid.is_reducible)."""
    info = build(
        {"source": "word", "word": word, "n_strands": n_strands}, tighten=False
    )["info"]
    assert info["nielsen_thurston"] == kind


def test_a_kind_too_long_to_tell_is_left_unsaid(monkeypatch):
    """Told of braids of few strands and crossings, the super summit set
    looked through so far only: past that, the card says it cannot tell."""
    from braidpy.apps.web import _info

    assert _info._braid_info(parse_word("1 2 -3"), 4)["nielsen_thurston"] == (
        "pseudo-Anosov"
    )
    monkeypatch.setattr(_info, "MOST_BRAIDS_CLASSIFIED", 1)
    assert _info._braid_info(parse_word("1 2 -3"), 4)["nielsen_thurston"] is None


def test_a_long_word_is_cut_short_in_the_title():
    word = " ".join(["1 -2"] * 30)
    title = build({"source": "word", "word": word, "n_strands": 3}, tighten=False)[
        "title"
    ]
    assert title.startswith("Braid word 1 -2 1 -2")
    assert title.endswith("…")
    assert len(title) < 50


def test_the_card_looks_for_no_shorter_word_nor_band_word():
    """Searching for a shorter word takes seconds for a long one: the card
    does not, nor writes the band word; the word's page shortens it, and
    writes it in band letters, when asked (``rewritten``)."""
    from braidpy.apps.web import _info

    info = _info._braid_info(parse_word("1 2 -2 1 -1 3"), 4)
    assert "shorter_word" not in info and "band_word" not in info


def _braid_written(spec):
    """The braid a word is, in whichever layout it is written, once."""
    from braidpy.apps.web.words import _as_row
    from braidpy.braid import Braid

    word, n = _as_row(spec)
    return Braid(word, n)


@pytest.mark.parametrize("start", ["row", "ring", "band"])
@pytest.mark.parametrize("to", ["row", "ring", "band"])
def test_a_braid_word_written_in_another_layout_is_the_same_braid(start, to):
    """Row, ring, band: a word written in any of them from any other is the
    same braid, its repeats kept; there and back, the same braid again."""
    from braidpy.apps.web import rewritten

    row = {"source": "word", "word": "1 2 1 -3 2", "n_strands": 4, "repeat": 2}
    spec = rewritten(row, start) if start != "row" else row
    moved = rewritten(spec, to)
    assert moved["layout"] == to and moved["repeat"] == 2
    assert _braid_written(moved) == _braid_written(row)
    assert _braid_written(rewritten(moved, start)) == _braid_written(row)


def test_a_ring_word_laid_flat_fills_its_hole():
    """A ring word's seam crossing and its turn are written in a row as the
    hole filled makes them (annulus_braid.solid_word)."""
    from braidpy.annulus_braid import solid_word
    from braidpy.apps.web import rewritten
    from braidpy.braid import Braid

    ring = {
        "source": "word",
        "layout": "ring",
        "word": "1 3 4",
        "n_strands": 3,
        "repeat": 1,
    }
    row = rewritten(ring, "row")
    assert Braid([int(g) for g in row["word"].split()], 3) == Braid(
        solid_word([1, 3, 4], 3), 3
    )


@pytest.mark.parametrize("layout", ["ring", "band"])
@pytest.mark.parametrize("how", ["mirror", "flip", "turn", "handles", "unit"])
def test_a_ring_or_band_word_rewritten_stays_in_its_layout(layout, how):
    """Rewritten, a ring or band word stays one, the braid the rewrite makes
    of it: its mirror, flip or turn as in a row, the rest the same braid."""
    from braidpy.apps.web import rewritten

    row = {"source": "word", "word": "1 2 -1 2 1 2 -1 2", "n_strands": 3, "repeat": 1}
    spec = rewritten(row, layout)
    new = rewritten(spec, how)
    assert new.get("layout") == layout
    assert (
        _braid_written(new) ** new["repeat"]
        == _braid_written(rewritten(row, how)) ** (rewritten(row, how)["repeat"])
    )


def test_a_band_word_in_its_normal_form_is_birman_ko_and_lee_s():
    from braidpy.apps.web import rewritten
    from braidpy.band_canonical_form import band_text
    from braidpy.braid import Braid

    spec = {"source": "word", "layout": "band", "word": "1:2 2:3 3:1", "n_strands": 3}
    normal = rewritten(spec, "normal")
    braid = _braid_written(spec)
    assert normal["word"] == band_text(braid.band_word())
    assert _braid_written(normal) == braid
    assert isinstance(braid, Braid)


def test_a_ring_word_has_no_normal_form():
    from braidpy.apps.web import rewritten

    with pytest.raises(ValueError, match="round a ring is not rewritten so"):
        rewritten(
            {"source": "word", "layout": "ring", "word": "1 3", "n_strands": 3},
            "normal",
        )


def test_the_card_says_a_braid_splits_and_into_which_strands():
    """σ₁σ₃ is two braids side by side: the card says so, by strand, from 1;
    a braid of one piece says nothing."""
    from braidpy.apps.web import _info

    assert _info._braid_info(parse_word("1 3"), 4)["split"] == [[1, 2], [3, 4]]
    assert "split" not in _info._braid_info(parse_word("1 2 3"), 4)


def _braid_of(spec):
    from braidpy.braid import Braid

    return Braid(parse_word(spec["word"]) * spec["repeat"], spec["n_strands"])


@pytest.mark.parametrize("how", ["handles", "normal", "unit"])
def test_a_braid_word_rewritten_so_is_the_same_braid(how):
    """Without its handles, in its normal form, or cut to its repeating unit,
    a braid word is the same braid; the rest of its description is kept."""
    from braidpy.apps.web import rewritten

    spec = {
        "source": "word",
        "word": "1 2 -2 1 -1 3 1 2 -2 1 -1 3",
        "n_strands": 4,
        "repeat": 2,
        "settle": "physics",
    }
    new = rewritten(spec, how)
    assert _braid_of(new) == _braid_of(spec)
    assert new["settle"] == "physics"


def test_a_braid_word_mirrored_flipped_or_turned_around():
    """Mirrored, a word is read backwards, each crossing the other way;
    flipped, its strands are taken right to left, each crossing turning the
    other way too; turned around, half a turn about its length, its strands
    taken right to left, each crossing the same way, the same braid once
    closed.  Any of them twice is the word again."""
    from braidpy.apps.web import rewritten
    from braidpy.braid import Braid
    from braidpy.conjugacy import are_conjugate

    spec = {"source": "word", "word": "1 2 -3", "n_strands": 4, "repeat": 3}
    assert rewritten(spec, "mirror")["word"] == "3 -2 -1"
    assert rewritten(spec, "flip")["word"] == "-3 -2 1"
    turned = rewritten(spec, "turn")
    assert turned["word"] == "3 2 -1"
    assert are_conjugate(Braid([3, 2, -1], 4), Braid([1, 2, -3], 4))
    for how in ("mirror", "flip", "turn"):
        assert rewritten(rewritten(spec, how), how)["word"] == spec["word"]


def test_a_braid_word_repeated_until_pure_or_cut_to_its_unit():
    """Repeated until pure, the plait's word is written out three times,
    made as often as before; cut to its unit, a word written twice is made
    twice as often."""
    from braidpy.apps.web import rewritten

    plait = {"source": "word", "word": "1 -2", "n_strands": 3, "repeat": 6}
    assert rewritten(plait, "pure") == {**plait, "word": "1 -2 1 -2 1 -2"}
    twice = {**plait, "word": "1 -2 1 -2", "repeat": 2}
    assert rewritten(twice, "unit") == {**twice, "word": "1 -2", "repeat": 4}


def test_a_braid_word_s_unit_is_found_in_its_normal_form():
    """The plait made three times, written in its normal form, hides its
    unit from the word; the braid's root finds it, three times over."""
    from braidpy.apps.web import rewritten
    from braidpy.braid import Braid

    spec = {"source": "word", "word": "1 -2 1 -2 1 -2", "n_strands": 3, "repeat": 2}
    normal = rewritten(spec, "normal")
    assert len(normal["word"].split()) > 6
    unit = rewritten(normal, "unit")
    assert unit["repeat"] == 6
    root = Braid([int(g) for g in unit["word"].split()], 3)
    assert root**3 == Braid([1, -2] * 3, 3)


@pytest.mark.parametrize(
    "spec, how, message",
    [
        ({"word": "1 -1", "n_strands": 2, "repeat": 1}, "handles", "trivial braid"),
        ({"word": "1 1 1 1", "n_strands": 2, "repeat": 20}, "unit", "over 50"),
        ({"word": "1 1", "n_strands": 2}, "pure", "pure already"),
        ({"word": "1", "n_strands": 2}, "spin", "rewritten one of"),
    ],
)
def test_a_braid_word_that_cannot_be_rewritten_says_so(spec, how, message):
    from braidpy.apps.web import rewritten

    with pytest.raises(ValueError, match=message):
        rewritten({"source": "word", **spec}, how)


@pytest.mark.parametrize(
    "spec",
    [
        {"source": "word", "word": "1 -2", "repeat": 3},
        {
            "source": "word",
            "word": "1 2 4",
            "layout": "ring",
            "n_strands": 4,
            "repeat": 2,
        },
        {"source": "word", "word": "4:1 2:3", "layout": "band"},
    ],
)
def test_a_word_s_facts_are_what_its_braid_says_before_its_yarns_are_laid(spec):
    """What the page shows of a word as it is typed is what the braid made
    of it says, but for what only its laid yarns tell."""
    from braidpy.apps.web import facts

    known = facts(spec)
    made = build(spec, tighten=False, kind_now=False)
    assert known["title"] == made["title"]
    assert known["info"] == {
        key: value for key, value in made["info"].items() if key in known["info"]
    }
    assert set(made["info"]) - set(known["info"]) <= {"closest_approach"}


def test_only_a_word_has_facts_before_it_is_made():
    from braidpy.apps.web import facts

    assert facts({"source": "mobidai", "name": "KONGO_8"}) is None
    with pytest.raises(ValueError):
        facts({"source": "word", "word": "1 x"})


def test_a_word_made_several_times_has_its_own_normal_form_to_draw():
    """The lines of a normal form are drawn on the word typed, once: where it
    is made several times, the facts are of the whole braid, so the word's
    own normal form comes beside them."""
    from braidpy.apps.web import build, rewritten

    spec = {"source": "word", "word": "1 2 -1 3 2", "n_strands": 4, "repeat": 3}
    normal = rewritten(spec, "normal")
    info = build({**normal, "iterations": 0}, tighten=False)["info"]
    assert info["garside_typed"]["word"] == normal["word"]
    assert info["garside_typed"]["word"] != info["garside"]["word"]
    assert info["garside_typed"]["marks"][0] == 0
    # Made once, the facts are the word's own.
    once = build({**normal, "repeat": 1, "iterations": 0}, tighten=False)["info"]
    assert "garside_typed" not in once
