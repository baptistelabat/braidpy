# Changelog

What changed in each release of braidpy.

## Unreleased

### New

- **A Jacquard lace machine's card, as cardboards to cut**
  (`braidpy.making.lace_planform`): `planform_svg` writes a sheet in
  millimetres, a strip for each step (`1`, `2`, `3`…) one under another, with
  the holes of both its lines (anticlockwise along the upper side, clockwise
  along the lower), two pin holes, groups of three holes to link the strips
  (the gears' holes, all on one grid, are in segments between them with two positions left empty at each, a gap two holes wide, as each machine has them: `32F 16/16`, `48F 16/18/14`, `64F 16/16 + 16/16` for two strips a step, side by side, the first gears on the right one, numbered from the right), and the numbers on their own
  layer to engrave, gears numbered from the right end, each hole's number on
  a reference layer that is neither cut nor engraved, to open in Inkscape and cut with a laser. The strip's width
  (21 mm, whatever the machine: it depends on the cardboard), the gear's hole (8 mm), the gap, the pins' distance (293 mm) and the
  length (340 mm, those of 32 gears, longer for more) are settings; in Braid
  Studio they are fields of the lace machine, folded away under **Cardboards to cut**
  as the yarn's are, with the pin and lacing holes' diameters, the distance between
  the two lines, the positions left empty at a group, the gears in each segment
  (`CardPlanform.empty_positions`, `segments`…) and the side of the number, so that
  any machine's measurements can be given; **Cardboards to cut (SVG)** is in
  **Save…** and a **Cardboards** tab, after **Other ways**, shows the sheet. A card
  that repeats is cut as its smallest unit only (`card_unit`).
  `planform_html` (and **Save…**) also give it as A4 pages to print at true
  size, to join, and a check print: one strip with every gear's hole punched,
  on the diagonal of a page, to lay on the machine before cutting
  (`planform_pages`). The layers are in the order to make them: numbers to
  engrave, **Cut 1: holes**, **Cut 2: horizontal lines** from the top of the
  sheet to its foot, and **Cut 3: vertical sides** last, so that no strip
  falls before; no outline round the sheet.
  The engraved numbers are strokes of a single-stroke font (Hershey's, the new
  dependency `hershey-fonts`, which Braid Studio's build bundles).
- **The suggestion dialog asks for a picture** of the braid (a link to an image
  or a photo, if the sender has one) and says that a braid already in the catalog
  can be suggested again for a change of colours that stands out: the link keeps
  the colours chosen.

- **Suggest a braid for the catalog, with no account** (Braid Studio, **Suggest
  for the catalog**, on braidpy's own site): a small dialog sends the braid shown
  (its link), its name, where it comes from and who to credit, and how to reach
  the sender if they wish, to the maintainer through Web3Forms, which keeps the
  maintainer's address out of the page; a hidden box catches robots. It is read
  by hand and nothing is published by itself. The dialog also offers the same as
  a prefilled GitHub issue.

- **The "Make it as…", "Also made as" and "Nearest braids" entries in Braid
  Studio are real links**: right-click gives "Open link in new tab". "Make it
  as…" also offers the braid word itself, to make again or copy.

- **Structured braids start colored by track** in Braid Studio: a horn gear
  machine (one with colors of its own, as a multiband's bands, keeps them), an
  Ashley sinnet and a kumihimo disk whose colors nobody chose (a disk of your
  own, Edo yatsu, Naiki, and mojikou.sakura.ne.jp's, which the file gives no
  colors for). Where they have several tracks, one of them of several strands,
  each track is in shades of one color along it, as the *Shades of each
  group's color* scheme does, instead of a color taken by strand number; with
  every strand alone on its track, or all going round one, the colors they had
  stay, and so do the colors an author chose (Kongo, Hira naiki, Kaku yatsu,
  Hayatomo genji, Rikyu arare...). Braid words keep the palette. Colors chosen
  by hand still win. `CatalogedMobidai.by_track` says which.

- **The front page's catalog opens a braid from anywhere on its line**, as its
  title does (a link inside it, a selection of its text, Ctrl or Cmd click
  keep their own meaning). The picture, clicked, is enlarged over the page
  until closed (the button, Escape, or a click outside); where there is a
  pointer, it grows beside it at its own size on hover. Both have the braid's
  name as a legend.

- **Round curves** (`braidpy.round_curves`): `kept_round_curve` says which
  round curve a reducible braid keeps, and in which conjugate (the braid
  read from another start, with the conjugator): `RoundCurve`, `round_curves(n)`
  (Caruso's figure 3: nine for five strands) and `round_curve_path`, where
  the strands inside go through each factor. `Braid.is_reducible` asks it,
  the same answer. `RoundCurve.tube()` says which strands of the braid as
  given run together as the tube. Braid Studio's card says which, and the
  braid diagram draws the other strands fainter (not hidden) while the word
  typed is the braid described, with *Read from* the braid read from where
  the curve is round. A new rewrite button, **Show one tube**, writes the
  braid `c · y · c⁻¹` (the same braid, only the word changes), `y` the braid
  read from where the curve is round, and the diagram sets `y` apart by two
  lines with a ring round the tube at each (`RoundCurve.tube_form`,
  `words.tube_section`). A braid may have several tubes
  (`round_curves.round_tubes`, each told once): pressed again, the button shows
  the next, with the same word for the same tube, until the last, then says
  every tube is shown. `Braid.is_reducible` looks at the braid as written, and
  as read from each of its crossings, before the summit sets, so a braid that
  keeps its curve as it is needs no conjugator.
  `conjugacy.sliding_circuit_conjugators` gives each braid of the sliding
  circuit set with what conjugates to it.

- **The ring program, without a braid word between** (`docs/source/ring_program.md`,
  its own page, moved out of *Making a braid*): `lace.card_from_program` makes
  a lace card from a ring program, the step back from `card_program`, and
  `hexagonal.routed_from_program` a hexagonal programme from one that is a row;
  `routed_program(braid)` is now `routed_from_program(from_braid(braid))`, the
  same programmes. A program a machine's rule does not allow is refused, with
  why.

- A page of the documentation, **Converting between braiding methods**
  (`docs/source/conversions.md`), tables from which braiding method to which
  braidpy converts, directly in Braid Studio or in braidpy, or through the
  braid word, and how exactly; with the diagonal the conversions inside one braiding
  method, and the list of what is missing and uneven.

- **Weaves as braids** (`braidpy.weaving`, `catalogs.weaves`): one weft strand
  going out and back over and under the warp threads, a crossing each way it
  goes over or under, so a weave is the braid of its picks. Plain, twill 2/2,
  satin of 5, basket 2×2 and herringbone twill are in the catalog and among
  Braid Studio's examples (with French titles), each as a weaver's draft
  (threading, tie-up, treadling: `weaving.drawdown`); honeycomb wants a draft
  checked against a source and is left for later. A test follows the strands to check that the
  weft goes over just the threads each pick says.
- **`ConjugacyClass`** (`braid.conjugacy_class()`,
  `braidpy.conjugacy_class`): a braid read from any starting point, equal
  when conjugate (proven, as for a pattern) and hashed by a key of its
  strands, writhe, permutation's cycle type and summit infimum and
  supremum. `w` and `w w` are two classes and one pattern. The inverse,
  mirror image, powers and roots go through to classes, and `circuit()`
  gives the sliding circuit set, a canonical piece of the class.

- Braid Studio's card **draws the normal form** of a braid word of up to 400
  crossings in it, as Caruso's figures do: the half twists Δ, each a heavier
  line, and the permutation braids, each set apart from the next by a line

- Braid Studio's braid diagram **sets apart the parts of the normal form**: when
  the word typed is the braid's left normal form (after **Normal form**, then
  **Braid**), a line runs between the permutation braids, and a heavier one
  between the half twists, as in Caruso's figures, up to 400 crossings
  (`garside_canonical_form.normal_form_marks`).

- **Caruso's pseudo-Anosov braids** (`catalogs.braids.caruso`, k = 2 and 3 in
  the catalog): five strands, `(σ₂σ₁)^(3k+1) σ₄^(2k+2) σ₃ σ₄^(2k−1)`, whose
  super summit set grows exponentially. braidpy agrees with the paper:
  infimum 0, supremum `4k − 1`, neither periodic nor reducible, and a super
  summit set well over its `2^(2k−2)` bound (424, 2428 and 10784 braids at
  k = 2, 3, 4). Issue 342.

- **Cyclic sliding** (`conjugacy.cyclic_sliding`, `sliding_circuit_set`,
  `is_rigid`, `has_rigid_conjugate`), after Gebhardt and González-Meneses:
  a part of the super summit set that is often far smaller, 14, 22 and 30
  braids for Caruso's k = 2, 3, 4. `Braid.is_reducible` asks it where the
  super summit set is past the limit and the braid is not periodic (the same
  answer as the super summit set's on 277 random braids and cables checked),
  so Caruso's k = 10 is told pseudo-Anosov. `Braid.infimum`, `supremum`, `canonical_length`,
  `summit_infimum` and `summit_supremum` give a braid's Garside invariants.

- An Ashley sinnet from a shape can lead its strands round the disk the way
  the book's #3058 and #3059 do, all anticlockwise (**Way strands go
  round**, `direction="anticlockwise"`, `sinnet_from_shape(all_right=True)`),
  where it led them only the usual way, odd spaces anticlockwise and even
  ones clockwise. The braid word is the same; the marudai sends the strands
  the other way round. Where a shape makes the book's moves in the book's
  order (#3045, #3047, #3049, #3051, #3057 to #3059, #3070), the disk's
  steps are now the book's exactly.

- Ashley sinnets from a shape can be made with **opposite strands together**,
  as the book makes a square or an oblong on a corner: the moves in a
  new order and the strands as many across the centre as the shape is
  symmetric (`order="opposite"`, `making.ashley.symmetric_counts`). The
  book's #3070, #3073 and #3074 are now made by their shapes: the same braid
  as the book's, where a shape's own order made another, asymmetric, one that
  looked like a diamond.

- Braid Studio groups a kumihimo disk's strands, and a braid word's, a
  second way, by **loop**: the cycles of the permutation of the braid made,
  after the tracks. A drifting disk's tracks, which come out the same
  whatever the cycles, become fewer loops as cycles are made (kongo gumi's
  two groups of four are one loop after two cycles, two again after eight);
  the **Groups** menu chooses.

- Braid Studio colours all the strands by a scheme from the **Colors** menu
  above them: random (and another draw), rainbow, a color for each group,
  shades of each group's color, and a pattern of shades along each group
  that repeats with each period that fits every group (light and dark in
  turn for an even number of strands, three shades for a multiple of
  three). A group is a track, the closed path strands go round: a
  machine's yarns are grouped by the curve the track plan draws their
  carrier on, and by slot cycle, a sinnet's by the track of the moves
  that take them, a disk's by the slots they go through, a word's by the
  cycles of its repeating unit's permutation, a cable's by bundle (`strand["group"]`,
  `strand["place"]` and `result["groupings"]`, `horn_gear.carrier_curves`,
  `horn_gear.carrier_cycles`, `making.ashley_solid_sinnet.strand_tracks`,
  `making.mobidai.strand_orbits`).

- Kaku yatsu's moves are made in pairs, each with the one across the disk
  from it, as the braid is made by hand: 6 steps a cycle, not 12. The braid
  is the same.

- Moves made at the same time on a kumihimo disk are written in a
  parenthesis, `(1>15, 17>31), (25>7, 9>23)`: one step for the page's
  stepping and the disk's animation, as the hands make them, the braid
  being the one the moves one after the other make
  (`apps.web.parse_move_groups`, `Move.together`,
  `CatalogedMobidai.together`). Strands moving together in a step now
  make their crossings in the order listed, where they were refused.

- Kaku yatsu, a kumihimo disk braid of 8 strands (12 moves a cycle, on 32
  slots, in blue and orange), among the mobidai braids
  (`catalogs.mobidai.KAKU_YATSU`), from the photo of it that issue 120 points
  to.

- Hayatomo genji, a kumihimo disk braid of 20 strands (32 moves a cycle, on
  32 slots, in orange, green and pink), among the mobidai braids, from
  mojikou.sakura.ne.jp's video of it
  (`catalogs.mobidai.HAYATOMO_GENJI`).

- Braid Studio's shapes can be painted: drag over cells to mark or unmark
  them all, or with Shift drag a rectangle round them, and **Room to
  paint** offers up to 12 rings of cells round the shape, not only the
  one beside it, so any shape is made in a few strokes. The braid made
  from a shape is unchanged.

- Braid Studio places a disk braid's and a sinnet's strands where they start,
  on the drawing, at its very first step (or the caret in **Strands start in
  slots**, **Strands in each space**): on a disk, click an empty slot for a
  strand there, drag a strand to start it in another slot (its moves
  follow), click it to take it off (Shift-click to start a move from it; with its moves and its colour); on a
  sinnet, a **+** in each space adds a strand, a strand dragged to another
  space starts there, a click takes one off. **Undo placing** undoes the
  last. The edits are `web/starts.js`, tested on every braid of the mobidai
  catalogue against braidpy (`tests/test_starts_js.py`).

- On Braid Studio, a disk braid's or a sinnet's moves open at their start,
  none made, to step through — they opened at the last — and a shape's
  move buttons are greyed where they do nothing: going back at the start,
  all of them before the shape is drawn.

- Braid Studio's card says which braid it is of, under its title, when it
  is not the one drawn as asked: a word as typed, not made yet, or the
  braid drawn, the form changed since.

- Braid Studio laid out anew, each part with one job: a bar across the
  top — the name, **Look braids up**, the sponsor link, **ⓘ** for what the
  page is, the language; on the left the form, its fields scrolling and
  **Braid** always in sight under them; on the right the braid — a card
  with a tab each for **This braid**, **Strands** (its colours, which were
  under the form) and **Other ways** (also made as, nearest braids, make it
  as…, notes), folded to its tabs when not wanted, and under it the 3D
  view, the cross-section and the view from above one above the other at
  its right. The form changed, each value of the card shows `--` until the
  braid is made again; a word's are found again as it is typed, before its
  yarns are laid (`braidpy.apps.web.facts`, new).

- A band word drawn on Braid Studio: its diagram, which stopped at the
  first colon (*Cannot read “:2 …” as a generator*), has a row for each
  letter, the two strands swapping behind those between; a cell clicked
  between neighbours writes their letter, a drag across a row the letter
  of the strands at either end. `web/word.js` reads band letters as
  `braidword.parse_band_word` does, `tests/test_word_js.py` running both.
  A band letter's strands cross *behind* those between, as
  `σ_{t-1} ⋯ σ_s ⋯ σ_{t-1}⁻¹` makes them, σᵢ's strand in place `i` in
  front: the docs said in front.

- Braid Studio's braid diagram has an empty row above the first, as under
  the last: a crossing clicked there goes before the others, the word
  written again around it.

- From Ashley's moves back to the shape on Braid Studio: a sinnet made
  from a shape has **From its shape** above its drawing, which opens the
  shape — the book's that a shape draws, by the catalogue
  (`catalogs.solid_sinnets.DRAWN`), or moves of your own that a shape on
  a grid makes, with strands more or less in its spaces as they have
  (`making.ashley.shapes_from_moves`), kept only if that shape's sinnet
  is the same, move for move.

- A sinnet from a shape seen from above as its track plan on Braid
  Studio, as a machine is: its bobbins going round the shape's tracks, as
  the drawing shows them, in step with the braid; and no marudai, whose
  moves the sinnet's are not, a moving strand going over the crown
  (`making.track_plan`: `bobbins_at`, `bobbin_trajectories`,
  `track_paths`). The drawing's bobbins are worked out in
  `web/bobbins.js`, of which `making.track_plan` is a port, checked
  against it. To make the braid by its bobbins (`bobbins_job`, and
  `making.carried.eyes_job`, which a machine's `carriers_job` now hands
  its carriers' eyes to), the moving bobbin is still to be lifted over the
  crown: the bobbins going round on the deck do not make the sinnet.

- A braiding machine's tracks drawn on Braid Studio as a shape's track
  plan draws its tracks: as thick, with a curved arrow outside each gear
  a track runs round, the way its carriers go there, in the panel and the
  view from above. One drawing for both (`web/trackmarks.js`), and the arcs
  a track runs round its gears given by braidpy
  (`making.horn_gear.visualization.track_arcs`, which `track_curves` now
  draws from). A lace or hexagonal machine, driven by its card, has no
  tracks: inside each of its intersecting gears, thin and dashed in grey,
  the circle its bobbins may go round, at their radius, with a curved
  arrow each way the card turns it
  (`possible_tracks`, `ProgrammedMachine.turning_ways`).

- A shape's sinnet opened on Ashley's stand at once, by **On Ashley's
  stand** under its track plan: the same braid as your own sinnet, its
  moves to make and change, with no searching for it. The shape's drawing
  carries it (`stand`, `making.ashley.sinnet_spec`). On the card, *Make
  it as…* gives that sinnet too, as it does a sinnet made on the stand,
  rather than searching for one.

- Ashley's method, from a shape, on Braid Studio: the **Braid** list
  gives the braids grid by grid, each grid's first a single cell (the
  book's #3070 on squares, #3045 on triangles) to draw your own from;
  the braid chosen sets the **Grid** and **Shape**, said as plain text
  till another is chosen. A slanted L, U and hollow rhomb join the skewed grid's
  braids, so that every shape has one (`Shape.one_cell`,
  `Shape.grouped_by`).

- Braid Studio's **Braid** button says how many times the braid is made,
  the number beside it: "Braid 6 times". It takes the place of each way
  of making's own field — Repeat, Cycles, Passes of the card or of the
  programme — the same in a link.

- A shape kept symmetric while it is changed: under **Keep it symmetric**
  on its track plan, the symmetries its grid allows — the square grid's
  quarter and half turns and mirrors across, up and on the diagonals, the
  triangular grid's sixths of a turn and mirrors every twelfth — chosen
  one by one, and drawn on it, a mirror's axis dashed, a turn's arc
  outside; a cell is marked with its images under them, about the
  shape's centre, and under all they make together
  (`making.ashley.GRID_SYMMETRIES`, `cell_images`, `shape_center`).

- A braid word made by clicking on Braid Studio: its drawing sits on a
  grid, a row a step and a column between each two neighbouring strands,
  each row's σs in front of it; a cell clicked crosses its strands one
  way, then the other, then not at all, the word following. A row holds
  several crossings at once, written in parentheses, `(1 3) -2`, which
  the page now reads as braidpy does (`braidword.parse_process`).

- A braid's roots, the unit it repeats however it is written: a braid
  ``c`` with ``cᵏ`` the braid, or proof there is none
  (`conjugacy.braid_root`), and the root repeated most
  (`conjugacy.largest_root`). Every left normal form a root's super summit
  set could hold is tried, their half twists and length the braid's summit
  ones divided by ``k`` (Lee–Lee), roots of one ``k`` being conjugate
  (González-Meneses). Braid Studio's **Smallest repeating unit** finds it
  so.

- A braid word in a row rewritten in place on Braid Studio, by buttons
  under its diagram, the braid made again: its mirror image across its
  length or across its width, turned around (`Braid.turn_around`, half a
  turn about its length), without its handles, in its normal form,
  written out until pure, or cut to its smallest repeating unit
  (`apps.web.rewritten`). The normal form's word is
  `garside_canonical_form.normal_form_word`.

### Changed

- **The Dehornoy floor, said as it is.** `GarsideCanonicalFactors.dehornoy_floor`
  was only a bound, and the same one for both normal forms, though the field it
  halves counts Δ in Artin's form and δ, a `1/n` turn, in Birman, Ko and Lee's:
  a full twist, floor 1, came out `n // 2` in the second (3 on six strands).
  It is now `dehornoy_floor_lower_bound`, which takes the form into account
  (`kind`, `"artin"` or `"band"`: `n_half_twist // 2` or `// n_strands`); the
  old name answers, warning, for this release and the next. The floor itself
  is `Braid.dehornoy_floor()`, found by Dehornoy's order from that bound.

- The page's "Track" and "Loop" groups of a word and a disk are made by one
  function, `apps.web._result.grouped_by_cycles`, rather than three copies of
  the same comprehension: the same groups for every build.

- `braidpy.making.ashley` (1774 lines) keeps the search for a sinnet and the
  sinnet from a shape; what finds a shape from a sinnet's moves, and the grids
  (`move_groups`, `shapes_from_moves`, `grid_shape`, `grid_outline`, `Cell`,
  `GRIDS`, `cell_images`...), is `braidpy.making.ashley_grid`. The old names
  answer, warning, for this release and the next. The same shapes and sinnets.

- *Further reading* lists Krauskopf, Rauh and Hein (2025), on listing all the
  collision-free carrier arrangements of maypole braiding machines, beside the
  other maypole machine simulations.

- `braidpy.making.lace` (1296 lines) keeps the card, its text and its reading
  back; the search for a card, `lace_card` and `ring_card`, is
  `braidpy.making.lace_search`. The old names answer, warning, for this release
  and the next. The same cards for every braid.

- `braidpy.apps.web.machines` (1144 lines) is three: the lace machine's and
  the hexagonal machine's sources, with their entries, are `apps.web.lace_machines` and
  `apps.web.hexagonal_machines`. The sources are offered in the same order, and the page's
  JSON is the same for every build.

- `braidpy.apps.web.disks` (1041 lines) keeps the kumihimo and mobidai
  sources; Ashley's sinnets and shapes are `apps.web.shapes` (`shape_drawing`
  and `shape_of` too). `braidpy.web.disks` still answers for both, warning.

- `horn_gear.visualization.animate` (296 lines) is a scene of what its frames
  share and three functions that build a frame's traces; the same figure, byte
  for byte, for the machines compared.

- Braid Studio has one palette in its scripts: `colours.js` takes `PALETTE`
  from `schemes.js` rather than writing it a second time. Nothing changes on
  the page.

- **braidpy needs Python 3.11 or later**, and is tested on 3.11 to 3.15. Python
  3.10 had been failing the daily run since the web app took `typing.NotRequired`
  and the tests `tomllib`; both are in 3.11, and 3.10 is nearly at its end of
  life. (`braidpy.geometry.weave.mesh`'s edge normal is also typed so that
  mypy accepts it on every numpy.)

- `braidpy.conjugacy_class` and `properties.conjugacy_class`, which listed a
  few conjugates by the generators, are now `braidpy.conjugates` and
  `properties.conjugates`: it was not the conjugacy class, which is
  `braid.conjugacy_class()` now. The old names keep working, warning, for
  this release and one more; `braidpy.conjugacy_class` is the module of that
  class now, and still answers a call as the function did.

- Braid Studio is ready to make a braid a second sooner on every visit:
  Python no longer works out what can be made, which the page already has
  from the site (`catalog.json`, made with it) — 1.2 s of the 3.8 s
  before braidpy was ready, here. A site without it is still given
  braidpy's.

- Braid Studio's card no longer looks for a shorter word, which took
  seconds for a word of some hundreds of crossings (4.5 s of the 4.8 s
  #3045 took to lay, more in a browser) before the braid could be shown —
  a braid word's page shortens it, **No handles** and **Smallest repeating
  unit** — nor writes the braid in band letters: choosing **band** as a
  word's layout does.
- Braid Studio's layout control converts a word typed: the same braid
  written in a row, round a ring or in band letters, instead of the text
  read anew. The rewrites under the diagram apply to every layout, each
  worked on the braid and written back in the word's own; **Normal form**
  is Garside's in a row, Birman, Ko and Lee's in band letters, and not
  offered round a ring. Which layouts each rewrite is offered for is data,
  `Word.rewrites`, sent to the page in the catalogue.
  `MOST_CROSSINGS_SHORTENED` goes.

### Fixed

- **The braid diagram no longer greys strands by itself**: a braid that keeps a round curve (a reducible one, as handle reduction often gives) had its other strands drawn fainter whenever its word was typed. They are now drawn fainter only in the word that **Show one tube** writes, where the tube is the point; the card still says which strands run together.
- `conjugacy.same_pattern` no longer tells apart a braid and a conjugate of it
  whose words repeat differently: `(σ₁σ₂)²` and `σ₂⁻¹(σ₁σ₂)²σ₂` are one pattern,
  but the second word repeats nothing, so its "repeating unit" was the whole
  word, with another writhe, and the fingerprints told them apart before any
  search. The pattern is now the braid's own root repeated the most times
  (`largest_root`), found only where the word's unit could be a power, up to
  `conjugacy.ROOT_MOST_STRANDS` (7) strands, and not for a unit whose crossings
  cancel (any number of repeats would be possible); beyond these the word's unit
  stands for it as before. `similarity.fingerprint` is still of the word's unit, which
  its module now says.

- The documentation builds with no warning of its own: a field list in
  `carriers_job`'s docstring, and the README's link to the licence (now the
  licence's own page, which PyPI shows too).

- An Ashley sinnet made from a shape is made on a marudai, as the same sinnet
  from its moves is, the default now: it was only tightened sideways, a
  thin bundle of yarns on a ring, where the sinnet from its moves took its
  cross-section's shape (a triangle for #3047). Its moves are the same (a
  test says so for #3059), and its track plan is still the view.

- On Braid Studio, the bobbins of an Ashley sinnet, drawn from a shape or
  on the drawing of a solid sinnet, are in the colors of its strands: those
  chosen for them, changing as they are.

- On Braid Studio, the strands on the drawing of a kumihimo disk are in the
  colors of the braid — the catalogue's, or those chosen, changing as they
  are — not in colors of their own.

- A braid of a few strands made on a marudai round a core — a lace
  machine's card, or a disk's moves — is laid on a ring wide enough for
  the core (`ring_trajectories(core_diameter=...)`). Three strands passed
  inside almost over the axis, so the braid was blown up tenfold to clear
  the core and laid in steps of three diameters, too long for tightening
  to keep its yarns apart.

- A braid word the page cannot read is no longer drawn as the word before
  it was.

## 0.5.0 — 2026-12-15

A release of wider braids and new machines, and of braidpy sorted into
areas. Hexagonal braiding machines
arrive, with and without switches — the lace machine's grid, and RWTH
Aachen's and Herzog's — a braid made on them by a programme read off the
strands, and Braid Studio's **Make it as…** writing that programme for any
braid with a gear a strand. A braid is said to be **uniform** — its strands
one curve at even phases — exactly when its repeating unit takes them round
one cycle, and braids of one track, even unevenly filled ones, are searched
for among the small ones. Strands become **bundles**: a braid of braids is
made and found again, the plait laid double among them, and braids are told
apart faster by proofs of difference — Burau and Lawrence–Krammer–Bigelow
among them — before the exact ones are asked. Carriers are followed round
their machine and the yarns carried by them, the settling shown as beads;
weaves lie snug on shapes, cubes and tubes that fork; and Braid Studio's
form is drawn anew — your own machine click-drawn, its fields in the order
given, a field's help behind a ?. Ashley's shapes are drawn as a track
plan, its bobbins going round, cells marked and changed at once; and
thirty-three kumihimo disk patterns of mojikou.sakura.ne.jp join the
catalogue, 16-kongo's spirals among them. braidpy itself is sorted into
areas, each a folder importing only from those below — `catalogs`,
`visualization`, `geometry`, `making`, `apps` — the core, braids as words,
staying where it was: what moved keeps its old name, warning, for this
release and the next.

### New

- Braids of one track (`braidpy.one_track`, docs: *Braids of one track*):
  a braid is **uniform** — its strands one curve at even phases, as
  carriers evenly spaced round one track — exactly when its repeating unit
  takes the strands round one cycle (`uniform_root`, `is_uniform`); a braid
  of one track, unevenly filled, is some of a uniform braid's strands
  (`Track`). Either needs a period of at least `Track.minimum_period`, a
  yarn diameter per strand for a uniform braid, however wide: Braid Studio
  says so on every braid's card.
- Braids of one track, searched for (experimental): the uniform braids
  listed as primes are, shortest first (`uniform_braids`), and those of one
  track unevenly filled (`one_track_braids`), a braid looked up among them
  (`find_track`); several tracks and cores, read off the word
  (`uniform_track`: the square braid two tracks of two, the rectangular
  braids two of seven and of ten) and searched for (`n_tracks`,
  `n_cores`); a uniform braid written by another unit, (σ₁²σ₂)² for
  (σ₁σ₂)³, found by its power (`uniform_power`); a period measured where
  the bound is not reached (`parametric_braid.laid_period`).
- A machine's carriers grouped by the track they share, each at its phase
  (`horn_gear.tracks.tracks`): one track for the plait and three
  for the three-band machine, where `slot_cycles` counts a path entered
  at another time as another track.
- The theory manual opens on braids in space (docs: *Braids in space:
  geometric and parametric*): a geometric braid, strands that never turn
  back nor meet, the same braid however moved without cutting, and points
  moving in a disk; braidpy's parametric braid, each strand a curve of its
  height, laid from a word or read off a yarn, and the word read back; a
  strand against a yarn. Two figures; the glossary's *geometric braid* and
  *parametric braid*.
- Braid Studio's card says when a braid is **split**, braids side by side on
  strands that never cross, and which strands each part has
  (`Braid.strand_groups`, `Braid.is_split`). Its *Closed up* line goes: what a braid
  closes into depends on how many times it is made.
- Hexagonal braiding machines (`horn_gear.hexagonal`): six-slot gears on a
  hexagonal grid, their circles cutting each other's, driven by a programme
  a line a step: without switches, as a lace machine on a grid, or with a
  two-slot rotor at each switch, between each two neighbours and on each
  edge slot, as RWTH Aachen's and Herzog's (7 gears, 30 switches),
  neighbours then turning together and a rotor's half turn taking a bobbin
  across. Examples of each (`machine_catalog.HEXAGONAL`), and Braid
  Studio's *Hexagonal braiding machine*, your own programme too, its
  yarns settled sideways, by physics, or by their carriers through a
  forming ring (not on a marudai, the bobbins crossing a whole grid).
  `horn_gear.ProgrammedMachine` drives the lace machine and the hexagonal
  ones alike. A hexagonal machine's braid is read from 15° off its grid's
  rows (`BraidingMachine.view_angle`, `flat_word(angle=)`): seen along them,
  notches lie level, one behind the other, and its words were misread.
- A braid as a programme for a hexagonal machine with switches, its
  bobbins routed across the grid, one to a gear
  (`making.hexagonal.routed_program`, `horn_gear.hexagonal_routed`): the
  strands along a line of gears, each crossing the two gears turned to face
  each other across a rotor and the rotor turned, its sign the rotor's way.
  Any braid with a gear a strand: the rectangular braids of 14 and 20 on 19
  and 37 gears. Braid Studio's **Make it as…** gives it for every braid:
  a link that makes it on the hexagonal machine, its programme to copy or
  download. Your own hexagonal programme's title counts its gears, not its
  rotors too.
- A braid's crossings in layers, those of a layer made at once: its
  Cartier–Foata normal form (`Braid.layers()`), its number of steps
  (`depth()`), the braid with its layers as steps (`layered()`), written
  `(σ₁σ₃)σ₂(σ₁σ₃)` (`format(layered=True)`) and read back
  (`braidword.parse_process`). `parse_word` reads crossings in
  parentheses, and `format()`'s own `σ₁σ₂⁻¹`, subscripts and all.
- Braid diagrams in layers (`Braid.plot(layered=True)`, `draw_diagram`,
  `strand_paths`): crossings that touch no strand in common side by side,
  at one height, as braid-visualiser's compact style drew them before
  braidpy drew its own diagrams; as many heights as the braid's depth.
- The Lawrence–Krammer–Bigelow representation, faithful for every number of
  strands: `properties.lkb_matrix_mod`, and `lkb_image_mod`, a braid's
  matrix times a vector without the matrix, modulo a prime at integers q
  and t.
- Cables are found whose bundles lie together only from another point of
  the word: where alike strands line up, or among the braid's conjugates
  (`find_cabling(conjugates=True)`), with where they were read from
  (`Cabling.start`, `Cabling.whole()`). `conjugacy.summit_conjugators`
  gives each of a braid's summit conjugates with the braid taking it
  there. Braid Studio's card says after which braid the bundles come
  together.
- `find_cabling` rules a grouping out by its Burau matrix, modulo a prime,
  before comparing braids crossing by crossing: a long braid that is no
  cable is answered in a second or two rather than minutes
  (`properties.burau_matrix_mod`).
- Braid Studio's card says a cable's bundles are twisted when each is only
  turned whole, so many half turns, rather than braided
  (`Cabling.inside`, `cabling.half_twist_power`).
- Braid Studio's *Make it as…* makes a cable whose bundles are laid side
  by side as its outer braid on a kumihimo disk, each bobbin wound with its
  bundle's yarns together: the plait laid double (ABOK #2972) is three
  bobbins of two yarns, five moves a repeat, rather than six bobbins and
  sixteen.
- Braid Studio makes braids of braids: *Braid of braids* takes a braid
  word and makes each of its strands a bundle, one size for all or one
  each, its strands side by side, twisted or braided inside, through every
  repeat or all at one end; each bundle in shades of one colour.
  `braidpy.cabling.cable_each` makes the inside once each repeat, and
  `slid_to_end` slides it to the braid's end.
- Braid Studio: draw your own horn gear machine. Under *Gears that mesh*,
  click to put gears down and drag them about: snapped next to the gears
  placed, on the square grid of a matrix machine or closing a ring, only
  which gears mesh is written; placed freely, where each one is, too. Gears
  that touch mesh; a contact clicked unmeshes them, or gives it to another
  part of a split gear; a gear chosen takes a slot more or fewer, splits in
  two or joins again. The text and the drawing follow each other.
- A horn gear machine may be placed: every gear's centre given in its
  graph, as `A@1.5,-2`, keeps the machine as placed rather than laid out,
  each contact where its neighbour lies (`machine_from_graph`), and is
  written back so (`graph_of`). Braid Studio's own machine takes it too.
- Cabling, braids of braids (`braidpy.cabling`): every strand of a braid
  made a bundle of strands, laid side by side, twisted or braided inside,
  `β ∘ (β₁, …, βₙ)` (`cable`); and the bundles found again in a braid made so
  (`find_cabling`). Braid Studio's card says when a braid is a cable: its
  outer braid, to make on its own, and what runs in each bundle. Ashley's
  #2972, the parallel double flat sinnet, is in the catalogue, made as the
  plait laid double; as a braid it is #2971.
- The documentation introduces its subjects with pictures of Braid Studio:
  the front page, the plait and its card, a kumihimo disk, the marudai,
  Ashley's stand and a sinnet from its shape, a braiding machine, the lace
  machine, a braid made by its carriers, a laid rope, a weave over cubes.
  Each is described in `docs/screenshots.toml` and taken by `make
  docs-screenshots`; clicking one opens the braid in the studio. They may
  be a little behind between releases, but `make release` refuses to tag
  while any is.
- Each pull request changing the documentation has it published, under
  `docs-pr/<number>/`, until it is closed, and a release's is published when
  its version is tagged. The site's front page lists everything published —
  each release's documentation and develop's, both studios, and each open
  pull request with its studio and documentation — written again at each
  publishing (`.github/pages_index.py`); `studio-pr/` sends on to it.
- Braid Studio in three places: `studio/` is the last release, built when a
  version is tagged; `studio-beta/` is `develop`; and each pull request
  changing the studio has its own, `studio-pr/<number>/`, listed at
  `studio-pr/` and taken down once the pull request is closed. A studio's
  address ending in `#235` opens pull request 235's, to compare a braid
  across branches. They are published in minutes rather than the better
  part of an hour: the catalogs and the braids made with the site are kept
  from one build to the next by braidpy's code, and the front page's
  pictures shown as last taken (`snapshots.py --stale`) but by the night's
  build and a release's.
- Woven strands drawn snug (`braidpy.geometry.weave.snug`, issue #217): lying on the
  shape as yarns drawn taut over it would — straight across each face, round
  each convex edge, the strand over riding on the one under, touching — laid
  in closed form from the weave's trace, without iteration. Braid Studio
  draws them so by default (**Drawn**), the loose drawing kept to compare;
  `weave()` is unchanged.
- A weave over a tube that forks is read as a braid
  (`braidpy.geometry.weave.woven_word`, `weave.examples.forked_tube`): every strand
  runs from the trunk's rim into one leg, and the word, read up the shape
  seen from the side, says which strands go into which leg and how they are
  interlaced above the fork. Braid Studio's **Woven over a shape** offers
  tubes forking in two and in three, and one that splits round a hole and
  closes, and gives the word of any weave that is a braid in its info card,
  to make as a braid word. Crossings are found exactly between the heights
  the strands are known at, however close together.
- Braid Studio weaves over a shape (**Woven over a shape**, and **Weave
  over a shape** on the front page): over the regular solids, balls of
  squares and of triangles, a torus, a mat, a tube and a basket
  (`braidpy.geometry.weave.examples.SURFACES`), or over cubes stacked into a shape —
  a cross in three dimensions, a staircase, a ring that is a torus, or your
  own, typed as `x y z` each — the braid woven over the surface
  (`braidpy.geometry.weave.examples.cubes`, `CUBE_SHAPES`), drawn on it, smoothed
  (`weave.geometry.smoothed`, a Catmull–Rom spline through the strand's
  points). Two cubes touching along an edge only are refused, named.
  The strands are flat, as a basket's splints, lying on the surface
  (`weave.geometry.strand_normals`), wider than thick by the **Width /
  thickness** chosen; the **Yarn diameter** is how far apart they pass
  crossing.
- Braids woven over a mesh (`braidpy.geometry.weave`): strands laid over the faces
  of any oriented mesh, one strip across every edge, crossing at its middle,
  over and under in turn — a plain weave — and drawn as a `ParametricBraid`
  (`weave`). The strands are the mesh's zigzags (`trace`): a tetrahedron
  weaves three, a cube four. A tube of quads weaves the diamond braid, read
  round its axis as a machine's braid is, as a test checks. The
  specification it implements the first case of, and notes on the rest, are
  in *Braiding over a mesh*.
- Braid Studio's **Import B3D…** is in the toolbar, beside **Save…** and
  its "For braid3dmin (B3D)", whatever the braid shown: a braid3d design is
  read as your own disk braid, as before, but no longer from the bottom of
  the disk braid's fields.
- `braidpy-mcp --http [host:]port`: braidpy's tools served over streamable
  HTTP, for the client that reaches the server across the network — a
  hosted one, a registry's runner. `braidpy-mcp` alone serves them over
  stdio, as before. A test drives the server as a client does
  (`tests/test_mcp_server.py`).
- Thirty-three kumihimo disk patterns of mojikou.sakura.ne.jp join the disk
  braids' catalogue, Braid Studio's among them: from yatsuse and Yedo
  yatsu gumi to 24-Yoshiwara tsunagi and 28-mitake, read from the
  patterns' file (`catalogs/data/kumihimo_disk_patterns.csv`,
  `catalogs.mobidai.mojikou`). Those that run on a disk as the file gives
  them are offered: their threads' slots given, each cycle of moves made
  into empty slots and coming round to where it began, or turned round
  the disk as a kongo spiral's. 16-kongo's Z and S spirals and 28-kongo
  inazuma have their threads' slots worked out from their moves: in
  pairs, not every other slot swapped as the file had them, the S
  spiral's lost move restored. Those the file leaves to their diagrams
  wait.
- Ashley's shapes drawn as a track plan, as the cover of Claudia Wollny's
  book draws one: each track in its colour, an arrow along each line, kept
  clear of the others, and a curved arrow round each space the way its
  track turns, the spaces numbered outside the figure. The bobbins go
  round their tracks, move by move or played round after round. A click
  on a curved arrow turns its track the other way; on a bobbin, takes its
  strand off, and on the empty one beside a turn, gives that space one,
  the braid then your own (`-3` in **Strands more or less in spaces** for
  a strand taken off space 3). Cells are marked by clicks, in the shape to
  take off and beside it to add, and changed at once by **Change the
  shape**: a cell that can't change alone, the others then meeting at a
  point only, changes with another. A **?** by **Track plan** says all a
  click does.

### Changed

- However it is settled, a braid word, in a row or in band letters, is
  laid in a line, as from a flat machine, and a ring word round a ring, as
  from a disk. A braid word settled by physics was laid round a ring, and
  a ring word settled otherwise in a line.
- braidpy is sorted into **areas**, each importing only from those below:
  applications (Braid Studio, the MCP server, the catalogue by topology),
  catalogs, visualization, manufacturing, geometry, core and foundation,
  listed in `pyproject.toml` and checked by `make layers` in CI. What was
  in the wrong area moved, its old name still answering, with a
  `DeprecationWarning`, for this release and the next:
  - drawing a braid is `visualization.diagram.draw_diagram(braid)`, its strands as
    curves `geometry.parametric_strand.parametric_strands(braid)`: `Braid.plot` and
    `Braid.to_parametric_strands` go (`Braid.draw`, in the console, stays);
  - a kumihimo or a sinnet is animated by
    `visualization.disk_animation.animate_kumihimo` and `animate_sinnet`, as a mobidai
    already was: `Kumihimo.animate` and `AshleySolidSinnet.animate` go;
  - the shapes of a laid rope and a braided tube (`lay_radius`,
    `rope_helices`, `tubular_braid`, `tubular_braid_radius` and their kin)
    are `braidpy.geometry.tubes`'; `annulus_braid` keeps the ring's words;
  - `Track.laid_period(d)` is `geometry.parametric_braid.laid_period(track, d)`;
  - looking among the catalogue's braids is `catalogs.braids.similar` and
    `catalog_braids`; `similarity.nearest` ranks the braids it is given;
  - Braid Studio's own ways of making a braid, `making.for_page` and
    `sinnet_for_page`, are `web.making`'s;
  - the catalogues are one package, `braidpy.catalogs`: `catalog` is
    `catalogs.entry`, and `braid_catalog`, `machine_catalog`,
    `mobidai_catalog` and `solid_sinnets_catalog` are `catalogs.braids`,
    `catalogs.machines`, `catalogs.mobidai` and `catalogs.solid_sinnets`;
    a package adds to a catalogue under its new name, as `machines`
    (`machine_catalog` is still read, with a warning);
  - drawing braids is one package too, `braidpy.visualization`:
    `braid_diagram` is `visualization.diagram`, `disk_animation`
    `visualization.disk_animation`;
  - and a braid's shape, `braidpy.geometry`: `parametric_strand`,
    `parametric_braid`, `symmetric_braid`, `crossing_strands`, `tubes`,
    `rope`, `form`, and the packages `take_off` and `weave`, each under
    `geometry.` (`geometry.take_off.sources`…);
  - and the making of braids, in `braidpy.making` with the ways of making
    one already there: `horn_gear` (and each of its modules), `kumihimo`,
    `mobidai`, `ashley_solid_sinnet`, `ring_program`, `marudai` and
    `carried`, each under `making.` (`making.horn_gear.model`…);
  - and what braidpy is used through, `braidpy.apps`: `web` (Braid
    Studio's side, and each of its modules), `tools`, `mcp_server`, `b3d`
    and `topology_catalog`, each under `apps.`; the `braidpy-mcp` command
    runs `apps.mcp_server`. The core, braids as words, stays where it was:
    `braidpy.braid`, `braidpy.similarity` and their kin.

- A horn gear machine's slots, as a carrier set off from each at step 0
  goes round them, are its **slot cycles**, not its tracks:
  `horn_gear.tracks.compute_tracks`, `compute_track` and `tracks_summary`
  are `slot_cycles`, `slot_cycle` and `slot_cycles_summary`, the old names
  still answering, with a `DeprecationWarning`, for this release and the
  next. Its tracks are `horn_gear.tracks.tracks`.
- A multiband machine's carriers are drawn as a cable's bundles are: each
  band in shades of its colour, lighter and darker in turn, so the bands
  are told apart and, within one, each carrier from its neighbours
  (`MultibandLine.carrier_colors`, `utils.bundle_colors`). A bundle too
  large for the shades' step is given shorter steps, its shades within
  `utils.SHADE_MOST` of its colour, short of white and black.
- Braid diagrams (`Braid.plot`, `draw_diagram`) draw the console's yellow
  strand in goldenrod, which can be seen on a white page. `draw_diagram`
  takes a colour for each strand (`colors`), and a cable's bundles get
  their shades from `utils.bundle_colors`.
- The drawn editor colours each gear and its name green or red as it
  turns: gears that mesh turn opposite ways, so the two colours say at a
  glance which gears mesh with which; each separate machine begun as it
  pleases. A cross where a gear could go takes the colour of the turn a
  gear there would join, and the error's red where it would mesh gears of
  both turns — a ring of an odd number, that cannot turn (web/gearmodel.js,
  web/gears.js).
- Comparing braids (`==`, `is_trivial`) first asks what can only prove
  them different: the strands' ends, the crossings' signs, the Burau
  matrix and the Lawrence–Krammer–Bigelow image of a vector, modulo a
  prime; then decides exactly, by handle reduction for words of up to 200
  crossings (`HANDLE_REDUCTION_MOST_CROSSINGS`), by the Garside normal form
  for longer ones. The same answers; on long random words, braids that
  differ are told so a thousand times faster, equal ones 2 to 10 times.
- Packages add to braidpy's catalogues under the entry point group
  `braidpy.catalogs`, as braidpy's names are spelled. The group's name
  before, `braidpy.catalogues`, is still read, with a `DeprecationWarning`,
  for this release and the next.
- Braid Studio's catalogued braids are longer where they were short for
  their width: each sinnet, kumihimo disk braid and shape example that,
  settled on a marudai, came out shorter than it is wide now comes with
  cycles of its own, enough to be half as long again as wide (twelve at
  most for a sinnet or a shape). They are kept with the braids
  (`catalogs.entry.Entry.cycles`, `catalogs.solid_sinnets.CYCLES`,
  `catalogs.mobidai.CYCLES`, a shape example's `cycles`), offered to the page
  as the braid's own default, and the front page's pictures show them so.
  Cycles given in a link are made as asked.
- Braid Studio is built faster. A pull request builds and tries the page
  without the braids made with the site, in minutes rather than up to an
  hour. On `develop` and for a beta, the front page's pictures are kept
  from one build to the next, by what each shows and the code drawing it,
  and only those of braids new or changed are taken again, several at once.
  The site is rebuilt from nothing every night.
- Tightening measures its distances directly, where `numpy.linalg.norm`'s
  overhead sat in the innermost loops: a braid tightens in about four fifths
  of the time it took, with the same result.
- A gear of your own machine, drawn, is easier to choose: a click on a gear
  is the gear's wherever it lands, the contact keeping only the gap between
  the two rims; the gear chosen is drawn over its neighbours, in a bolder
  tint; and the gears are named in a row under the drawing, one to click to
  choose, for a machine too big to click its gears in. A drag or a click to
  place lands where it is meant when the drawing is fitted whole into its
  box, as it is when the machine is taller or wider than the box.

### Fixed

- Woven braids are pictured for the front page as soon as they are drawn,
  rather than waited on till the time allowed ran out: the pictures' step
  of a build takes seconds, not twenty-five minutes.
- A gear added to a machine, drawn, had as many slots as "Slots per gear"
  said, and none where it said nothing: an empty field — as it is until
  braidpy has said what the machine chosen before is — drew the ghost
  crosses without their dashed gear, and a gear added unseen, of no slots.
  The drawn editor reads the empty field as braidpy does, its default of 4
  (web/gears.js).
- A horn gear machine of your own can be typed in again: every keystroke
  asked braidpy to lay the machine out again (seconds for one of many
  gears, in the page), so typing a long graph queued minutes of asks and
  the machine seemed to follow only the drawn editor. The form asks once
  the typing stops (machine.js), the worker answers only the newest ask
  (worker.js), and `machine_geometry` draws a machine once, from what it
  said before.
- The documentation and Braid Studio of a pull request closed while it
  could not be merged stayed on the site (#254's): GitHub starts no
  `pull_request` workflow for it. They are taken down on
  `pull_request_target`, which it starts even then, and every publishing
  takes down the pages of each pull request no longer open
  (`.github/gh_pages.sh`).
- `properties.burau_matrix_mod` and `burau_polynomial_mod` took a 0 in a
  word, a place kept, for a crossing, and changed the matrix's last row:
  σ₁·0·σ₂ was not σ₁σ₂.
- `find_cabling(conjugates=True)` finds a cable whose outer braid is not
  pure, its bundles each ending where another began, as the plait laid
  double once rather than three times. It also says where the braid is
  read from (`Cabling.start`) in a crossing or two, as σ₂ for the plait
  laid double seen after σ₂, rather than as the conjugator the super summit
  search ends with, a word of 81 crossings for that same braid.
- A ring of gears' braid is read from carriers sampled half a sample
  late, between the moments a step starts: on a symmetric machine, as a
  square of gears placed by hand, carriers come in line with the centre at
  those moments, crossed at once, and some crossings were lost. The
  catalogue's words are unchanged, but for the tubular braider of 12's,
  the same braid with its commuting crossings in another order.
- `Braid.is_reducible` follows the round curve through the normal form's
  factors, wherever they carry it: a cable, whose bundles go round the
  braid and come back, was said to be pseudo-Anosov.
- Braid Studio draws a braid before saying which of periodic, reducible or
  pseudo-Anosov it is. Classifying some braids of a few dozen crossings
  takes seconds natively and a minute in the browser, and the braid waited
  for it: `1 -2 5 -4 3` on 6 strands, repeated 12 times, only to be told
  "too much to tell". The card now says "working it out…" and fills in its
  kind when known (`web.build(..., kind_now=False)`, then `web.classify`).
  Built in Python, braids are classified as before.
- Tightening no longer lets yarns pass through each other where it draws one
  into a kink. Contact is looked for between samples, and a yarn pushed one
  way above a level and the other way below it could step two diameters
  sideways between them, across another yarn: the braid came out another
  braid. No step between two free samples may now grow past half a
  diameter, or past its length as laid (`take_off.LONGEST_STEP`), in
  `tighten_yarns` and the page's `tighten.js` alike. Braids tightened change a little, and Braid
  Studio's settled braids are settled again once.
- Braid Studio no longer runs an old braidpy with a new page. The wheel
  kept its name from one build to the next, and a browser that had kept it
  installed it with a newer catalogue, which then named braids the old
  braidpy did not know ("Unknown shape 'split'"). Each wheel now lies in a
  folder named by its fingerprint, and the manifest naming them is fetched
  afresh.
- Two samples of different yarns on the very same spot — where a braid laid
  coarsely puts them, or a degenerate one — had no direction between them to
  push along, and stayed stuck on top of each other however long the braid
  tightened: they are now parted along the radius round the axis, one sample
  out and the other in, or along +x where they sit on it — in Python, and,
  matching it step for step, in the page's `web/tighten.js`. A test tightens
  two yarns laid exactly one upon the other, and the page tightens them
  alike.

### Documentation

- The braid algebra page has a figure for each section, drawn by
  `scripts/gen_docs_figures.py`, which checks the claim each one
  illustrates: the group, Artin's relations, a handle reduced to nothing,
  a word shortened, the twists, a conjugate and the same conjugate
  repeated (`(c b c⁻¹)ᵏ = c bᵏ c⁻¹`), and the plait laid double.
- The braid representations page begins with a braid in space: the plait
  drawn in depth, then seen from three sides, each view's shadow and the
  word it gives, the plane chosen and the braid the same; and the braid algebra page shows a
  conjugate as the same braid seen from another side, the view turned past
  where two ends line up.
- A release is made by `make release` (`scripts/release.sh`): from an
  up-to-date `main`, with `pyproject.toml`, `server.json` and
  `CHANGELOG.md` agreeing on the version and no tag of it yet, it tags and
  pushes, stopping first with what to do when any of these fails. `make docs`
  runs Sphinx in the project's environment (`uv run`), and `make doc-deploy`
  fetches `gh-pages-multi` itself (`npx`); the developer guide says the steps.

## 0.4.0 — 2026-11-27

braidpy tells braids apart by what they are, and makes them more ways.
Four kinds of "the same braid" — the same word, the same braid, the same
pattern repeated, the same knot or link — each with its own `==`; normal
forms of its own, Artin's and the band generators', so math-braid is no
longer needed; whether a braid is periodic, reducible or pseudo-Anosov.
Horn gear machines are written as their graphs, with split gears, cores and
axials anywhere, sized for their bobbins; a tube is made as a tube on a lace
machine; disk moves are made in band letters where that is quicker;
Ashley's sinnets come from the shape they take, and 37 more of his plat
sinnets join the catalogue. Braid Studio speaks French, makes braids round
a core, and steps through a disk's or a sinnet's moves. braidpy's names now
take American spelling (`color`, `center`, `catalog`), the old ones still
answering, with a warning.

### New

- 37 more of Ashley's plat sinnets as braid words (`braid_catalog.ASHLEY_PLATS`,
  #2976–#3019): French, flat, twill, duplex and doubled-edge sinnets led to
  the centre, and square, half-round, ellipse and round sinnets by the square
  sinnet's method, each written as the book gives its leads ("u3 o1", under
  three, over one) and made by `AshleyPlat`. What the book says of them holds:
  #3018 is #3001, #2989 divided equally is #3003 turned end for end, and #2999,
  #2965, #2967 and #2968 are the sinnets already catalogued.
- Which of periodic, reducible or pseudo-Anosov a braid is, on Braid
  Studio's card and in `tools.describe_braid` (`nielsen_thurston`): said
  of braids of few strands and crossings, the super summit set looked
  through only so far — past that, the card says it cannot tell.
- Whether a braid is reducible (`Braid.is_reducible`): some of its strands
  gathered into groups, fewer groups than strands, each running inside one
  tube, the tubes themselves free to braid — a round curve round consecutive
  strands, two of them at least, all but two at most, brought back to itself.
  Asked of the super summit set `conjugacy` computes, a reducible braid
  having a conjugate there that keeps a round curve (Benardete, Gutiérrez
  and Nitecki 1993; Calvez 2014, theorem 10).  With `Braid.is_periodic`,
  this says which of periodic, reducible or pseudo-Anosov a braid is.
- A machine's braid as a ring word round an axis
  (`braidpy.horn_gear.word.ring_word`): an axial, or any spot one could be
  fed at, the core the machine braids round if not said (`default_axis`).
  The turns are kept, so with the core kept as a strand
  (`annulus_braid.cored_word`) it is the braid the machine makes round a
  yarn fed there: a tube is not a flat braid curled up. `shortened()`
  shortens it, the relations read round the ring
  (`shortening.shortened_ring`, `annulus_braid.turns_last`).
- A tube made as a tube on a lace machine (`making.lace.ring_card`): a
  ring word's strands go round across the seam, a pass need not bring
  them home, and the card's braid round the core is the word's. A
  machine's tube is the fewest steps that repeat (`horn_gear.word.ring_unit`):
  2 of the 16-carrier tubular machine's 16. Braid Studio's **Make it as…**
  makes a braid made round a core so — a ring machine's, a ring word's —
  in far fewer steps (that machine: 5 a pass instead of 34), round a core
  of yarn. `RingProgram.ring_word` reads a program round its ring.
- Four kinds of "the same braid", each with its own `==` and hash
  (`braidpy.braid_word`, `braid_pattern`, `closed_braid`): `BraidWord`
  (`braid.word()`), the same crossings;
  `Braid`, the same braid; `BraidPattern` (`braid.pattern()`), the same
  braid made over and over, proven by conjugacy where it can be; and
  `ClosedBraid` (`braid.closed()`), the same knot or link, by its loops,
  linking numbers and Alexander polynomial, however many strands.
  `conjugacy.same_braid` is now `same_pattern`, which is what it tells;
  the old name is kept. The topology catalogue groups braids by pattern
  key, with the same 91 topologies as before.
- Catalogues from outside: a package of a site's own adds braids to
  braidpy's catalogues (`braidpy.catalog.extended`, entry points in
  the group `braidpy.catalogues`), as braid-designer adds machines of its
  own without braidpy knowing them. A profile's `packages` name the
  site's packages: the build runs braidpy with them, installs their
  wheels in the page, and merges the words of their braids from their own
  `locales/`. A profile must now give `packages`.
- Braid Studio in French, or another language: a profile's `language`
  (`web/profile.toml`) names the catalogue its pages are shown in,
  `web/locales/fr.toml` for French, each text braidpy writes in English,
  in Python or in the page, put into it as it is shown (`web/i18n.js`).
  A site opens in its profile's language, braidpy's in English,
  braid-designer's in French with `language = "fr"`; a menu at the top of
  each page switches between them there and then, the braid on show kept,
  and remembers the choice (or `?lang=fr` in a link). A profile must now
  give `language`.
- A design saved by braid3d (`.b3d`) read as a mobidai braid
  (`braidpy.b3d.mobidai_from_b3d`, `braidpy.web.from_b3d`): its yarns in
  their colours, its moves and its repeat, on a disk of as few slots as
  hold its yarns. In Braid Studio, **Import a braid3d design** under the
  mobidai braids fills your own with it and makes it. Ashley's #3054, as
  designed in braid3d, is the sinnet the catalogue has from his drawing;
  disk braids and sinnets saved for braid3d read back as the same braid.
  `braidpy.b3d` is braidpy's one reader of the format (`read_b3d`,
  `write_b3d`): `braidpy.craft_design_online` and its `BraidModel` are
  gone, and with them the dependency on `dataclasses-json`.
- A braid saved for braid3dmin writes, with each step, where the yarns are
  before it, as braid3dmin's own files do; and a strand moved half a turn
  or more, as kumihimo takes one across the disk, as two steps each less
  than half a turn, since a move's angles say only the short way round: it
  was written going the other way round. The angle of a disk's slot is
  one rule, `slotAngle` in `web/marudai.js` (`braidpy.marudai.slot_angle`),
  which `web/b3d.js` and `braidpy.b3d` use.
- Braid Studio built under another name, crediting and linking otherwise:
  what the site calls itself, whom it credits, where it links and whether
  search engines are welcome are a profile (`web/profile.toml`), and
  `web/build.py --profile` builds the site with another. With braidpy's
  own, the pages are as before. How a private site would build on braidpy
  without forking it: *A site of your own* in the developer guide. The
  studio no longer names braidpy while loading, nor in *Also made as*.
- The catalogue's horn gear machines written as their graphs, as a machine
  of your own is (`machine_catalog`): the gears that mesh, where they feed
  axial yarns, and, should it be given one, the carriers it starts with
  (`machine_from_graph(..., axials=, loading=)`,
  `described.read_axials`, `read_loading`, `BraidingMachine.with_loading`).
  `horn_gear.examples` builds them so. Each is the machine it was, with as
  many carriers, but its slots may be numbered from another one round and
  it loads itself: the tubular braids of 12 and 16 now start on other
  slots, and a loading written for a machine as it was may load it
  otherwise. The machines braiding
  several bands at once are built as before. A soutache's or princess
  braid's cords are named after their gear (`axial_A`).
- A machine written as its graph puts a gear's contacts where the layout
  has them whenever whole slots can say so exactly, and only otherwise as
  evenly as its slots allow: the ring of four gears now has each gear's
  contacts a slot apart, as they are, rather than two.
- Every place a horn gear machine could feed an axial yarn
  (`layout.axial_spots`: up each gear, down each ring of gears with room),
  drawn in Braid Studio on the machine: a click loads a spool there or
  takes it off (**Axial yarns**, `axials` in a link, `none` for none).
- Split gears in a machine of your own: a gear split into parts on one
  axle, written `A-B1 B2-C B1+B2`, in two parts or more (`H1+H2+H3`),
  anywhere in the graph; each part's neighbour stands where that part's
  horns come round. Every catalogued machine, the twin plait and the
  three-band machine among them, is written as its graph, and "Your own
  machine…" starts from any. A tree of gears now branches round a gear
  meshing with three or more, rather than piling them on one another; and
  a machine's yarns are drawn off fast enough that two passing the same
  point, as a split gear's parts' carriers do, are a diameter apart.
- A machine braiding round cores has a braid word: each core is a strand
  of it, standing still where it rises through the deck, which the
  carriers pass in front of or behind (`horn_gear.word.flat_word`,
  `annular_word`; they refused such machines). Soutache, princess and the
  triaxial braid now have their word, crossings and permutation in Braid
  Studio, and join the catalogue of braids by topology. Soutache's word
  read off the machine is the one read off its yarns hanging in space,
  cords and all.
- Any horn gear machine, written as the gears that mesh: `A-B B-C C-D D-A`,
  a gear with its own slots `A:6` (`horn_gear.described.machine_from_graph`;
  `graph_of` writes a machine back so). Each gear's direction and contacts
  are worked out from the graph; a ring of an odd number of gears, or gears
  in separate machines, are refused saying why. In Braid Studio, **Your own
  machine…**, starting from the machine chosen before. Studio now reads a
  machine's braid round its ring whenever its gears make one, not by its
  name.
- A machine's carrier tracks in Braid Studio, as the demo draws them: on
  the machine to load, and in the view of it turning, each track in a
  colour of its own (`horn_gear.visualization.track_curves`, which the
  demo now draws its tracks with too). A machine's braid gives them in its
  timeline (`tracks`); otherwise every build is as before.
- Braid Studio's front page: every braid it offers as it comes, in a table
  to filter by name, by what makes it, by strands, by the loops it closes
  into and by writhe, each with a picture of it settled, its links (the
  book, videos, pages) and what else makes the same braid, and opened in
  the studio at once (`braidpy.web.braids`, `web/home.js`,
  `web/snapshots.py`). The studio itself is now `make.html`; old addresses
  naming a braid go on there.
- Each catalogued braid's links, as data: where it comes from and where it
  is shown made, each a title, a kind (book, article, video, page, post)
  and a web address (`catalog.Link`, `Entry.links`; `Entry.reference` is
  now the first link's title). The addresses that were in the catalogues'
  docstrings and notes are there now, and go out with the topology
  catalogue (`topology_catalog.export`), for Braid Studio to show.
- Tightening a braid as a window on an endless one rather than a piece
  held at both ends (`take_off.Periodic`, `tighten_yarns(periodic=...)`):
  the yarn leaving the fell end of the window runs on into the top of it,
  so the braid is not pinched where it was held. The window must be a
  whole number of periods; `take_off.Periodic.closing` finds the wrap a laid braid
  closes on. Without it, tightening is as before. In Braid Studio,
  **Sideways, endless** under *Settle the yarns* (`web/tighten.js`, tested
  against braidpy step for step).
- Whether a braid is Brunnian: pure, and trivial once any one of its
  strands is taken out, as the Borromean rings' braid (`Braid.is_brunnian`,
  with `Braid.without_strand`; it raised NotImplementedError). Braid
  Studio's card says so of a pure braid.
- A braid made by its carriers (`braidpy.carried`): a horn gear machine's
  carriers go round at the machine's real size, each pulling its yarn at a
  steady tension up through a forming ring into the braid taken off above,
  the yarns held where they cross by friction. Drawn near, and to scale
  beside the machine (`examples/demo_carried.py`).
- A triaxial braid among the machines: the tubular braid of 16 round an
  axial yarn up each of its eight gears, as a triaxial braider feeds them
  up its hollow horn gear spindles (`horn_gear.triaxial_braid_16`; J. H.
  van Ravenhorst's thesis on the references page). At every axial the
  carriers going round one way pass it on one side and those going the
  other way on the other, so it lies between the two sets. Braid Studio
  says how many cores a machine braids round, where it said "a core" of
  the soutache's two cords and now these eight.
- A kumihimo or mobidai braid can be made round a core in Braid Studio,
  down the disk's middle, of yarn or rigid, as a machine's core is.
- The marudai makes a braid round a core: up the braid's axis, of yarn or
  rigid, each move passing beside it (`braidpy.marudai`, `web/marudai.js`).
  A disk braid, a lace braid made from its card, or a lace machine's round
  its core, is made on the marudai with it.
- A tubular machine, or a lace machine of six gears or more, can braid
  round a core in Braid Studio, of yarn or rigid, down the hole its ring of
  gears encloses (`horn_gear.ring_core`); soutache can braid without its
  cords. **Core** replaces **Cores**, which said only how stiff a machine's
  own cores were: links made with it make the same braid.
- A lace machine's braid can be made on a marudai in Braid Studio: the
  braid grows at the fell as the card turns the gears, each gear's turn its
  two notches swapping bobbins. Worked out from the card alone
  (`making.lace.card_program`), without building the machine or loading
  what it needs.
- The multiband machines draw every carrier of a band in that band's colour,
  so the bands can be told apart in the braid they make together; a band
  shown alone keeps its colour (`BraidingMachine.carrier_colors`).
- A line of horn gears that braids three bands at once: the 10-15-10
  machine of the Atelier de Tressage (`braidpy.horn_gear.multiband`). Where
  two bands meet, a six-horn gear is split between them, three horns each, so
  each band turns its carriers back on a gear of its own and the bands never
  meet. Its 35 carriers run the whole machine, shown in Braid Studio whole
  or a band at a time, with the smallest such machine beside it: two plaits
  braided at once on three gears, the middle one split.
- Braid Studio's **Make it as…** makes the braid on a lace machine too: the
  card it shows is a link to your own lace machine, loaded with that card and
  its bobbins, at an address of its own. Bobbins can be named by their
  notch, `A-B`, as the card names them.
- Four kumihimo disk braids shared by Richard Buenger: edo yatsu, naiki,
  hira-naiki and uneri-maru-genji (`braidpy.mobidai_catalog`).
- Braid Studio steps through a disk's or a sinnet's moves, as through a
  machine's: ⏮ ◀ ▶ ⏭ or the caret in the moves typed show the strands after
  any move, without undoing it. A move clicked goes in at the cursor.
- Whether two braids are the same braid however written, proven rather than
  measured: `braidpy.conjugacy.same_braid` decides conjugacy by the super
  summit set. It proves edo yatsu and ABOK #3070 different, and the flat
  braid of 6 and ABOK #3021.
- A sinnet from the shape it is to take, as Ashley draws it
  (`braidpy.making.ashley.sinnet_from_shape`): lines across the shape
  parallel to its sides, turning at the outline in bights, the bights the
  stand's spaces and the lines its moves, in the book's order or space by
  space. Triangles are the book's #3045, #3047, #3051 and #3059 exactly,
  #3049 with a strand more at each corner (`corner_spaces`), #3057 made
  space by space; flat oblongs, with their chisel edges, #3071 and #3072. A
  shape may turn back, as an L or a U, its lines cut in pieces, or have a
  hole, its bights numbered with the outline's, an inner one between two
  outer ones, so that the sinnet goes round the hole as a tube does. Its
  tracks (`shape_tracks`) can each be made the other way round. On a grid,
  a shape is its cells, squares, squares cut on their diagonals or
  triangles (`grid_shape`, `grid_outline`); on the diagonal grid its
  outline may run on a slant, its lines across and up (`grid_lines`): a
  square standing on a corner has the lines of #3073 and #3074, an oblong
  on a corner those of #3075.
- And back, from a sinnet's moves to its shape: the moves grouped by the
  direction of their lines (`move_groups`), the same at any size for shapes
  drawn on one principle, say the grid, and their number the size; the
  shapes of that grid with as many lines are kept if they join the very
  spaces the moves join (`shapes_from_moves`). Every shape on a grid comes
  back so, and the book's #3045 to #3051, #3059 and #3070 to #3075. The
  book's sinnets that a shape draws say so in the catalogue
  (`solid_sinnets_catalog.DRAWN`), and Braid Studio's list of shapes' braids
  is made from it.
- In Braid Studio, **Ashley's method, from a shape**: a grid, square,
  diamond or hexagonal, and a shape it offers to start from (an oblong, an
  L, a U, a hollow square; a square or an oblong on a corner; a triangle or
  a hexagon), or one of thirteen braids made so; drawn once made, its
  cells, tracks and spaces clicked to change the shape, turn a track round
  or add a strand.
- Two split gears may mesh once for each pairing of their parts
  (`A1-B1 A2-B2 A1+A2 B1+B2`), as a matrix of split gears wants: they touch
  at one contact, the pairing named first handing over at the end of each
  step, the next part way through it (`Connection.phase`). A carrier handed
  on twice in a step is stopped where it meets another.
- A machine is sized for its bobbins: drawn larger, sizes and places
  together, it keeps its carriers further apart in proportion
  (`horn_gear.take_off.clearance`, `Clearance.scale_for`). Braid Studio sizes every
  machine for bobbins of 20 mm (`Machine.bobbin_diameter_mm`) and says how
  large its horns, gears and deck come out; it stops a machine only where
  two carriers come to one point (`horn_gear.take_off.too_close`), which no size
  keeps apart.

### Changed

- braidpy's names are spelled in American English, as Python's and its
  libraries' are (`color`, `center`, `neighbor`, `catalog`) — one rule, no
  exceptions; prose may be British. A test keeps it so
  (`tests/test_spelling.py`). Renamed, the old names still answering with
  a `DeprecationWarning` (`braidpy._renamed`), each for the release that
  renames it and one more:
  `ashley_solid_sinnet.strand_colors`,
  `horn_gear.visualization.colored_tracks`, `horn_gear.word.deck_center`,
  `BraidingMachine.carrier_colors`, `StrandTrajectories.center`,
  `DescribedMachine(centers=)` and its `centers`, the `color=` of
  `BraidGrowth.traces`, and the attributes `b3d.Design.colors`,
  `CarriedBraid.colors` and `AnnularWord.center` (built with the old
  keyword, these three no longer are); the module `braidpy.catalogue` and
  `web.catalogue()` are `braidpy.catalog` and `web.catalog()`, the
  topology catalogue's `catalogue()` is `catalog()`, `similarity`'s
  `catalogue_braids()` is `catalog_braids()`, the mobidai catalogue's
  `CataloguedMobidai` and `CataloguedBraid` are `CatalogedMobidai` and
  `CatalogedBraid`, and each catalogue's `CATALOGUE` is `CATALOG`; the
  catalogue modules keep the names 0.3.0 shipped them — `braid_catalog`,
  `machine_catalog`, `mobidai_catalog`, `solid_sinnets_catalog` and
  `topology_catalog`. Braid Studio's links and the JSON its pages serve
  are unchanged, but the site writes its catalog as `catalog.json`,
  keeping `catalogue.json` beside it for the sites built before it (a few
  months, a release at least), each to be dropped in a later one.
- Braids are compared as patterns (`braidpy.braid_pattern`) where braidpy
  compares them: `BraidPattern.alike`, and `braid_pattern.alike(a, b)` for
  two braids, say nothing measured tells two patterns apart — fast, the
  fingerprints — where `==` proves it. The ways of making a braid, the
  Ashley search and `similarity.similar` check by it, with the same
  results as before. `ring_program.same_braid` is its old name, kept.
  `tools.compare_braids`, and so the MCP server, now also says whether
  two braids are `proven` the same pattern.
- Braids in band generators, braidpy's own
  (`braidpy.band_canonical_form`): `a_ts`, strands t and s crossing in
  front of those between, as round a kumihimo disk or a marudai. Birman,
  Ko and Lee's normal form (`Braid.get_band_canonical_factors`, before
  math-braid's: the same, checked against it, faster) and a braid as band
  letters (`Braid.band_word`, `artin_from_band`). Disk braids spell far
  shorter so: Kongo gumi on 8 strands, 81 crossings, is 43 band letters;
  the 16-strand disk braid, 351, is 117.
  Braid Studio's card gives a braid's band word where it is shorter than
  its word, as a disk braid's is, and Artin's word elsewhere; a band word
  can be typed too (layout **band**: `4:1 1:3`), and the MCP server's
  `describe_braid` gives it.
- A braid is made on a kumihimo disk in band letters where that takes
  fewer moves (`making.disk.disk_moves`): two strands far apart cross in
  three moves, lifted over those between, where crossings of neighbours
  take three each. Kongo gumi takes 129 moves instead of 243, the 12-strand
  disk braid 261 instead of 567, the 8-carrier tubular machine's 78 instead
  of 96; a braid no shorter so, as a flat machine's, is made as before,
  move for move. `band_canonical_form.band_letters` reads a word as band
  letters as it stands.
- braidpy no longer needs math-braid (PyPI 0.8, 2018, unmaintained): a
  braid's triviality, and so `==`, falls back on braidpy's own Garside
  normal form when handle reduction takes too long, and the page no longer
  installs it; the tests still check braidpy against it. The normal form
  (`artin_left_normal_form`, `left_weighted`) is the same, worked out
  another way: the half twists kept at the word's end, each factor made
  left-weighted with those before it in one pass back, the crossings each
  can begin and end with changed only where a crossing moves. Fifty times
  faster: ABOK #3082 on 61 strands against itself rewritten, three seconds
  (math-braid: seventeen).

- In a ring of gears timed so that every contact is on a horn
  (`described`, `layout.time_ring`), the parts of a split gear are
  stacked on their axle, each keeping its own time, the axle as large as
  one part; the bands they join are laid out each alone and put
  together, each split gear's parts half a pitch apart (or j/k of k).
  Two matrices of gears joined by split gears, the split ladder, now each
  braid as they do alone: 28 carriers rather than 14, clear of each other.
  Machines without split gears in a ring are as before.

- A sinnet whose strands all move to the right (`AshleySolidSinnet.all_right`),
  as the book's #3058, #3059 and #3066 to #3069 do: a strand from an even
  space is led anticlockwise too, still from the left of its space. The
  disk, its animation and the mobidai pattern go round as the book says;
  the braid is the same, a strand carried over all being free to swing
  over the top. #3057 and #3058, given one table in the book, now differ
  as the book has them, in this alone.

- Every contact of a horn gear machine hands over when a horn of each gear
  comes round to it: round a ring of six or eight gears of four slots, or a
  matrix of gears of several sizes, the gears are moved and sized so that
  they do (`layout.time_ring`), a contact handing over part way through a
  step where it must. tubular_12, tubular_16 and triaxial_16 build so, with
  the same carriers, period and braid.
- Gears in a ring are drawn to touch, those that do not mesh kept clear
  (`layout.ring_geometry`), rather than shrunk from a spring layout till no
  mesh was too long, which left gears of several sizes running through each
  other.
- A quantity not in SI units carries its unit in its name:
  `making.ashley_sinnet` and `making.sinnet_for_page` take `time_limit_s`.
- Leftovers removed: `braidpy.operations` (its one function, `conjugate(b,
  c)`, is `c * b * c.inverse()`), `braidpy.material_braid` (an early sketch;
  yarns with a thickness are `take_off`'s and `rope`'s), the empty
  `braid_catalog.triangle_sinnet_9` and `triangle_sinnet_10` (ABOK #3057,
  #3058 and #3045 are in `solid_sinnets_catalog`), and `src/braidpy/analytic/`,
  which held only a pointer to *Why there is no closed form*.

- `braidpy.take_off` is a package rather than one module of 1734 lines:
  the trajectories laid and the yarns (`paths`), laying (`laying`),
  contact between yarns (`contact`), tightening (`tighten`), drawing
  (`drawing`), where each source's strands go (`sources`) and a disk's
  braid laid round a ring (`ring`). Every name is imported from
  `braidpy.take_off` as before, and every braid Braid Studio makes with the
  site comes out the same.

### Fixed

- The nearness of a band's new axles to those placed, on a machine of
  split gears, comes out a plain float: it was numpy's, as `np.linalg.norm`
  gave it.
- `Braid.is_periodic()` answers the theorem it quoted: a braid is periodic
  when its nth power or its (n − 1)st power is a power of the half-twist
  Δ, read in the Garside canonical form.  It asked only whether such a
  power was pure, so σ₁² kept every strand's place and was said periodic,
  as was the catalogue's asymmetric_flat4, which is not; a rotation's
  braid, as σ₁σ₂ on three strands, is.
- `hash(Braid)` agrees with `==`: two words for one braid hash alike,
  so a braid is one key in a dict or a set however it is written. It
  hashed the word, while `==` compares the braid itself; it now hashes
  what every word for a braid shares (strands, exponent sum,
  permutation). `word_eq` still compares words.
- The package says where braidpy lives: its repository, documentation,
  Braid Studio, changelog and issues (`project.urls`), for PyPI to show.
  Modules that began with a form (file name, author, date) say what they
  hold instead; `horn_gear.multiband` is in the API reference; and the
  documentation's one link to a section, the marudai round a core, leads
  there.
- Tightening warns when a braid is laid too coarsely for it: it looks for
  contact between samples only, so two yarns whose sideways steps between
  two levels add up to two diameters can cross there unseen, as the
  three-band machine's did. A step of a diameter or more is warned of
  (`take_off.SAFE_STEP`, `longest_step`), for the page's tightening too.
  Every machine is laid well inside it; a two-strand word settled by
  physics, and a lace braid made on a marudai round a core, are not.
- Carriers no longer jump where a line of gears bends. On the three-band
  machine, folded round, and on the 12- and 16-carrier tubular braiders, a
  gear's horns turned rigidly cannot meet both its contacts, so a carrier
  was drawn jumping, by up to a third of a gear, as it was handed on. The
  jump left yarns too long between samples for tightening to see one pass
  through another, and at the three-band machine's seams, where the bands
  pull apart, the yarns twisted together there slipped through each other,
  so the bands came apart into three. Such a gear's horns are now drawn
  spread unevenly, the one at a contact always on it
  (`horn_gear.layout.slot_angles`, `GearAngles`): carriers are handed on
  where they are, and the bands stay one braid when tightened. Which
  carrier crosses which is unchanged; machines whose horns met their
  contacts are drawn as before.
- The 10-15-10 machine is loaded as its drawing is: each eight-horn gear
  carries one carrier each way, as drawn, where both went the same way
  (`MULTIBAND_10_15_10_LOADING`: G3 and G5 carry on slots 2 and 5, G10 and
  G12 on 1 and 4). Every other gear was already as drawn. The braid it
  makes changes; how the bands join does not.
- Braid Studio stepped a big machine's braid, the three-band machine's,
  badly: the page drew the whole braid again at every frame, even when
  nothing moved, so it was slow to answer, and the handle, pressed a few
  times meanwhile, then turned on by itself. The view is drawn only while
  something changes, and a press the page could not answer in time is let
  go. The slider under the view goes a sub-step at a time, an eighth of a
  machine's step or a disk's move, the arrow keys a sub-step and with
  Shift a step, and says which step it is at.
- Braid Studio's machine handle, held part way through a step (▸), went
  back to the step's start to turn it whole when pressed on, ▸ or ▶: it
  now turns on from where it is held.
- A Braid Studio link could carry colours for strands its braid does not
  have: colours chosen on a braid of twenty strands stayed when one of
  sixteen was made after it, and its link listed all twenty. They are let go
  once the braid is made, and empty places after the last colour are not
  written.
- Braids were taken for the same braid when their Alexander polynomial
  vanished and the rest of their fingerprint agreed: edo yatsu with ABOK
  #3070, and the flat braid of 6 with ABOK #3021. The fingerprint now holds
  the characteristic polynomial of the braid's Burau matrix too
  (`properties.burau_polynomial_on_circle`), which tells them apart.
- A braid with a long home braid, read from another starting point, could
  seem another braid: the Alexander polynomial was taken from the Burau
  matrix raised to the repeats, whose entries reach 1e19 for ABOK #3057, and
  lost the digits it cancelled. It is now taken from the matrix's
  eigenvalues, as the Burau polynomial is.
- A braid's fingerprint took a minute when its home braid was hundreds of
  repeats of a long unit (the three-band machine: 210 repeats of 34515
  crossings). Its linking numbers are now summed from the unit once, the
  repeats at once (`linking.linking_matrix(braid, repeats)`), and the Burau
  matrix is built a column update per crossing: five seconds.
- Two words of one long braid could have fingerprints apart, their
  polynomials sampled in floating point: fingerprints now compare the
  Burau matrix's characteristic polynomial computed exactly, modulo a prime
  (`burau_mod`).
- A word of tens of thousands of crossings overflowed its floating-point
  Burau matrix, and `fingerprint()` raised: the matrix is scaled down as it
  grows.
- A machine's flat word missed a carrier passing several others in one
  sample, every later crossing given to the wrong strands; and carriers
  crossing just as a period starts were counted at neither end (flat_4's
  word is twelve crossings, pure every period). A word is read over the
  loading's own period: flat_9's is 18 steps, not 180.
- Yarns passing nearly the same point, as on one split axle, are lifted by
  the take-off rather than drawn out a hundredfold to part them.
- A machine's carrier track is drawn round its loop once: on a machine with
  a long period, the points kept fell laps apart and were joined across the
  deck.

### Documentation

- *Laying out a horn gear machine*: how gears are placed, sized and timed,
  with figures and equations.

## 0.3.0 — 2026-10-24

braidpy grows from braid words to the braids people make: on braiding and
lace machines, kumihimo disks, a marudai and Ashley's stand, laid and
settled in 3D, compared by their topology, and shown in Braid Studio, in the
browser.

### New

- **Braid Studio**, a web page where braidpy runs in the browser: describe a
  braid — a word, a kumihimo or mobidai pattern, an Ashley sinnet, a braiding
  or lace machine — and see it laid, tightened and made in 3D, with nothing
  installed. The braids it offers are made and settled with the site, and
  shown at once. A braid made on a disk can be saved for braid3dmin (B3D),
  bead for bead, its moves as braid3dmin lists them.
- **Braiding machines** (`braidpy.horn_gear`): horn gear (maypole) machines,
  flat, tubular and soutache, and the Jacquard lace machine driven by its
  punchcard; their tracks, collisions, threading and animation, and their
  handle turned by hand.
- **Kumihimo and mobidai disks**, animated from above, and **43 of Ashley's
  solid sinnets** (ABOK #2965–#3082), each worked on its stand, with its
  braid word and its mobidai pattern.
- **A braid made move by move on a marudai** (`braidpy.marudai`), each yarn
  carried over the others and drawn tight.
- **Ways of making a braid** (`braidpy.making`): from a braid word to how to make it — moves
  on a kumihimo disk, a Jacquard lace punchcard, a sinnet on Ashley's stand —
  each checked by reading the braid back off what it makes.
- **Comparing braids** (`braidpy.similarity`, `braidpy.topology_catalog`): a
  fingerprint that does not change however a braid is written, the braids
  most like one, and a catalogue of braids by topology with every way of
  making each.
- **The shape of a braid**: laid in 3D as it comes off whatever made it, and
  tightened; closed forms for the shapes that have one (a laid rope, a
  braided tube, the flat braid); yarns settled by their own physics
  (`braidpy.rope`, `braidpy.form`), in Python and in the page.
- **For AI assistants**: `braidpy.tools`, a few questions answered in plain
  data, and `braidpy-mcp`, an MCP server offering them (`pip install
  "braidpy[mcp]"`).
- Linking numbers, pure braids and their closures, full twists, the braid
  word read in any of its notations (`braidword.parse_word`).
- `braidpy.__version__`.

### Changed

These may need changes to code using 0.2.2.

- **Drawing is an extra**: matplotlib, plotly and imageio are installed with
  `pip install "braidpy[viz]"`; `pyqt6` and `tornado` are no longer
  required. braidpy alone installs in 100 MB rather than 489 MB, and a
  drawing library missing says what to install.
- **Python 3.10 to 3.15** are supported, and tested daily.
- The 2D braid diagram is drawn by braidpy itself, in its own colours.
- `GarsideCanonicalFactors.n_half_twist` counts half twists (it counted full
  ones).
- Handle reduction (`braidpy.handles_reduction`) has a new interface.
- `Braid ==` and `is_trivial()` are decided by handle reduction, math-braid's
  normal form only when it is slow: faster on most braids.
- Drawing libraries, sympy and math-braid are imported only when used.
- `braidpy.ordered_strands`, a stub nothing used, is removed.
- `double_flat3` makes ABOK 2971 by default; `parallel=True`, asking for
  ABOK 2972, raises `NotImplementedError`, as 2972 is not made yet.

### Fixed

- Comparing a braid with the trivial braid crashed; `is_trivial()` looked
  only at the word, so `σ₁σ₁⁻¹` was not trivial.
- Parametric strands stopped short of their end.
- The documentation's 3D example passed a braid where an amplitude was
  expected (issue #8).
- Sinnets of more than 30 strands, made on a marudai, grew hundreds of yarn
  diameters long instead of a few.
- `double_flat3(parallel=True)` gave ABOK 2971, not the 2972 it asked for.
- `braidpy-mcp` without the `mcp` extra ended in a traceback; it now says
  what to install.

### Documentation

- In three parts: a user manual, a theory manual and a developer guide, with
  an API reference covering every module.

## 0.2.2

The release before these notes were kept: braids as words in Artin's
generators, their operations and properties, handle reduction, and their
drawing in the console, in 2D and in 3D.
