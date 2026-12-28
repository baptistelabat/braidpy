# To do

What is known and left for later, each with enough said to pick it up.

## Before or around a release

- **Two Braid Studio braids are laid too coarsely to tighten reliably**:
  a two-strand word settled by physics (yarns move 3.7 diameters sideways
  between two levels) and a lace braid made on a marudai round a rigid core
  (3.0). Tightening warns of it (`take_off.SAFE_STEP`); lay them in more
  samples.

## Later

- **A paper to read**: <https://journals.sagepub.com/doi/epub/10.1177/00405175211026533>
  (Textile Research Journal, 2021).  Read it for what braidpy could use or
  cite, and add it to `docs/source/references.md` if it does.

- **A chapter to read**: <https://www.degruyterbrill.com/document/doi/10.1515/9783110574432-011/html>
  (De Gruyter, doi 10.1515/9783110574432-011).  Same: what braidpy could use
  or cite, and `docs/source/references.md` if it does.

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
    in turn, but has not been checked to tighten into a tube.
  - Braid Studio's *Find a sinnet* still searches blindly
    (`making.ashley.ashley_sinnet`, three seconds): a braid that a shape
    makes could be offered its shape instead.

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
- **Docstrings of private helpers**: coverage is 88%; what lacks one is
  mostly `conjugacy`'s internals and `web.disks`' builders.
- **One spelling**: `*_catalog` modules beside `catalogue.py`. Renaming
  breaks imports.
