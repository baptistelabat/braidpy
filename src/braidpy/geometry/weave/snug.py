# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A weave drawn snug: each strand lying on the surface it covers, as a
yarn drawn taut over a rigid shape lies, and touching the strand it
crosses — where :func:`~braidpy.geometry.weave.geometry.weave` draws it loose.

A taut yarn on a rigid surface follows a geodesic: across a flat face, a
straight line.  So the snug shape needs no search and no iteration — the
weave's own trace (:func:`~braidpy.geometry.weave.strands.trace`) already says every
contact — and is laid piece by piece, in order along each strand:

- **Across each face**, a straight run, its centre half a diameter off the
  face: lying on it.
- **Round each edge it crosses**, an arc about the edge, its normal
  sweeping from the one face's to the other's: hugging a convex edge, where
  smoothing would cut the corner; across a valley, the one point half a
  diameter from both faces.
- **At each crossing**, the strand under on the surface, the strand over a
  whole thickness higher, their centres a diameter apart: touching.  Off
  the crossing the strand over comes down round the one under it, on a
  circle about it, and lies on the face again beyond — a flat strand, past
  its half width first.
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from .mesh import Edge, Mesh
from .strands import Strand, trace

#: Points round an edge's arc, where a strand bends from one face onto the
#: next.
ARC_STEPS = 6
#: Points down each side of a crossing, where the strand over comes down
#: round the one under it onto the face.
RAMP_STEPS = 6
#: Faces whose normals are this close are one plane: the edge between them
#: is no bend.
FLAT = 1e-9
#: The least sine of a crossing's angle the strand over is let climb for:
#: strands crossing nearly along each other would climb without end.
LEAST_SLANT = 0.3


def _bends_out(mesh: Mesh, e: Edge, before: int, after: int) -> bool:
    """Whether the surface turns away from the strand at edge ``e``, going
    from face ``before`` to face ``after``: a convex edge, to hug."""
    middle = mesh.midpoint(e)
    beyond = mesh.vertices[list(mesh.faces[after])].mean(axis=0)
    return float((beyond - middle) @ mesh.face_normal(before)) < 0


