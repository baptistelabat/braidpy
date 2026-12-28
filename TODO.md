# To do

What is known and left for later, each with enough said to pick it up.

## Before or around a release

- **Two Braid Studio braids are laid too coarsely to tighten reliably**:
  a two-strand word settled by physics (yarns move 3.7 diameters sideways
  between two levels) and a lace braid made on a marudai round a rigid core
  (3.0). Tightening warns of it (`take_off.SAFE_STEP`); lay them in more
  samples.

## Later

- **Ashley's method, from a shape**: what the book does that it does not.
  - The direction strands go round: the book's #3058 and #3059 send every
    strand anticlockwise (`all_right`), where a shape's sinnet sends those of
    even spaces the other way, so the same moves cross other strands: the
    shape could take the direction along its tracks, or a setting.
  - The order of the moves of an oblong on a corner (#3075), whose lines the
    shape does not draw as the book does: #3070, #3073 and #3074 are made
    with opposite strands together (`order="opposite"`).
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
  - reducible says a round curve is kept, not which one: finding the
    reducing curves would let the card show the tubes (Caruso's figure 3
    draws the nine round curves of five strands, and follows them through
    each factor);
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
