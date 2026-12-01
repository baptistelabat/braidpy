# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A weave drawn snug: each strand lying on the surface it covers, as a
yarn drawn taut over a rigid shape lies, and touching the strand it
crosses — where :func:`~braidpy.weave.geometry.weave` draws it loose.

A taut yarn on a rigid surface follows a geodesic: across a flat face, a
straight line.  So the snug shape needs no search — the weave's own trace
(:func:`~braidpy.weave.strands.trace`) already says every contact — and is
laid piece by piece, in order along each strand:

- **Across each face**, a straight run, its centre half a thickness off the
  face: lying on it.
- **Round each edge it crosses**, an arc about the edge, its normal
  sweeping from the one face's to the other's: hugging a convex edge, where
  smoothing would cut the corner; across a valley, the one point half a
  thickness from both faces.
- **At each crossing**, the strand under on the surface, the strand over a
  whole thickness higher, their centres a diameter apart: touching.  Off
  the crossing the strand over comes down round the one under it, on a
  circle about it, and lies on the face again beyond — a flat strand, past
  its half width first.

The pieces as laid meet at corners, which no yarn of any stiffness would:
so every strand is then relaxed.  Each point is drawn toward its
neighbours, across its own way only — the bending part of the draw, none
of it along the strand, so nothing slides or shrinks — and pressed back
out of the faces and off the strands under.  The rounds are the yarn's
bending stiffness, which the laid pieces lack: bends spread, and the
strand lifts a little off the face coming on to and off of what it
crosses, as a real yarn rises before an obstacle.  Where relaxation has
drawn two strands nearer than a diameter, they are pressed apart again.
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
#: Rounds of relaxation: how often each point is bent toward its
#: neighbours, then pressed back out of the faces and the strands under.
#: More rounds, rounder bends: the yarn's bending stiffness, which the laid
#: pieces lack, meeting round instead of at a corner.
RELAX_ROUNDS = 60
#: How far toward its neighbours' average a point goes each round.
RELAX_STEP = 0.35
#: A height this little over lying is on the face: nothing under it rides.
ON_FACE = 1e-9
#: Rounds between strands' being pressed apart: bending and seating keep
#: every strand to its own keeping, and the strands' clearing one another
#: is settled a few times over, not every round.
APART_EVERY = 5


def _bends_out(mesh: Mesh, e: Edge, before: int, after: int) -> bool:
    """Whether the surface turns away from the strand at edge ``e``, going
    from face ``before`` to face ``after``: a convex edge, to hug."""
    middle = mesh.midpoint(e)
    beyond = mesh.vertices[list(mesh.faces[after])].mean(axis=0)
    return float((beyond - middle) @ mesh.face_normal(before)) < 0


def _round_edge(
    mesh: Mesh, e: Edge, before: int, after: int, lying: float, above: float
) -> tuple[list[np.ndarray], list[np.ndarray], list, list, bool]:
    """The points, and normals, of a strand's centre crossing edge ``e``
    from face ``before`` to face ``after``: ``lying`` off the surface, and
    ``above`` further out — a thickness, over the strand crossing it there,
    or nothing, under it.  With each point's keeping: the faces it must
    stay outside of, or, round a convex edge, the edge itself, the strand
    bending about it.  Last, whether the crossing holds: where the strands
    over and under meet, at a flat edge or in a valley, relaxation must
    leave the two a diameter apart, as laid."""
    middle = mesh.midpoint(e)
    first, last = mesh.face_normal(before), mesh.face_normal(after)
    if float(first @ last) > 1 - FLAT:
        return (
            [middle + (lying + above) * first],
            [first],
            [((middle, first),)],
            [None],
            True,
        )
    if not _bends_out(mesh, e, before, after):
        # A valley: the strand under at the one point as far from both
        # faces, the one over on it, out along the valley's middle.
        bisector = (first + last) / np.linalg.norm(first + last)
        across = (first + last) / (1 + float(first @ last))
        return (
            [middle + lying * across + above * bisector],
            [bisector],
            [((middle, first), (middle, last))],
            [None],
            True,
        )
    points, normals = [], []
    for s in np.linspace(0.0, 1.0, ARC_STEPS + 1):
        normal = (1 - s) * first + s * last
        normal /= np.linalg.norm(normal)
        points.append(middle + (lying + above) * normal)
        normals.append(normal)
    # Round a convex edge the centre keeps ``lying`` (and, over a crossing,
    # a thickness more) from the edge itself: an arc about it.
    along = mesh.vertices[e[1]] - mesh.vertices[e[0]]
    along /= np.linalg.norm(along)
    keep = [(middle, along, lying + above)] * len(points)
    return points, normals, [()] * len(points), keep, False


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


