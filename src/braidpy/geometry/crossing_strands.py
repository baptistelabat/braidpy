# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Two strands crossing between two rotating disks.

Each strand is pinned to a bottom disk and a top disk, on opposite sides of
the axis, and the top disk is turned by ``spiral_angle_deg``.  At mid-height
the two straight lines between the pins are ``2 R_disk cos(Φ / 2)`` apart.
So the strands go through three regimes as the top disk turns:

- **Apart**: two straight skew lines that do not touch, until they first
  touch at mid-height, round, at their radii's sum ``r1 + r2``:

      Φ_round = 2 arccos((r1 + r2) / (2 R_disk)).

- **Pressing**: still straight, touching at mid-height and flattening there
  as the disk turns on, their centres ``2 R_disk cos(Φ / 2)`` apart, until
  they are as flat as they go, ``b1 + b2`` apart (``flattening_ratio``
  times their radii), at

      Φc = 2 arccos((b1 + b2) / (2 R_disk)).

- **Wrapped**: past ``Φc`` they wrap round each other, ``b1 + b2`` apart:
  a straight lead-in from each bottom pin, a double helix where they touch,
  and a straight lead-out to each top pin.  Seen from above, each straight
  run leaves the helix tangent to it; and the strand rises at one slope
  all along, so that it is smooth where they meet: the path of a taut
  thread wrapped round a cylinder.

The tensions decide who wraps round whom.  The helix turns round the centre
of tension, ``(T1 L1 + T2 L2) / (T1 + T2)`` where ``L1`` and ``L2`` are the
straight lines between the pins: on the axis for equal tensions, so a
symmetric double helix; on strand 1's straight line when ``T1 ≫ T2``, so
strand 1 stays straight and strand 2 goes round it.  Each strand's distance
from the axis, ``ρ1 + ρ2`` being the contact distance, is where the two
press on each other equally.  A helix of radius ``ρ`` and pitch ``2π c``
under tension ``T`` presses inwards ``T ρ / (ρ² + c²)`` a unit of its
length, and has ``√(ρ² + c²) / c`` of length a unit of height; touching
along the same heights, the two press equally a unit of height when

    T1 ρ1 / √(ρ1² + c²) = T2 ρ2 / √(ρ2² + c²),

``T sin α`` alike, ``α`` each helix's angle to the axis.  For a slender
helix, ``ρ1 / ρ2 = T2 / T1``.

What the model leaves out: the strands' stiffness, stretch and friction.
Only the ratio of the two tensions matters, not their size.
``crimp_factor`` scales the contact distances, round and flat, as a free
allowance; it stands for no physics of its own.  The strands are their
centrelines: flattened, they come closer, but their cross-section is not
carried on to :meth:`TwoStrandCrossingModel.to_parametric_strands`.

The shape is drawn, not solved for: straight lines and a helix joined end to
end.  It is then checked, every point of one strand against every point of
the other, and the helix widened until the strands come no closer than their
contact distance anywhere: where a straight run meets the helix, points at
different heights can come closer than at the same one
(:meth:`TwoStrandCrossingModel.compute_contact_clearance` says by how much
it was widened).

