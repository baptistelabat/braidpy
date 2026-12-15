# To do

What is known and left for later, each with enough said to pick it up.

## Later

- **An Ashley sinnet made by its bobbins, lifted over the crown**: a
  shape is seen from above as its track plan (#312,
  `making.track_plan`), but its braid is laid from the sinnet's moves:
  its bobbins going round on the deck do not make it, a moving strand
  going over the crown on Ashley's stand, over all the others. To make it
  by its bobbins (`track_plan.bobbins_job`, `carried.eyes_job`), the
  moving bobbin's eye rises over the crown and the forming ring, and
  comes down at its new space: eyes in 3D, in `carried` and
  `web/carried.js`. Then, as the user chooses, the braid taken off at a
  speed that varies with the moves, or the moves of one group
  (`making.ashley.move_groups`) made at the same time.
- **Ashley's method, from a shape**: what the book does that it does not.
  - The order of the moves of a square or an oblong on a corner (#3070,
    #3073 to #3075): the shape draws the book's lines, the book makes the
    moves in an order of its own, moving opposite strands together.
  - Pentagons and pentalphas (#3079 to #3082): on no grid; a grid of
    lines at fifths of a half turn would hold them.
  - A hollow shape's braid is made round the hole, inner and outer spaces
    in turn, but has not been checked to tighten into a tube.
  - Braid Studio's *Find a sinnet* still searches blindly
    (`making.ashley.ashley_sinnet`, three seconds) for a braid not made
    as a sinnet: one that a shape makes, made another way (a word, a
    machine), could be offered its shape instead
    (`making.ashley.shapes_from_moves`).

- **Which of the three a braid is, said on Braid Studio's card**: it can
  now be told — `Braid.is_reducible` asks the super summit sets
  `conjugacy` computes, after Benardete, Gutiérrez and Nitecki 1993 and
  Calvez 2014, and `Braid.is_periodic` asks whether the nth or (n − 1)st
  power is a power of Δ.  What is left:
  - the answer needs the whole super summit set, exponential at worst;
    Lee and Lee's ultra summit set (J. Algebra 2008) or González-Meneses
    and Wiest's sliding circuits (Algebr. Geom. Topol. 11, 2011),
    libbraiding's way, would take fewer;
  - reducible says a round curve is kept, not which one: finding the
    reducing curves would let the card show the tubes;
  - Bestvina and Handel's train-tracks (Topology, 1995), flipper's way,
    remain the other road, slow in Python so far.
- **Lace braids on the front page**: they have no topology, so their
  strands, loops and writhe are not shown. A lace machine's braid has a
  braid word: adding lace to the topology catalogue's methods would give
  them.
- **An axial that stays straight but moves**: a triaxial braid's axials are
  tensioned yarns, straight, yet free to shift sideways as the braid closes
  up. A core is either of yarn (bends) or rigid (does not move at all).
- **Docstrings of private helpers**: coverage is 88%; what lacks one is
  mostly `conjugacy`'s internals and `web.disks`' builders.
- **One spelling**: `*_catalog` modules beside `catalogue.py`. Renaming
  breaks imports.
