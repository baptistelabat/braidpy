# Braid Studio: braidpy on the web

Braid Studio is a web page where anyone can describe a braid — a braid word,
a kumihimo pattern, a disk braid, an Ashley sinnet, a horn gear braiding
machine — and see it laid and tightened in 3D, without installing anything.

```{screenshot} plait
The plait, typed as its braid word: the form on the left, **Braid** under it; the card saying what it is over the braid in 3D, its cross-section and view from above beside it. Click a picture to open it in the studio.
```

This page says what it does and how to use it. How it is built is in the
developer guide.

## Looking braids up

Its front page lists every braid it offers as it comes — each catalogued
braid, each braid word example — in a table, each with a picture of it
settled, as the studio shows it. The table can be narrowed down by what the
braid is: by name, by what makes it, by how many strands it has, by the
loops its strands make when its ends are joined (one, several, or one per
strand, a pure braid), and by its writhe, its crossings counted with their
signs (see {mod}`braidpy.similarity` for what each says). Each row says
what else makes the same braid (the catalogue of braids by topology,
{mod}`braidpy.apps.topology_catalog`), and where the braid comes from and is
shown made: the book, videos, pages ({class}`braidpy.catalogs.entry.Link`).
Clicking a braid opens it in the studio, at once.

```{screenshot} front_page
The front page, its braids filtered by what they are.
```

A braid made round cores — a machine's axial yarns, held straight up
through it, as soutache's two cords or a triaxial braid's eight — counts
each core as a strand standing still, which the other yarns pass in front
of or behind. A lace machine's braid has no figures yet: it has a word,
but the catalogue of braids by topology ({mod}`braidpy.apps.topology_catalog`)
does not take lace machines yet.

## What it does

The studio has a form and a 3D view.

- **Made by** picks the source: a braid word; a braid from the mobidai
  catalogue; an Ashley solid sinnet, or a loop braid's track plan; a braiding machine; a Jacquard lace
  machine; or a braid woven over cubes. Kumihimo's
  `S`/`R` moves are out of the menu for now, but a link to one still makes
  it.

  ```{screenshot} form_source
  Made by, and a braid word's examples.
  ```

- A braid word starts from a list of examples — a plait, a twist, a flat
  four-strand braid, a two-ply, a rope — as the other sources start from
  their catalogues; changing the word makes it your own.
- Each source asks for what it needs: the word and the number of strands; the
  pattern and how often to repeat it; which braid, and for how many cycles.
  The advanced section sets the yarn diameter and how hard the yarns are
  pulled (the tightening steps; 0 lays them with no tension). A field with
  more to say about how to fill it in has a **?** beside its name: pointed
  at, its help shows between the name and the field; clicked, it stays,
  until clicked again (on a touch screen, as nothing is pointed at).

  ```{screenshot} form_fields
  A braid word's form, Yarn and tightening unfolded.
  ```

- A braid word is drawn as it is typed, as a 2D diagram — strands running
  down, the one passing behind broken where they cross — before the braid
  is made, under the title **Braid diagram**, its **?** saying how its
  grid is clicked. It is drawn on a grid, a row for each step of the word and a
  column between each two neighbouring strands (round a ring, one across
  the seam too), each row's σs written in front of it. Clicking a cell
  crosses its two strands there, σᵢ; again, the other way, σᵢ⁻¹; again,
  not at all; the word follows, and an empty row above the first and under
  the last takes a crossing before or after it. A row holds several crossings made at once, none
  sharing a strand, written in parentheses: `(1 3) -2` (as
  `braidword.parse_process` reads it).

  ```{screenshot} word_diagram
  A word drawn as it is typed.
  ```

- Choosing another layout for a word already typed writes the same braid
  in it, rather than reading the text anew: a braid word in a row becomes
  a ring word letter for letter, or a band word in Birman, Ko and Lee's
  letters, never longer; a ring word laid in a row fills its hole
  (`braidpy.annulus_braid.solid_word`); a band word is written in Artin's
  letters again.

- Under the diagram, a word is rewritten in place, in its own layout, and
  the braid made again: **Mirror**, its mirror image across its length, the
  word read backwards with each crossing the other way; **Flip**, across
  its width, the strands taken right to left; **Turn around**, half a turn
  about its length, seen from behind, σᵢ becoming σₙ₋ᵢ, the same braid
  once closed; **No handles**, its handles taken away, Dehornoy's
  reduction; **Normal form**, its left normal form written out, Garside's
  for a braid word in a row, Birman, Ko and Lee's for a band word, none for
  a ring word; **Show one tube**, for a braid in a row that keeps round curves, written
  `c · y · c⁻¹` (the same braid), one curve round in the stretch `y`, set apart
  in the diagram by two lines and a ring each, the next tube each time it is
  pressed ({func}`~braidpy.round_curves.round_tubes`); **Repeat until pure**, the word written out as many times as
  bring every strand home, the repeats kept; **Smallest repeating unit**,
  the braid cut to the unit it repeats, made as many times more: found
  however the word is written — in normal form, with handles — as the
  braid's root repeated most (`braidpy.conjugacy.largest_root`). No
  handles, Normal form and Smallest repeating unit make the same braid.
  Each is worked on the braid and written back in the word's layout; which
  layouts each is offered for is `Word.rewrites`
  (`braidpy.apps.web.rewritten`).

