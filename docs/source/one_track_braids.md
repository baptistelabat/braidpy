# Braids of one track

[Why a braid's shape has no closed form](why_no_closed_form.md) §3.0 names
a class of braids whose period has a lower bound whatever the width: the
**uniform** braids, every strand one curve repeated at even phases. This page
says what they are as braid words, widens them to the braids whose strands
all follow **one track**, unevenly spaced along it, and lists both as primes
are listed: by searching, the shortest first. `braidpy.one_track` does it.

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
`uniform_braids` and `one_track_braids` in some ten minutes.

A braid not found may still be of one track, with a longer α or more
phases: the search is complete only up to what it is given. It grows fast,
as (2*N* − 3) to the power of the crossings: five strands and six crossings
take minutes.

## What it does not do

- **A machine's tracks.** Fifteen carriers on one track are fifteen strands
  of perhaps forty phases, far past the search. Whether a machine's
  carriers share one track is better read off the machine than off its
  braid; `horn_gear.tracks` counts a path entered at another time as
  another track, so it is not yet that count.
- **Cores.** A strand standing still, as a machine's core, follows no
  track, so a braid with one is not of one track.
- **The same braid by another unit.** A pattern keeps the cycles of its
  unit, so (σ₁²σ₂)², which is the very braid (σ₁σ₂)³, is a pattern of its
  own and not uniform, though made over and over the two are the same cord.
