# Braids of one track

[Why a braid's shape has no closed form](why_no_closed_form.md) §3.0 names
a class of braids whose period has a lower bound whatever the width: the
**uniform** braids, every strand one curve repeated at even phases. This page
says what they are as braid words, widens them to the braids whose strands
all follow **one track**, unevenly spaced along it, then to several tracks
and cores, as machines have, and lists them as primes are listed: by
searching, the shortest first. `braidpy.one_track` does it.

## Uniform braids, as words

Over a period, a uniform braid of *n* strands is

> **αⁿ**, for a braid α that takes the strands round all *n* slots in one
> cycle.

Each strand goes through the *n* pieces of α in turn, one piece behind the
strand before it, which is §3.0's "strand *k* is strand 0 a fraction of a
period later". The converse holds too: any such α can be laid as one closed
curve, the piece α gives strand *k* drawn as the *k*-th piece of the curve.
So the family is exactly these α.

| braid | α |
|---|---|
| the plait, (σ₁σ₂⁻¹)³ | σ₁σ₂⁻¹ |
| a rope laid one turn a period | σ₁σ₂…σₙ₋₁ |
| the flat sinnets, ABOK #2976–#2998 | their repeating unit |

As braidpy compares braids (by their pattern, `BraidPattern`, see
[Comparing braids](comparing_braids.md)), a braid is uniform exactly when
its repeating unit, its cancelling crossings taken out, takes the strands
round one cycle: a pattern keeps the cycles of its unit, and a power of a
permutation is one cycle only if the permutation is. So
`uniform_root(braid)` reads α off the word at once, and Braid Studio says
it on every braid's card, with the bound of §3.0: a period of at least as
many yarns as there are strands.

*Uniform* is not Nielsen–Thurston's *periodic*, a braid some power of which
is a power of the full twist (`is_periodic()`, the kind Braid Studio's card
names a row above): the two are unrelated. The plait is uniform, and neither
periodic nor reducible: it is pseudo-Anosov. The idea itself is known to
celestial mechanicians as a **simple choreography**, *N* bodies chasing each
other round one closed curve at a constant phase shift (Chenciner, Gerver,
Montgomery and Simó, 2002; the figure-eight orbit of Chenciner and
Montgomery, 2000); a 2025 paper on the braids they make (arXiv:2505.01867)
calls α the *primitive braid word*.

## One track

Carriers going round a single track of a braiding machine all follow one
path, but need not be evenly spaced along it. A machine moves in steps, so
its carriers sit on a grid of *N* even phases, some taken and some not:
the braid is *n* of the *N* strands of a uniform braid αᴺ, the others taken
out (`Braid.without_strand`). `Track` holds α, *N* and the phases taken;
uniform is every phase taken.

The bound of §3.0 holds for any track, and the nearest two strands set it.
Two strands following one curve pass the same point of it, the second later
by the phases between them, so the nearest two, *g* phases of *N* apart,
need *g·P/N* of height there to keep a diameter apart:

> **P ≥ N·d / g** — `Track.minimum_period`.

Uniform, *g* = 1 and *N* = *n*, which is §3.0's *P ≥ n·d*. Like it, the
bound is never reached.

## Searching for them

A one-track braid's word shows neither α nor its phases, so it is not told
from its word as a uniform one is. It is found as a prime is: by listing.
`uniform_braids(n, c)` lists every α of at most *c* crossings, once per
pattern, the shortest first; `one_track_braids(n, N, c)` takes every
spacing of *n* strands among *N* phases of each, once per turn round the
track; `find_track(braid, c, N)` looks a braid up among them, proven the
same pattern by the conjugacy search where it is short enough.

How many uniform braids there are, by the crossings of their shortest α:

| strands | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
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

| strands | phases | α of 3 | 4 | 5 | 6 |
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

## Several tracks, and cores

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

`Track` holds both (`n_tracks`, and `cores`, read off α), and the search
takes them (`uniform_braids(n, c, n_tracks, n_cores)`, the same for
`one_track_braids` and `find_track`). The bound holds track by track: *P* ≥
*m·d / g* for the nearest two on one track of *m* phases, and a strand
alone on its track is *m* phases behind itself, which gives *P* ≥ *d*.

## The same braid by another unit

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

## A machine's tracks

Whether a machine's carriers share a track is read off the machine
(`horn_gear.tracks.shared_tracks`): two carriers are on one track when one
goes, some steps later, exactly where the other went, by angle and not by
slot. Each track comes with its carriers in order and their phases, as
`Track` has them: the plait's three carriers are one track of three even
phases, and the flat braid of four's four carriers are four of eight,
unevenly spaced, so its braid is of one track and not uniform, as
`uniform_track` says of the braid it makes. `compute_tracks` counts a path
entered at another time as another track: three for the plait, twelve for
the three-band machine, which `shared_tracks` counts one and three.

## A measured period

The bound *P* ≥ *m·d / g* is never reached. `Track.laid_period(d)` measures
the period one way of laying the braid needs: crossing by crossing, its
crossings in layers, slots one and a half diameters apart, a crossing
strand riding three quarters of a diameter off the axis, stretched along
its axis until no two strands come nearer than a diameter
(`closest_approach`). The true shortest period lies between the two. The
plait, laid so, needs 6.6 diameters, where the bound says 3: a crossing
laid this way takes 1.1 diameters of height, and the plait has six. The
laying is crude, every crossing alike, so it says more of how many layers
a braid has than of its shape.
