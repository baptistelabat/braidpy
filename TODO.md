# To do

What is known and left for later, each with enough said to pick it up.

## Later

- **Papers to read**, for what braidpy could use or cite (none is in the
  references yet):
  - Textile Research Journal, 2021, doi
    [10.1177/00405175211026533](https://journals.sagepub.com/doi/epub/10.1177/00405175211026533);
  - a chapter of De Gruyter, doi
    [10.1515/9783110574432-011](https://www.degruyterbrill.com/document/doi/10.1515/9783110574432-011/html);
  - Ficker, Miksch, Grosser and Kocaman, *Variation Braiding: from 4x4 to
    6x6*, Communications in Development and Assembling of Textile Products 7,
    23–32 (2026), doi
    [10.25367/cdatp.2026.7.p23-32](https://cdatp.publia.org/cdatp/article/view/180).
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
- **Conversions between braiding methods**: the table of what goes
  from which to which, direct or through the word, exact or approximate, is
  `docs/source/conversions.md`; its list of what is missing is the to do:
  a machine and a weave to convert *to*, strands read back exactly, the ring
  program as the way between a disk, a lace card and a hexagonal programme, and
  alike names, results and a said exactness for every conversion.

- **Ashley's method, from a shape**: what the book does that it does not.
  - The direction strands go round, chosen for the shape (`direction`), is not
    carried to *On Ashley's stand* (own sinnets have no such setting yet):
    it makes the moves the usual way.
  - #3075 and #3078, whose braids a shape does not make (checked by
    comparing the moves, relabelling the spaces round and mirrored):
    - #3078 (skew oblong): its 14 moves are the book's, the spaces numbered
      from another start, but in another order; with the book's order the
      least counts are the book's exactly (20 strands, the shape's own
      order needs 21). Its order is "an order of the book's own": each
      move starts beside where the last ended, one on, one back, as the
      book's rule has it, but twice it jumps half a turn round, and no
      other starting space or direction of the alternating rule, nor
      space by space, makes it (tried from every space, both ways). The
      book's moves for it were corrected by hand, which may be where it
      parts from a rule.
    - #3075 (diagonal oblong): its moves are the book's only with every
      track reversed and the spaces numbered the other way round, and the
      book's counts are the least ones (18 strands) plus a strand at two
      corner spaces. No `order`, `turned` and `corners` together make the
      book's braid, itself or its inverse.
  - #3071 and #3072 are the book's sinnets exactly, their spaces numbered
    from the opposite start (half a turn), so their disk steps are the
    book's turned by half a turn; #3073 and #3074 are the same braid with
    the moves in another order.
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
  now be told — `Braid.is_reducible` asks the sliding circuit sets
  `conjugacy` computes (Gebhardt and González-Meneses 2010; González-Meneses
  and Wiest 2011), or the super summit sets for a periodic braid, after
  Benardete, Gutiérrez and Nitecki 1993 and Calvez 2014, and
  `Braid.is_periodic` asks whether the nth or (n − 1)st power is a power of
  Δ.  What is left:
  - a sliding circuit set can still be exponential (Prasolov's and
    González-Meneses' reducible families), so the answer is "cannot tell"
    past a limit; the ultra summit set (Lee and Lee, J. Algebra 2008)
    would take fewer, and libbraiding's way is faster still;
  - reducible now says which round curve is kept
    (`round_curves.kept_round_curve`) but in the braid read from another
    start, not in the word's own: the curve there is the conjugator's image
    of a round one, not round. Drawing it in the braid as given, and the
    tubes in 3D, wants the curve followed back through the conjugator;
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
