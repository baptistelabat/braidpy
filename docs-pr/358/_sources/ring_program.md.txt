# The ring program


A braid word, a kumihimo disk and a lace machine all make a braid by
moving strands round a ring of places, two neighbours at a time. A
{class}`~braidpy.making.ring_program.RingProgram` says so once, for all of them:

- the places round the ring, and which strand starts where — a place may be
  empty;
- rows of **swaps**: two neighbouring places exchanging what they hold, the
  swaps of a row sharing no place, so made at once. Two strands swapping
  make a crossing; a strand and an empty place make none, the strand only
  moving on by a place.

The ring is seen from above, from the side the braider works from on a
kumihimo disk, and the braid is made downwards, away from the eye, as it
hangs below a disk. Places are numbered clockwise from 0, the ring's seam
between the last and place 0, and the swap of place `p` exchanges places
`p` and `p + 1`. Its sign is the crossing's, as a braid word writes it:

- **+1**: the strand at `p + 1` goes first, anticlockwise, lifted over the
  one at `p` — over seen from above, so passing inside it, nearer the
  braid's axis — and the strand at `p` moves clockwise into the place it
  left. With the strands at places 1 to n counted from the seam, the
  positive swap of place `i - 1` is σᵢ.
- **−1**: the strand at `p` goes first, clockwise, over the one at `p + 1`:
  σᵢ⁻¹.

A swap with an empty place crosses nothing, and its sign changes nothing.

```python
from braidpy import Braid
from braidpy.making.ring_program import from_braid

plait = Braid((1, -2) * 3, 3)
program = from_braid(plait, n_places=6)  # three strands, three empty places
program.braid() == plait  # True: read back off its disk moves
program.disk()  # the same, as a disk's moves
```

A braid word becomes a ring program crossing by crossing
({func}`~braidpy.making.ring_program.from_braid`), the crossings packed into rows
where they commute. It is read back as a disk braid is
({func}`~braidpy.geometry.take_off.disk_annular_word`): a swap is the lifted strand
moved over its neighbour, then the neighbour into the place it left.

The ring has a seam, between its last place and its first. Strands carried
across it twist the braid below them, as carriers going round a tubular
braiding machine do: every strand once round the ring is a full twist. That
is still a braid, and often a shorter way to make one; but a braid word has
its strands in a row from the seam, so the ways made from a word keep them off
it for now, and make that very word. Shorter programs, going over the seam,
are for later.

## What goes through it

The ring program is the one intermediate that several braiding methods share,
and the only one a conversion can go through without a braid word. What is
direct today, and what is not, as {doc}`conversions` tables it:

- **Word → ring program**: {func}`~braidpy.making.ring_program.from_braid`,
  exact, the crossings packed into rows.
- **Ring program → braid**: {meth}`RingProgram.braid() <braidpy.making.ring_program.RingProgram.braid>`,
  exact, seam included.
- **Lace card ⇄ ring program**: {func}`~braidpy.making.lace.card_program` and
  {func}`~braidpy.making.lace.card_from_program`, exact both ways. A gear turns
  one way only, so a program becomes a card as it stands only if each swap of
  two strands has the sign of its gear; otherwise the strands must be routed
  through the empty notches, which {func}`~braidpy.making.lace_search.lace_card`
  searches for from the braid.
- **Ring program → hexagonal programme**:
  {func}`~braidpy.making.hexagonal.routed_from_program`, exact, for a program
  that is a row (strands at places 0 to n − 1, none across the seam), as
  {func}`~braidpy.making.hexagonal.routed_program` makes of a braid.
- **Ring program → disk**: only as the abstraction
  {meth}`RingProgram.disk() <braidpy.making.ring_program.RingProgram.disk>`,
  in which the lifted strand lands, for a moment, where the other is. A real
  disk's move goes to an empty slot, over the strands between and leaving
  them where they are, so a program has no disk of its own until its strands
  are routed through empty slots; {func}`~braidpy.making.disk.disk_moves` does
  that from the braid.

So the program is the hub only where the machine's own rule is kept by the
program: a gear turning one way, a rotor between gears, a disk's empty slots.
Where it is not, a conversion through the program needs the routing the
word-based functions already do, and the word is not avoided.