def _other_edge(mesh: Mesh, f: int, e: Edge, toward: Edge) -> Edge:
    """The face's other edge beside ``e``: the way the strand crossing
    ``e`` the other goes, on to it."""
    loop = mesh.faces[f]
    k = next(k for k in range(len(loop)) if mesh.face_edge(f, k) == e)
    beside = {mesh.face_edge(f, k - 1), mesh.face_edge(f, (k + 1) % len(loop))}
    return (beside - {toward}).pop() if len(beside) == 2 else toward


def _slant(mesh: Mesh, f: int, e: Edge, toward: Edge) -> float:
    """The sine of the angle two strands cross at, at edge ``e`` in face
    ``f``: the one heading on to edge ``toward``, and the other, heading to
    the face's other edge beside ``e``."""
    other = _other_edge(mesh, f, e, toward)
    middle = mesh.midpoint(e)
    mine, theirs = mesh.midpoint(toward) - middle, mesh.midpoint(other) - middle
    sine = np.linalg.norm(np.cross(mine, theirs)) / (
        np.linalg.norm(mine) * np.linalg.norm(theirs)
    )
    return max(float(sine), LEAST_SLANT)


def _under(
    mesh: Mesh, f: int, e: Edge, toward: Edge, lying: float
) -> tuple[np.ndarray, np.ndarray]:
    """The strand crossed at edge ``e``, as the line of its centre on face
    ``f``: a point half a thickness off the face, and its heading across
    the face, for the strand over to keep a thickness clear of."""
    normal = mesh.face_normal(f)
    heading = mesh.midpoint(_other_edge(mesh, f, e, toward)) - mesh.midpoint(e)
    heading -= (heading @ normal) * normal
    return mesh.midpoint(e) + lying * normal, heading / np.linalg.norm(heading)


