# Braids in space: geometric and parametric

Before a braid is a word, it is a thing in space: strands. This page says
what that thing is in mathematics, the **geometric braid**, and how braidpy
holds one as numbers, the **parametric braid**. The pages after it start
from here: {doc}`braid_representations` writes a geometric braid down,
{doc}`braid_algebra` computes with what is written, and the pages on a
braid's shape and its physics give its strands a thickness.

## A geometric braid

A **geometric braid** on *n* strands is *n* curves in a slab of space, between
a top plane and a bottom one, such that:

- each strand runs from a point on the top to a point on the bottom, the
  *n* points the same on both: its **ends**. The usual definition puts them
  in a row, at 1, 2, …, *n* along a line, on both planes, so that two braids
  can be stacked, the bottom ends of one on the top ends of the next;
- it never turns back: every plane across the slab meets each strand once;
- no two strands meet.

Cut across at any height, a geometric braid is *n* points in a disk. Going
down it, the points move round each other and never meet: a braid is the
motion of *n* points in a disk, the height the time. That is the braid of a
braiding machine's carriers, moving round each other on its deck while the
yarns are drawn off above.

![The plait in space, cut across at four heights, and each cut a disk with its three points](geometric_slices.svg)

Two geometric braids are **the same braid** when one can be moved into the
other without cutting a strand, every moment of the move a geometric braid,
the ends held. Strands bent, stretched, slid round each other in the slab:
the braid is what stays. It is not the curves' shape, which the move
changes, but how they wind round each other.

Every strand ends where some strand started, so a braid takes each place to
a place: its **permutation**. (With ends not in a row, a place is an end's
rank in the order its shadow comes, below.) A braid that brings every strand back to its
own place is **pure**. Joining each bottom end to the top end above it, round
the outside, makes closed loops: the braid's **closure**, a knot or a link.

## From a geometric braid to a word

Looked at from one side, a geometric braid casts a shadow, its **diagram**,
and where two shadows cross, one strand passes in front. Moved slightly if
need be, so that no two crossings happen at one height, it gives a list of
crossings, its **word** ({doc}`braid_representations`). Artin proved that this
is enough (1925, 1947), for braids whose ends lie in a row across the view:
two are the same braid exactly when their words can be turned into each
other by the braid relations, which are the moves of the strands seen in
the diagram ({doc}`braid_algebra`). From there on, braids are computed with
as words.

A braid whose ends are not in a row, as the plait's three ends round its
axis, is read by the order of its ends' shadows across the view, all the
word needs: its word is that of the braid with its ends slid into a row in
that order. A real braid, or a parametric one, is read this way: its ends
need not be the same points, top and bottom, only come in the same order.

Which side the braid is looked from is a choice; the braid is the same from
every side, and its word changes by a conjugate (*Conjugates* in
{doc}`braid_algebra`).

## A parametric braid

braidpy holds a geometric braid as numbers: each strand a curve, given by
where it is across, `(x, y)`, at each height `z`. That is a **parametric
braid**: a curve of its height for each strand, so it never turns back, by
construction. Any curves that answer `position(z)` over a common length will
do, whoever made them:

- **Laid from a word** ({func}`~braidpy.parametric_strand.strand_paths`): a
  unit of height a crossing, the strands in places a `spacing` apart. In a
  crossing, the two strands swap places, moving across along a profile, the
  straight line or the smoothstep, which leaves and arrives parallel to the
  axis; and they ride off the axis, towards the viewer the one passing in
  front, away the one behind, as far as the `amplitude`. Crossings made at
  once (*Crossings made at once* in {doc}`braid_representations`) may share
  a height (`layered=True`). `Braid.to_parametric_strands()` lays the same
  for a 3D view ({doc}`visualization`).
- **A shape of its own**: the plait as three figure-eight strands
  ({func}`~braidpy.symmetric_braid.figure_eight_strands`), a rope laid as a
  helix ({doc}`laid_rope`), a tube's strands round its axis
  ({doc}`braided_tube`).
- **Points along a yarn**, as a settled yarn or a yarn simulated is
  ({class}`~braidpy.parametric_strand.SampledStrand`; and
  {func}`~braidpy.parametric_strand.sample_strands` the other way, curves to
  points).

![The word σ₁σ₂⁻¹ laid as a parametric braid: from the front its diagram, from the side each crossing strand riding off the axis, and the profile it moves across along](parametric_laying.svg)

And back: {func}`~braidpy.symmetric_braid.braid_word` reads the word off any
parametric braid, looking at it from the front. So a shape is checked against
the braid it claims to be, rather than taken on trust.

## A strand, and a yarn

A strand in mathematics has no thickness; a yarn has. A parametric braid of
yarns of diameter *d* must keep its strands *d* apart, at every height and
between heights:
{func}`~braidpy.parametric_braid.closest_approach` measures how near two
strands come, comparing every pair of heights, not only equal ones. Laid from
a word, a braid is a geometric braid but not yet a yarn's shape: its
crossings are wherever the laying put them. Which shape the yarns take, and
why it has no formula, is the subject of the pages on the shape a braid
takes ({doc}`laid_rope`, {doc}`braided_tube`, {doc}`why_no_closed_form`);
how they are settled into it, of {doc}`rope_physics`.

## References

- E. Artin, "Theorie der Zöpfe", *Abh. Math. Sem. Univ. Hamburg* 4, 47 (1925),
  and "Theory of braids", *Ann. of Math.* 48, 101 (1947): braids as strands,
  and the relations between their words.
- J. S. Birman, *Braids, Links, and Mapping Class Groups* (Princeton, 1974).
- C. Kassel and V. Turaev, *Braid Groups* (Springer, 2008): geometric braids,
  their isotopy, and braids as points moving in a disk.
