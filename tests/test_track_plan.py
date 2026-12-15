# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A sinnet's bobbins going round its shape's track plan, and the braid
made by them as a machine's is by its carriers."""

import math

import numpy as np
import pytest

from braidpy.apps.web import build, shape_drawing
from braidpy.making.track_plan import (
    LINE_SPACING,
    bobbin_trajectories,
    bobbins_at,
    bobbins_job,
    sinnet_moved,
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


def test_the_page_gets_the_bobbins_job_when_made_by_its_carriers():
    """Settled by its carriers, a shape's result carries the bobbins' job:
    an eye a strand, a move a step, the stand to scale, the spaces its
    deck, the yarns in the braid's colours."""
    spec = {**TRIANGLE, "cycles": 1, "settle": "carriers"}
    result = build(spec, tighten=False)
    job = result["carriers"]
    shape = result["ashley_shape"]
    eyes = np.asarray(job["eyes"])
    assert eyes.shape[1] == len(result["strands"]) == sum(shape["counts"])
    assert eyes.shape[0] == len(shape["lines"]) * job["substeps"] + 1
    assert set(job["deck"]["centres"]) == {
        str(k + 1) for k in range(len(shape["spaces"]))
    }
    assert job["colours"] == [s["colour"] for s in result["strands"]]
    # To scale: the spaces as far apart as the lines on the stand.
    centers = np.asarray(list(job["deck"]["centres"].values()))
    middles = np.asarray(shape["spaces"])
    assert math.dist(centers[0], centers[1]) == pytest.approx(
        math.dist(middles[0] * LINE_SPACING, middles[1] * LINE_SPACING)
    )
    assert "carriers" not in build({**TRIANGLE, "cycles": 1}, tighten=False)


def test_the_job_s_eyes_go_round_the_middle_of_the_spaces():
    shape = shape_drawing(TRIANGLE)
    job = bobbins_job(shape, 2, substeps=6)
    eyes = np.asarray(job["eyes"])
    middle = np.mean(np.asarray(shape["spaces"]), axis=0)
    np.testing.assert_allclose(
        eyes, (bobbin_trajectories(shape, 2, 6) - middle) * LINE_SPACING
    )