def _lay(
    mesh: Mesh, strand: Strand, thickness: float, width: float
) -> tuple[np.ndarray, np.ndarray, list, list, np.ndarray]:
    """One strand's snug shape laid piece by piece, unrelaxed: its points,
    the surface's normal at each, and, with each point, its keeping — the
    faces it must stay outside of and, where it rides, the strand under it —
    and which points are held: a crossing's arc, where the weave's over and
    under meet and relaxation must not move them apart."""
    lying = thickness / 2
    n = len(strand.edges)
    points: list[np.ndarray] = []
    normals: list[np.ndarray] = []
    planes: list = []
    tubes: list = []
    held: list[bool] = []

    def face_before(i: int) -> int | None:
        if i > 0 or strand.closed:
            return strand.faces[i - 1][0]
        return None

    def face_after(i: int) -> int | None:
        return strand.faces[i][0] if i < len(strand.faces) else None

    def at_edge(i: int) -> tuple[list, list, list, list, bool]:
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
            return (
                [middle + lying * normal + side * width / 2 * along_edge],
                [normal],
                [((middle, normal),)],
                [None],
                True,
            )
        return _round_edge(mesh, e, before, after, lying, reach - lying)

    arcs = [at_edge(i) for i in range(n)]
    for i in range(len(strand.faces)):
        arc_points, arc_normals, arc_planes, arc_tubes, arc_held = arcs[i]
        points += arc_points
        normals += arc_normals
        planes += arc_planes
        tubes += arc_tubes
        held += [arc_held] * len(arc_points)
        f = strand.faces[i][0]
        normal = mesh.face_normal(f)

        # From where it leaves this edge to where it reaches the next, both
        # clear of any wall rising beside the face.
        # Each end on the face through its own edge's middle, as a face that
        # is not quite flat has no one plane.
        here, there = strand.edges[i], strand.edges[(i + 1) % n]
        start = _foot(arc_points[-1], mesh.midpoint(here), normal)
        end = _foot(arcs[(i + 1) % n][0][0], mesh.midpoint(there), normal)
        run = float(np.linalg.norm(end - start))
        direction = (end - start) / run
        # Down off this crossing, along the face, up onto the next.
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
        under_here = _under(mesh, f, here, there, lying)
        under_there = _under(mesh, f, there, here, lying)
        # The ramps stop where the arcs onto the crossings begin, no lower:
        # into a valley the strand bends out in the air, off the face, and
        # down to the face it would dip and climb again.
        out_here = float((arc_points[-1] - mesh.midpoint(here)) @ normal)
        out_there = float((arcs[(i + 1) % n][0][0] - mesh.midpoint(there)) @ normal)
        leaving[:, 1] = np.minimum(leaving[:, 1], out_here)
        arriving[:, 1] = np.minimum(arriving[:, 1], out_there)
        # Between the ramps the strand runs straight on the face: points
        # along it, a thickness apart, for the relaxation to bend.
        profile = [(d, h, under_here) for d, h in leaving[1:]] + [
            (run - d, h, under_there) for d, h in arriving[::-1][:-1]
        ]
        gap = run - float(leaving[-1, 0]) - float(arriving[-1, 0])
        steps = int(np.ceil(gap / thickness))
        profile += [
            (float(leaving[-1, 0]) + gap * k / steps, float(leaving[-1, 1]), under_here)
            for k in range(1, steps)
        ]
        profile.sort(key=lambda piece: piece[0])
        for d, h, under in profile:
            points.append(start + d * direction + h * normal)
            normals.append(normal)
            planes.append(((mesh.midpoint(here), normal),))
            tubes.append(None if h <= lying + ON_FACE else (*under, thickness))
            held.append(False)
    if strand.closed:
        points.append(points[0])
        normals.append(normals[0])
        planes.append(planes[0])
        tubes.append(tubes[0])
        held.append(held[0])
    else:
        points += arcs[-1][0]
        normals += arcs[-1][1]
        planes += arcs[-1][2]
        tubes += arcs[-1][3]
        held += [arcs[-1][4]] * len(arcs[-1][0])
    return np.array(points), np.array(normals), planes, tubes, np.array(held)


