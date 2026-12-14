# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Two strands crossing between two rotating disks:
braidpy.geometry.crossing_strands."""

import numpy as np
import pytest

from braidpy.geometry.crossing_strands import TwoStrandCrossingModel
from braidpy.geometry.parametric_strand import ParametricStrand


def test_simplified_circular_non_penetration():
    """
    Test Simplified Case (Pure circular cylinders, flattening_ratio = 1.0).
    Verifies that the surface clearance gap is >= 0 for all twist angles:
    from 0° untwisted up to 720° multi-turn spirals.
    """
    twist_angles = [0.0, 45.0, 90.0, 154.0, 180.0, 270.0, 360.0, 540.0, 720.0]
    for phi in twist_angles:
        model = TwoStrandCrossingModel(
            disk_radius=1.8,
            radius1=0.4,
            radius2=0.4,
            flattening_ratio=1.0,  # Pure circular cylinders (without flattening)
            spiral_angle_deg=phi,
            tension1=1.0,
            tension2=1.0,
        )
        res = model.compute_contact_clearance(n_samples=201)
        assert res["surface_gap"] >= -1e-3, (
            f"Physical penetration detected at phi={phi}°: gap={res['surface_gap']:.5f} mm"
        )
        assert not res["has_penetration"], f"has_penetration flag set at phi={phi}°"


def test_flattened_elliptical_non_penetration():
    """
    Test General Case with Contact Flattening (flattening_ratio = 0.75).
    Verifies that the flattened elliptical faces press flush against each other
    without interpenetration along the dynamic contact normal.
    """
    for phi in [180.0, 360.0, 540.0, 720.0]:
        model = TwoStrandCrossingModel(
            disk_radius=1.8,
            radius1=0.4,
            radius2=0.4,
            flattening_ratio=0.75,  # Flattened tape / compacted braid
            spiral_angle_deg=phi,
            tension1=1.0,
            tension2=1.0,
        )
        res = model.compute_contact_clearance(n_samples=201)
        assert res["surface_gap"] >= -1e-3, (
            f"Interpenetration in flattened case at phi={phi}°: gap={res['surface_gap']:.5f} mm"
        )


def test_tension_asymmetry_high_t1_straight_strand():
    """
    When T1 >> T2 (e.g. 10.0 N vs 0.1 N, ratio 100:1), Strand 1 must be nearly straight
    between its disk anchor pins, and Strand 2 circles around it.
    """
    model = TwoStrandCrossingModel(
        disk_radius=1.8,
        radius1=0.4,
        radius2=0.4,
        flattening_ratio=1.0,
        spiral_angle_deg=360.0,
        tension1=10.0,
        tension2=0.1,
    )

    # Strand 1 positions at bottom, midpoint, and top
    p_bot = model.eval_disk_helix_position(1, -1.0)
    p_mid = model.eval_disk_helix_position(1, 0.0)
    p_top = model.eval_disk_helix_position(1, 1.0)

    # Midpoint of the straight chord connecting the two disk anchor pins
    chord_mid = 0.5 * (p_bot + p_top)
    deviation = float(np.linalg.norm(p_mid - chord_mid))

    # Taut strand 1 should have minimal deviation (< 0.05 mm) from chord
    assert deviation < 0.05, (
        f"Strand 1 is not straight under high tension: dev={deviation:.4f} mm"
    )


def test_tension_asymmetry_high_t2_straight_strand():
    """
    When T2 >> T1 (e.g. 0.1 N vs 10.0 N, ratio 1:100), Strand 2 must be nearly straight
    between its disk anchor pins, and Strand 1 circles around it.
    """
    model = TwoStrandCrossingModel(
        disk_radius=1.8,
        radius1=0.4,
        radius2=0.4,
        flattening_ratio=1.0,
        spiral_angle_deg=360.0,
        tension1=0.1,
        tension2=10.0,
    )

    # Strand 2 positions at bottom, midpoint, and top
    p_bot = model.eval_disk_helix_position(2, -1.0)
    p_mid = model.eval_disk_helix_position(2, 0.0)
    p_top = model.eval_disk_helix_position(2, 1.0)

    chord_mid = 0.5 * (p_bot + p_top)
    deviation = float(np.linalg.norm(p_mid - chord_mid))

    assert deviation < 0.05, (
        f"Strand 2 is not straight under high tension: dev={deviation:.4f} mm"
    )


def test_regime1_straight_parallel_lines():
    """At 0° twist angle, both strands must be straight parallel lines separated by 2*R_disk."""
    model = TwoStrandCrossingModel(
        disk_radius=1.8,
        radius1=0.4,
        radius2=0.4,
        flattening_ratio=1.0,
        spiral_angle_deg=0.0,
    )
    expected_sep = 2.0 * 1.8
    for t in np.linspace(-1.0, 1.0, 21):
        p1 = model.eval_disk_helix_position(1, float(t))
        p2 = model.eval_disk_helix_position(2, float(t))
        dist = float(np.linalg.norm(p1 - p2))
        assert np.isclose(dist, expected_sep, atol=1e-5), (
            f"Distance at t={t} is {dist:.4f}, expected {expected_sep:.4f}"
        )


def test_braidpy_parametric_strands():
    """The strands as braidpy's ParametricStrand, over [0, 1] from bottom pin
    to top pin."""
    model = TwoStrandCrossingModel(disk_radius=1.8, spiral_angle_deg=360.0)
    strands = model.to_parametric_strands()
    assert len(strands) == 2
    for k, strand in enumerate(strands, start=1):
        assert isinstance(strand, ParametricStrand)
        for s, t in [(0.0, -1.0), (0.5, 0.0), (1.0, 1.0)]:
            assert np.allclose(strand.evaluate(s), model.eval_disk_helix_position(k, t))


@pytest.mark.parametrize("tensions", [(1.0, 1.0), (10.0, 0.1), (0.1, 10.0), (3.0, 1.0)])
@pytest.mark.parametrize("flattening", [1.0, 0.75])
def test_no_penetration_whatever_the_tensions(tensions, flattening):
    """Strands that wind round each other pass closest at different heights:
    unequal tensions used to bring them up to 0.03 closer than they touch, at
    every pair of heights sampled finer than the model settles with."""
    for phi in range(0, 1081, 90):
        model = TwoStrandCrossingModel(
            flattening_ratio=flattening,
            spiral_angle_deg=phi,
            tension1=tensions[0],
            tension2=tensions[1],
        )
        res = model.compute_contact_clearance(n_samples=601)
        assert res["surface_gap"] >= -2e-3, (phi, res["surface_gap"])


def test_the_strands_touch_once_wound():
    """Widened no more than it must be: past the critical angle the strands
    touch, within sampling."""
    model = TwoStrandCrossingModel(flattening_ratio=1.0, spiral_angle_deg=360.0)
    assert model.compute_contact_clearance(n_samples=401)["surface_gap"] < 0.02


def test_the_frame_is_orthonormal_and_faces_the_other_strand():
    model = TwoStrandCrossingModel(spiral_angle_deg=360.0)
    for t in (-0.9, -0.2, 0.0, 0.5):
        f = model.eval_strand(1, t)
        frame = np.array([f["tangent"], f["normal"], f["binormal"]])
        assert np.allclose(frame @ frame.T, np.eye(3), atol=1e-6)
        towards = model.eval_disk_helix_position(2, t) - f["pos"]
        assert np.dot(towards, f["normal"]) > 0


def test_a_helix_not_widened_enough_is_said_so():
    """Widening that runs out before the strands are clear raises, rather
    than leaving them passing through each other unsaid."""
    model = TwoStrandCrossingModel(spiral_angle_deg=360.0)
    model._widening /= 2
    assert model.compute_contact_clearance()["has_penetration"]
    with pytest.raises(ValueError, match="closer than"):
        model._settle(attempts=0)


def _critical(h, radius=1.8):
    """The turn, in degrees, at which the straight lines come ``h`` apart at
    mid-height."""
    return float(np.degrees(2 * np.arccos(h / (2 * radius))))


def test_round_strands_first_touch_then_flatten_as_they_press():
    """Flattened to three quarters, the strands are round until they touch,
    0.8 apart, then straight and pressing at mid-height down to 0.6, and only
    then wrapped: in between they keep the lines' own distance, and none of it
    is taken for penetration."""
    touch, flat = _critical(0.8), _critical(0.6)
    before = TwoStrandCrossingModel(spiral_angle_deg=touch - 5)
    assert before.contact == pytest.approx(0.8)
    assert before.compute_contact_clearance()["surface_gap"] > 0
    for angle in np.linspace(touch + 0.5, flat - 0.5, 5):
        model = TwoStrandCrossingModel(spiral_angle_deg=float(angle))
        middle = 2 * 1.8 * np.cos(np.radians(angle) / 2)
        assert model.contact == pytest.approx(middle)
        assert 0.6 < model.contact < 0.8
        res = model.compute_contact_clearance(n_samples=401)
        assert res["min_centerline_distance"] == pytest.approx(model.contact, abs=1e-3)
        assert not res["has_penetration"] and res["widening"] == 1.0
        # Still straight: the middle on the chord between the pins.
        mid = model.eval_disk_helix_position(1, 0.0)
        chord = 0.5 * (
            model.eval_disk_helix_position(1, -1.0)
            + model.eval_disk_helix_position(1, 1.0)
        )
        assert np.allclose(mid, chord)
    after = TwoStrandCrossingModel(spiral_angle_deg=flat + 5)
    assert after.contact == pytest.approx(0.6)


def test_the_contact_distance_goes_down_without_a_jump():
    """From round, through pressing, to flat, every tenth of a degree; and
    flat still however far on it is turned."""
    angles = np.linspace(0, 170, 1701)
    contact = [
        TwoStrandCrossingModel(spiral_angle_deg=float(a)).contact for a in angles
    ]
    assert np.all(np.diff(contact) <= 1e-12)
    # 2 R cos(phi / 2) falls by R dphi at most.
    assert np.max(np.abs(np.diff(contact))) <= 1.8 * np.radians(0.1) * (1 + 1e-9)
    assert contact[0] == pytest.approx(0.8) and contact[-1] == pytest.approx(0.6)
    for angle in (360.0, 720.0):
        assert TwoStrandCrossingModel(spiral_angle_deg=angle).contact == pytest.approx(
            0.6
        )


@pytest.mark.parametrize("tensions", [(1, 1), (3, 1)])
def test_the_derivatives_are_the_curves_own(tensions):
    """Exact derivatives: as finite differences find them, away from where a
    straight run meets the helix."""
    model = TwoStrandCrossingModel(
        spiral_angle_deg=400.0, tension1=tensions[0], tension2=tensions[1]
    )
    tc = model._shape()["tc"]
    step = 1e-4
    for k in (1, 2):
        for t in (-0.9, -tc / 2, 0.1, tc / 2, 0.9):
            f = model.eval_strand(k, t)
            p = [model.eval_disk_helix_position(k, t + i * step) for i in (-1, 0, 1)]
            assert np.allclose(f["vel"], (p[2] - p[0]) / (2 * step), atol=1e-6)
            assert np.allclose(f["acc"], (p[2] - 2 * p[1] + p[0]) / step**2, atol=1e-3)


def test_the_helix_bends_as_a_helix_and_the_runs_not_at_all():
    """Equal tensions: each strand half the contact distance off the axis,
    bent 1 / (rho + c^2 / rho) on the helix; straight on the runs."""
    model = TwoStrandCrossingModel(spiral_angle_deg=400.0, flattening_ratio=1.0)
    shape = model._shape()
    rho = shape["h_eff"] / 2
    c = model.crossing_length / 2 / shape["turning"]
    on_helix = model.eval_strand(1, 0.0)
    assert on_helix["curvature"] == pytest.approx(rho / (rho**2 + c**2))
    assert on_helix["torsion"] == pytest.approx(c / (rho**2 + c**2))
    assert model.eval_strand(1, -0.99)["curvature"] == 0.0


@pytest.mark.parametrize("tensions", [(2, 1), (10, 1), (1, 3)])
def test_the_strands_press_on_each_other_alike_a_unit_of_height(tensions):
    """T sin(alpha), alpha the helix's angle to its axis, the same for both:
    the taut strand nearer the axis, by the slender rule for a gentle wrap
    and nearer still for a tight one."""
    t1, t2 = tensions
    for angle in (200.0, 720.0):
        model = TwoStrandCrossingModel(
            spiral_angle_deg=angle, tension1=t1, tension2=t2, flattening_ratio=1.0
        )
        shape = model._shape()
        rho1, rho2 = abs(shape["offset"][1]), abs(shape["offset"][2])
        assert rho1 + rho2 == pytest.approx(shape["h_eff"])
        c = model.crossing_length / 2 / shape["turning"]
        assert t1 * rho1 / np.hypot(rho1, c) == pytest.approx(
            t2 * rho2 / np.hypot(rho2, c)
        )
    # A long crossing, the helix far longer a turn than it is wide.
    gentle = TwoStrandCrossingModel(
        spiral_angle_deg=200.0,
        crossing_length=600.0,
        tension1=t1,
        tension2=t2,
        flattening_ratio=1.0,
    )
    share = abs(gentle._shape()["offset"][1]) / gentle._shape()["h_eff"]
    assert share == pytest.approx(t2 / (t1 + t2), abs=1e-3)


def test_the_clearance_says_how_much_the_helix_was_widened():
    straight = TwoStrandCrossingModel(spiral_angle_deg=90.0)
    assert straight.compute_contact_clearance()["widening"] == 1.0
    wound = TwoStrandCrossingModel(spiral_angle_deg=400.0, tension1=10.0)
    assert wound.compute_contact_clearance()["widening"] > 1.0


@pytest.mark.slow
@pytest.mark.parametrize("angle", [90.0, 200.0])
def test_the_bead_physics_leaves_the_shape_where_it_is(angle):
    """Laid as the model draws them, round strands a diameter thick, then
    settled by braidpy.geometry.rope at one tension, fed from their bobbins, the top
    plate drawn up as the strands pull it down: apart and wrapped alike, the
    beads hardly move, and never press their cores together."""
    from braidpy.geometry.rope import relay, settle

    model = TwoStrandCrossingModel(
        disk_radius=1.8,
        radius1=0.5,
        radius2=0.5,
        flattening_ratio=1.0,
        crossing_length=8.0,
        spiral_angle_deg=angle,
    )
    yarns = []
    for k in (1, 2):
        points = np.array(
            [model.eval_disk_helix_position(k, t) for t in np.linspace(-1, 1, 400)]
        )
        points[:, 2] += model.crossing_length / 2
        yarns.append(relay(points.ravel().tolist(), 0.5))
    pull = sum(model.eval_strand(k, 1.0)["tangent"][2] for k in (1, 2))
    rest = settle(yarns, spacing=0.5, force=pull, feed=1.0, steps=40000, tolerance=1e-4)
    for laid, settled in zip(yarns, rest["yarns"]):
        moved = np.linalg.norm(
            np.reshape(laid, (-1, 3)) - np.reshape(settled, (-1, 3)), axis=1
        )
        assert moved.max() < 0.05
    assert rest["deepestEver"] == 0.0
