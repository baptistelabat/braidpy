# Braids in space: geometric and parametric

Before a braid is a word, it is a thing in space: strands. This page says
what that thing is, first as numbers, the **parametric braid**, each strand
where it is at each height, as braidpy holds it; then as curves in space,
the **geometric braid** of the mathematics books, which is the same thing
drawn. The pages after it start from here: {doc}`braid_representations` writes a geometric braid down,
{doc}`braid_algebra` computes with what is written, and the pages on a
braid's shape and its physics give its strands a thickness.

## A parametric braid

A **parametric braid** on *n* strands gives, for each strand, where it is
across, `(x, y)`, at each height `z` from the top, 0, to the bottom, a
length *L*: *n* curves of the height, continuous, such that no two strands
are at one place at one height. Where they are at the top and at the bottom
are its **ends**: any *n* points at the top, and any *n* at the bottom.

Cut across at any height, a parametric braid is *n* points in a disk. Going
down it, the points move round each other and never meet: a braid is the
motion of *n* points in a disk, the height the time. That is the braid of a
braiding machine's carriers, moving round each other on its deck while the
yarns are drawn off above.

## A geometric braid

Drawn in space, the same braid is a **geometric braid**: *n* curves in a slab
of space, between a top plane and a bottom one, such that:

- each strand runs from a point on the top to a point on the bottom, its
  ends;
- it never turns back: every plane across the slab meets each strand once;
- no two strands meet.

The two are one. A parametric braid's strands, drawn, meet every plane across
once, so they never turn back; a geometric braid's strands, each meeting every
plane across once, are each where it is at each height: a parametric braid.
The books define a braid the second way (Artin; Kassel and Turaev); braidpy
holds it the first.

![The plait in space, cut across at four heights, and each cut a disk with its three points](geometric_slices.svg)

Two geometric braids are **the same braid** when one can be moved into the
other without cutting a strand, every moment of the move a geometric braid,
the ends held. Strands bent, stretched, slid round each other in the slab:
the braid is what stays. It is not the curves' shape, which the move
changes, but how they wind round each other. The ends must be held: were
the bottom ends free to move round each other, they could unwind any braid.

## Ends in a row: the braid group

Most books (Artin; Kassel and Turaev) ask more of the ends: the same *n*
points on the top and on the bottom, in a row, at 1, 2, …, *n* along a line.
Then any two braids can be stacked, the bottom ends of one on the top ends
of the next, and stacking makes the braids a group, the **braid group**
*B<sub>n</sub>* ({doc}`braid_algebra`).

Ends anywhere lose nothing. A braid then goes from one set of points to
another, and two can be stacked only where the bottom ends of the first are
the top ends of the second: the braids make a groupoid (the fundamental
groupoid of the configuration space of *n* points in the plane), of which
*B<sub>n</sub>* is the part from the row to itself. Choose a side to look
from, and slide the ends, top and bottom, into a row across the view, in the
order their shadows come and never letting two shadows pass: the braid is
now one of *B<sub>n</sub>*, and that is the braid its word is
(below).

With its ends in a row, a braid takes each place to a place: its
**permutation**; with ends anywhere, a place is an end's rank in the order
its shadow comes across the view. A braid that brings every strand back to
its own place is **pure**. Joining each bottom end to the top end of the same
place, round the outside, makes closed loops: the braid's **closure**, a knot
or a link.

## From a geometric braid to a word

Looked at from one side, a geometric braid casts a shadow, its **diagram**,
and where two shadows cross, one strand passes in front. Moved slightly if
need be, so that no two crossings happen at one height, it gives a list of
crossings, its **word** ({doc}`braid_representations`). The ends' shadows
come in an order across the view, top and bottom, and that order is all the
word needs: wherever the ends are, the word is that of the braid with its
ends slid into a row. Artin proved that the word is enough (1925, 1947): two
braids with their ends in a row are the same braid exactly when their words
can be turned into each other by the braid relations, which are the moves of
the strands seen in the diagram ({doc}`braid_algebra`). From there on,
braids are computed with as words.

Which side the braid is looked from is a choice, and the word changes with
it: the ends' shadows pass each other as the view turns, a braid more at the
top and another at the bottom. Where the ends are the same points top and
bottom, the one at the bottom is the inverse of the one at the top, and the
word changes by a conjugate (*Conjugates* in {doc}`braid_algebra`).

## Parametric braids in braidpy

braidpy takes as a parametric braid any curves that answer `position(z)` over
a common length, whoever made them:

- **Laid from a word** ({func}`~braidpy.geometry.parametric_strand.strand_paths`): a
  unit of height a crossing, the strands in places a `spacing` apart. In a
  crossing, the two strands swap places, moving across along a profile, the
  straight line or the smoothstep, which leaves and arrives parallel to the
  axis; and they ride off the axis, towards the viewer the one passing in
  front, away the one behind, as far as the `amplitude`. Crossings made at
  once (*Crossings made at once* in {doc}`braid_representations`) may share
  a height (`layered=True`). `parametric_strands(braid)` lays the same
  for a 3D view ({doc}`visualization`).
- **A shape of its own**: the plait as three figure-eight strands
  ({func}`~braidpy.geometry.symmetric_braid.figure_eight_strands`), a rope laid as a
  helix ({doc}`laid_rope`), a tube's strands round its axis
  ({doc}`braided_tube`).
- **Points along a yarn**, as a settled yarn or a yarn simulated is
  ({class}`~braidpy.geometry.parametric_strand.SampledStrand`; and
  {func}`~braidpy.geometry.parametric_strand.sample_strands` the other way, curves to
  points).

![The word σ₁σ₂⁻¹ laid as a parametric braid: from the front its diagram, from the side each crossing strand riding off the axis, and the profile it moves across along](parametric_laying.svg)

A braid laid from a word has its ends in a row; one of a shape of its own, or
a yarn's points, need not, and its ends may be other points at the top than at
the bottom. And back: {func}`~braidpy.geometry.symmetric_braid.braid_word` reads the
word off any parametric braid, looking at it from the front, the ends ordered
by their shadows. So a shape is checked against
the braid it claims to be, rather than taken on trust.

## A strand, and a yarn

A strand in mathematics has no thickness; a yarn has. A parametric braid of
yarns of diameter *d* must keep its strands *d* apart, at every height and
between heights:
{func}`~braidpy.geometry.parametric_braid.closest_approach` measures how near two
strands come, comparing every pair of heights, not only equal ones. braidpy
does not check, as it takes curves, that they never meet: a closest approach
above zero is that check. Laid from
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