Laid as drawn, round strands a diameter thick, and settled by braidpy's bead
physics (:mod:`braidpy.geometry.rope`) at one tension, the beads stay within a
twentieth of a diameter of where they were laid, apart and wrapped
(``tests/test_crossing_strands.py``).
"""

from __future__ import annotations

import numpy as np

from braidpy.geometry.parametric_strand import ParametricStrand

__all__ = ["TwoStrandCrossingModel"]

# The model's defaults, in its one unit of length (millimetres, say): the
# pins on each disk so far from the axis, each strand's radius, and how
# thick strands flattened against each other are through the contact, of
# their radius.
DISK_RADIUS = 1.8
STRAND_RADIUS = 0.4
FLATTENING = 0.75
# The least tension a strand is given: the centre of tension, and each
# strand's share of the push off it, are fractions of the two tensions'
# sum, which must not be 0.
LEAST_TENSION = 0.01
# Strands sampled so many times each, every point of one against every
# point of the other: to settle the helix's width, and to say how close
# they come.
SETTLE_SAMPLES = 201
CLEARANCE_SAMPLES = 151
# The helix widened at most so many times before giving up; settled once
# the strands come within so much of their contact distance, of it; and
# each time widened a little more than the shortfall, by so much of it, so
# that it ends.
SETTLE_ATTEMPTS = 30
SETTLED = 1e-6
OVERSHOOT = 1e-4
# The strands penetrate when they come closer than their contact distance
# by more than so much of it.
PENETRATION = 0.01
# The helix's half-length, of the strand's, kept between these: never
# nothing, as just past the critical angle, where the helix would shrink to
# a point and the straight runs meet on it in a kink; and never the whole
# strand, so that a straight run is left to each pin.
SHORTEST_HELIX = 0.001
LONGEST_HELIX = 0.95
# Halvings of the bracket, from 0 to the contact distance, the two
# strands' share of it is found in: far finer than any sampling.
BALANCE_STEPS = 60


class TwoStrandCrossingModel:
    """Two strands crossing between two rotating disks; see the module.

    Lengths are in one unit throughout (millimetres, say), tensions in
    another (newtons); only the tensions' ratio matters.

    Args:
        disk_radius: Where the pins are on each disk: strand 1 at
            ``(+R, 0)``, strand 2 at ``(-R, 0)`` on the bottom disk.
        radius1: Strand 1's radius.
        radius2: Strand 2's radius.
        flattening_ratio: Thickness through the contact over the radius,
            pressed as flat as they go: 1 for strands that stay round.
        crossing_length: Height between the disks.
        spiral_angle_deg: How far the top disk is turned, in degrees: 0 for
            two parallel strands, 360 for a full turn of one round the other.
        tension1: Strand 1's tension; at least ``LEAST_TENSION``.
        tension2: Strand 2's tension; at least ``LEAST_TENSION``.
        crimp_factor: Scale on the contact distances, round and flat; 1 for
            strands that just touch.  A free allowance.

    Attributes:
        h_round: The strands' centres apart when they first touch, round.
        h0: Their centres apart pressed as flat as they go: where they are
            wrapped round each other.
        contact: Their contact distance at this turn of the disk: ``h_round``
            while apart, down to ``h0`` as they press, ``h0`` wrapped.
    """

    def __init__(
        self,
        disk_radius: float = DISK_RADIUS,
        radius1: float = STRAND_RADIUS,
        radius2: float = STRAND_RADIUS,
        flattening_ratio: float = FLATTENING,
        crossing_length: float = 6,
        spiral_angle_deg: float = 180,
        tension1: float = 1,
        tension2: float = 1,
        crimp_factor: float = 1,
    ):
        self.disk_radius = float(disk_radius)
        self.radius1 = float(radius1)
        self.radius2 = float(radius2)
        self.flattening_ratio = float(flattening_ratio)
        self.crossing_length = float(crossing_length)
        self.spiral_angle_deg = max(0.0, float(spiral_angle_deg))
        self.tension1 = max(LEAST_TENSION, float(tension1))
        self.tension2 = max(LEAST_TENSION, float(tension2))
        self.crimp_factor = float(crimp_factor)

        # Thickness of each strand through the contact, flattened; and the
        # distance their centres keep where they touch, round and flat.
        self.b1 = self.radius1 * self.flattening_ratio
        self.b2 = self.radius2 * self.flattening_ratio
        self.h_round = (self.radius1 + self.radius2) * self.crimp_factor
        self.h0 = (self.b1 + self.b2) * self.crimp_factor
        # The turns at which they first touch, round, and are pressed as flat
        # as they go; between, the straight lines' distance at mid-height,
        # which they keep while pressing.
        R2 = 2.0 * self.disk_radius
        Phi = np.radians(self.spiral_angle_deg)
        touch = 2.0 * np.arccos(min(1.0, self.h_round / R2))
        flat = 2.0 * np.arccos(min(1.0, self.h0 / R2))
        if Phi <= touch:
            self.contact = self.h_round
        elif Phi < flat:
            self.contact = float(R2 * np.cos(0.5 * Phi))
        else:
            self.contact = self.h0
        self._wrapped = bool(Phi > flat)

        # How much the helix is widened beyond its drawn width, so that the
        # strands keep their contact distance at every pair of heights, not
        # only at equal ones: found by _settle.
        self._widening = 1.0
        self._layout_for: float | None = None
        self._layout: dict = {}
        self._settle()

    def _settle(
        self, n_samples: int = SETTLE_SAMPLES, attempts: int = SETTLE_ATTEMPTS
    ) -> None:
        """Widen the helix until the strands come no closer than their
        contact distance, sampled ``n_samples`` times each: between the
        samples they may come a little closer still.  Apart or pressing,
        the strands are straight, and there is nothing to widen.

        Raises:
            ValueError: If ``attempts`` widenings were not enough.
        """
        if not self._wrapped:
            return
        for _ in range(attempts):
            nearest = float(
                self.compute_contact_clearance(n_samples)["min_centerline_distance"]
            )
            if nearest >= self.contact * (1 - SETTLED):
                return
            # A little more than the shortfall, so this ends.
            self._widening *= (self.contact / nearest) * (1 + OVERSHOOT)
        raise ValueError(
            f"The strands still come closer than {self.contact:g} after "
            f"{attempts} widenings of the helix."
        )

    def _shape(self) -> dict:
        """What every point of the strands is found from, worked out once
        for each widening: the pins, and, wrapped, the helix's axis, its
        turning, where it starts and ends, and each strand's share of the
        contact distance."""
        if self._layout_for == self._widening:
            return self._layout
        Lz = self.crossing_length
        R_disk = self.disk_radius
        Phi = np.radians(self.spiral_angle_deg)
        shape: dict = {
            # The pins: bottom disk at z = -Lz/2, top disk turned by Phi.
            "A": {
                1: np.array([R_disk, 0.0, -0.5 * Lz]),
                2: np.array([-R_disk, 0.0, -0.5 * Lz]),
            },
            "B": {
                1: np.array([R_disk * np.cos(Phi), R_disk * np.sin(Phi), 0.5 * Lz]),
                2: np.array([-R_disk * np.cos(Phi), -R_disk * np.sin(Phi), 0.5 * Lz]),
            },
        }
        if self._wrapped:
            # The distance between the strands where they touch, as drawn:
            # the contact distance, widened where they would otherwise pass
            # closer off level.
            h_eff = self.contact * self._widening
            Rh = 0.5 * h_eff
            # The critical angle, for the helix as drawn.
            Phic = 2.0 * np.arccos(min(1.0, max(0.0, Rh / R_disk)))
            # The helix, from -tc to tc, turning from Phic / 2 to
            # Phi - Phic / 2.  Seen from above, each straight run is
            # Rh tan(Phic / 2) long, tangent to the helix from its pin, and
            # the helix Rh (Phi - Phic): the height is shared in proportion,
            # so that the strand rises at one slope all along.
            extra = Phi - Phic
            tc = extra / (extra + (2.0 * np.tan(0.5 * Phic) or 1.0))
            tc = max(SHORTEST_HELIX, min(LONGEST_HELIX, tc))
            # Its pitch over 2 pi: height over angle turned (wrapped, it
            # turns: extra > 0).
            c = tc * Lz / extra
            share1 = self._share(h_eff, c)
            shape.update(
                h_eff=h_eff,
                tc=tc,
                theta_entry=0.5 * Phic,
                turning=extra / (2.0 * tc),
                # Strand 1 on the axis's one side, strand 2 on the other.
                offset={1: share1 * h_eff, 2: -(1.0 - share1) * h_eff},
                # The axis, through the centre of tension, as each strand's
                # share puts it: (alpha2 - alpha1) L1, L2 being -L1 in x and
                # y; straight, so its slope is constant.
                tilt=1.0 - 2.0 * share1,
            )
        self._layout_for, self._layout = self._widening, shape
        return shape

    def _share(self, h: float, c: float) -> float:
        """Strand 1's share of the contact distance ``h``, its distance from
        the helix's axis over ``h``: where the two press on each other
        equally a unit of height, ``T1 ρ1 / √(ρ1² + c²)`` and
        ``T2 ρ2 / √(ρ2² + c²)`` equal, ``ρ1 + ρ2 = h``, for a helix of
        pitch ``2π c`` (see the module).  Found by halving: the first grows
        with ``ρ1`` and the second shrinks, so they are equal once only."""
        t1, t2 = self.tension1, self.tension2
        if t1 == t2:
            return 0.5
        low, high = 0.0, h
        for _ in range(BALANCE_STEPS):
            rho1 = 0.5 * (low + high)
            rho2 = h - rho1
            if t1 * rho1 / np.hypot(rho1, c) < t2 * rho2 / np.hypot(rho2, c):
                low = rho1
            else:
                high = rho1
        return 0.5 * (low + high) / h

    def _curve(self, strand_idx: int, t: float) -> tuple[np.ndarray, ...]:
        """A strand's centre at ``t`` and its first three derivatives by
        ``t``, exactly: straight runs, and a helix round a straight axis."""
        if strand_idx not in (1, 2):
            raise ValueError("strand_idx is 1 or 2.")
        shape = self._shape()
        A, B = shape["A"][strand_idx], shape["B"][strand_idx]
        none = np.zeros(3)
        if not self._wrapped:
            # Apart, or pressing at mid-height: two straight skew lines.
            u = (t + 1.0) / 2.0
            return (1.0 - u) * A + u * B, 0.5 * (B - A), none, none
        tc = shape["tc"]
        if t < -tc:
            # Straight, from the bottom pin to where the helix begins.
            start = self._helix(shape, strand_idx, -tc)[0]
            s = (t + 1.0) / (1.0 - tc)
            return (1.0 - s) * A + s * start, (start - A) / (1.0 - tc), none, none
        if t > tc:
            # Straight, from where the helix ends to the top pin.
            end = self._helix(shape, strand_idx, tc)[0]
            s = (t - tc) / (1.0 - tc)
            return (1.0 - s) * end + s * B, (B - end) / (1.0 - tc), none, none
        return self._helix(shape, strand_idx, t)

    def _helix(self, shape: dict, strand_idx: int, t: float) -> tuple[np.ndarray, ...]:
        """On the helix at ``t``, and its derivatives: the axis, straight,
        plus the strand's offset off it, turning steadily."""
        Lz = self.crossing_length
        A1, B1 = shape["A"][1], shape["B"][1]
        u = (t + 1.0) / 2.0
        line = (1.0 - u) * A1 + u * B1
        k = shape["tilt"]
        axis = np.array([k * line[0], k * line[1], t * 0.5 * Lz])
        axis_slope = np.array(
            [0.5 * k * (B1 - A1)[0], 0.5 * k * (B1 - A1)[1], 0.5 * Lz]
        )
        w = shape["turning"]
        theta = shape["theta_entry"] + (t + shape["tc"]) * w
        r = shape["offset"][strand_idx]
        out = r * np.array([np.cos(theta), np.sin(theta), 0.0])
        out_slope = r * w * np.array([-np.sin(theta), np.cos(theta), 0.0])
        return axis + out, axis_slope + out_slope, -w * w * out, -w * w * out_slope

    def eval_disk_helix_position(self, strand_idx: int, t: float) -> np.ndarray:
        """Where a strand is, from its bottom pin, ``t = -1``, to its top pin,
        ``t = 1``.

        Args:
            strand_idx: 1 or 2.
            t: Along the strand, ``-1`` to ``1``, in proportion to height.

        Returns:
            Its centre, ``[x, y, z]``.
        """
        return self._curve(strand_idx, t)[0]

    def eval_strand(self, strand_idx: int, t: float) -> dict[str, np.ndarray | float]:
        """A strand's derivatives and frame at ``t``, exactly.

        Args:
            strand_idx: 1 or 2.
            t: Along the strand, ``-1`` to ``1``.  Where a straight run
                meets the helix, the helix's.

        Returns:
            ``pos``, ``vel``, ``acc``, ``jerk`` (by ``t``), ``speed``,
            ``curvature``, ``torsion``, the unit ``tangent``, ``normal``
            towards the other strand, square to the tangent, and
            ``binormal``.
        """
        t = max(-1.0, min(1.0, t))
        pos, vel, acc, jerk = self._curve(strand_idx, t)

        speed = float(np.linalg.norm(vel))
        v_cross_a = np.cross(vel, acc)
        cross_norm = float(np.linalg.norm(v_cross_a))
        curvature = cross_norm / speed**3 if speed > 1e-9 else 0.0
        torsion = (
            float(np.dot(v_cross_a, jerk)) / cross_norm**2
            if cross_norm > 1e-12
            else 0.0
        )

        tangent = vel / speed if speed > 1e-9 else np.array([0.0, 0.0, 1.0])
        towards = self.eval_disk_helix_position(3 - strand_idx, t) - pos
        normal = towards - np.dot(towards, tangent) * tangent
        if np.linalg.norm(normal) < 1e-6:
            up = np.array([0.0, 1.0, 0.0])
            normal = up - np.dot(up, tangent) * tangent
        normal = normal / np.linalg.norm(normal)
        binormal = np.cross(tangent, normal)

        return {
            "pos": pos,
            "vel": vel,
            "acc": acc,
            "jerk": jerk,
            "speed": speed,
            "curvature": curvature,
            "torsion": torsion,
            "tangent": tangent,
            "normal": normal,
            "binormal": binormal / np.linalg.norm(binormal),
        }

    def compute_contact_clearance(
        self, n_samples: int = CLEARANCE_SAMPLES
    ) -> dict[str, float | bool]:
        """How close the strands come: every sampled point of one against
        every sampled point of the other, as strands that wind round each
        other pass closest at different heights.

        Args:
            n_samples: Points along each strand.  A minimum over samples, so
                it comes down as they go up.

        Returns:
            ``min_centerline_distance`` and where, ``t1_at_min`` and
            ``t2_at_min``; ``contact_distance``, what they keep at this turn
            of the disk, and ``contact_separation_h0``, pressed flat;
            ``surface_gap``, the first less the contact distance;
            ``has_penetration``, whether they come closer than it by more
            than ``PENETRATION`` of it; and ``widening``, how much the helix
            was widened beyond its drawn width, 1 for not at all.
        """
        ts = np.linspace(-1.0, 1.0, n_samples)
        pts1 = np.array([self.eval_disk_helix_position(1, t) for t in ts])
        pts2 = np.array([self.eval_disk_helix_position(2, t) for t in ts])
        distances = np.linalg.norm(pts1[:, None, :] - pts2[None, :, :], axis=2)
        i, j = np.unravel_index(np.argmin(distances), distances.shape)
        nearest = float(distances[i, j])
        gap = nearest - self.contact
        return {
            "min_centerline_distance": nearest,
            "contact_distance": self.contact,
            "contact_separation_h0": self.h0,
            "surface_gap": gap,
            "has_penetration": gap < -PENETRATION * self.contact,
            "widening": self._widening,
            "t1_at_min": float(ts[i]),
            "t2_at_min": float(ts[j]),
        }

    def to_parametric_strands(self) -> list[ParametricStrand]:
        """The two strands as braidpy's
        :class:`~braidpy.geometry.parametric_strand.ParametricStrand`, over ``[0, 1]``
        from bottom to top, as :func:`~braidpy.geometry.parametric_strand.parametric_strands`
        gives a braid's.
        """

        def strand(k: int) -> ParametricStrand:
            return ParametricStrand(
                lambda s: tuple(self.eval_disk_helix_position(k, 2.0 * s - 1.0))
            )

        return [strand(1), strand(2)]
