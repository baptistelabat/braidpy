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
from braidpy.weave.examples import (
    CUBE_SHAPES,
    SURFACES,
    cube,
    cubes,
    quad_cylinder,
    tetrahedron,
)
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


def test_cubes_stacked_into_any_shape_are_woven_over():
    """The surface of stacked cubes, every face seen from outside: each shape
    offered weaves closed strands only, every edge crossed once over and once
    under; two cubes touching along an edge only are refused, naming them."""
    from braidpy.weave.examples import CUBE_SHAPES, cubes

    for name, (_, cells) in CUBE_SHAPES.items():
        mesh = cubes(cells)
        assert all(not mesh.is_boundary(e) for e in mesh.edges), name
        strands = trace(mesh)
        assert all(s.closed for s in strands), name
        assert sum(len(s.edges) for s in strands) == 2 * len(mesh.edges), name
    assert len(cubes(CUBE_SHAPES["ring"][1]).faces) == 32
    with pytest.raises(
        ValueError, match=r"\(0, 0, 0\) and \(1, 1, 0\) touch along an edge"
    ):
        cubes([(0, 0, 0), (1, 1, 0)])


def test_braid_studio_weaves_over_cubes():
    """The page's source: a shape offered, or your own cubes typed; every
    strand drawn through as many points, nothing left for the page to
    tighten."""
    from braidpy.web import build, catalog

    about = catalog()["weave"]
    assert about["entries"][-1]["name"] == "custom"
    result = build({"source": "weave", **about["defaults"]})
    assert "tighten" not in result
    lengths = {len(s["points"]) for s in result["strands"]}
    assert lengths == {len(result["times"])}
    assert result["info"]["n_strands"] == len(result["strands"])
    # The yarn's diameter given: the strands pass that far apart crossing.
    thick = build({"source": "weave", **about["defaults"], "yarn_diameter": 0.3})
    assert thick["yarn_diameter"] == 0.3
    assert thick["strands"][0]["points"] != result["strands"][0]["points"]
    # Flat, as a basket's splints: wider than thick by the ratio chosen,
    # lying as the surface's normal at every point says.
    assert result["yarn_width"] == pytest.approx(
        result["yarn_diameter"] * about["defaults"]["width_ratio"]
    )
    for strand in result["strands"]:
        normals = np.array(strand["normals"])
        assert normals.shape == np.array(strand["points"]).shape
        assert np.allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-2)
    round_yarn = build({"source": "weave", **about["defaults"], "width_ratio": 1})
    assert round_yarn["yarn_width"] == round_yarn["yarn_diameter"]
    own = build({"source": "weave", "name": "custom", "cubes": "0 0 0, 1 0 0\n2 0 0"})
    assert own["title"] == "Your own cubes, 3 cubes"
    with pytest.raises(ValueError, match="three whole numbers"):
        build({"source": "weave", "name": "custom", "cubes": "0 0"})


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


@pytest.mark.parametrize("name", SURFACES)
def test_every_surface_offered_is_woven_over_from_outside(name):
    """Each surface the page offers is woven plain — every edge between two
    faces crossed once over and once under, every strand alternating — its
    faces turned out, so that over is outside; and the page makes it."""
    from braidpy.web import build

    mesh = SURFACES[name][1]()
    middle = mesh.vertices.mean(axis=0)
    if not any(mesh.is_boundary(e) for e in mesh.edges) and name != "torus":
        # A closed solid round its middle: every face looks away from it.
        for f, loop in enumerate(mesh.faces):
            center = mesh.vertices[list(loop)].mean(axis=0)
            assert mesh.face_normal(f) @ (center - middle) > 0, (name, f)
    passes: dict = {}
    for strand in trace(mesh):
        overs = [over for over in strand.over if over is not None]
        assert all(a != b for a, b in itertools.pairwise(overs)), name
        for e, over in zip(strand.edges, strand.over):
            passes.setdefault(e, []).append(over)
    for e, overs in passes.items():
        expected = [None, None] if mesh.is_boundary(e) else [False, True]
        assert sorted(overs, key=str) == expected, (name, e)
    made = build({"source": "weave", "name": name})
    assert made["info"]["n_strands"] == len(trace(mesh))


def test_a_woven_tube_read_up_is_its_ring_word_read_down():
    """Read up the tube, seen from the side, the weave is the braid its ring
    word says read down it: the one the inverse of the other, up to where
    the ring is cut open — a check of the reading against the ring's, made
    independently."""
    from braidpy.conjugacy import are_conjugate
    from braidpy.weave.reading import woven_word

    mesh = quad_cylinder(3, 3)
    moves, n = tube_ring_word(mesh)
    down = Braid(tuple(cored_word(moves, n)), n + 1).without_strand(1)
    word, n_strands = woven_word(mesh)
    assert n_strands == n
    up_inverted = Braid(tuple(-g for g in reversed(word)), n_strands)
    assert are_conjugate(down, up_inverted)


