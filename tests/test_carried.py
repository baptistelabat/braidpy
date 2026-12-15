# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid made by its carriers: braidpy.making.carried."""

import math

import numpy as np
import pytest

from braidpy.catalogs.machines import CATALOG
from braidpy.making.carried import (
    CLEAR,
    RADIUS,
    braid_by_carriers,
    carriers_job,
    figure,
)

# Steps of the flat plait, enough for its first crossings to be taken off.
STEPS = 8


@pytest.fixture(scope="module")
def plait():
    return braid_by_carriers(CATALOG["flat_3"].make(), STEPS)


def _crossings(yarns, n=4000):
    """A flat braid's crossings, oldest first: neighbours across x swapping,
    signed by which passes nearer, as flat_word signs them."""
    lo = max(y[:, 2].min() for y in yarns)
    hi = min(y[:, 2].max() for y in yarns)
    zs = np.linspace(hi, lo, n)
    at = np.stack(
        [
            np.stack(
                [
                    np.interp(zs, y[np.argsort(y[:, 2]), 2], y[np.argsort(y[:, 2]), c])
                    for c in (0, 1)
                ],
                axis=1,
            )
            for y in yarns
        ],
        axis=1,
    )
    order = list(np.argsort(at[0, :, 0]))
    word = []
    for k in range(1, n):
        for j in range(len(order) - 1):
            a, b = order[j], order[j + 1]
            if at[k, a, 0] > at[k, b, 0]:
                word.append((j + 1) * (1 if at[k, a, 1] < at[k, b, 1] else -1))
                order[j], order[j + 1] = b, a
    return word


@pytest.mark.slow
def test_the_plait_made_has_the_machines_crossings(plait):
    """Read above the ring, the braid the carriers made crosses as the braid
    laid off the machine does, crossing for crossing, its first ones made."""
    from braidpy.making.horn_gear import yarn_paths

    above = [y[y[:, 2] > plait.ring["height"] + 2 * RADIUS] for y in plait.yarns]
    made = _crossings(above)
    laid = _crossings(
        [
            np.asarray(p)
            for p in yarn_paths(CATALOG["flat_3"].make(), n_steps=STEPS).points.values()
        ]
    )
    assert len(made) >= STEPS // 3
    assert made == laid[: len(made)]


@pytest.mark.slow
def test_the_yarns_pass_inside_the_ring_and_reach_their_carriers(plait):
    ring = plait.ring
    for k, yarn in enumerate(plait.yarns):
        r = np.hypot(yarn[:, 0], yarn[:, 1])
        from_wire = np.hypot(r - ring["radius"], yarn[:, 2] - ring["height"])
        assert from_wire.min() >= 0.95 * (ring["wire"] + RADIUS)
        # Inside it, where it crosses the ring's height.
        level = np.argmin(abs(yarn[:, 2] - ring["height"]))
        assert r[level] < ring["radius"]
        assert plait.eyes[k][2] == 0
    assert math.isfinite(plait.deepest)


def _pressed_job():
    """A step of the flat plait, its second yarn started a third of a
    diameter beside its first: the two press into each other at once."""
    job = carriers_job(CATALOG["flat_3"].make(), 1, substeps=2)
    first = np.asarray(job["start"][0]).reshape(-1, 3)
    second = np.asarray(job["start"][1]).reshape(-1, 3)
    second[: len(first)] = first[: len(second)] + [RADIUS * 2 / 3, 0, 0]
    job["start"][1] = second.ravel().tolist()
    return job


def test_it_says_when_and_where_two_yarns_pressed_into_each_other():
    from braidpy.making.carried import make

    made = make(_pressed_job())
    assert made["deepest"] > 0
    at = made["deepest_at"]
    assert sorted(at["yarns"]) == [0, 1]
    assert 0 < at["step"] <= 1
    assert at["height"] > 0


def test_it_warns_when_two_yarns_may_have_passed_through_each_other(monkeypatch):
    """Pressed in as deep as PASSED, the braid made may not be the
    machine's: said so, with when and where."""
    from braidpy.making import carried

    job = _pressed_job()
    monkeypatch.setattr(carried, "carriers_job", lambda *args, **kwargs: job)
    monkeypatch.setattr(carried, "PASSED", 0.0)
    with pytest.warns(UserWarning, match=r"Yarns [01] and [01] pressed .* step"):
        braid_by_carriers(CATALOG["flat_3"].make(), 1)


@pytest.mark.parametrize("name", list(CATALOG))
def test_tied_as_the_deck_the_yarns_start_apart_in_their_carriers_places(name):
    """Tied as the carriers lie, scaled down: on any deck, each yarn a little
    more than touching the nearest, where its carrier is."""
    job = carriers_job(CATALOG[name].make(), 1, substeps=1, tied="deck")
    tops = np.array([flat[:2] for flat in job["start"]])
    apart = np.linalg.norm(tops[:, None] - tops[None], axis=2)
    np.fill_diagonal(apart, np.inf)
    assert apart.min() == pytest.approx(2 * CLEAR * RADIUS)
    eyes = np.asarray(job["eyes"][0])
    assert np.allclose(tops * np.linalg.norm(eyes) / np.linalg.norm(tops), eyes)
    assert job["ring"]["radius"] > np.linalg.norm(tops, axis=1).max()


@pytest.mark.parametrize("name", list(CATALOG))
def test_gathered_the_yarns_start_packed_each_on_its_carriers_way(name):
    """Slid in from their carriers towards the centre: none nearer another
    than touching, each touching the centre or a yarn, each still the way
    its carrier lies from the centre, as near as it was or nearer."""
    job = carriers_job(CATALOG[name].make(), 1, substeps=1)
    tops = np.array([flat[:2] for flat in job["start"]])
    apart = np.linalg.norm(tops[:, None] - tops[None], axis=2)
    np.fill_diagonal(apart, np.inf)
    touching = 2 * CLEAR * RADIUS
    assert apart.min() >= touching * (1 - 1e-9)
    from_center = np.linalg.norm(tops, axis=1)
    assert np.all((from_center < 1e-9) | (apart.min(axis=1) <= touching * (1 + 1e-9)))
    eyes = np.asarray(job["eyes"][0])
    eye_far = np.linalg.norm(eyes, axis=1)
    cross = eyes[:, 0] * tops[:, 1] - eyes[:, 1] * tops[:, 0]
    assert np.allclose(cross, 0, atol=1e-9 * eye_far.max() ** 2)
    assert np.all(np.einsum("ij,ij->i", eyes, tops) >= -1e-9)
    assert np.all(from_center <= eye_far + 1e-9)


def test_the_yarns_start_tied_gathered_or_as_the_deck():
    with pytest.raises(ValueError, match="'gathered' or 'deck'"):
        carriers_job(CATALOG["flat_3"].make(), 1, substeps=1, tied="knot")


@pytest.mark.slow
@pytest.mark.parametrize("view", ["braid", "machine"])
def test_the_braid_is_drawn_near_and_to_scale(plait, view):
    fig = figure(plait, view)
    names = {t.name for t in fig.data}
    assert "Forming ring" in names
    assert ("Carriers" in names) == (view == "machine")


def test_a_view_is_braid_or_machine():
    with pytest.raises(ValueError, match="braid' or 'machine"):
        figure(None, "side")
