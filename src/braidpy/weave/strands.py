# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The strands a mesh weaves: one strip across every edge, plain woven.

Each face holds one segment at each of its corners, from the middle of the
edge before the corner to the middle of the edge after it.  At the middle
of an edge between two faces, four segments meet and two strands cross: each
goes straight on, from the segment at one end of the edge in one face to the
segment at the other end in the other — a zigzag, turning one way in a face
and the other way in the next.  These are the mesh's Petrie zigzags; a cube
weaves four strands, a tetrahedron three.  At an edge with one face, the two
segments there end two strands.

Which strand goes over is decided at each edge, with no search: the faces
run along the edge in opposite directions, and the strand through the
corners at which each face's run starts goes over, the other under.  Along a
strand the two alternate — over, under, over — on any oriented mesh: a plain
weave.  "Over" is on the side the faces' normals point to.
"""

from __future__ import annotations

from dataclasses import dataclass

from .mesh import Edge, Mesh

# A segment: (face, corner), the corner the place of its vertex in the
# face's loop.  Its two ends: at the edge before the corner (0) and the edge
# after it (1).
Segment = tuple[int, int]
End = tuple[Segment, int]


@dataclass(frozen=True)
class Strand:
    """One strand of a weave.

    Args:
        edges: The middles of edges it passes, in order.  An open strand
            starts and ends at an edge with one face; a closed one comes
            back to its first after its last.
        over: For each edge, True where it passes over the other strand
            there, False under, None at an open strand's two ends.
        faces: The segment it follows between each edge and the next — and,
            closed, from its last back to its first — as ``(face, corner)``.
        closed: Whether it comes back to its start.
    """

    edges: tuple[Edge, ...]
    over: tuple[bool | None, ...]
    faces: tuple[Segment, ...]
    closed: bool


def _links(mesh: Mesh) -> dict[End, tuple[End, Edge, bool]]:
    """Where a strand goes on from each segment's end: the other face's
    segment it carries on along, the edge between, and whether it passes
    over there.  An end with none is at an edge with one face."""
    links: dict[End, tuple[End, Edge, bool]] = {}
    for e, sides in mesh.edge_faces.items():
        if len(sides) < 2:
            continue
        (fa, ka), (fb, kb) = sides
        na, nb = len(mesh.faces[fa]), len(mesh.faces[fb])
        # Through the corners each face starts its run along the edge at:
        # over.  Through the corners each ends it at: under.
        first = ((fa, ka), 1), ((fb, kb), 1)
        second = ((fa, (ka + 1) % na), 0), ((fb, (kb + 1) % nb), 0)
        for (one, other), over in ((first, True), (second, False)):
            links[one] = (other, e, over)
            links[other] = (one, e, over)
    return links


def _edge_at(mesh: Mesh, end: End) -> Edge:
    (f, k), side = end
    return mesh.face_edge(f, (k - 1 + side) % len(mesh.faces[f]))


def trace(mesh: Mesh) -> list[Strand]:
    """The strands woven over a mesh, one strip across each edge.

    Deterministic: open strands first, from the edges with one face in
    order, then closed ones, from the segment of the lowest face and corner.

    Args:
        mesh: The mesh.

    Returns:
        The strands.  Every segment is followed by exactly one strand, once;
        every edge between two faces is passed twice, once over and once
        under, and an edge with one face ends two strands.
    """
    links = _links(mesh)
    used: set[Segment] = set()
    strands: list[Strand] = []

    def follow(start: End, closed: bool) -> Strand:
        edges: list[Edge] = [] if closed else [_edge_at(mesh, start)]
        over: list[bool | None] = [] if closed else [None]
        faces: list[Segment] = []
        end = start
        while True:
            segment, side = end
            used.add(segment)
            faces.append(segment)
            leaving = (segment, 1 - side)
            if leaving not in links:
                edges.append(_edge_at(mesh, leaving))
                over.append(None)
                return Strand(tuple(edges), tuple(over), tuple(faces), False)
            end, e, passes_over = links[leaving]
            edges.append(e)
            over.append(passes_over)
            if end[0] == start[0]:
                # The first segment lies between the last edge and the first.
                faces = faces[1:] + faces[:1]
                return Strand(tuple(edges), tuple(over), tuple(faces), True)

    segments = [(f, k) for f, loop in enumerate(mesh.faces) for k in range(len(loop))]
    free = sorted(
        (
            (segment, side)
            for segment in segments
            for side in (0, 1)
            if (segment, side) not in links
        ),
        key=lambda end: (_edge_at(mesh, end), end),
    )
    for end in free:
        if end[0] not in used:
            strands.append(follow(end, closed=False))
    for segment in segments:
        if segment not in used:
            strands.append(follow((segment, 0), closed=True))
    return strands
