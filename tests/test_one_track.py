# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Uniform and one-track braids: told from their word, searched for, found."""

import pytest

from braidpy.braid import Braid
from braidpy.one_track import (
    Track,
    find_track,
    is_uniform,
    one_track_braids,
    uniform_braids,
    uniform_root,
)
from braidpy.pure_braid import cycles, is_pure
from braidpy.similarity import catalog_braids
from braidpy.symmetric_braid import minimum_period


@pytest.mark.parametrize(
    "word, n_strands, root",
    [
        ((1, -2), 3, (1, -2)),  # the plait
        ((1, -2) * 3, 3, (1, -2)),  # the plait over a period
        ((1, 2, 3), 4, (1, 2, 3)),  # a laid rope
        ((-1, 1, 1, 1), 2, (1,)),  # σ₁² once σ₁⁻¹σ₁ is cancelled
        ((-2, 1, -2, 2), 3, (-2, 1)),  # the plait, σ₂⁻¹σ₂ cancelled
    ],
)
def test_uniform_root_reads_alpha_off_the_word(word, n_strands, root):
    found = uniform_root(Braid(word, n_strands))
    assert found is not None and tuple(found.generators) == root


@pytest.mark.parametrize(
    "word, n_strands",
    [
        ((1, 1, 2), 3),  # a transposition, not one cycle
        ((1, 1), 3),  # strand 3 never moves
        ((1, -1), 2),  # no crossing at all
    ],
)
def test_not_uniform(word, n_strands):
    assert not is_uniform(Braid(word, n_strands))


def test_catalog_flat_braids_are_uniform_and_weaves_not():
    braids = catalog_braids()
    assert is_uniform(braids["flat3"])
    assert is_uniform(braids["abok_2976"])
    assert not is_uniform(braids["weave3"])
    assert not is_uniform(braids["square4"])


def test_uniform_braids_take_strands_round_one_cycle_once_each():
    found = uniform_braids(3, 4)
    words = [tuple(a.generators) for a in found]
    assert words[:3] == [(1, 2), (1, -2), (-1, -2)]
    assert all(len(cycles(a)) == 1 for a in found)
    # One cycle of n strands is a permutation of parity n − 1.
    assert all(len(w) % 2 == (3 - 1) % 2 for w in words)
    patterns = [a.pattern() for a in found]
    assert all(
        not patterns[i].alike(patterns[j]) for i in range(len(found)) for j in range(i)
    )
    assert len(found) == 7


def test_a_track_braid_is_alpha_to_the_n_less_the_strands_left_out():
    rope = Braid((1, 2), 3)
    whole = Track(rope, 3, (0, 1, 2))
    assert whole.uniform and whole.gaps == (1, 1, 1)
    assert whole.braid() == Braid((1, 2) * 3, 3)
    uneven = Track(Braid((1, 2, -3), 4), 4, (0, 1, 2))
    assert not uneven.uniform and uneven.gaps == (1, 1, 2)
    assert uneven.braid().n_strands == 3 and is_pure(uneven.braid())


def test_minimum_period_is_n_diameters_uniform_and_more_uneven():
    diameter = 0.3
    assert Track(Braid((1, -2), 3), 3, (0, 1, 2)).minimum_period(
        diameter
    ) == pytest.approx(minimum_period(3, diameter))
    # Four phases, the nearest two strands one apart: four diameters.
    assert Track(Braid((1, 2, -3), 4), 4, (0, 1, 2)).minimum_period(
        diameter
    ) == pytest.approx(4 * diameter)
    # Six phases, every gap two: three diameters, as if uniform.
    assert Track(Braid((1, 2, 3, 4, 5), 6), 6, (0, 2, 4)).minimum_period(
        diameter
    ) == pytest.approx(3 * diameter)


def test_one_track_braids_list_uniform_first_then_uneven():
    found = one_track_braids(3, 4, 4)
    assert all(t.braid().n_strands == 3 for t in found)
    kinds = [t.uniform for t in found]
    assert kinds == sorted(kinds, reverse=True) and not kinds[-1]
    for track in found:
        assert is_uniform(track.braid()) == track.uniform
    patterns = [t.braid().pattern() for t in found]
    assert all(
        not patterns[i].alike(patterns[j]) for i in range(len(found)) for j in range(i)
    )


def test_find_track_recognizes_an_uneven_braid_however_written():
    uneven = next(t for t in one_track_braids(3, 4, 4) if not t.uniform)
    word = tuple(uneven.braid().generators)
    turned = Braid(word[2:] + word[:2], 3)
    found = find_track(turned, max_crossings=4, max_phases=4)
    assert found is not None and not found.uniform
    assert sorted(found.gaps) == sorted(uneven.gaps)
    # Searching even phases only, it is not found.
    assert find_track(turned, max_crossings=4) is None


def test_find_track_reads_a_uniform_braid_with_no_search():
    found = find_track(Braid((1, -2) * 3, 3), max_crossings=0)
    assert found is not None and found.uniform
    assert tuple(found.root.generators) == (1, -2)
