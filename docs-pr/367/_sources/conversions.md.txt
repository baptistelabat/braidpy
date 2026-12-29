# Converting between braiding methods

A braid is given by a **braiding method**: a braid word, moves on a kumihimo
disk, moves on Ashley's stand, the carriers of a braiding machine, a lace
machine's punchcard, a hexagonal machine's programme, a cable of other braids,
or strands laid in space. This page lists what braidpy does to go from one
braiding method to another, how directly, and how exactly: the table is what
there is today, and the list under it what is missing or uneven.

A word on words. *Braiding method* is what a braid is made or described by,
and *conversion* going from one to another. The documentation also says *a way
of making* a braid ({doc}`making`), and *a method* for the catalog; Braid Studio
says a *source* (the *Made by* menu) and *Make it as…*; they are the same
thing. *Representation* is left to its mathematical sense, a group acting on a
space (the Burau matrices of {doc}`braid_representations`).

## The braiding methods

| Short | Braiding method | Braid Studio's *Made by* | Where |
|---|---|---|---|
| **Word** | a braid word, in a row, round a ring or in band letters | Braid word | {mod}`braidpy.braid` |
| **Disk** | moves on a kumihimo disk (a mobidai) | Kumihimo, Mobidai | {mod}`braidpy.making.disk` |
| **Stand** | moves of a sinnet on Ashley's stand, or the shape it takes | Sinnet, Shape | {mod}`braidpy.making.ashley` |
| **Machine** | a horn gear braiding machine's carriers | Machine | {mod}`braidpy.making.horn_gear` |
| **Lace** | a Jacquard lace machine's punchcard | Lace | {mod}`braidpy.making.lace` |
| **Hex** | a hexagonal machine's programme | Hexagonal | {mod}`braidpy.making.hexagonal` |
| **Cable** | a braid of braids: each strand a bundle | Cabled | {mod}`braidpy.cabling` |
| **Strands** | strands laid in space: curves, or settled by physics | every braid's 3D view | {mod}`braidpy.geometry` |
| **Weave** | strands woven over a shape | Woven over a shape | {mod}`braidpy.geometry.weave` |

## The table

Read it from a row, *from*, to a column, *to*. The diagonal, in bold, is
what is done inside one braiding method.

- **●** a button or a source in Braid Studio, from that braiding method to that
  one; **◐** Braid Studio offers it for any braid it has made (its *Make it
  as…* card), by way of the braid word; **○** a function of braidpy, not on
  the page; **◌** two or more calls through the braid word, nothing ready
  made; **✕** none.
- **=** exact: the braid made is the same braid, as the word read back off it
  says (up to where it is read from, a conjugate, once repeated); **≈**
  approximate: numerical, as laying strands in space or settling them by
  physics are; **?** found by a search that can find nothing.

| from \ to | Word | Disk | Stand | Machine | Lace | Hex | Cable | Strands | Weave |
|---|---|---|---|---|---|---|---|---|---|
| **Word** | **●=** | ●= | ●? | ✕ | ●= | ●= | ●? | ●≈ | ✕ |
| **Disk** | ●= | **●=** | ◐? | ✕ | ◐= | ◐= | ◐? | ●≈ | ✕ |
| **Stand** | ●= | ○= ◐ | **●= ≈** | ✕ | ◐= | ◐= | ◐? | ●≈ | ✕ |
| **Machine** | ●= | ◐= | ◐? | **●=** | ◐= | ◐= | ◐? | ●≈ | ✕ |
| **Lace** | ●= | ◐= | ◐? | ✕ | **●=** | ◐= | ◐? | ●≈ | ✕ |
| **Hex** | ●= | ◐= | ◐? | ✕ | ◐= | **●=** | ◐? | ●≈ | ✕ |
| **Cable** | ●= | ●= | ◐? | ✕ | ◐= | ◐= | **●=** | ●≈ | ✕ |
| **Strands** | ○≈ | ◌≈ | ◌≈ | ✕ | ◌≈ | ◌≈ | ◌≈ | **●≈** | ✕ |
| **Weave** | ●= (forks, tubes) | ◌= | ◌? | ✕ | ◌= | ◌= | ◌? | ●≈ | **○=** |

### What each cell is

