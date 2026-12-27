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
    in turn, but has not been checked to tighten into a tube. Tightened
    sideways it stays on the ring it is laid on (24 yarns of a hollow
    square 6 by 2 at radius 0.575, the ring's own, a few strands dipping
    in), as a solid square does: telling a tube needs settling by physics,
    and a measure of the hole.
  - Braid Studio's *Find a sinnet* still searches blindly
    (`making.ashley.ashley_sinnet`, three seconds) for a braid made another
    way (a word, a machine): one that a shape makes could be offered its
    shape. A sinnet's own page now links to its shape (#313): the book's
    that a shape draws, by `DRAWN`, and #3069; the other book sinnets a
    shape is found for come in another order or numbering of their moves.

- **Moves made together, further**: a kumihimo disk's moves in
  parentheses are one step (#332), and kaku yatsu is written so (#335).
  - Other catalogued braids are still written move by move: which of
    them a braider makes two at a time (Hayatomo genji's video, the
    mojikou patterns) is for the sources to say; `CatalogedMobidai.together`
    holds it.
  - A sinnet's moves flatten the parentheses (`parse_moves`): its groups
    of moves made at the same time (`making.ashley.move_groups`) could be
    typed and stepped the same way.
- **Placing and painting on a touch screen**: at the very first step a
  click on a strand takes it off, and Shift-click takes hold of it for a
  move; a finger has no Shift. Painting a shape's cells (#330) is
  dragged with a pointer and has not been tried on a touch screen either.
- **Lace machines with an odd number of carriers**: factories run them
  with up to 97. braidpy's ring needs an even number of gears
  (neighbours turn opposite ways) but not of carriers, notches may stay
  empty (`making.lace`); whether a core or a stationary thread is counted
  among the 97, or the machine is a flat row, is to ask of the makers
  before the lace page says anything of it.
- **Docs pictures**: a zoomed picture for each paragraph of the Braid
  Studio pages (crop by selector, regions, clicks), page by page; the
  first dozen are on the main pages.
- **Issues**: #153 (a pattern of Carey's book, which one is to be said,
  and the book is not free to copy) and #151 (beaded patterns, which need
  a design: where a bead sits on a strand, and how it is drawn).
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
- **Docstrings of private helpers**: `conjugacy`'s internals, the web
  builders and the marudai's are written (#314); about 90 module- and
  class-level helpers are left, a few in each of many modules.
- **One spelling**: `*_catalog` modules beside `catalogue.py`. Renaming
  breaks imports.
