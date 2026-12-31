# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The surface a weave lies on: a mesh of faces, consistently oriented.

The mesh is the truth: its edges are where strands cross, its faces where
they turn, its normals which side of the surface "over" is.  It is checked
once, when made, for what weaving over it needs — every edge between one
face and two, no face visiting a vertex twice, and the two faces of an
edge running along it in opposite directions, so that "over" means the
same side everywhere.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import reduce

import numpy as np

#: An edge, as the pair of its vertices' indices, the lower first.
Edge = tuple[int, int]


def edge(u: int, v: int) -> Edge:
    """The edge between two vertices, however they are given."""
    return (u, v) if u < v else (v, u)


@dataclass(frozen=True)
class Mesh:
    """Faces over vertices, as a weave lies on them.

    Args:
        vertices: ``(n, 3)``, the corners in space.
        faces: Each face's vertices in order round it, triangles, quads or
            any polygon; every face of the mesh going round the same way,
            so that their normals, by the right-hand rule, point to the
            same side of the surface.

    Raises:
        ValueError: If an edge borders more than two faces, a face visits a
            vertex twice or has fewer than three, or two faces of an edge
            run along it the same way: a mesh not oriented, or not one that
            can be.  The message names the edge or face.
    """

    vertices: np.ndarray
    faces: tuple[tuple[int, ...], ...]
    #: Each edge's faces, as (face, place of the edge in the face's loop),
    #: the face running along the edge from its lower vertex first.
    edge_faces: dict[Edge, tuple[tuple[int, int], ...]] = field(
        init=False, repr=False, compare=False
    )

    def __eq__(self, other: object) -> bool:
        # The dataclass's own would compare the vertices' ndarray with ==,
        # and die on its truth; the faces are tuples and compare plainly.
        if not isinstance(other, Mesh):
            return NotImplemented
        return self.vertices.tobytes() == other.vertices.tobytes() and (
            self.faces == other.faces
        )

    def __hash__(self) -> int:
        return hash((self.vertices.tobytes(), self.faces))

    def __post_init__(self) -> None:
        vertices = np.asarray(self.vertices, dtype=float)
        if vertices.ndim != 2 or vertices.shape[1] != 3:
            raise ValueError(f"Vertices are (n, 3), not {vertices.shape}.")
        object.__setattr__(self, "vertices", vertices)
        faces = tuple(tuple(int(v) for v in face) for face in self.faces)
        object.__setattr__(self, "faces", faces)
        found: dict[Edge, list[tuple[int, int, bool]]] = {}
        for f, loop in enumerate(faces):
            if len(loop) < 3 or len(set(loop)) != len(loop):
                raise ValueError(
                    f"Face {f} {loop}: at least three vertices, each once."
                )
            if not all(0 <= v < len(vertices) for v in loop):
                raise ValueError(f"Face {f} {loop}: a vertex the mesh does not have.")
            for k, u in enumerate(loop):
                v = loop[(k + 1) % len(loop)]
                found.setdefault(edge(u, v), []).append((f, k, u < v))
        edge_faces: dict[Edge, tuple[tuple[int, int], ...]] = {}
        for e, sides in sorted(found.items()):
            if len(sides) > 2:
                raise ValueError(
                    f"Edge {e} borders {len(sides)} faces, not one or two."
                )
            if len(sides) == 2 and sides[0][2] == sides[1][2]:
                raise ValueError(
                    f"Edge {e}: faces {sides[0][0]} and {sides[1][0]} run along it "
                    "the same way; the mesh is not oriented."
                )
            # The face running from the edge's lower vertex first.
            ordered = sorted(sides, key=lambda side: not side[2])
            edge_faces[e] = tuple((f, k) for f, k, _ in ordered)
        object.__setattr__(self, "edge_faces", edge_faces)

    @property
    def edges(self) -> list[Edge]:
        """Every edge, in order."""
        return list(self.edge_faces)

    def is_boundary(self, e: Edge) -> bool:
        """Whether the edge borders one face only."""
        return len(self.edge_faces[e]) == 1

    def face_edge(self, f: int, k: int) -> Edge:
        """The edge from a face's ``k``-th vertex to its next."""
        loop = self.faces[f]
        return edge(loop[k], loop[(k + 1) % len(loop)])

    def midpoint(self, e: Edge) -> np.ndarray:
        """The middle of an edge."""
        return (self.vertices[e[0]] + self.vertices[e[1]]) / 2

    def face_normal(self, f: int) -> np.ndarray:
        """A face's unit normal, by the right-hand rule round its loop
        (Newell's, so a face need not be flat)."""
        loop = self.vertices[list(self.faces[f])]
        following = np.roll(loop, -1, axis=0)
        normal = np.cross(loop, following).sum(axis=0)
        return normal / np.linalg.norm(normal)

    def edge_normal(self, e: Edge) -> np.ndarray:
        """The normal at an edge: its faces' normals averaged."""
        normal = reduce(np.add, (self.face_normal(f) for f, _ in self.edge_faces[e]))
        return normal / np.linalg.norm(normal)

    def mean_edge_length(self) -> float:
        """The edges' mean length, the mesh's own scale."""
        return float(
            np.mean(
                [
                    np.linalg.norm(self.vertices[u] - self.vertices[v])
                    for u, v in self.edges
                ]
            )
        )
