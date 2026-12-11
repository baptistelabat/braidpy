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

A braid written by another unit is not recognized: (σ₁²σ₂)² is the very braid
(σ₁σ₂)³, made over and over, but its unit, σ₁²σ₂, is not one cycle.

*Uniform* says how the strands follow each other. The Nielsen–Thurston
classification says how a braid winds: **periodic**, some power of it a
power of the full twist (`is_periodic()`); **reducible**, its strands in
groups that can be ringed apart (`is_reducible()`); or **pseudo-Anosov**.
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
(`horn_gear.tracks.shared_tracks`): two carriers are on one track when one
goes, some steps later, exactly where the other went. Each track comes with
its carriers in order round it and their phases.

![Machines from above, each carrier coloured by its track: flat braids of 3 and 4 (one track, the empty phases of the second hollow), a tubular braid of 8 (two tracks), the three-band machine (three tracks)](one_track_machines.svg)

`horn_gear.tracks.compute_tracks` answers another question: it follows every
slot from the first step, so it counts the same path entered at another time
as another track, three for the flat braid of three and twelve for the
three-band machine, where `shared_tracks` counts one and three.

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

Not done yet: finding whether a braid not uniform is of one track (it does not
show in the word), several tracks in one braid, and a braid's cores.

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