@pytest.mark.parametrize("legs", [2, 3])
def test_a_forked_tube_is_a_braid_sharing_its_strands_between_its_legs(legs):
    """Over a tube that forks, every strand runs from the trunk's rim into
    one leg, as many into each; and the word read is the same braid seen a
    little more from one side or the other — the same permutation and
    exponent sum — so it belongs to the shape, not to the view."""
    from braidpy.weave import reading
    from braidpy.weave.examples import forked_tube

    mesh = forked_tube(legs)
    word, n_strands = reading.woven_word(mesh)
    assert n_strands == 2 * legs * 4
    # The legs' rims: the bottom's rim edges, joined where they meet.
    bottom = min(mesh.midpoint(e)[2] for e in mesh.edges)
    rims = [
        e
        for e in mesh.edges
        if mesh.is_boundary(e) and mesh.midpoint(e)[2] < bottom + 1e-9
    ]
    leg_of = {v: v for e in rims for v in e}

    def root(v):
        while leg_of[v] != v:
            v = leg_of[v]
        return v

    for u, v in rims:
        leg_of[root(u)] = root(v)
    feet = [
        root(e[0]) for s in trace(mesh) for e in (s.edges[0], s.edges[-1]) if e in rims
    ]
    assert len(feet) == n_strands
    assert sorted(feet.count(leg) for leg in set(feet)) == [n_strands // legs] * legs
    braid = Braid(tuple(word), n_strands)
    for turn in (reading.VIEW_TURN - 0.03, reading.VIEW_TURN + 0.03):
        old, reading.VIEW_TURN = reading.VIEW_TURN, turn
        try:
            seen = reading.woven_word(mesh)[0]
        finally:
            reading.VIEW_TURN = old
        assert Braid(tuple(seen), n_strands).perm() == braid.perm()
        assert sum(np.sign(seen)) == sum(np.sign(word))


def test_only_a_weave_that_runs_rim_to_rim_is_read_as_a_braid():
    """A closed shape's strands close, a mat's run across it: neither is a
    braid up z, and says why; the page gives a braid word only where there
    is one."""
    from braidpy.weave.examples import mat
    from braidpy.weave.reading import woven_word
    from braidpy.web import build

    with pytest.raises(ValueError, match="closes"):
        woven_word(cube())
    with pytest.raises(ValueError, match="turns back|does not run"):
        woven_word(mat(3))
    assert "word" not in build({"source": "weave", "name": "jack"})["info"]
    fork = build({"source": "weave", "name": "fork"})["info"]
    assert fork["word"] and len(fork["permutation"]) == fork["n_strands"]


def _surface_distance(mesh, point):
    """How far a point is from a mesh's surface: from the faces it is over,
    and from their edges and corners."""
    best = np.inf
    for f, loop in enumerate(mesh.faces):
        corners = mesh.vertices[list(loop)]
        normal = mesh.face_normal(f)
        height = (point - corners[0]) @ normal
        foot = point - height * normal
        over = all(
            np.cross(corners[(k + 1) % len(loop)] - corners[k], foot - corners[k])
            @ normal
            >= -1e-9
            for k in range(len(loop))
        )
        if over:
            best = min(best, abs(height))
    for u, v in mesh.edges:
        a, b = mesh.vertices[u], mesh.vertices[v]
        t = np.clip((point - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        best = min(best, np.linalg.norm(point - (a + t * (b - a))))
    return best


def _closest(a, b):
    return np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)).min()


# Shapes no strand crosses an edge of twice — at each crossing, one strand
# over, another under — the cross in three dimensions with twelve valleys.
SNUG_SHAPES = {
    "cube": cube(),
    "jack": cubes(CUBE_SHAPES["jack"][1]),
    "tube": quad_cylinder(6, 3, radius=1.0),
    "rattan_ball": SURFACES["rattan_ball"][1](),
}


@pytest.mark.parametrize(
    "name",
    # The cross's surface, measured point by point, takes seconds.
    [
        pytest.param(n, marks=pytest.mark.slow) if n == "jack" else n
        for n in SNUG_SHAPES
    ],
)
def test_snug_strands_lie_on_the_surface_and_touch_where_they_cross(name):
    """Drawn snug, a strand's centre keeps half a thickness off the surface,
    round convex edges too, where the loose draw goes inside it; two strands
    crossing touch, their centres a diameter apart, where the loose draw
    holds them a diameter over 0.9 apart; and no two strands come closer
    than a diameter anywhere — relaxed together, the weave keeps all this."""
    from braidpy.weave.geometry import smoothed
    from braidpy.weave.snug import snug_weave

    shape = SNUG_SHAPES[name]
    mesh = Mesh(shape.vertices / shape.mean_edge_length(), shape.faces)
    d = 0.144
    strands = trace(mesh)
    drawn = [points for points, _ in snug_weave(mesh, d)]
    # Arcs are drawn as chords, a little inside the curve.
    chord = 0.98
    if name in ("cube", "jack"):
        lowest = min(_surface_distance(mesh, p) for points in drawn for p in points)
        assert lowest >= chord * d / 2
        loose = [smoothed(strand_points(mesh, s, d / 1.8), s.closed) for s in strands]
        assert min(_surface_distance(mesh, p) for pts in loose for p in pts) < d / 2
    # At each crossing, each strand's point on the edge's normal.
    at_edge: dict = {}
    for s, points in zip(strands, drawn):
        for e, over in zip(s.edges, s.over):
            if over is None:
                continue
            ray = mesh.edge_normal(e)
            rel = points - mesh.midpoint(e)
            off_ray = np.linalg.norm(rel - np.outer(rel @ ray, ray), axis=1)
            at_edge.setdefault(e, {})[over] = points[
                np.argmin(off_ray + (rel @ ray < 0))
            ]
    gaps = [np.linalg.norm(both[True] - both[False]) for both in at_edge.values()]
    assert np.allclose(gaps, d, rtol=0.02)
    nearest = min(
        _closest(drawn[i], drawn[j])
        for i in range(len(drawn))
        for j in range(i + 1, len(drawn))
    )
    assert nearest >= 0.95 * d


def test_a_snug_strand_runs_straight_across_each_face():
    """Taut over a flat face, a strand is a straight line: seen from above
    the face, every point of its run there on the line between the middles
    of the two edges it crosses — the face's geodesic.  Laid, that is so
    exactly; relaxed, the run's ends bend off it, rounding into the
    crossings, as a yarn's stiffness does."""
    from braidpy.weave.snug import snug_strand

    mesh = cube()
    for s in trace(mesh):
        points, normals = snug_strand(mesh, s, 0.144, rounds=0)
        for i, (f, _) in enumerate(s.faces):
            normal = mesh.face_normal(f)
            a = mesh.midpoint(s.edges[i])
            b = mesh.midpoint(s.edges[(i + 1) % len(s.edges)])
            run = [p for p, n in zip(points, normals) if np.allclose(n, normal)]
            assert len(run) > 2
            for p in run:
                foot = p - ((p - a) @ normal) * normal
                off = np.linalg.norm(np.cross(foot - a, b - a)) / np.linalg.norm(b - a)
                assert off < 1e-9


@pytest.mark.parametrize("name", ["cube", pytest.param("jack", marks=pytest.mark.slow)])
def test_a_snug_strand_bends_round_where_its_pieces_met(name):
    """Laid piece by piece, a strand turns a corner where a straight run
    meets a crossing's ramp: the relaxation bends that round, as a yarn's
    stiffness does, and no turn is left sharper than the surface's own
    creases — a valley's, which a taut yarn does kink in."""
    from braidpy.weave.snug import snug_weave

    shape = SNUG_SHAPES[name]
    mesh = Mesh(shape.vertices / shape.mean_edge_length(), shape.faces)
    for points, _ in snug_weave(mesh, 0.144):
        steps = np.diff(points, axis=0)
        lengths = np.linalg.norm(steps, axis=1)
        steps = steps[lengths > 1e-12]
        lengths = lengths[lengths > 1e-12]
        turns = np.degrees(
            np.arccos(
                np.clip(
                    np.einsum("...i,...i->...", steps[:-1], steps[1:])
                    / (lengths[:-1] * lengths[1:]),
                    -1,
                    1,
                )
            )
        )
        assert turns.max() < 65


def test_a_snug_tube_still_runs_rim_to_rim_and_the_page_draws_either_way():
    """Open strands drawn snug still end at the rims, the two ending at each
    rim edge side by side; Braid Studio draws snug, or loose to compare."""
    from braidpy.weave.snug import snug_weave
    from braidpy.web import build

    mesh = quad_cylinder(4, 2)
    d = 0.144
    ends = []
    for (points, _), s in zip(snug_weave(mesh, d), trace(mesh)):
        assert {round(points[0][2], 9), round(points[-1][2], 9)} == {0.0, 2.0}
        ends += [points[0], points[-1]]
    ends = np.array(ends)
    assert _closest(ends[:1], ends[1:]) >= 0.99 * d
    snug_page = build({"source": "weave", "name": "jack"})
    loose_page = build({"source": "weave", "name": "jack", "drawn": "loose"})
    assert snug_page["strands"][0]["points"] != loose_page["strands"][0]["points"]
    with pytest.raises(ValueError, match="snug, loose"):
        build({"source": "weave", "name": "jack", "drawn": "tight"})
