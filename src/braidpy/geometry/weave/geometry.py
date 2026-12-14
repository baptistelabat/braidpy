# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A weave's strands in space, lying on the mesh they cover.

Each strand passes through the middle of every edge it crosses, lifted off
the surface along the edge's normal — outwards where it goes over, inwards
where it goes under — and through the middle of each segment between, on
the surface.  Nothing is tightened: the surface carries the shape.
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from braidpy.geometry.parametric_braid import ParametricBraid
from braidpy.geometry.parametric_strand import ParametricStrand

from .mesh import Mesh
from .strands import Strand, trace

#: How far a strand is lifted off the surface where it crosses another, as
#: a fraction of the mesh's mean edge length: enough to see which is over.
LIFT = 0.08
#: Points a strand is drawn through between two of its points, smoothed.
SMOOTH_STEPS = 8


def strand_points(mesh: Mesh, strand: Strand, lift: float) -> np.ndarray:
    """The points a strand passes, in order; closed, its first again last.

    Args:
        mesh: The mesh.
        strand: One of its strands (:func:`~braidpy.geometry.weave.strands.trace`).
        lift: How far off the surface it crosses another, in the mesh's
            units.

    Returns:
        ``(m, 3)``.
    """
    at_edges = [
        mesh.midpoint(e)
        + (0.0 if over is None else (lift if over else -lift)) * mesh.edge_normal(e)
        for e, over in zip(strand.edges, strand.over)
    ]
    points: list[np.ndarray] = []
    nexts = strand.edges[1:] + (strand.edges[:1] if strand.closed else ())
    for here, e, next_edge in zip(at_edges, strand.edges, nexts):
        points.append(here)
        # The segment's middle, on the surface.
        points.append((mesh.midpoint(e) + mesh.midpoint(next_edge)) / 2)
    points.append(at_edges[0] if strand.closed else at_edges[-1])
    return np.array(points)


def strand_normals(mesh: Mesh, strand: Strand) -> np.ndarray:
    """The surface's normal at each point :func:`strand_points` gives: the
    edge's at an edge, the face's at a segment's middle.  A flat strand
    lies with its width across it, as a basket's splints do.

    Args:
        mesh: The mesh.
        strand: One of its strands.

    Returns:
        ``(m, 3)``, unit vectors, one per point.
    """
    normals: list[np.ndarray] = []
    for e, (f, _) in zip(strand.edges, strand.faces):
        normals += [mesh.edge_normal(e), mesh.face_normal(f)]
    last = strand.edges[0] if strand.closed else strand.edges[-1]
    normals.append(mesh.edge_normal(last))
    return np.array(normals)


def smoothed(points: np.ndarray, closed: bool, steps: int = SMOOTH_STEPS) -> np.ndarray:
    """A strand's points joined by a Catmull–Rom spline, which passes through
    every one of them: where it crosses another, it is as far off the
    surface as before.

    Args:
        points: ``(m, 3)``, as :func:`strand_points` gives them; closed, the
            first again last.
        closed: Whether the strand comes back to its start.
        steps: Points drawn between two of the strand's.

    Returns:
        ``(k, 3)``, the first again last if closed.
    """
    if closed:
        ring = points[:-1]
        before, after = np.roll(ring, 1, axis=0), np.roll(ring, -1, axis=0)
        beyond = np.roll(ring, -2, axis=0)
        here = ring
    else:
        padded = np.vstack(
            [2 * points[0] - points[1], points, 2 * points[-1] - points[-2]]
        )
        before, here, after, beyond = (
            padded[:-3],
            padded[1:-2],
            padded[2:-1],
            padded[3:],
        )
    t = np.arange(steps)[:, None, None] / steps
    curve = 0.5 * (
        2 * here
        + (after - before) * t
        + (2 * before - 5 * here + 4 * after - beyond) * t**2
        + (3 * here - before - 3 * after + beyond) * t**3
    )
    spans = curve.transpose(1, 0, 2).reshape(-1, 3)
    return np.vstack([spans, points[:1] if closed else points[-1:]])


def _along(points: np.ndarray) -> ParametricStrand:
    """A strand through points, ``t`` from 0 to 1 by length along them."""
    steps = np.linalg.norm(np.diff(points, axis=0), axis=1)
    reach = np.concatenate([[0.0], np.cumsum(steps)]) / steps.sum()

    def position(t: float) -> tuple[float, float, float]:
        x, y, z = (float(np.interp(t, reach, points[:, axis])) for axis in range(3))
        return x, y, z

    return ParametricStrand(position)


def weave(mesh: Mesh, lift: Optional[float] = None) -> ParametricBraid:
    """The braid a mesh weaves, one strip across each edge, plain woven
    (:func:`~braidpy.geometry.weave.strands.trace`), as strands in space — to draw,
    compare and describe as any :class:`ParametricBraid`.

    Args:
        mesh: The mesh.
        lift: How far off the surface a strand crosses another, in the
            mesh's units; :data:`LIFT` of the mean edge length if None.

    Returns:
        One strand per strand traced, in the order traced.
    """
    if lift is None:
        lift = LIFT * mesh.mean_edge_length()
    return ParametricBraid(
        [_along(smoothed(strand_points(mesh, s, lift), s.closed)) for s in trace(mesh)]
    )
