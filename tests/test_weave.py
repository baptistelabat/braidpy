# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braids woven over a mesh: braidpy.weave, checked as
docs/source/mesh_braids.md says to know it worked."""

import itertools

import numpy as np
import pytest
from weave_ring_word import tube_ring_word

from braidpy import Braid
from braidpy.annulus_braid import cored_word
from braidpy.weave import Mesh, trace, weave
from braidpy.weave.examples import cube, quad_cylinder, tetrahedron
from braidpy.weave.geometry import strand_points

MESHES = {
    "tetrahedron": tetrahedron(),
    "cube": cube(),
    "tube": quad_cylinder(5, 3),
}


@pytest.mark.parametrize("name", MESHES)
def test_every_edge_is_crossed_as_counted(name):
    """One strip across each edge: an edge between two faces is passed twice,
    once over and once under; an edge with one face ends two strands."""
    mesh = MESHES[name]
    passes: dict = {}
    for strand in trace(mesh):
        for e, over in zip(strand.edges, strand.over):
            passes.setdefault(e, []).append(over)
    assert set(passes) == set(mesh.edges)
    for e, overs in passes.items():
        expected = [None, None] if mesh.is_boundary(e) else [False, True]
        assert sorted(overs, key=str) == expected, e


@pytest.mark.parametrize("name", MESHES)
def test_strands_close_or_end_at_the_rim_and_alternate(name):
    """Every segment is followed once; a strand closes or runs rim to rim,
    and goes over and under in turn all along, round a closed one too."""
    mesh = MESHES[name]
    strands = trace(mesh)
    followed = [segment for s in strands for segment in s.faces]
    assert sorted(followed) == sorted(
        (f, k) for f, loop in enumerate(mesh.faces) for k in range(len(loop))
    )
    for s in strands:
        overs = [over for over in s.over if over is not None]
        assert all(a != b for a, b in itertools.pairwise(overs))
        if s.closed:
            assert overs[0] != overs[-1]
        else:
            assert mesh.is_boundary(s.edges[0]) and mesh.is_boundary(s.edges[-1])


def test_two_runs_are_the_same_weave():
    mesh = cube()
    assert trace(mesh) == trace(cube())
    first, second = weave(mesh), weave(cube())
    for a, b in zip(first.strands, second.strands):
        assert np.allclose(np.array(a.sample(50)), np.array(b.sample(50)))


def test_the_solids_weave_their_petrie_zigzags():
    """A tetrahedron weaves three closed strands, each passing four edges; a
    cube four, each six: their Petrie polygons."""
    assert [(len(s.edges), s.closed) for s in trace(tetrahedron())] == [(4, True)] * 3
    assert [(len(s.edges), s.closed) for s in trace(cube())] == [(6, True)] * 4


def test_a_woven_tube_is_the_diamond_braid_laid_by_hand():
    """A tube of quads, ``n`` round, weaves ``2n`` strands rim to rim, and
    read round its axis it is the diamond braid as one would write it: every
    other neighbouring pair crossing at each level, the other pairs at the
    next, each strand over one, under one."""
    n, rows = 4, 6
    moves, n_strands = tube_ring_word(quad_cylinder(n, rows))
    assert n_strands == 2 * n
    evens = list(range(2, 2 * n + 1, 2))
    odds = [-k for k in range(1, 2 * n, 2)]
    # A level at each row's middle and at each rim between rows.
    by_hand = (evens + odds) * (rows - 1) + evens
    assert moves == by_hand
    braid = Braid(tuple(cored_word(moves, n_strands)), n_strands + 1)
    assert braid == Braid(tuple(cored_word(by_hand, n_strands)), n_strands + 1)


def test_a_strand_over_another_lies_outside_it():
    """Where two strands cross, the one over is lifted off the surface along
    the normal, the one under as far the other way."""
    mesh, lift = cube(), 0.05
    at: dict = {}
    for s in trace(mesh):
        points = strand_points(mesh, s, lift)
        for i, (e, over) in enumerate(zip(s.edges, s.over)):
            at.setdefault(e, {})[over] = points[2 * i]
    for e, both in at.items():
        assert np.allclose(both[True] - both[False], 2 * lift * mesh.edge_normal(e))


def test_a_mesh_that_cannot_be_woven_over_says_why():
    vertices = cube().vertices
    flipped = list(cube().faces)
    flipped[0] = tuple(reversed(flipped[0]))
    with pytest.raises(ValueError, match="not oriented"):
        Mesh(vertices, flipped)
    fin = [(0, 1, 2), (1, 0, 3), (0, 1, 4)]
    with pytest.raises(ValueError, match="borders 3 faces"):
        Mesh(np.eye(5, 3), fin)
    with pytest.raises(ValueError, match="each once"):
        Mesh(np.eye(4, 3), [(0, 1, 1)])


def test_an_open_strand_is_drawn_from_rim_to_rim():
    """A tube's strands are open: each is drawn from the middle of one rim
    edge to the middle of another, on the surface there, through a crossing
    point lifted off it at every edge between."""
    mesh, lift = quad_cylinder(4, 2), 0.05
    strands = trace(mesh)
    assert len(weave(mesh).strands) == len(strands) == 8
    for s in strands:
        points = strand_points(mesh, s, lift)
        assert len(points) == 2 * len(s.edges) - 1
        assert np.allclose(points[0], mesh.midpoint(s.edges[0]))
        assert np.allclose(points[-1], mesh.midpoint(s.edges[-1]))
