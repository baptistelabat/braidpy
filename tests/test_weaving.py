# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""braidpy.weaving and the weaves catalog: a fabric as one weft's braid."""

import pytest

from braidpy.braid import Braid, weave_strand
from braidpy.catalogs.weaves import CATALOG, WEAVES, pattern
from braidpy.pure_braid import is_pure
from braidpy.weaving import warp_count, weft_word


def _passes(word, n_strands):
    """What the word does, read off by tracking the strands: for each
    crossing, the warp thread the weft meets and whether it goes over it.
    The weft is strand 0; σᵢ passes the strand on the left over."""
    order = list(range(n_strands))
    seen = []
    for g in word:
        i = abs(g) - 1
        left, right = order[i], order[i + 1]
        over = left if g > 0 else right
        weft, thread = (left, right) if left == 0 else (right, left)
        assert weft == 0, "a crossing of two warp threads"
        seen.append((thread, over == 0))
        order[i], order[i + 1] = right, left
    return seen


def test_a_pick_is_one_pass_of_the_weft_over_and_under_in_turn():
    """The first pick of a plain weave is the book's weave strand, σ₁σ₂⁻¹σ₃…"""
    assert weft_word(["ouou"]) == list(weave_strand(4).generators)
    assert weft_word(["ou"]) == [1, -2]


def test_the_weft_comes_back_over_what_it_went_under():
    """Coming back, the strand over is the other: the same pick written with
    the crossings the other way round."""
    assert weft_word(["ou", "ou"]) == [1, -2, 2, -1]


@pytest.mark.parametrize("name", sorted(WEAVES))
def test_a_weave_is_woven_as_its_picks_say(name):
    """Followed strand by strand, the weft passes over just the threads the
    picks say, out and back, and the warp never crosses itself."""
    picks = pattern(WEAVES[name])
    n = warp_count(picks)
    word = weft_word(picks, 2)
    seen = _passes(word, n + 1)
    assert len(seen) == 2 * len(picks) * n
    for k, pick in enumerate(list(picks) * 2):
        out = k % 2 == 0
        row = seen[k * n : (k + 1) * n]
        threads = [thread for thread, _ in row]
        # Threads are met in turn, going out and coming back; each is
        # the strand it began as.
        assert sorted(threads) == list(range(1, n + 1))
        assert threads == sorted(threads, reverse=not out)
        overs = ["o" if over else "u" for _, over in row]
        # In the order the weft meets them, going out or coming back.
        assert "".join(overs) == (pick if out else pick[::-1])


@pytest.mark.parametrize("name", sorted(WEAVES))
def test_a_weave_comes_home_as_a_pure_braid(name):
    braid = CATALOG[f"weave_{name}"].make()
    assert braid.n_strands == warp_count(pattern(WEAVES[name])) + 1
    assert is_pure(braid)


def test_a_weave_has_each_thread_over_and_under_in_its_pattern():
    """Plain weave: each thread is over the weft, then under, down the
    fabric; satin: each thread over the weft four picks in five."""
    plain = pattern(WEAVES["plain"])
    for thread in range(8):
        column = "".join(pick[thread] for pick in plain)
        assert column in ("ou", "uo")
    satin = pattern(WEAVES["satin"])
    for thread in range(10):
        assert "".join(pick[thread] for pick in satin).count("u") == 1


def test_a_pattern_has_picks_of_one_length_and_nothing_but_o_and_u():
    with pytest.raises(ValueError, match="pick"):
        warp_count(["ou", "o"])
    with pytest.raises(ValueError, match="pick"):
        warp_count(["ox"])
    with pytest.raises(ValueError, match="at least one"):
        warp_count([])


def test_the_weaves_are_the_braids_the_catalog_makes():
    braid = CATALOG["weave_plain"].make()
    assert braid == Braid(tuple(weft_word(pattern(WEAVES["plain"]))), 9)


# The weaves as weavers draw their picks, across one repeat.
PICKS = {
    "plain": ("ou", "uo"),
    "twill": ("oouu", "uoou", "uuoo", "ouuo"),
    "satin": ("uoooo", "oouoo", "oooou", "ouooo", "ooouo"),
    "basket": ("oouu", "oouu", "uuoo", "uuoo"),
    "herringbone": ("oouuuuoo", "uoouuoou", "uuoooouu", "ouuoouuo"),
}


@pytest.mark.parametrize("name", sorted(PICKS))
def test_each_weave_draft_works_out_to_the_picks_it_is_known_by(name):
    from braidpy.weaving import drawdown

    weave = WEAVES[name]
    width = len(PICKS[name][0])
    assert drawdown(weave.threading, weave.tie_up, weave.treadling) == PICKS[name]
    assert pattern(weave)[0][:width] == PICKS[name][0]


def test_a_draft_is_threaded_across_as_often_as_it_takes():
    from braidpy.weaving import drawdown

    # A rising shed: a lifted thread is up, the weft under it.
    assert drawdown((1, 2), {1: (1,), 2: (2,)}, (1, 2), warps=5) == (
        "uouou",
        "ououo",
    )