**The word is the hub.** Every braiding method gives its braid word, and most
are made from one (not a machine, nor a weave: nothing makes those from a word
yet), so a conversion between two others is the word between them: ◐ in Braid Studio, which makes the braid and offers the others on its
card, ◌ in braidpy, which is two calls. Only a few go direct, from one to another
without the word: a stand to a disk (`AshleySolidSinnet.to_mobidai`), a cable
of laid bundles to a disk with yarns wound together
({func}`braidpy.apps.web.making.for_page`'s `bundled`), and the ring program
({doc}`ring_program`), which a word, a lace card and a hexagonal programme go
through without each other: a lace card to a ring program and back
({func}`~braidpy.making.lace.card_program`,
{func}`~braidpy.making.lace.card_from_program`), a ring program to a hexagonal
programme ({func}`~braidpy.making.hexagonal.routed_from_program`). A disk is not
among them yet.

**Diagonal, inside a braiding method:**

- **Word**: the same braid in another word, in Braid Studio's buttons: its
  Garside normal form or Birman, Ko and Lee's, its handles taken away
  (Dehornoy), a shorter word ({meth}`~braidpy.braid.Braid.shortened`), its
  smallest repeating unit, repeated until pure, its mirror, flip or turn, and
  in a row, round a ring or in band letters. All exact; the same braid, the
  normal form unique ({doc}`braid_algebra`).
- **Disk**: the moves as text and as a description
  ({meth}`DiskMoves.text <braidpy.making.disk.DiskMoves.text>`, `spec()`), with
  simultaneous moves in parentheses.
- **Stand**: the shape a sinnet takes to its moves and back
  ({func}`~braidpy.making.ashley.sinnet_from_shape`, exact, and
  {func}`~braidpy.making.ashley_grid.shapes_from_moves`, strands more or less in
  their spaces): so exact one way, approximate the other.
- **Machine**: the word as three words, flat, round the machine's ring and
  round a core ({mod}`braidpy.making.horn_gear.word`), and the machine's
  tracks ({mod}`braidpy.making.horn_gear.tracks`).
- **Lace**: a card as text, as gears' names and as digits, and the shortest
  conjugate of its braid that makes it in fewer steps
  ({func}`~braidpy.making.lace.card_conjugate`).
- **Hex**: a programme as text, and the bobbins routed across the grid.
- **Cable**: a braid of braids built ({func}`~braidpy.cabling.cable`,
  `cable_each`), slid to where its bundles lie together (`slid_to_end`) and
  found again ({func}`~braidpy.cabling.find_cabling`).
- **Strands**: curves laid, tightened and settled by physics
  ({mod}`braidpy.geometry.take_off`, {doc}`rope_physics`): approximate.
- **Weave**: strands woven over a mesh ({mod}`braidpy.geometry.weave`).

**Only some conversions are exact.** Everything to a braid word is exact,
except from strands in space: the word is read off numerically, with a
tolerance ({func}`braidpy.geometry.symmetric_braid.braid_word`). From a word,
a disk, a lace card and a hexagonal programme are exact (a test reads each
back); a sinnet and a cabling are looked for, and may not exist; strands in
space are laid by a chosen profile, so the braid is exact and the shape is
only one of many. A machine, or a weave, has no way made *to* it: no
general way to find the machine that makes a given braid, and a woven
shape is not found from a word.

## What is missing, and what is uneven

To do, the aim being to fill the table and make the conversions alike:

- **✕ in the Machine column.** Finding a horn gear machine, its loading and
  its programme, that makes a given braid, as for lace and hexagonal ones;
  for uniform and one-track braids {mod}`braidpy.one_track` goes part of the
  way (the track, not the machine).
- **✕ in the Weave column.** Which shape a braid could be woven over.
- **Strands → word** is numerical; a reading with a proof of its
  tolerance, or the word kept with the strands, would make it exact.
- **Direct conversions where the word is the only road**: the ring program
  ({doc}`ring_program`) is the way between a lace card and a hexagonal
  programme only where the program keeps each machine's own rule (a gear
  turning one way, a row of strands for the hexagonal grid); otherwise the
  strands must be routed, which the functions from a braid already do. A disk
  has no way from a ring program yet, as its move goes to an empty slot over
  the strands between: that routing is the next step, and a ring program that
  keeps a card's repeats and a disk's slots on the way.
- **Names and shapes differ.** The way to is `disk_moves`, `lace_card`,
  `routed_program`, `ashley_sinnet`, `find_cabling`, `from_braid`; the way
  back is `disk_braid`, `lace_braid`, nothing, `.braid()`, `cable`,
  `.braid()`. Their results are a `DiskMoves`, a `LaceCard`, a `RoutedProgram`,
  an `AshleySearch` holding an `AshleySolidSinnet`, a `Cabling`, a `RingProgram`:
  each with its own `text()`, `spec()` and ways of saying how many times it is
  repeated (`cycles`, `repeat`, `passes`).
- **Exactness is not said.** Some conversions give the very word, some a
  conjugate that makes the same braid once repeated, some only a braid
  whose pattern is alike
  ({func}`~braidpy.braid_pattern.alike`); none says which. Saying it, in one
  field, would let the table be generated and tested.
- **Internal conversions differ too.** A word has its rewrites as buttons
  ({func}`braidpy.apps.web.words.rewritten`); the other braiding methods have
  theirs as functions of different names and in different places.