- A disk braid's or a sinnet's **moves** are typed, or clicked on a drawing
  of the disk or of Ashley's spaces. The drawing shows the strands with the
  moves made up to a cursor, the last of them as an arrow; a braid opens
  at its start, none made, and ⏮ ◀ ▶ ⏭ step it
  through the moves, as a machine's handle is turned, and the caret in the
  moves typed puts it on the move it is in. Stepping changes no move: a move
  clicked goes in after the cursor, the ones after it kept, and **Undo
  move** takes out the move at the cursor.

  Two moves a braider's hands make at once are written in a parenthesis,
  `(1>15, 17>31), (25>7, 9>23)`: one step, which the arrows and ◀ ▶ take as
  one (`Move 1 of 2: 1>15 + 17>31`), the moves of it made in the order
  written, so each must find its slot free then. The braid is the one the
  same moves made one after the other make; only the steps differ. A
  parenthesis round a single move changes nothing, and one cannot hold
  another. A catalogued braid whose moves are made together
  (`CatalogedMobidai.together`, the indexes of the moves made with the one
  before) is written so.

  At the very first step, with no move made, the same drawing places the
  strands where they start — or put the caret in **Strands start in slots**
  (a sinnet's **Strands in each space**), which takes it there. On a disk,
  click an empty slot to start a strand in it, drag a strand to start it in
  another, click one to take it off (Shift-click takes hold of it for a move instead): a strand started elsewhere makes
  the moves it made from there, and one taken off takes its moves and its
  colour with it. On a sinnet, each space has a **+** to click for a strand
  more in it, a strand dragged to another space starts there, and
  clicking a space takes a strand off (Shift-click takes hold of it for a
  move instead). **Undo placing** puts the
  strands back as they were before the last. Each change makes the braid
  your own, as changing a move does.
  A sinnet made from a shape — one of the book's that a shape draws
  ({data}`~braidpy.catalogs.solid_sinnets.DRAWN`), or moves of your own
  that a shape on a grid makes, strands more or less in its spaces as they
  have ({func}`~braidpy.making.ashley_grid.shapes_from_moves`) — has, once made,
  **From its shape** above its drawing: the shape, opened as *Ashley's
  method, from a shape* draws it. **Way strands go round** there sets whether
  every strand goes anticlockwise round the disk (as the book's #3058 and
  #3059 have it) or odd spaces anticlockwise and even ones clockwise: the
  braid is the same, the marudai's steps are not.

  ```{screenshot} disk_moves
  Kongo gumi's moves, typed and on the disk, the cursor at the last.
  ```

- A braid word can also be a **ring word**, its strands round a circle as
  on a marudai: `1` to `n - 1` cross neighbours as in a braid word, `n`
  crosses the last strand and the first, across the seam, and `n + 1` turns
  every strand one place round. It is drawn on a cylinder cut at the seam,
  and made on the marudai move by move as written. A turn carries every
  bobbin round together, passing nobody, the braid held: the yarns twist
  into a rope, each as far from its axis as the others.

  ```{screenshot} ring_word
  A ring word, drawn on a cylinder cut at its seam.
  ```

- Or a **band word**, its strands round a circle, any two crossing in front
  of those between: `4:1` crosses strands 4 and 1, `1:4` the other way
  ([in band generators](braid_representations.md#in-band-generators)).
  Its diagram has a row for each letter, the two strands swapping places
  behind those between, as Artin's letters make it; a cell clicked between
  neighbours writes their letter, and a drag across a row the letter of the
  strands at either end.

  ```{screenshot} band_word
  A band word: any two strands crossing behind those between.
  ```

- **Braid of braids** makes every strand of a braid word a bundle of
  strands ({doc}`braid_algebra`'s cabling): *Strands in each bundle*, one
  number for all or one each (`1 3 1`, a strand laid triple between two
  alone); *Inside each bundle*, side by side, twisted so many half turns
  each repeat, or braided by a braid word of its own; and where the inside
  is made, through every repeat or all at one end — the same braid, its
  inside slid along its bundles, though not the same yarns. Each bundle is
  drawn in shades of one colour, and the card says it is a cable, of what.

  ```{screenshot} cabled_plait
  A plait of twisted pairs: each pair twists round itself as the pairs plait.
  ```

- **Your own machine…** is any horn gear machine, written as the gears that
  mesh: `A-B B-C C-D D-A` is four gears in a ring, a gear with its own
  number of slots `A:6`, the others with *Slots per gear* (4 to start
  with), a split gear as its parts joined on their axle, `A-B1 B2-C B1+B2`
  (two plaits side by side), in as many parts as wanted. Gears may be named
  as you like. The first gear named turns anticlockwise, its neighbours the
  other way; a ring goes clockwise from the gear whose name sorts first,
  whichever way the pairs are written. Every gear may also be placed,
  `A@1.5,-2`, to keep the machine as placed rather than laid out. It starts
  from the machine chosen before, written so. braidpy works out the rest — which way each gear turns, where they
  meet, how it loads — as {mod}`braidpy.making.horn_gear.described` says, and
  says why a graph cannot be a machine: a ring of an odd number of gears,
  gears in two separate machines.

  Or draw it, under the text, which follows as you go. *Snap next to the
  gears placed* ticked, a cross marks each place a gear could go: against a
  gear already there, a quarter turn apart round it, the square grid of a
  matrix machine, or against two at once, closing a ring. Click one to put
  a gear there; drag a gear to another; gears that touch mesh. Only which
  gears mesh is written, and braidpy lays the machine out. Unticked, a gear
  goes wherever it is clicked or dragged, drawn in against a gear it nearly
  touches, and stays there: every place is written. A dot marks each
  contact, filled where the gears mesh: click it — in the gap between the
  two rims — to change which parts of a split gear mesh there, or to
  unmesh two gears; a click on a gear itself is the gear's. Gears that
  mesh turn opposite ways: each gear and its name is drawn green or red
  as it turns, each separate machine begun as it pleases, and a cross
  takes the colour of the turn a gear there would join — the error's red
  where it would close a ring of an odd number, that cannot turn. Choose
  a gear by clicking it (or by its name in the row under the drawing, when
  the machine is too big to click) to give it a slot more or fewer (+ and
  − too), split it in two parts on one axle or join them again, or remove
  it (Delete). What
  cannot be a machine — a ring of an odd number of gears, gears apart — is
  said under the drawing, as braidpy says it.

  ```{screenshot} gear_editor
  The twin plait drawn: its middle gear split, a part meshing with each neighbour.
  ```
- A braiding machine is drawn from above in the panel, as it starts: its
  gears, the contacts between them and every slot, its carriers on them,
  and its tracks, each in a colour of its own: the closed paths its
  carriers follow, as the demo draws them
  ({func}`~braidpy.making.horn_gear.visualization.track_curves`), drawn as a
  shape's track plan draws its tracks: as thick, with a curved arrow outside
  each gear a track runs round, the way its carriers go there
  ({func}`~braidpy.making.horn_gear.visualization.track_arcs`). A lace
  machine, its gears turned by its card, or a hexagonal one by its
  programme, has none: inside each of its intersecting gears, thin and
  dashed in grey, the circle its bobbins may go round, at their radius,
  with a curved arrow each way the card turns it
  ({func}`~braidpy.making.horn_gear.visualization.possible_tracks`).
  Click a slot to put a carrier on it or take it off, or type them in as
  `gear:slot`; **Its own loading** puts back the machine's. Two carriers on
  the same point are ringed at once. Carriers that meet as the machine turns,
  or come to one point ({func}`~braidpy.making.horn_gear.take_off.too_close`),
  stop the braiding there: the braid is what it made until then, the note
  says at which step and where, and the carriers that met are ringed where
  they started. Left as the machine loads itself, the loading is not
  written into the link. A note says how large the machine must be for its
  bobbins, 20 mm across or `bobbin_diameter_mm` in the link
  ([How large a machine must be for its bobbins](horn_gear_layout.md#how-large-a-machine-must-be-for-its-bobbins)).

  ```{screenshot} machine_panel
  Nine carriers on a flat machine's single track, and its handle.
  ```

- Its **handle** turns it, a step at a time: ▶ turns a step, smoothly, ◀
  turns it back, ⏮ goes back to step 0, and **Run** turns it until carriers
  meet, or until stopped. Carriers that meet stop the handle, ringed, at the
  step they met. What is turned is always the loading at step 0 — what the
  machine braids with — so a carrier put on a slot at a later step is loaded
  on the slot at step 0 that brings it there; taken off, the same.
  braidpy does the turning (`braidpy.making.horn_gear.handle`) and says where every
  slot and carrier is through each step: the same places as its plotly
  animation, so the page and Python agree. In Python,
  `Handle(machine).turn(5).figure()` is the same handle, drawn with plotly.
- A **Jacquard lace machine** (`braidpy.making.horn_gear.jacquard`) is a ring of
  gears driven by a punchcard rather than geared together: a bobbin sits in
  a notch, where two gears overlap, and the card says which gears turn at
  each step, the anticlockwise ones and then the clockwise ones. It is drawn,
  threaded by hand and turned by its handle as a braiding machine is. Its
  examples are a ring with every gear turning, as a tubular braider, and
  cards punched for braids of the catalogue — the Dutch braid, the plait,
  the weave of 3, two four-strand sinnets, a flat braid of 6
  ({func}`~braidpy.making.lace_search.lace_card`). Its word is read off the
  machine itself, a pass of the card a repeat
  ({func}`~braidpy.making.lace.ring_braid`), and the card is in the notes,
  as punched. The gears and the card of the machine chosen are shown, ready
  to change, as a sinnet's moves are: **Your own card…** takes an even
  number of gears, up to 72, and a card: the gears each step turns, by
  name, a step after another with `/` between — `A C / B / -`, `-` a step
  turning none, and after Z, AA, AB… — or a step a line in 0 and 1, the
  gears turning anticlockwise then those turning clockwise, a digit a gear
  — `1010 0100`. The card is written in the address by gear names, far
  shorter than its digits; the punched card, ● and ○, is in the notes, to
  copy or download. A card that cannot drive the machine says why, in the
  panel.

  **Cardboards to cut** (in **Save…**, with a lace machine) saves the card as
  the cardboards it is punched on, as one SVG in millimetres to open in
  Inkscape at true size and cut with a laser
  ({func}`~braidpy.making.lace_planform.planform_svg`), and the **Cardboards**
  tab, after **Other ways**, shows the same sheet. A card that repeats is cut
  as its smallest repeating unit only: the machine goes round and round its
  cardboards. A strip for each step,
  **1**, **2**, **3**…, one under another from the top, the gears along it from
  the left; both of the step's lines are on it, the anticlockwise gears' holes
  (A, C, E… or 1, 3, 5…) along its upper side and the clockwise gears' (B, D,
  F… or 2, 4, 6…) along its lower, the gears numbered from the right end of
  the strip to the left, and each hole's number written on a layer of its own to read the sheet by,
  neither cut nor engraved. So each line
  has the holes of every other gear only, the holes of both lines on one grid, a gear's hole 8 mm from the next along the strip and from the other line across it. The number is at the right end of a strip, or on a machine of two strips to a step at the outside: the left end of the first and the right end of the second. Each strip also has two pin holes (8 mm, as the gears' holes)
  and three groups of three small holes to link the strips, one on the middle
  and one half on each edge, so that strips one above the other make whole
  holes. **Cardboards to print, A4 pages** saves the same sheet as a web page
  of A4 pages to print at true size, from a browser, on a printer (a strip is
  longer than a sheet is wide: the strips are cut in pages, each with where to
  join the next, and a 100 mm bar on each to check the print by);
  **the check print, on the diagonal**, is one strip alone on a page with every
  gear's hole punched, whatever the card, set at the angle that fits it (about
  33°), its plain ends beyond the outer groups left off when the printer's
  margin needs it, never the holes, the groups or the pins: to lay on the
  machine and check against its gears before cutting (for the 32 gears for
  now, a machine of two strips to a step is not printed so) ({func}`~braidpy.making.lace_planform.planform_html`). The gears' holes are in segments between the groups, as many to each as the machine has them, all on one grid with two positions left empty at each group between two segments (a gap two holes wide from edge to edge, the group between) (`32F 16/16`, `48F 16/18/14`, and `64F 16/16 + 16/16` for two strips to a step, side by side on its row, each numbered by its step, the gears numbered from the right so that the first gears are on the right strip: {data}`~braidpy.making.lace_planform.MACHINE_SEGMENTS`), a machine not in the table having them shared out evenly. The cuts are red, in two
  layers to cut in order: the holes first, so that a strip does not move when
  it is cut; then the horizontal lines, along the strips, from the top of the
  sheet to its foot; the vertical sides last, each strip's after another, so
  that no strip falls before (no outline round the whole sheet); the numbers, drawn as lines of a single-stroke font, are blue on
  their own layer, to engrave first. The sheet's page has a millimetre
  of room all round, so that no viewer cuts its edge. The settings are in the form: a strip's width (21 mm, which depends on the cardboard used and not on the machine),
  a gear's hole (8 mm), the gap between the holes of neighbouring gears (0),
  the distance between the pin holes and the strip's length (293 mm and 340 mm
  for the 32 gears these were measured on, wider by a gear's width for each
  gear more, narrower for each less), and the room between strips (0). To
  fit any machine, whatever its measurements, there are also the pin holes'
  diameter (8 mm), the lacing holes' (5 mm), the distance between the two lines
  of holes (a pitch), the positions left empty at each group of lacing holes
  (2), the gears in each segment of each strip (`16 16`, or `16 18 14`; two
  strips apart by `/`: the machine's if empty) and which end of a strip its
  number is at. They are all folded away under **Cardboards to cut**, as the
  yarn's are under **Yarn and tightening**: open it to change them.

  ![A 32-gear machine's cardboard with its measurements, in millimetres: the whole strip, its left end and its middle group](lace_cardboard_32f.svg)

  ```{screenshot} lace_card
  The plait's card, by gear names, and the ring of gears it drives.
  ```

  ```{screenshot} lace_punched
  The same card as punched, in the notes.
  ```

- A **hexagonal braiding machine** (`braidpy.making.horn_gear.hexagonal`) is six-slot
  gears on a hexagonal grid, driven by a programme, with or without a
  two-slot rotor at each switch, drawn among the gears
  ([hexagonal machines](making.md#hexagonal-braiding-machines)).
  It is drawn, threaded by hand and turned by its handle as a lace machine
  is, its programme in the notes; **Your own programme…** takes its radius,
  its switches and its programme.
- A machine can braid round a **core**: its own, as soutache braids round
  its cords, or, for a ring of gears — a tubular machine, a lace machine of
  six gears or more — one down the hole the ring encloses
  ({func}`~braidpy.making.horn_gear.ring_core`). **Core** chooses: as the machine
  is built, none, of yarn, held at both ends and giving way between to the
  yarns pressing on it, or rigid, straight. Either way each core keeps its
  own place, where the machine lays it, and no yarn or other core ever
  passes through it. A machine with nowhere for a core — a flat one, or a
  ring of four lace gears, whose bobbins cross its middle — says so.
  **Axial yarns** says where a horn gear machine's cores are fed: up a
  gear's hollow spindle, `B`, or down the hole of a ring of gears,
  `A-B-C-D` ({func}`~braidpy.making.horn_gear.described.read_axials`). Every place
  there is room for one is drawn on the machine as a dashed ring; click one
  to load a spool there, filled grey, or take it off. Left as it is, the
  machine feeds its own. A
  kumihimo or mobidai braid can be made round a core too, down the disk's
  middle, of yarn or rigid as a machine's; its word is the yarns' own. On
  a marudai, the core rises up the braid's axis and the yarns are carried
  round it ([the marudai, round a core](marudai.md#round-a-core)); a lace
  braid made there can have one whatever its card, the marudai having room
  for one where four lace gears do not.

  ```{screenshot} soutache_core
  Soutache, round its own cores.
  ```

- A disk braid — kumihimo, mobidai, a sinnet — is **made on a marudai**
  (`web/marudai.js`): the disk's own moves, one by one, each moved yarn
  laid over the others and drawn tight, as braid3dmin makes a braid. It is
  the closest to a real braid, sinnets taking the shapes of their
  cross-sections. So is an Ashley sinnet from a shape, the shape's moves being
  a sinnet's, whose track plan is shown beside it. A braid word is made there too, its strands rolled onto
  a ring of bobbins, the braid held; and a lace machine's, its card run
  round its ring of notches, each gear's turn its two notches swapping
  bobbins ({func}`~braidpy.making.lace.card_program`), worked out from the
  card alone. A machine's braid is tightened
  **sideways**, fast, keeping the pitch it was laid with. Under "Yarn and tightening", **Settle the
  yarns** can choose otherwise: sideways for a disk braid too; **sideways,
  endless**, the braid tightened as a length cut from a longer one, its fell
  end running on into its top rather than both ends held (see *Periodicity,
  instead of holding both ends* in [Solving a braid's shape
  numerically](solving_numerically.md)); or, for any
  braid, by physics (`web/rope.js`, in beta) — each yarn an elastic
  chain of beads, clamped at the fell and fed from a bobbin, the braid
  beaten up until its crossings jam — or made crossing by crossing, with
  friction; or, a machine's, a hexagonal one's too, by its carriers going round, each pulling its
  yarn up through a forming ring ({mod}`braidpy.making.carried`, in beta). The
  view follows each as it goes. Settled as beads — by physics, crossing by
  crossing, on a marudai or by its carriers — **Beads**, under View, shows
  the beads themselves with the braid, each as thick as the yarn — made on
  a marudai, each moment's own as the slider replays the making — and
  **Wireframe** lets them be seen inside its tubes; made by its carriers,
  the making itself: the braid's beads greyed, each yarn's straight run
  dashed down to its carrier, the ring and the deck's gears, to scale.
  However it is settled, a braid word, in a row or in band letters, is
  laid in a line, as from a flat machine, and a ring word round a ring,
  as a disk braid is, each crossing two neighbours swapping places. A
  machine's braid and a braid word are laid on a fell ring the size of
  the braid, as a braid really forms, not drawn in to a point: settled by
  physics, the yarns are held there apart, and keep the braid they were
  laid as. A machine braiding round rigid cores is only tightened sideways:
  the physics would bend them as yarns.

  ```{screenshot} marudai_making
  Kongo gumi on the marudai, part made.
  ```

- A disk's top view is turned so its seam — where its numbering closes,
  between its first slot or space and its last — is up, away from you; a
  braid made on a marudai is turned to match, each yarn going to its
  carrier where the top view has it, and seen from the top view's bottom,
  the seam behind it. A braid word is seen half round, its ring's seam
  behind it too. A sinnet's disk shows its spaces as numbered sectors, as
  the book draws them.

  ```{screenshot} topview_disk
  A disk's top view, its seam up.
  ```

  ```{screenshot} topview_sinnet
  A sinnet's: its spaces as numbered sectors.
  ```

- **Hanging** shows a braid hanging from its fell, as from a kumihimo disk
  or a marudai, or, unticked, rising from it, as from a braiding machine.
  Braids made on a marudai hang unless asked otherwise. Made, they show
  their yarns' tails too, as on a real marudai: up from the fell to the
  hole in a see-through mirror, flat across it, and over its edge towards
  their bobbins. The physics pulls each yarn at the hole, where the mirror
  takes the pull; the rest is drawn. The making shows as it goes — each
  yarn carried up over the others to its new place, drawn tight, the braid
  settling — and **Grow** replays it, move by move, before showing the
  braid made. Each moment is kept only as its yarns still free: a bead
  frozen into the braid moves only as the whole braid turns, so it is put
  back from the braid as made, turned back to where it was. Even a sinnet
  of 45 strands keeps some eighty moments within a few megabytes, made
  with the site. It is a half turn of the view
  about a level axis: the braid stays the braid it is, where only flipping
  its heights would show its mirror image.

  ```{screenshot} hanging_sinnet
  Ashley's #3042 hanging from its fell, its tails up to the mirror.
  ```

- A disk braid or a sinnet can also be **your own**: choosing "Your own
  moves…" shows what the braid chosen before is made of — the slots its
  strands start in and its moves, or its spaces' counts and moves — ready to
  change, as text or by clicking on a drawing of the disk: a strand, then
  the slot it goes to (or a space, then the space a strand goes to).
  A kumihimo disk's braid, or an Ashley sinnet, shows what it is made of
  always, ready to change there: changing a move, its slots, its counts or
  its turn makes it your own, and the catalogued braid stays as it was, to
  choose again.
- **Woven over a shape** (the front page's **Weave over a shape**) weaves a
  braid over a surface: one strip across every edge, crossing another at its
  middle, each over one and under one in turn
  ([braiding over a mesh](mesh_braids.md#what-is-implemented)). The shape is
  cubes stacked into one — a cross in three dimensions, a staircase, a ring
  that is a torus, or your own, typed in **Cubes** as `x y z` each; cubes may
  share a face, not an edge alone, which is refused, naming the two — or
  one of the other surfaces offered: the regular solids, the dodecahedron's
  pentagons included; a ball of squares, and one of triangles, whose strands
  run three ways as a rattan ball's; a torus, its strands helices; and,
  open, a flat mat, a tube that weaves the diamond braid, a square basket,
  and tubes that fork in two or three or split round a hole and close,
  their strands ending at the rims. Where every strand runs from the top
  rim down — the tubes, the forks — the weave is a braid, and the info card
  gives its word and all it says of a braid word, to **Make from it** as a
  braid word ([a woven fork is a braid](mesh_braids.md#what-is-implemented)).
  Nothing is tightened: the surface carries the shape, and the strands lie on
  it, lifted off where one passes over another, so **Yarn and tightening**
  offers only the **Yarn diameter**, in the shape's edges (scaled to a unit
  long on average): how far apart two strands pass where they cross. The
  strands are flat, as a basket's splints, lying on the surface: **Width / thickness** says how much wider
  than thick, the thickness being the yarn diameter; 1 draws them round.
  **Drawn** is snug by default — each strand lying on the shape as a yarn
  drawn taut over it would, straight across each face and round each edge,
  the strand over riding on the one under
  ([snug](mesh_braids.md#what-is-implemented)) — or loose, smoothed through
  the crossings, as first drawn, to compare.
  Exported as STL or OBJ, they are flat too.

  ```{screenshot} weave_form
  A weave's form: the shape, and how its strands are drawn.
  ```

  ```{screenshot} woven_jack
  Woven over the jack, snug.
  ```

- **Ashley's method, from a shape** makes a sinnet from the shape it is to
  take, as Ashley draws it (see
  [Making](making.md#from-the-shape-it-is-to-take)). Its **Braid** list
  gives the braids grid by grid, each grid's first a single cell to draw
  your own from; the braid chosen sets the **Grid** and the **Shape**,
  said as text, not fields, till another is chosen, and the shape then changes by its cells,
  on the drawing. The grid is
  square (lines at 0° and 90°), diamond (the same lines, the sides free to
  run at 45°), triangular (lines at 0°, 60° and 120°) or skewed (lines at
  0° and 120°, and at 60° between their crossings, as in #3078: see
  [Making](making.md#from-the-shape-it-is-to-take)), the shape one
  that grid offers: an oblong,
  an L, a U or a hollow square on squares, or skewed (an oblong a
  parallelogram); a square or an oblong on a
  corner on the diamond grid; a triangle or a hexagon on triangles, so many
  lines along a side (an oblong's width and height, an L's or a U's width
  and arms, a hollow square's width and sides). The braids are those
  made with the site and found among the others by topology: the book's
  triangles, flat oblong, squares on a corner and #3078, a hexagon, a
  square, #3078 larger and longer, an L, a U and hollow squares, upright
  and slanted. The shape is its grid's cells,
  squares or triangles, and is drawn once made: its cells, its lines,
  coloured by track, each with an arrow the way its strands go, put clear
  of the others, and its spaces, numbered outside the figure, each with a curved arrow round
  it in its track's colour, the way the track turns there, as the cover of
  Claudia Wollny's book draws a track plan. Each track turns round the
  outside of each of its spaces, a loop, and each bobbin waits on its
  space's turn; the buttons under the drawing make the moves a step at a
  time, or play them round after round, each bobbin going smoothly along
  its track — going back greyed at the start — ({mod}`braidpy.making.track_plan`). Made, the braid is seen
  from above as its track plan, as a machine is, its bobbins going round
  their tracks, in step with the braid: no marudai, whose moves the
  sinnet's are not, a moving strand going over the crown of the braid.
  It is laid from the sinnet's moves, and tightened sideways or settled by
  physics. As a horn gear machine's core
  is offered, an empty bobbin, dashed and of no colour, just outside each space's
  turn gives it a strand more from the start, and clicking a bobbin takes
  it off, the braid then your own: one of the shape's own taken off is
  written in **Strands more or less in spaces** as the space with a minus
  (`-3`), and a move from a space left empty makes nothing. Clicking a
  space's curved arrow turns its track the other way. Clicking cells marks
  them, in the shape to take off and beside it, drawn thin, to add;
  **Change the shape** then makes the braid once for them all, the cells
  listed in **Cells**, the shape's own. A cell that can't change alone,
  darker in the shape or dashed beside it, the cells then meeting at a
  point only, changes with another marked with it: the middle of a
  triangle, its cells pointing down, comes out with a cell beside each.
  To make any shape quickly, press on a cell and drag: every cell passed
  over is made as the first became, marked or unmarked; hold Shift and drag
  a rectangle to mark, or unmark, every cell whose middle it holds. **Room
  to paint** offers more rings of cells round the shape, up to 12, each
  against the one before, for a shape that grows far from the one started
  from, or has gaps; cells far from the shape are not checked alone, the
  shape they make being checked as a whole by **Change the shape**.
  Cells braidpy can't make a shape of are left as they were, still
  marked. The **?** by the
  drawing's title, **Track plan**, lists all a click does. Under **Keep it
  symmetric**, choose the symmetries to keep, of those the grid allows —
  turns by so many degrees and mirrors whose axis is at so many from
  across — and a cell is marked with its images, about the shape's centre:
  under each, and under all they make together, a third of a turn and a
  mirror making all a triangle's (`making.ashley_grid.cell_images`). The symmetries chosen are drawn on the shape: a mirror's
  axis dashed through its centre, a turn as an arc round it, outside. A
  symmetry taking no cell onto another about the shape's centre is greyed: the
  diagonal mirrors of an oblong on the square grid, which the diagonal
  grid, turned by 45°, allows. **On Ashley's stand**, under the drawing,
  opens the shape's sinnet as your own on Ashley's stand at once, its
  moves to make and change there: the same braid, with no searching for
  it (*Make it as…*). **At each corner** adds
  strands at every corner at once, as the book sharpens a shape's edges: a
  triangle of four lines a side with one is #3049. **Order of the moves**
  is the book's, alternating where it can, or space by space: a triangle of
  two lines a side so is #3057.

  ```{screenshot} shape_editor
  A triangle on the triangular grid: its cells, tracks and spaces.
  ```

- **Loop braid, from its track plan** (:mod:`braidpy.making.loop_plan`) makes
  a two-layer loop braid from Noémi Speiser's track plans
  ([the plans](https://loopbraider.com/track-plans/)): each column of the plan
  has a loop transfer, **turned** (`X`, the two lines crossing) or
  **straight** (`O`). Type them left to right, or choose the plan a braid
  name stands for: the solid rectangle `XXXX`, the hollow double `XOOX`, the
  flat double `XOOO`, the divided braid `OOOO` — two flat braids that never
  cross — and the "square and a half" braids of three columns. An odd number
  of turned transfers makes one track, an even number two; with **Round** the
  columns close up, as round a core, and `OOOO` is the double-tubular braid,
  of four tracks. The plan is a sinnet on Ashley's stand, so the strands are
  in the book's spaces and made as the other sinnets are: the diamond oblong
  of Ashley's method has the spaces and tracks of the solid rectangle.
  **Several lines** are several stretches of one braid, each its transfers
  and the cycles it is made, as `XXXX 2`: a solid braid that parts into two
  for a stretch and closes again (`XXXX 2`, `OOOO 2`, `XXXX 2`), or that
  turns hollow. Under the fields the plan is **drawn** (
  {func}`~braidpy.making.loop_plan.loop_plan_svg`): its transfers over two rows
  of numbered bumps, each track a closed curve of its own colour with a dot, a
  strand, going round it the way the moves run; several lines are drawn one
  under another.

- The yarn diameter and the tightening steps, left empty, take the braid's
  own defaults, shown greyed with "default" once it is made; going into the
  field puts the default in, so that its arrows step from there. The
  marudai draws its yarns tight itself, without tightening steps.

  ```{screenshot} form_defaults
  Defaults greyed once the braid is made.
  ```

- **Strands**, a tab of the card over the view, gives each strand its own colour, changed
  everywhere the braid is drawn. Strands of one colour are a **group**,
  listed above the strands with how many there are: pointing at a group
  shows its strands among the others, and changing its colour changes them
  all. A strand joins a group by taking its colour — the braid's own colours
  come first in the palette — and Ctrl-, Cmd- or Shift-clicking strands
  colours several at once. Groups are only colours, so the link says them as
  it says the colours.

  The **Colors** menu above them colours all the strands by a scheme, at
  once and without making the braid again: *Random* (each strand a different
  color of the rainbow, *Another draw* for another) and *Rainbow* (in order)
  for any braid; and, by group, *A color for each group*, *Shades of each
  group's color* (as a cable and a multiband machine are drawn) and a
  pattern of shades along each group, *Alternating light and dark* or, for a
  group of six strands, *Shades repeating every 3 strands*: a pattern is
  offered for each period that goes a whole number of times into the strands
  of every group, so it comes round at the end of a closed track as it
  began, and none where that is only 1. *As made* puts back the braid's own.
  A group is a **track**: the closed path strands go round. A machine's yarns
  are grouped by the curve the track plan draws their carrier on (a multiband
  machine's three bands are its three tracks), and by **cycle**, the finer
  slot cycles several carriers of a track may share, a menu *Groups* chooses
  between; an Ashley sinnet's by the track of the moves that take them; a
  kumihimo disk's by the slots they go through; a braid word's by the cycles of the permutation of its repeating unit (the strands that go round one another when the unit is made, as the tracks of a machine's word are found); a cable's by bundle. A disk's strands and a word's are grouped a second way too, by **loop**, the cycles of the permutation of the braid made: a drifting disk's tracks (kongo gumi's two groups of four) exchange their places as cycles are made, and are one loop after two. The schemes are only colours chosen,
  which the link keeps as it keeps any (`web/schemes.js`, tested against
  `braidpy.utils.bundle_colors`).

  ```{screenshot} strands_colors
  A colour for each strand.
  ```

- The braid is drawn as tubes, one colour per yarn, and can be turned, zoomed
  and spun. **Grow** replays it being made, by the clock of whatever made
  it: the oldest rows first, carried up as the newest form at the fell. An
  inset shows what made it, seen from above, at the same instant — the disk
  with its strands as spokes, the machine's gears, tracks and carriers — and a
  disk's braid turns with the disk, each strand at the fell nearest its
  carrier. The slider beside it goes through the making a sub-step at a
  time, an eighth of a machine's step or a disk's move: the arrow keys a
  sub-step, with Shift a step, and it says which step it is at.

  ```{screenshot} toolbar
  Grow, and the slider through the making, at its middle.
  ```

- The page has a bar across its top — its name, **Look braids up**, the
  sponsor link, **ⓘ** for what the page is, and the language — and under
  it the form on the left, its fields scrolling and **Braid** always in
  sight under them; on the right, the braid: a card with a tab each for
  **This braid**, **Strands** and **Other ways**, a third of the height at
  most, folded to its tabs by clicking the tab shown or ▾, and under it the
  view in 3D. **This braid** says what is known of the braid, as many facts
  to a line as the width holds: its strands; after how many of its words or cycles it is pure
  — every strand back where it started — how many were made, and so
  whether it is; its crossings and word (its ring word too, for a disk
  braid), the permutation it makes, whether it is **split** (braids side by side, on strands that never cross each other, the card naming each part's strands), its Garside
  normal form and full twists, how close the yarns come. A word that is
  its braid's normal form has its half twists and permutation braids set apart by
  lines in the braid diagram, as in Caruso's figures.
  Long words show three lines; **Make from it** makes the braid again from
  its own word or ring word, as a braid word — the same braid, made on the
  marudai much as the disk made it — and **Copy** copies it. **Other
  ways** has **Also made as**, which lists every other way the catalogues make the same braid
  — the plait typed as a word is also the three-carrier flat machine's — and
  **Nearest braids** the braids of the catalogues most like it, whatever
  makes them, each with how unlike it is; your own braid too, found by its
  fingerprint ({doc}`comparing_braids`). Each is a link that makes it. And
  **Make it as…** gives the braid made other ways ({doc}`making`), from
  its word shortened: its moves on a kumihimo disk, to make; a lace machine's punchcard, to make,
  copy or download — for a braid made round a core, on a ring of gears or
  as a ring word, made as a tube, the shortest stretch that repeated makes
  it ([as a tube](making.md#as-a-tube)); for a cable whose bundles are laid side by
  side, its outer braid on a disk, each bobbin wound with its bundle's yarns
  together, far fewer bobbins and moves; a hexagonal machine's programme,
  its bobbins routed across the grid a bobbin a gear
  ([routed](making.md#hexagonal-braiding-machines)), to make, copy or
  download; and, when asked, a sinnet on Ashley's stand, searched for, to
  make. A braid made as a sinnet, from a shape or on the stand, is not
  searched for: it is that sinnet, its spaces and moves.

  What is known of a braid comes with it once laid, before its yarns are
  tightened or settled. Change the form, and each value shows `--` until the
  braid is made again; for a word, what is known of it comes back as it is
  typed, before **Braid** ({func}`~braidpy.apps.web.facts`), its kind, and
  how wide it is across, `--` until it is made. A line under the card's
  title says which braid it is of then: the word as typed, not made yet, or
  the braid drawn, the form changed since. The cross-section and the
  view from above stand one above the other at the view's right, the braid
  drawn in the middle of what they leave free.

  ```{screenshot} card_info
  What is known of the plait.
  ```

  ```{screenshot} card_kin
  Also made as, and the nearest braids.
  ```

  ```{screenshot} card_making
  Make it as…: on a disk, on a lace machine, on Ashley's stand.
  ```

- A braid word or ring word is made on the marudai hanging free, as a disk
  braid is; when the bobbins turn together it is held while they turn,
  twisting the yarns in, and a word of nothing but turns — a rope — is held
  all the while. Under "Yarn and tightening", **Twist, on the marudai**
  can choose otherwise: kept, the braid held throughout, so it never turns
  to balance and turning the bobbins together always twists the yarns in
  (a kumihimo's R moves too); or untwisted, the braid hanging free
  throughout, so the bobbins turning together carry it round with them and
  twist nothing in — a rope then comes straight back out, its yarns
  hanging straight and side by side, and the page says the braid is no
  longer the one its word says. Held, the yarns are laid
  out to their carriers and drawn tight after every move as when free; only
  while the bobbins turn together are they carried round, not over each
  other.
- **Twist** applies to each way of settling the yarns as it can: on a
  marudai, kept, held while the bobbins turn together, or untwisted;
  settled by physics, the end plate the braid is drawn off by held still
  (kept) or free to turn (untwisted); tightened sideways, endless or not, it
  is not offered,
  the yarns keeping the twist they were laid with.
- A sinnet's disk, to click your own moves on, is numbered as its top view
  is: anticlockwise from the top, the first space and the last meeting
  there.
- These choices offer no "automatic": each braid's own is selected and
  marked "(default)" — guessed from its source, then as it was made — and
  only one chosen otherwise goes into the link.
- The view's switches — tubes, spin, hanging, the top view and the
  cross-section — are in the toolbar's **View** menu.

  ```{screenshot} view_menu
  The View menu.
  ```

- **Import from Braid 3D (.b3d)…**, in the toolbar beside **Save…** (with a
  link to [Braid 3D](https://craftdesignonline.com/braid-3d/), the web
  designer whose files these are), reads a `.b3d` file saved by Braid 3D (the
  designer braid3dmin runs) or saved here for it, as your own mobidai braid: its yarns in their
  colours, its moves, and its repeat as cycles, on a disk of as few slots
  as hold its yarns ({mod}`braidpy.apps.b3d` says how). It is the braid the
  design makes, crossing for crossing; only the spacing round the disk may
  differ. A move of exactly half a turn, whose way round a file from
  braid3d does not say, goes up the slots, as any mobidai move of half a
  turn does. A braid saved here reads back as it was made, but for the
  disk's turns, which the file leaves out.
- A kumihimo disk's braid or an Ashley sinnet can be saved as **The moves, a
  page to print** (HTML): a title, then for each move of one cycle a small
  picture of the ring before it, the strand that moves marked with an arrow
  to where it goes, and a sentence saying what to do (the strand in slot 5
  goes to slot 9, clockwise, over the strands in slots 6 and 8; for a sinnet,
  the strand of a space goes to another, over so many strands). Open the file
  in a browser to read it or print it.
- **Suggest for the catalog**, in the same toolbar, lets anybody send the braid
  shown to be added to the catalog, with no account: a dialog asks for its name,
  where it comes from and who to credit, a link to a picture or a photo of it if
  there is one, and how to reach them if they wish,
  and for their agreement that it may be published with its credit. It goes to
  the maintainer by mail (through Web3Forms, so that no address is in the page),
  is read by hand, and nothing is published by itself. For somebody with a
  GitHub account, the dialog links the same suggestion as a prefilled issue. A
  braid already in the catalog can be suggested again for a change of colours
  that stands out: the link keeps the colours chosen.
- The address bar always describes the braid shown, so **Copy link** shares
  it. **Save…** keeps a picture, the yarns as an STL file for 3D printing or
  an OBJ model, or their points as JSON. A braid made on a disk can also be
  saved **for Braid 3D (.b3d)**: the braid as made move by move on the
  marudai, each yarn bead by bead, with its moves listed as braid3dmin
  lists them, and with each step where the yarns are before it, as
  braid3dmin writes them. When the disk turns with the braid on it, nothing
  moves against anything else, so braid3dmin has no step for it, and the
  angles that follow are counted from the braid. A move's angles go the
  short way round, so a strand moved half a turn or more, as kumihimo takes
  one across the disk, is two steps, each less than half a turn. A braid whose cycle comes round
  exactly, as a sinnet's does, is saved as one cycle and braid3dmin's
  repeat; any other, move by move, as braid3dmin's repeat would move its
  yarns back its own way.
- **Braid** makes the braid described, as many times as the number beside
  it says — "Braid 6 times": a braid word's repeats, a disk's, sinnet's
  or machine's cycles, a lace card's or a programme's passes, whatever the
  way of making it repeats. Asking for another while one is
  being made stops it at once: the yarns are settled in a worker of their
  own (`web/settle.js`), apart from braidpy's, which is ended and started
  again without reloading Python. On the marudai, asking for more of the
  same braid — more repeats or cycles — goes on from where it was left,
  making only the moves still to come, even while it is still being made;
  the note says from which move. **Reset** stops whatever is being made and
  forgets the marudai, so the next braid is made from the start.
- The last few braids made are kept: going back to one is instant.

How the page is built, how to run it locally and what comes next are in the
developer guide: [Braid Studio's internals](braid_studio_internals.md).