def _round_edge(
    mesh: Mesh, e: Edge, before: int, after: int, lying: float, above: float
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """The points (and normals) of a strand's centre crossing edge ``e``
    from face ``before`` to face ``after``: ``lying`` off the surface, and
    ``above`` further out — a thickness, over the strand crossing it there,
    or nothing, under it."""
    middle = mesh.midpoint(e)
    first, last = mesh.face_normal(before), mesh.face_normal(after)
    if float(first @ last) > 1 - FLAT:
        return [middle + (lying + above) * first], [first]
    if not _bends_out(mesh, e, before, after):
        # A valley: the strand under at the one point as far from both
        # faces, the one over on it, out along the valley's middle.
        bisector = (first + last) / np.linalg.norm(first + last)
        across = (first + last) / (1 + float(first @ last))
        return [middle + lying * across + above * bisector], [bisector]
    points, normals = [], []
    for s in np.linspace(0.0, 1.0, ARC_STEPS + 1):
        normal = (1 - s) * first + s * last
        normal /= np.linalg.norm(normal)
        points.append(middle + (lying + above) * normal)
        normals.append(normal)
    return points, normals


def _foot(point: np.ndarray, on_face: np.ndarray, normal: np.ndarray) -> np.ndarray:
    """Where a point is over a plane (through ``on_face``, facing
    ``normal``), on it."""
    return point - float((point - on_face) @ normal) * normal


def _ramp(
    room: float, over: bool, thickness: float, width: float, slant: float
) -> np.ndarray:
    """A strand leaving a crossing, as (distance along the face, height off
    it), ``(k, 2)``.  The strand under lies on the face, half its thickness
    off it; the one over keeps a thickness higher past the under strand's
    half width, then comes down round its edge, on a circle of one
    thickness, onto the face.  Crossing it at an angle whose sine is
    ``slant``, it goes ``1 / slant`` as far along itself to be as far from
    the one under; within ``room``, as much of the run as it may take,
    squeezed if there is less."""
    lying = thickness / 2
    if not over:
        return np.array([[0.0, lying]])
    plateau = max(0.0, (width - thickness) / 2)
    angles = np.linspace(0.0, np.pi / 2, RAMP_STEPS + 1)
    along = (plateau + thickness * np.sin(angles)) / slant
    up = thickness * np.cos(angles)
    if plateau > 0:
        along = np.concatenate([[0.0], along])
        up = np.concatenate([[thickness], up])
    return np.column_stack([along * min(1.0, room / along[-1]), lying + up])


def _slant(mesh: Mesh, f: int, e: Edge, toward: Edge) -> float:
    """The sine of the angle two strands cross at, at edge ``e`` in face
    ``f``: the one heading on to edge ``toward``, and the other, heading to
    the face's other edge beside ``e``."""
    loop = mesh.faces[f]
    k = next(k for k in range(len(loop)) if mesh.face_edge(f, k) == e)
    beside = {mesh.face_edge(f, k - 1), mesh.face_edge(f, (k + 1) % len(loop))}
    other = (beside - {toward}).pop() if len(beside) == 2 else toward
    middle = mesh.midpoint(e)
    mine, theirs = mesh.midpoint(toward) - middle, mesh.midpoint(other) - middle
    sine = np.linalg.norm(np.cross(mine, theirs)) / (
        np.linalg.norm(mine) * np.linalg.norm(theirs)
    )
    return max(float(sine), LEAST_SLANT)


def snug_strand(
    mesh: Mesh, strand: Strand, thickness: float, width: Optional[float] = None
) -> tuple[np.ndarray, np.ndarray]:
    """One strand drawn snug: its centre's points along it, and the
    surface's normal at each, the way its thickness lies.

    Args:
        mesh: The mesh it covers.
        strand: One of the mesh's strands (:func:`~braidpy.geometry.weave.strands.trace`).
        thickness: The strand's thickness, in the mesh's units: across the
            surface.
        width: Its width, along the surface, in the mesh's units; as thick
            as it is if None, a round yarn.

    Returns:
        ``(m, 3)`` points and ``(m, 3)`` unit normals; closed, the first
        point again last.
    """
    width = thickness if width is None else width
    lying = thickness / 2
    n = len(strand.edges)
    points: list[np.ndarray] = []
    normals: list[np.ndarray] = []

    def face_before(i: int) -> int | None:
        if i > 0 or strand.closed:
            return strand.faces[i - 1][0]
        return None

    def face_after(i: int) -> int | None:
        return strand.faces[i][0] if i < len(strand.faces) else None

    def at_edge(i: int) -> tuple[list[np.ndarray], list[np.ndarray]]:
        e = strand.edges[i]
        before, after = face_before(i), face_after(i)
        reach = lying + (thickness if strand.over[i] else 0.0)
        if before is None or after is None:
            # At a rim, two strands end at each edge: side by side along it,
            # each on the side it heads off to.
            face = after if before is None else before
            assert face is not None
            normal = mesh.face_normal(face)
            middle = mesh.midpoint(e)
            along_edge = mesh.vertices[e[1]] - mesh.vertices[e[0]]
            along_edge /= np.linalg.norm(along_edge)
            neighbor = strand.edges[1] if before is None else strand.edges[-2]
            side = np.sign(float((mesh.midpoint(neighbor) - middle) @ along_edge))
            return [middle + lying * normal + side * width / 2 * along_edge], [normal]
        return _round_edge(mesh, e, before, after, lying, reach - lying)

    arcs = [at_edge(i) for i in range(n)]
    for i in range(len(strand.faces)):
        arc_points, arc_normals = arcs[i]
        points += arc_points
        normals += arc_normals
        f = strand.faces[i][0]
        normal = mesh.face_normal(f)

        # From where it leaves this edge to where it reaches the next, both
        # clear of any wall rising beside the face.
        # Each end on the face through its own edge's middle, as a face that
        # is not quite flat has no one plane.
        start = _foot(arc_points[-1], mesh.midpoint(strand.edges[i]), normal)
        end = _foot(
            arcs[(i + 1) % n][0][0], mesh.midpoint(strand.edges[(i + 1) % n]), normal
        )
        run = float(np.linalg.norm(end - start))
        direction = (end - start) / run
        # Down off this crossing, along the face, up onto the next.
        here, there = strand.edges[i], strand.edges[(i + 1) % n]
        leaving = _ramp(
            run / 2,
            bool(strand.over[i]),
            thickness,
            width,
            _slant(mesh, f, here, there),
        )
        arriving = _ramp(
            run / 2,
            bool(strand.over[(i + 1) % n]),
            thickness,
            width,
            _slant(mesh, f, there, here),
        )
        profile = [(d, h) for d, h in leaving[1:]] + [
            (run - d, h) for d, h in arriving[::-1][:-1]
        ]
        for d, h in profile:
            points.append(start + d * direction + h * normal)
            normals.append(normal)
    if strand.closed:
        points.append(points[0])
        normals.append(normals[0])
    else:
        points += arcs[-1][0]
        normals += arcs[-1][1]
    # Where an arc and a run meet at one point, it once.
    drawn = np.array(points)
    kept = np.concatenate(
        [[True], np.linalg.norm(np.diff(drawn, axis=0), axis=1) > FLAT]
    )
    return drawn[kept], np.array(normals)[kept]


def snug_weave(
    mesh: Mesh, thickness: float, width: Optional[float] = None
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Every strand of a mesh's weave drawn snug (:func:`snug_strand`), in
    the order :func:`~braidpy.geometry.weave.strands.trace` gives them.

    Args:
        mesh: The mesh.
        thickness: The strands' thickness, in the mesh's units.
        width: Their width, in the mesh's units; as thick if None.

    Returns:
        Per strand, its points and normals.
    """
    return [snug_strand(mesh, s, thickness, width) for s in trace(mesh)]
