# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Uniform and one-track braids: told from their word, searched for, found."""

import pytest

from braidpy.braid import Braid
from braidpy.catalogs.braids import catalog_braids
from braidpy.geometry import parametric_braid
from braidpy.geometry.parametric_braid import laid_period
from braidpy.geometry.symmetric_braid import minimum_period
from braidpy.one_track import (
    Track,
    _joined,
    _words,
    find_track,
    is_uniform,
    one_track_braids,
    uniform_braids,
    uniform_power,
    uniform_root,
    uniform_track,
)
from braidpy.pure_braid import cycles, is_pure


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


def test_the_search_drops_only_words_that_cannot_make_the_cycles():
    """Each crossing joins two cycles or splits one, so a word too many
    cycles from those wanted for the crossings it has left can be dropped:
    the words kept are exactly those that make the cycles."""
    for n, length in [(3, 4), (4, 5)]:
        every = list(_words(n, length))
        kept = list(_words(n, length, n_cycles=1))
        assert kept == [w for w in every if len(cycles(Braid(w, n))) == 1]
        assert len(kept) < len(every)


def test_uniform_braids_are_counted_as_the_docs_table_says():
    """The table of the docs page, by the crossings of the shortest α."""
    counts = [len(uniform_braids(3, c)) for c in (2, 4, 6, 8)]
    assert counts == [3, 3 + 4, 3 + 4 + 14, 3 + 4 + 14 + 36]
    assert [len(uniform_braids(4, c)) for c in (3, 5)] == [6, 6 + 22]


@pytest.mark.parametrize(
    "name, n_tracks, per_track",
    [
        ("flat3", 1, 3),
        ("square4", 2, 2),  # a square braider: two tracks, opposite ways
        ("rectangular14", 2, 7),
        ("rectangular20", 2, 10),
    ],
)
def test_uniform_track_reads_tracks_off_the_word(name, n_tracks, per_track):
    track = uniform_track(catalog_braids()[name])
    assert track is not None and track.uniform and not track.cores
    assert (track.n_tracks, track.per_track) == (n_tracks, per_track)


def test_braids_side_by_side_are_not_tracks_of_one_braid():
    """σ₁σ₃ is two twists side by side: two braids, neither crossing the
    other, not one braid of two tracks."""
    assert not _joined(Braid((1, 3), 4))
    assert uniform_track(Braid((1, 3), 4)) is None
    assert _joined(Braid((1, 2, 2, 3), 4))
    assert uniform_track(Braid((1, 2, 2, 3), 4)).n_tracks == 2


def test_a_core_is_a_strand_the_unit_brings_home_the_tracks_go_round():
    """σ₁²σ₂: strand 1 goes round strand 2 and comes back, the other two
    trade places: one track of two round a core.  σ₁ on three strands
    leaves strand 3 aside, crossed by nothing: no core."""
    track = uniform_track(Braid((1, 1, 2), 3))
    assert track is not None and track.cores == (0,) and track.per_track == 2
    assert not is_uniform(Braid((1, 1, 2), 3))
    found = [tuple(a.generators) for a in uniform_braids(3, 4, n_cores=1)]
    assert found == [(1, 1, 2), (1, 1, -2), (1, -2, -2), (-1, -1, -2)]
    for t in one_track_braids(4, 5, 4, n_cores=1):
        assert len(t.cores) == 1 and t.braid().n_strands == 4


def test_several_tracks_evenly_and_unevenly_filled():
    """Four strands on two tracks of two, every phase taken: read back as
    two tracks.  Three strands on two tracks of two phases cannot fill them
    all: uneven, and not uniform."""
    for n_strands, max_phases, uniform in [(4, 6, True), (3, 4, False)]:
        found = one_track_braids(n_strands, max_phases, 4, n_tracks=2)
        assert found and all(t.uniform == uniform for t in found)
        for track in found:
            assert track.n_tracks == 2 and track.braid().n_strands == n_strands
            even = uniform_track(track.braid())
            assert (even is not None and even.n_tracks == 2) == uniform


def test_a_track_s_gaps_and_bound_are_per_track():
    """Two tracks of three phases, two strands on the first and one on the
    second: the first's are a phase apart, the lone strand a whole track
    behind itself, and the nearest two set the bound."""
    root = Braid((1, 2, 3, 3, 4, 5), 6)
    track = Track(root, 6, (0, 1, 3), n_tracks=2)
    assert track.per_track == 3 and track.gaps == (1, 2, 3)
    assert track.minimum_period(0.5) == pytest.approx(3 * 0.5)
    with pytest.raises(ValueError):
        Track(root, 6, (0, 1, 2))


def test_a_uniform_braid_by_another_unit_is_found_by_its_power():
    """(σ₁²σ₂)² is the very braid (σ₁σ₂)³, written by a unit that is no
    cycle: not uniform by its word, uniform as a braid made over and over."""
    other = Braid((1, 1, 2, 1, 1, 2), 3)
    assert not is_uniform(other)
    for found in (uniform_power(other, 4), find_track(other, 4)):
        assert found is not None and tuple(found.root.generators) == (1, 2)
    assert uniform_power(catalog_braids()["weave3"], 4) is None


def test_the_laid_period_lies_above_the_bound():
    """Measured where the bound is not reached: the plait laid crossing by
    crossing clears a diameter at a period above n·d."""
    plait = Track(Braid((1, -2), 3), 3, (0, 1, 2))
    laid = laid_period(plait, 1.0)
    assert plait.minimum_period(1.0) < laid < 3 * plait.minimum_period(1.0)
    assert laid_period(plait, 2.0) == pytest.approx(2 * laid, rel=0.01)


def test_a_laying_whose_crossings_touch_never_clears(monkeypatch):
    monkeypatch.setattr(parametric_braid, "LAID_SPACING", 1.0)
    monkeypatch.setattr(parametric_braid, "LAID_AMPLITUDE", 0.5)
    with pytest.raises(ValueError):
        laid_period(Track(Braid((1, -2), 3), 3, (0, 1, 2)), 1.0)


def test_laid_period_moved_to_the_geometry_still_answers_on_the_track():
    """Track.laid_period is braidpy.geometry.parametric_braid.laid_period now: the
    method answers for a release, warning, the same period."""
    plait = uniform_track(Braid((1, -2), 3))
    with pytest.warns(DeprecationWarning, match="parametric_braid.laid_period"):
        assert plait.laid_period(1.0) == laid_period(plait, 1.0)
