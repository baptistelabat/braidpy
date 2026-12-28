# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A sinnet's bobbins going round its shape's track plan, as Braid Studio
shows them, and what the braid would be made from by them."""

import numpy as np

from braidpy.apps.web import build, shape_drawing
from braidpy.making.track_plan import (
    LINE_SPACING,
    bobbin_trajectories,
    bobbins_at,
    bobbins_job,
    sinnet_moved,
    track_paths,
)

TRIANGLE = {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 3}


def test_a_move_takes_an_odd_space_s_last_strand_and_an_even_one_s_first():
    assert sinnet_moved([2, 2], [(1, 2)]) == [[0], [2, 3, 1]]
    assert sinnet_moved([2, 2], [(2, 1)]) == [[2, 0, 1], [3]]


def test_a_bobbin_goes_round_its_track_without_jumping():
    """Every bobbin moves smoothly, a move after another: from one place to
    the next never more than a tenth of a line apart, forty places a move,
    though a bobbin moving goes round two turns and along a line; and the
    moves made
    once round, the bobbins stand where they started, each in another's
    place, the sinnet's strands having changed spaces."""
    shape = shape_drawing(TRIANGLE)
    n = len(shape["lines"])
    places = bobbin_trajectories(shape, n, 40)
    assert places.shape == (n * 40 + 1, sum(shape["counts"]), 2)
    assert not np.isnan(places).any()
    steps = np.linalg.norm(np.diff(places, axis=0), axis=-1)
    assert steps.max() < 1 / 10
    start = {tuple(np.round(p, 9)) for p in places[0]}
    end = {tuple(np.round(p, 9)) for p in places[-1]}
    assert start == end


def test_a_moment_s_bobbins_are_where_the_drawing_has_them():
    shape = shape_drawing(TRIANGLE)
    at = bobbins_at(shape, 0)
    rows = bobbin_trajectories(shape, 1, 4)
    np.testing.assert_allclose(rows[0], [(x, -y) for x, y in at])


def test_a_shape_is_seen_from_above_as_its_track_plan_and_made_on_a_marudai():
    """Its timeline is its bobbins going round its tracks, a move a unit of
    time, as many moves as it makes, in step with the braid laid from its
    moves; its tracks in their colours, its spaces numbered; made on a
    marudai from the same moves as the sinnet from its moves is."""
    spec = {**TRIANGLE, "cycles": 2}
    result = build(spec, tighten=False)
    shape = result["ashley_shape"]
    seen = result["timeline"]
    n_moves = 2 * len(shape["lines"])
    assert seen["kind"] == "machine"
    assert seen["times"][-1] == n_moves
    assert seen["clock"]["source"][-1] == n_moves
    assert seen["clock"]["source"] == sorted(seen["clock"]["source"])
    assert [t["colour"] for t in seen["tracks"]] == shape["track_colors"]
    assert [name for *_, name in seen["slots"]] == [
        str(k + 1) for k in range(len(shape["spaces"]))
    ]
    assert len(seen["strands"]) == sum(shape["counts"])
    assert "carriers" not in result
    # The marudai's moves are the sinnet's: the same as from its moves, for
    # the book's #3047, which the shape of four lines a side draws.
    drawn = {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 4}
    from_shape = build({**drawn, "cycles": 2}, tighten=False)
    from_moves = build(
        {"source": "sinnet", "name": "abok_3047", "cycles": 2}, tighten=False
    )
    assert from_shape["disk"] == from_moves["disk"]


def test_each_track_goes_round_its_lines_and_turns_closed():
    shape = shape_drawing(TRIANGLE)
    paths = track_paths(shape)
    assert sorted(paths) == list(range(1, shape["tracks"] + 1))
    for points in paths.values():
        np.testing.assert_allclose(points[0], points[-1])


def test_the_job_s_eyes_go_round_the_middle_of_the_spaces():
    shape = shape_drawing(TRIANGLE)
    job = bobbins_job(shape, 2, substeps=6)
    eyes = np.asarray(job["eyes"])
    middle = np.mean(np.asarray(shape["spaces"]), axis=0)
    np.testing.assert_allclose(
        eyes, (bobbin_trajectories(shape, 2, 6) - middle) * LINE_SPACING
    )
