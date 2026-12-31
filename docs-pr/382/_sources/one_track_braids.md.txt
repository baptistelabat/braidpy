# Braids of one track

On a braiding machine whose gears are geared together, every carrier follows
a **track**: the closed path its gears hand it round, the same at every
turn. A tubular machine has two, one each way round; a flat machine one, the
carriers running out to one edge and back. A machine driven by a programme,
as a lace machine is, has tracks only as far as its programme, run over and
over, sends each carrier the same way again. This page is
about braids whose strands follow such a path, and about what that says of
the braid. `braidpy.one_track` does it.

What it is for:

- **How tight a braid can be.** If all a braid's strands follow one curve,
  it cannot be shorter, per repeat, than a yarn diameter for each strand,
  however wide it is drawn. Braid Studio says so on each braid's card.
- **Which machine makes a braid.** A braid whose strands follow one track
  can be made by carriers going round one track of a machine: evenly spaced
  along it, they make the uniform ones; unevenly, the others.
- **How many tracks a machine has.** Read off the machine, with the carriers
  on each and where they are along it, which is what loading a machine needs.

## One curve, at even phases

The plait is three strands, but it is one curve: the second strand does what
the first did a third of a period before, and the third what the second did.

![The plait's three strands, and the first one moved up by a third and two thirds of a period, landing on the others](one_track_plait.svg)

Such a braid is **uniform**: one curve, its strands at even phases along it,
as carriers evenly spaced round one track. A braid takes each strand to a
place, its **permutation** ({doc}`glossary`); following one strand from a
repeat of the braid to the next, it goes from place to place until it is
back in its own: those places are a **cycle** of the permutation. Written as
a word, over a period a uniform braid is

> **αⁿ**, for a braid α whose permutation is one cycle of all *n* places,

since each strand goes through the *n* pieces of α in turn, a piece behind
the strand before it. α is not pure, its strands moved on a place each; αⁿ
is, every strand home.

Evenly spaced is not at every place: carriers at every other place round a
track are evenly spaced too, and make a uniform braid, the strands of the
places left empty taken out of it. For the plait, α = σ₁σ₂⁻¹; for a rope laid one turn a
period, α = σ₁σ₂…σₙ₋₁; the flat sinnet #2976 of *The Ashley Book of Knots*
is uniform too.

## Told from the word

braidpy compares braids by their repeating unit
([Comparing braids](comparing_braids.md)), and a power of a permutation is
one cycle only if the permutation is. So a braid is uniform exactly when its
repeating unit, its crossings that cancel taken out, has a permutation of
one cycle. `uniform_root(braid)` gives that α, or None, with no search;
`is_uniform(braid)` says yes or no.

A braid written by another unit is not recognized from its word: (σ₁²σ₂)² is
the very braid (σ₁σ₂)³, made over and over, but its unit, σ₁²σ₂, is not one
cycle. A search finds it (see [below](#the-same-braid-by-another-unit)).

*Uniform* says how the strands follow each other. The Nielsen–Thurston
classification says how a braid winds: **periodic**, some power of it a
power of the full twist (`is_periodic()`); **reducible**, its strands in
groups that can be ringed apart (`is_reducible()`, and
{func}`~braidpy.round_curves.kept_round_curve` for which round curve is kept,
in which conjugate); or **pseudo-Anosov**.
The two are independent, and a uniform braid can be of any kind: the laid
rope (σ₁σ₂)³ is periodic, a full twist; the plait (σ₁σ₂⁻¹)³ is
pseudo-Anosov; α⁴ for α = σ₁³σ₂σ₃, on four strands, is reducible. The
*periodic* of this classification is not the period of a braid made over
and over.

## The shortest period

Write:

- *P* for the braid's **period**, the height over which it repeats;
- *d* for the yarns' diameter;
- *N* for the even **phases** the track is cut into, as many as places for
  carriers round it;
- *g* for the phases between the nearest two strands.

Two strands following one curve pass the same point of it, one after the
other, the second *g/N* of a period after the first. So a height of *g·P/N*
lies between them there, and it must be a yarn diameter at least:

> **P ≥ N·d / g** — `Track.minimum_period(d)`.

![The track unrolled: each strand a line; two neighbours g phases apart are g·P/N apart in height where they pass one point](one_track_bound.svg)

Evenly spaced, *g* = 1 and *N* = *n*: a uniform braid needs at least as many
diameters per period as it has strands. The plait needs three, as
`symmetric_braid.minimum_period` finds for its figure-eight strands. The
bound holds however wide the braid is, and is never reached: at it the
nearest two strands would touch only there, which takes an infinite width.

## One track, unevenly filled

Carriers on one track need not be evenly spaced. A machine moves in steps,
so they sit on a grid of *N* even phases, some taken and some empty: the
braid is *n* of the *N* strands of a uniform braid αᴺ, the others taken out.
`Track(α, N, phases)` holds it, and `Track.braid()` makes it.

The flat braid of four is one: its four carriers go round one track of eight
phases, at 0, 2, 5 and 7, and the nearest two are one phase apart. So its
period is at least eight diameters, twice what four evenly spaced strands
would need, and its braid is not uniform.

## A machine's tracks

Which carriers share a track is read off the machine
(`horn_gear.tracks.tracks`): two carriers are on one track when one
goes, some steps later, exactly where the other went. Each track comes with
its carriers in order round it and their phases.

![Machines from above, each carrier coloured by its track: flat braids of 3 and 4 (one track, the empty phases of the second hollow), a tubular braid of 8 (two tracks), the three-band machine (three tracks)](one_track_machines.svg)

`horn_gear.tracks.slot_cycles` answers another question: it follows every
slot from the first step, so it counts the same path entered at another time
as another cycle: three for the flat braid of three and twelve for the
three-band machine, which have one track and three.

## Experimental: finding them, several tracks, cores

What follows is braidpy's own and experimental: searches and measures with
no published counterpart that we know of, checked only by braidpy's tests.

### Searching for them

A one-track braid's word shows neither α nor its phases, so it is not told
from its word as a uniform one is. It is found as a prime is: by listing.
With *n* the braid's strands, *c* the most crossings α may have, and *N*
the phases of the track ([the shortest period](#the-shortest-period)):

- `uniform_braids(n, c)` lists every α on *n* strands, of at most *c*
  crossings, whose permutation is one cycle ([told from the
  word](#told-from-the-word)): every uniform braid of *n* strands with so
  short an α, once per pattern ([Comparing braids](comparing_braids.md)),
  the shortest first;
- `one_track_braids(n, N, c)` takes each of those α on *N* strands, and
  every way of keeping *n* of its *N* phases, the others taken out ([one
  track, unevenly filled](#one-track-unevenly-filled)), once per turn round
  the track;
- `find_track(braid, c, N)` looks a braid up among them, proven the same
  pattern by the conjugacy search where it is short enough.

How many uniform braids there are, a row for each number of strands *n*, a
column for the crossings of their shortest α:

| *n* \ crossings of α | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| 2 | 2 | | | | | | | |
| 3 | | 3 | | 4 | | 14 | | 36 |
| 4 | | | 6 | | 22 | | 120 | |
| 5 | | | | 10 | | 64 | | |

Two strands are always uniform: σ₁ⁿ repeats σ₁ or σ₁⁻¹. Beyond, the counts
go up only every other crossing: one cycle of *n* strands is a permutation
of the parity of *n* − 1, and so is α's number of crossings.

Braids of one track that are not uniform, by the phases of their track and
the crossings of its α, from α of at most six crossings — each counted
once, with the fewest phases that make it:

| strands *n* | phases *N* | crossings of α: 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| 3 | 4 | 4 | | 22 | |
| 3 | 5 | | 2 | | 19 |
| 3 | 6 | | | 1 | |
| 4 | 5 | | 6 | | 48 |
| 4 | 6 | | | 38 | |

The first is three strands on a track of four phases, one left empty: α =
σ₁σ₂σ₃⁻¹, gaps 1, 1 and 2, the braid σ₁σ₂⁻¹σ₁σ₂σ₁σ₂⁻¹. That word is its own
repeating unit and brings every strand home, three loops and not one
cycle, so it is no uniform braid. The table was made by
`uniform_braids` and `one_track_braids` in under a minute.

A braid not found may still be of one track, with a longer α or more
phases: the search is complete only up to what it is given. It grows as
(2*N* − 3) to the power of the crossings, and two things keep it in hand:

- a word is grown only while it can still take the strands round the
  cycles asked for. Each crossing joins two cycles or splits one, so a
  word *r* crossings from its end and more than *r* cycles from them is
  dropped;
- most of the time went into proving words the same pattern as one listed
  already, by the conjugacy search. A word whose rotation is the same braid
  (the same normal form) as one met already is a conjugate of it, and
  needs no search: four strands and seven crossings went from two minutes
  to five seconds, five strands and six from many minutes to about twenty.

Neither changes what is listed.

### Several tracks, and cores

A machine has more than one track as a rule: a tubular braider has two,
its carriers going opposite ways round, and a square braider two. Its
braid is then uniform on each: over a period it is αᵐ, for an α that takes
the strands round *k* cycles of *m* slots, one a track. `uniform_track`
reads them off the word, as `uniform_root` reads one: the catalogue's
square braid of four is two tracks of two, and its rectangular braids of
14 and 20 two tracks of seven and of ten. The tracks have to cross each
other: σ₁σ₃ is two twists side by side, two braids and not one of two
tracks.

A **core** is a strand α brings back to its own slot, which the tracks go
round: σ₁²σ₂ is a track of two strands round a core, the first strand going
round it as the two trade places. As a word, a core is any strand the unit
brings home, whether or not it stands still in between; one nothing
crosses is a strand left aside, and no core.

A braid round a core is a braid in an annulus, the core its hole: the other
strands wind round it, and a strand that comes home can always be combed
straight and taken for the hole, as braidpy's ring words take the core
(`annulus_braid.cored_word`, the core strand 1). Such braids are a group of
their own, the braids of the annulus (Kent and Peifer, 2002): a core extends
a braid, rather than being one more of its strands. One core does not make
a braid reducible, a ring round a single strand not counting; a core of
several yarns is a bundle, and the braid round it then a braid of braids,
reducible ([cabling](braid_algebra.md#cabling-braids-of-braids)).

`Track` holds both (`n_tracks`, and `cores`, read off α), and the search
takes them (`uniform_braids(n, c, n_tracks, n_cores)`, the same for
`one_track_braids` and `find_track`). The bound holds track by track: *P* ≥
*m·d / g* for the nearest two on one track of *m* phases, and a strand
alone on its track is *m* phases behind itself, which gives *P* ≥ *d*.

### The same braid by another unit

A pattern keeps the cycles of its unit, so (σ₁²σ₂)², which is the very
braid (σ₁σ₂)³, is a pattern of its own, and `is_uniform` says it is not
uniform. Made over and over, though, it is the same cord as a uniform one,
and `find_track` finds it so (`uniform_power`): every strand brought home,
both are pure, and it is a power of some αⁿ read from another starting
point (conjugate). A braid's roots are unique up to conjugacy
(González-Meneses, 2003), so which power is read off what powers multiply:
the signs of the crossings summed, and the sizes of the linking numbers.
It is looked for among the α the search lists, so is complete as far as
they go.

### A measured period

The bound *P* ≥ *m·d / g* is never reached. `parametric_braid.laid_period(track, d)` measures
the period one way of laying the braid needs: crossing by crossing, its
crossings in layers, slots one and a half diameters apart, a crossing
strand riding three quarters of a diameter off the axis, stretched along
its axis until no two strands come nearer than a diameter
(`closest_approach`). The true shortest period lies between the two. The
plait, laid so, needs 6.6 diameters, where the bound says 3: a crossing
laid this way takes 1.1 diameters of height, and the plait has six. The
laying is crude, every crossing alike, so it says more of how many layers
a braid has than of its shape.

## What is known, and what is braidpy's

Known:

- A machine's carriers ride on tracks, handed from gear to gear; how they are
  laid out and loaded is the subject of Kyosev's book.
- Bodies chasing each other round one closed curve at a constant phase shift
  are a **simple choreography** in celestial mechanics, the figure-eight
  orbit of three bodies the best known; a uniform braid is the braid such a
  motion traces.
- The Nielsen–Thurston classification of braids, and that a braid's roots are
  unique up to conjugacy, which lets braidpy compare braids by their units.

braidpy's own, as far as we know: the word form αⁿ and its test from the
repeating unit; the bound *P ≥ N·d/g*, an elementary argument given above;
and reading a machine's tracks by where its carriers go. They are checked by
braidpy's tests, on the plait, the laid rope, a flat sinnet and the machines
above.

The searches, several tracks and cores, below, are braidpy's own and
experimental.

## References

- Y. Kyosev, *Braiding Technology for Textiles* (Woodhead, 2015): tracks,
  carriers, horn gears and their loading.
- A. Chenciner and R. Montgomery, "A remarkable periodic solution of the
  three-body problem in the case of equal masses", *Ann. of Math.* 152, 881
  (2000): the figure-eight orbit.
- A. Chenciner, J. Gerver, R. Montgomery and C. Simó, "Simple choreographic
  motions of N bodies: a preliminary study", in *Geometry, Mechanics, and
  Dynamics* (Springer, 2002): simple choreographies.
- J. González-Meneses, "The nth root of a braid is unique up to conjugacy",
  *Algebr. Geom. Topol.* 3, 1103 (2003).
- W. P. Thurston, "On the geometry and dynamics of diffeomorphisms of
  surfaces", *Bull. Amer. Math. Soc.* 19, 417 (1988): the classification.
- R. P. Kent IV and D. Peifer, "A geometric and algebraic description of
  annular braid groups", *Internat. J. Algebra Comput.* 12, 85 (2002): braids
  round a core, braids of the annulus.