def _keepings(
    planes: list, tubes: list, m: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Every point's keeping, as arrays: the faces each must stay outside
    of, half a thickness off; and the strand each rides over, a thickness
    from its centre, or, round a convex edge, the edge itself."""
    anchors = np.zeros((m, 2, 3))
    walls = np.zeros((m, 2, 3))
    walled = np.zeros((m, 2), dtype=bool)
    for i, pairs in enumerate(planes):
        for k, (at, out) in enumerate(pairs):
            anchors[i, k], walls[i, k], walled[i, k] = at, out, True
    centers = np.zeros((m, 3))
    headings = np.zeros((m, 3))
    radii = np.zeros(m)
    for i, tube in enumerate(tubes):
        if tube is not None:
            centers[i], headings[i], radii[i] = tube
    return anchors, walls, walled, centers, headings, radii


def _bend(body: np.ndarray, closed: bool, held: np.ndarray) -> None:
    """Draw each point toward its neighbours' average, across its own way
    only — the bending part of the draw, none of it along the strand, for a
    yarn's bending stiffness shortens no yarn, and no strand slides along
    itself.  In place; points held (an open strand's rim, a crossing's arc)
    are not drawn: the crossing stays where the weave put it."""
    if closed:
        drawn = (np.roll(body, 1, axis=0) + np.roll(body, -1, axis=0)) / 2
        tangent = np.roll(body, -1, axis=0) - np.roll(body, 1, axis=0)
    else:
        drawn = body.copy()
        drawn[1:-1] = (body[:-2] + body[2:]) / 2
        tangent = np.zeros_like(body)
        tangent[1:-1] = body[2:] - body[:-2]
    tangent /= np.maximum(np.linalg.norm(tangent, axis=1), 1e-300)[:, None]
    step = RELAX_STEP * (drawn - body)
    step -= (np.einsum("mc,mc->m", step, tangent))[:, None] * tangent
    step[held] = 0.0
    body += step


def _seat(
    body: np.ndarray,
    anchors: np.ndarray,
    walls: np.ndarray,
    walled: np.ndarray,
    centers: np.ndarray,
    headings: np.ndarray,
    radii: np.ndarray,
    lying: float,
    held: np.ndarray,
) -> None:
    """Press the points back out of every face they must stay outside of,
    and off the strand each rides over, the faces last, so no point ends
    within them.  In place; points held stay put."""
    free = ~held
    for _ in range(2):
        off = np.einsum("mkc,mkc->mk", body[:, None] - anchors, walls)
        low = walled & (off < lying)
        body += (free & (low.any(axis=1)))[:, None] * (
            (low * (lying - off))[..., None] * walls
        ).sum(axis=1)
        rel = body - centers
        along = np.einsum("mc,mc->m", rel, headings)
        aside = rel - along[:, None] * headings
        far = np.linalg.norm(aside, axis=1)
        short = np.linalg.norm(headings, axis=1) > 0
        short &= far < radii
        aside = aside / np.maximum(far, 1e-300)[:, None]
        body += (free & short)[:, None] * ((short * (radii - far))[:, None] * aside)
    off = np.einsum("mkc,mkc->mk", body[:, None] - anchors, walls)
    low = walled & (off < lying)
    body += (free & (low.any(axis=1)))[:, None] * (
        (low * (lying - off))[..., None] * walls
    ).sum(axis=1)


def _apart(a: np.ndarray, b: np.ndarray, diameter: float, held_a, held_b) -> None:
    """Press two relaxed strands apart where relaxation has drawn them
    nearer than a diameter: each point of the one, from the point of the
    other nearest it, both giving way alike — unless held, as an open
    strand's rim points are, where the other gives way alone.  In place."""
    diff = a[:, None, :] - b[None, :, :]
    far = np.sqrt(np.einsum("mnc,mnc->mn", diff, diff))
    near = far < diameter
    if held_a is not None:
        near[held_a] = False
    if held_b is not None:
        near[:, held_b] = False
    if not near.any():
        return
    k = far.argmin(axis=1)
    rows = np.flatnonzero(near.any(axis=1))
    unit = diff[rows, k[rows]] / np.maximum(far[rows, k[rows]], 1e-300)[:, None]
    share = ((diameter - far[rows, k[rows]]) / 2)[:, None]
    a[rows] += share * unit
    np.add.at(b, k[rows], -share * unit)


def _relax(
    points: np.ndarray,
    planes: list,
    tubes: list,
    closed: bool,
    lying: float,
    rounds: int,
    held: np.ndarray,
) -> np.ndarray:
    """A strand's points relaxed, alone: bent toward their neighbours and
    pressed back out of the faces and the strand it crosses, ``rounds``
    times over."""
    body = points[:-1] if closed else points
    held = held[:-1] if closed else held
    keep = _keepings(
        planes[:-1] if closed else planes, tubes[:-1] if closed else tubes, len(body)
    )
    for _ in range(rounds):
        _bend(body, closed, held)
        _seat(body, *keep, lying, held)
    return np.vstack([body, body[:1]]) if closed else body


def _relaxed_normals(points: np.ndarray, planes: list, tubes: list, lying: float):
    """The surface's normal at each relaxed point: of the face, edge or
    strand under it that the point lies closest to — between two faces
    where it lies on their crease, as at a valley."""
    normals = np.zeros_like(points)
    for i, (pairs, tube) in enumerate(zip(planes, tubes)):
        near = [((points[i] - at) @ out - lying, out) for at, out in pairs]
        if tube is not None:
            center, heading, radius = tube
            rel = points[i] - center
            aside = rel - (rel @ heading) * heading
            far = np.linalg.norm(aside)
            if far > 1e-9:
                near.append((far - radius, aside / far))
        near.sort(key=lambda found: found[0])
        normals[i] = near[0][1]
        # As near one face as the other: on their crease, between them.
        tight = [out for margin, out in near[:2] if margin < near[0][0] + 1e-6]
        if len(tight) == 2:
            between = tight[0] + tight[1]
            normals[i] = between / np.linalg.norm(between)
    return normals


def _kept(drawn: np.ndarray) -> np.ndarray:
    """Which points to keep: where an arc and a run meet at one point, it
    once."""
    return np.concatenate(
        [[True], np.linalg.norm(np.diff(drawn, axis=0), axis=1) > FLAT]
    )


def snug_strand(
    mesh: Mesh,
    strand: Strand,
    thickness: float,
    width: Optional[float] = None,
    rounds: int = RELAX_ROUNDS,
) -> tuple[np.ndarray, np.ndarray]:
    """One strand drawn snug: its centre's points along it, and the
    surface's normal at each, the way its thickness lies.

    Args:
        mesh: The mesh it covers.
        strand: One of the mesh's strands (:func:`~braidpy.weave.strands.trace`).
        thickness: The strand's thickness, in the mesh's units: across the
            surface.
        width: Its width, along the surface, in the mesh's units; as thick
            as it is if None, a round yarn.
        rounds: How many rounds to relax the laid pieces over: the yarn's
            bending stiffness, rounding where they meet.  0 lays them and
            leaves the corners.

    Returns:
        ``(m, 3)`` points and ``(m, 3)`` unit normals; closed, the first
        point again last.
    """
    width = thickness if width is None else width
    lying = thickness / 2
    points, normals, planes, tubes, held = _lay(mesh, strand, thickness, width)
    if rounds:
        drawn = _relax(points, planes, tubes, strand.closed, lying, rounds, held)
        laid = _relaxed_normals(drawn, planes, tubes, lying)
    else:
        drawn, laid = points, normals
    kept = _kept(drawn)
    return drawn[kept], laid[kept]


def snug_weave(
    mesh: Mesh, thickness: float, width: Optional[float] = None
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Every strand of a mesh's weave drawn snug (:func:`snug_strand`), in
    the order :func:`~braidpy.weave.strands.trace` gives them, and relaxed
    together: where relaxation draws two strands nearer than a diameter,
    they are pressed apart, an open strand's rim ends staying put.

    Args:
        mesh: The mesh.
        thickness: The strands' thickness, in the mesh's units.
        width: Their width, in the mesh's units; as thick if None.

    Returns:
        Per strand, its points and normals.
    """
    width = thickness if width is None else width
    lying = thickness / 2
    strands = trace(mesh)
    laid = [_lay(mesh, s, thickness, width) for s in strands]
    bodies, keeps, rims = [], [], []
    for (points, _normals, planes, tubes, held), s in zip(laid, strands):
        body = points[:-1] if s.closed else points
        bodies.append(body)
        keeps.append(
            _keepings(
                planes[:-1] if s.closed else planes,
                tubes[:-1] if s.closed else tubes,
                len(body),
            )
        )
        rims.append(held[:-1] if s.closed else held)
    for round in range(RELAX_ROUNDS):
        for body, keep, rim, s in zip(bodies, keeps, rims, strands):
            _bend(body, s.closed, rim)
            _seat(body, *keep, lying, rim)
        if round % APART_EVERY == APART_EVERY - 1 or round == RELAX_ROUNDS - 1:
            boxes = [(body.min(axis=0), body.max(axis=0)) for body in bodies]
            for i in range(len(bodies)):
                for j in range(i + 1, len(bodies)):
                    # Strands whose bounds, a diameter out, do not meet
                    # cannot be nearer than a diameter anywhere.
                    low_i, high_i = boxes[i]
                    low_j, high_j = boxes[j]
                    if np.any(low_i - thickness > high_j) or np.any(
                        low_j - thickness > high_i
                    ):
                        continue
                    _apart(bodies[i], bodies[j], thickness, rims[i], rims[j])
        for body, keep, rim in zip(bodies, keeps, rims):
            _seat(body, *keep, lying, rim)
    drawn = []
    for body, (points, _normals, planes, tubes, _held), s in zip(bodies, laid, strands):
        full = np.vstack([body, body[:1]]) if s.closed else body
        along = _relaxed_normals(full, planes, tubes, lying)
        kept = _kept(full)
        drawn.append((full[kept], along[kept]))
    return drawn
