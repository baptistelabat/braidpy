# Braiding over a mesh

Braiding so far starts from motion: a machine's carriers, a word's slots, a
parametric curve. A different kind of braid starts from a *shape*: strands
laid over the faces of a mesh, following its edges, passing over and under
one another where the pattern says so. Any closed mesh then carries a braid —
a torus, a handle, a last, a lamp shade — and the braid covers it evenly
whatever the shape.

This page states that problem as braidpy would pose it: the inputs, the
methods, what each takes and returns and refuses, how the pieces compose, and
how to tell whether it worked. Its first case — one strip across every
edge — is implemented ({mod}`braidpy.weave`, [below](#what-is-implemented));
the rest is a specification, not a description — like [Solving a braid's
shape numerically](solving_numerically.md), which it complements: that page settles
strands held by tension in space; this one lays strands held by the surface
they lie on, where there is nothing to tighten and the crossings are decided
by counting, not by force.

---

## What kind of braid this is

A strand of a mesh braid walks from face to face across the mesh's edges. At
each edge it crosses a fixed number of other strands — the edge's *strip
count* — and at each face it turns or goes straight, passing over or under
the strands it meets. Nothing is pulled taut: the surface carries the shape,
and the weave carries the crossings. What braidpy gains is a braid over
*any* shape, and — because the result is ordinary strand curves in space —
the whole downstream of what exists already: drawing, comparing, describing,
and the MCP tools, unchanged.

It is worth being clear about what this is not. It is not `take_off`: no
fell, no take-off, no carrier motion, and no contact physics — a strip that
would overlap its neighbour is a miscount, not a force to push apart. The
specification's job is to make the counting right by construction.

## What is implemented

{mod}`braidpy.weave` weaves one strip across every edge, plain woven, over
any oriented mesh — the case every larger strip count builds on, and the one
that needs no search and no table of tiles:

- **The strands** ({func}`~braidpy.weave.strands.trace`). Each face holds a segment at
  each corner, from the middle of the edge before it to the middle of the edge
  after. At an edge between two faces two strands cross, each going straight
  on: from the segment at one end of the edge in one face to the segment at
  the other end in the other. A strand so turns one way in a face and the
  other way in the next — the mesh's Petrie zigzags, three for a tetrahedron,
  four for a cube. At an edge with one face, two strands end.
- **Over and under** is decided at each edge, with no search: the two faces
  run along it in opposite directions, and the strand through the corners at
  which each face's run starts goes over. Along every strand that alternates —
  over, under, over — on any oriented mesh: a plain weave, over the side the
  faces' normals point to.
- **In space** ({func}`~braidpy.weave.geometry.weave`): a
  {class}`~braidpy.parametric_braid.ParametricBraid`, each strand through the
  middle of the edges it crosses, lifted off the surface along the normal, out
  where it goes over and in where it goes under, and through each segment's
  middle on the surface, joined by a Catmull–Rom spline through those points
  ({func}`~braidpy.weave.geometry.smoothed`), as stage 5 asks: where it crosses
  another it is as far off the surface as before.
- **Snug** ({func}`~braidpy.weave.snug.snug_weave`): drawn as yarns drawn taut over
  the shape lie, rather than loose. A taut yarn on a rigid surface follows a
  geodesic — across a flat face, a straight line — and the weave's trace
  already names every contact, so the snug shape is laid in closed form, no
  search: across each face a straight run half a thickness off it; round
  each convex edge an arc about the edge, where smoothing would cut the
  corner; in a valley, the one point half a thickness from both faces; and at
  each crossing the strand under on the surface and the strand over riding on
  it, their centres a diameter apart — touching — coming down round it onto
  the face beyond, as far along as the angle they cross at asks.
  Then the laid shape is relaxed, as a yarn's own stiffness would settle it:
  each point drawn toward its neighbours' average — none of it along the
  strand, for bending shortens no yarn — and pressed back out of the faces
  and off the strand each rides over, till the corners the pieces met at are
  bent round. The crossings' points hold: over and under meet a diameter
  apart, and stay so. Where two strands' relaxed shapes would come nearer
  than a diameter, they are pressed apart, an open strand's rim ends staying
  put. Checked so: every centre at least half a thickness off the surface,
  where the loose draw goes inside it; a diameter apart at each crossing,
  where the loose draw holds them a diameter over 0.9; never closer than a
  diameter anywhere; no turn left sharper than the surface's own creases.
  A snug strand is longer than the loose one, not shorter: the loose strand
  under passes inside the shape, the snug one goes round its outside. Where a
  fork is pinched, the faces shrink to nothing and no yarn of any thickness
  fits; there the strands still meet.
- **Over cubes** ({func}`~braidpy.weave.examples.cubes`): the surface of cubes
  stacked side by side, any shape, each face seen from outside — Braid
  Studio's **Woven over a shape**. Two cubes touching along an edge only leave an
  edge of four faces, not a surface, and are refused, named.
- **Over other surfaces** ({data}`~braidpy.weave.examples.SURFACES`): the
  regular solids, a cube and an icosahedron blown out onto a sphere (on
  triangles, the strands run three ways, a triaxial weave), a torus, and open
  surfaces whose strands end at the rim: a mat, a tube, a square basket. The
  rule is the same on all; only the faces differ.
- **A woven fork is a braid** ({func}`~braidpy.weave.reading.woven_word`,
  {func}`~braidpy.weave.examples.forked_tube`): over a tube that forks into
  two or three legs — its trunk pinched into lobes that meet at the axis, a
  corner of the mesh and no edge, so the weave goes on round it — every
  strand runs from the trunk's rim into one leg, as many into each. Read up
  the shape, seen from the side, its word says which strands go into which
  leg and how the legs' strands are interlaced above the fork: the recipe
  for a braid that branches, as a cable's breakout or a forked braided
  sleeve. Its ends lie on one ring at the top and on two or three below, so
  the word depends on the side it is seen from: the legs are laid apart
  along x and it is read along y, a little turned ({data}`~braidpy.weave.reading.VIEW_TURN`)
  so that no two strands cross at once; each crossing is found exactly, not
  sampled. A tube that splits round a hole and closes again is read the
  same way.
- **A woven tube is a braid**: over a
  tube of quads, strands run rim to rim, and read round its axis as a
  machine's braid is, it is the diamond braid — each strand over one, under
  one — exactly as one writes it by hand. This is the specification's fifth
  check, made on a tube rather than a torus: a torus's strands close, and a
  braid needs ends. The tube is read so only in the test
  (`tests/weave_ring_word.py`): braidpy does not offer it, as a tube round
  an axis always weaves the diamond braid, which braidpy makes many other
  ways.

`braidpy.weave.examples` has the meshes: the tetrahedron, the cube and the
quad tube. `tests/test_weave.py` makes the checks below, one to five.

## Notes on the specification

Implementing it brought these out; the stages below are as first written.

- **Strands cross edges; they do not run along them.** The opening says a
  strand walks from face to face across the edges, but stage 3 speaks of walks
  along edges, visiting vertices and leaving "by a different edge than it
  arrived by". The first is the weave, and what is implemented: a strand's
  places are the middles of edges, and it turns in faces, at corners.
- **One strip across each edge needs neither count nor tile.** With one strip,
  stages 1, 2 and 4 are settled by the mesh alone: the strands are the zigzags,
  and over and under alternate by a rule local to each edge. Strip counts and
  tiles are for more strips across an edge, which this does not yet weave.
- **Stages 1 and 2 are not yet exact enough to implement.** The pairing
  condition at a vertex, and the face count's longest path, need stating as
  equations on the counts, with what is solved for and what is given — before
  code, and with a mesh whose answer is known by hand.
- **At a boundary, a strand ends** — as stage 3 says — rather than turning back
  into the face. The tube braid depends on it: its strands enter at one rim and
  leave at the other.

## Provenance

The pipeline below follows the stages of florarobotica's PolyMeshLib.Braid
(a Visual Basic Grasshopper library, unlicensed and dormant since 2019,
read as ideas only — no code, no names and no data of it come across): solve
a strip count for every edge, equalise the paths' lengths, trace the strands,
look up a tile plan at each face, and build the geometry. Everything here is
re-derived from that reading against braidpy's own conventions; where the
two differ, this page is what braidpy would do.

## The mesh

    weave.Mesh(vertices, faces)

A new value type, in a new subpackage `braidpy.weave` (the same layout
`take_off` uses: small modules, one stage each).

- `vertices`: shape `(n, 3)`, the corners in space.
- `faces`: one loop of vertex indices per face; triangles and quads to
  start, any valence in principle.

Derived once, in `__post_init__`: the edges (unordered vertex pairs), the
faces each edge borders, and the adjacency both ways. The mesh must be
manifold enough to weave over: every edge borders one or two faces — one is
a boundary edge — and no face visits a vertex twice. Anything else raises
`ValueError`, naming the offending edge or face. Vertices may be shared by
any number of faces; vertex normals come from the average of its faces',
normalised.

Ordering is part of the value: faces and their loops are kept as given, and
every later stage breaks ties by index, so two runs over the same mesh give
the same braid.

## Stage 1: how many strips cross each edge

    weave.strip_counts(mesh, sources, smallest=1) -> dict[edge, int]

From the edges named in `sources`, breadth-first over the vertices: each
edge is given the count it must carry for the weave to pass through it, and
the wavefront carries the counts outward. The count is what makes the weave
close: round any vertex, the strips arriving must leave in pairs, so the
counts of the edges about a vertex must admit a pairing of their half-edges.
A vertex where they do not is reported by name and index in a `ValueError`,
with the counts found — the user's way in is to move `sources` or add
edges, and the error should say which vertex defeats them and why.

Args:

- `sources`: edges of the mesh the strands start from; a boundary's edges,
  for an open braid, or a spanning set for a closed one.
- `smallest`: no edge carries fewer strips than this. PolyMeshLib default 3;
  braidpy defaults to 1 and lets the caller ask for more.

Returns the count per edge. Every edge is covered or the mesh is not
connected from `sources`; an unreachable region is a `ValueError` too.

## Stage 2: how long each crossing is

    weave.face_counts(mesh, strip_counts) -> dict[edge, int]

Traced strands must meet the same number of faces between two visits to the
same place, or the tiles do not line up and the weave will not close. This
assigns a face count per edge — how many faces a strand crosses along it —
so that every walk the next stage traces has the same total. It is a longest
path problem over the vertices, solved as PolyMeshLib solves it: walk from
every source, take each vertex's depth as the longest walk reaching it, then
raise every sink to the longest walk of all. Edges left with an impossible
difference are a `ValueError`, naming the edge.

## Stage 3: the strands' walks

    weave.trace(mesh, strip_counts, face_counts) -> list[Walk]

Turns the counted mesh into strands: directed, edge-disjoint walks, each
edge crossed exactly its strip count times, each visit to a vertex leaving
by a different edge than it arrived by. A walk that returns to its start
closes; one that reaches a boundary edge ends there. Output is one `Walk`
per strand: the sequence of `(edge, face, direction)` it takes, in order.

The invariants that make this testable:

- every edge is used exactly `strip_counts[edge]` times, counted over all
  walks;
- no walk visits a vertex twice without closing in between;
- every walk is either closed or ends at a boundary.

A vertex where the pairing cannot be continued — every exit edge used up —
is a `ValueError` naming the vertex and the walk that is stuck. Tracing is
deterministic: exits are tried in the mesh's own index order.

## Stage 4: the tile a face weaves

    weave.tile_plan(face, strip_counts) -> list[Plan]

At each face, the strip counts of its edges, read in order, pick a *tile
plan*: where each strand enters and leaves, whether it turns, and whether it
passes over or under each strand it meets. The plans live in a dictionary
keyed by that configuration, default ones written for the shapes worth
having first — a triangle with one strip per edge, the quad cases, the
2-strip triangle — and a caller may put their own in. A configuration with
no plan raises `NotImplementedError` saying what the face's counts were: the
dictionary is meant to grow, case by case, and the error is the queue.

The over/under decision is where this differs from everything else in
braidpy: it is *chosen*, by the tile, not settled by physics. Which strand
goes over is what makes two weaves different braids, so the tile plan is
part of the specification of a weave, the way a word is for a braid.

## Stage 5: from tiles to strands in space

    weave.weave(mesh, sources, smallest=1, tiles=None) -> ParametricBraid

Composes the stages: strip counts, face counts, walks, tile plans, and then
geometry. Each tile plan places its strands' points inside its face — a
small grid per tile, as PolyMeshLib's tiles do — lifted off the surface
along the normal by a fraction of the strand's thickness, so strands do not
sit in the surface they cover. Each strand's points, face by face along its
walk, are joined and smoothed (a Catmull–Rom spline through the tile points;
the polyline stays available, as `take_off` keeps its samples). One strand
per walk, in the order traced, as a `ParametricBraid` — so drawing,
comparison and the MCP tools work on a mesh braid with nothing new.

Args:

- `smallest`: passed to `strip_counts`.
- `tiles`: extra tile plans, keyed as `tile_plan` keys them, over the
  defaults.
- Thickness comes with the mesh: a `strand_width` on `Mesh`, defaulting to
  a tenth of a typical edge, used only to lift the strands — there is no
  yarn to overlap here, and `tighten_yarns` is not called.

## How to know it worked

1. **The counts are respected.** After `trace`, every edge's crossings
   number exactly its strip count — a cheap, complete check over the walks.
2. **Walks close or end at a boundary**, and never revisit a vertex in
   between.
3. **Two runs are identical.** Every stage is deterministic by index order;
   a test weaves twice and compares strand for strand.
4. **Golden meshes.** A tetrahedron, a cube and a quadrilateral torus, each
   with known counts, give known walks and tiles; their rendered braids are
   the fixtures.
5. **The torus reads as a braid word.** A weave over a quad torus, cut
   along two loops, is an ordinary braid: its crossings, read tile by tile,
   give a word that `Braid` accepts and that matches the word of the same
   pattern laid by hand. This is the one check that ties the new kind of
   braid to everything braidpy already knows.

## Out of scope, on purpose

- No tension, no contact, no settling: the surface carries the shape. If a
  mesh braid is ever to sag or stretch, that is a solver of its own, on the
  pattern of [solving a braid's shape numerically](solving_numerically.md).
- No strip material, width per strand or colour ways beyond the drawing's.
- No re-meshing: the user's mesh is the truth, and its edges are the
  strands' paths. A bad mesh weaves badly, and says so.
