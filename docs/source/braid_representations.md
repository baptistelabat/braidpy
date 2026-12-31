# Braid representations

A braid can be written down many ways. braidpy reads and writes each of
these, and moves between them.

## A braid in space, and the word read from one side

A braid is strands in space, running from one end to the other without
ever turning back, as down a tube: a geometric braid
({doc}`geometric_braids`).

![A plait in space: three strands running down a tube, the farther parts paler, and arrows for three sides it can be looked at from](representation_space.svg)

To write it down, it is looked at from one side, and what is seen is its
shadow on a plane across the view, as on a wall behind it. Where the shadows
of two strands cross, the strand nearer the viewer passes in front. That
shadow is the braid's **diagram**. Read from the top down, each crossing is
named by the places it swaps, counted from the left: `σᵢ` when the strand in
place `i` passes in front of the one in place `i + 1`, `σᵢ⁻¹` when it passes
behind. The crossings in order are the braid's **word**, as the next section
writes them.

Which side the braid is looked from is a choice. The strands are the same
from every side, and so is the braid; its word is not. From another side,
the same braid gives another word, sometimes with more crossings. How the
words of one braid seen from different sides are related is told under
*Conjugates* in {doc}`braid_algebra`.

![One plait seen from three sides: its ends from above with the plane of each view, the shadow, and the word it gives](representation_views.svg)

## A braid word

A braid on `n` strands is written as its crossings in order, each an Artin
generator: `σᵢ` crosses the strand in place `i` over the one in place
`i + 1`, `σᵢ⁻¹` under ({doc}`usage`). braidpy keeps a braid as the list of
signed indices, `Braid([1, -2], n_strands=3)` for `σ₁σ₂⁻¹`, and writes it in
the usual notations:

{studio}`Open the plait, σ₁σ₂⁻¹ repeated, in Braid Studio <plait>`.

| Notation | `σ₁σ₂⁻¹` | Written by | Read by |
|---|---|---|---|
| Signed indices | `1 -2` | `generators` | `Braid([...])`, `parse_word` |
| Greek | `σ₁σ₂⁻¹` | `format()` | `parse_word` (also `s1 s2^-1`) |
| Letters | `aB` | `format_to_notation("alpha")` | `parse_word` |
| LaTeX | `s_{1}^{1.0} s_{2}^{-1.0}` | `format_to_notation("artin")` | |
| math-braid, braidlab | `<1 : -2>` | `format_to_notation()` | |

In letters, `a` is `σ₁`, `b` is `σ₂` and so on; a capital is the inverse.

**Crossings made at once.** Crossings at slots `i` and `j` with
`|i − j| ≥ 2` touch no strand in common: they commute, and a hand or a
machine makes them at the same time. A braid's steps may say so, a tuple
for crossings made at once: `Braid([(1, 3), 2, (1, 3)], 3)`, written
`(σ₁σ₃)σ₂(σ₁σ₃)` (an empty tuple, `()`, is a step where nothing crosses).
`braid.layers()` groups any word so, each crossing in the earliest layer
it can be: its **Cartier–Foata normal form** (Cartier and Foata, 1969), the
same however crossings far apart are swapped, and in as few steps as can
be, the braid's `depth()`. `braid.layered()` is the braid with its layers as
steps, `braid.format(layered=True)` writes them, and
{func}`~braidpy.braidword.parse_process` reads them back
({func}`~braidpy.braidword.parse_word` reads the crossings, in order, and
reads `format()`'s own `σ₁σ₂⁻¹` too).

```python
from braidpy.visualization.diagram import draw_diagram

b = Braid([1, 3, 2, 3, 1, -2, 4], n_strands=5)
b.layers()  # [(1, 3), (2,), (1, 3), (-2, 4)]
b.depth()  # 4 steps for 7 crossings
b.format(layered=True)  # '(σ₁σ₃)σ₂(σ₁σ₃)(σ₂⁻¹σ₄)'
draw_diagram(b, layered=True)  # a layer's crossings side by side: 4 heights, not 7
```

## A ring word, round a core

A tube's strands go round its axis, and a braid word, its strands in a
row, cannot say so: a tube and a flat braid curled up have the same word.
A **ring word** ({mod}`braidpy.annulus_braid`, written as Braid Studio takes
it, [ring word](braid_studio.md)) can: its strands are in a ring round the
axis, crossing `n` crosses the two either side of a seam and `n + 1` turns
the ring a slot. Kept as a strand, the core tells the two apart:
`cored_word` is the braid word with the core as strand 1, `solid_word` the
one with the middle filled.

{func}`~braidpy.making.horn_gear.word.ring_word` reads a machine's braid as a ring
word round an axis: an axial, or any spot one could be fed at
({func}`~braidpy.making.horn_gear.layout.axial_spots`), the core a machine braids
round if not said ({func}`~braidpy.making.horn_gear.word.default_axis`). Round
another axis the same machine makes another braid round its core.
`shortened()` makes the word shorter, as {func}`~braidpy.shortening.shortened`
does a braid word, the relations read round the ring:

```python
from braidpy.making.horn_gear import examples
from braidpy.making.horn_gear.word import ring_word

word = ring_word(examples.tubular_braid_8())  # round the tube's hole
len(word.moves), len(word.shortened().moves)  # 40, 32: the turns cancel
```

## In band generators

Round a circle — a kumihimo disk, a marudai — any two strands can cross
directly, behind those between: the **band generator** `a_ts`
(Birman, Ko and Lee), `σ_{t-1} ⋯ σ_{s+1} σ_s σ_{s+1}⁻¹ ⋯ σ_{t-1}⁻¹` in Artin's
letters, `a_{s+1,s}` being `σ_s` ({mod}`braidpy.band_canonical_form`). A
ring word's crossing across the seam is `a_{n,1}`, and its turn is
`δ = a_{n,n-1} ⋯ a_{2,1}`. `braid.band_word()` writes a braid so, as its band
normal form spells it, `(t, s)` for `a_ts` and `(s, t)` for its inverse;
`artin_from_band` reads one back.

| Braid | Strands | Crossings | Band letters |
|---|---|---|---|
| Kongo gumi, a disk braid | 8 | 81 | 43 |
| The 16-strand disk braid | 16 | 351 | 117 |
| Tubular braider, 16 carriers | 16 | 44 | 30 |
| A machine's flat braid, neighbours crossing | 28 | 68 | 378 |

The crossings are each braid's repeat, shortened. A braid of strands carried
across the disk is shorter so; one of neighbours crossing, as most machines
make, is longer.

## Where the strands go

A braid takes the strand starting in each place to a place at the other end:
its **permutation**. `perm()` gives where each strand ends, and
`permutations()` the order of the strands after each crossing:

```python
Braid([1, -2], n_strands=3).perm()  # [2, 3, 1]
```

A braid whose permutation is the identity is **pure**
({mod}`braidpy.pure_braid`). Many words share a permutation; the
permutation forgets which strand passed over.

## A matrix

The **Burau representation** sends each generator to a matrix in a variable
`t`, and a braid to the product of its generators' matrices
(`to_matrix()`, `to_reduced_matrix()`). Equal braids have equal matrices;
the reduced matrix gives the closure's **Alexander polynomial**
({func}`braidpy.properties.alexander_polynomial`), an invariant of the knot
or link the braid closes into.

Equal braids have equal matrices; whether different braids always have
different ones — whether the representation is **faithful** — depends on
the number of strands. It is for two and three strands (Magnus and Peluso,
1969), and is not from five on: Moody found braids of nine strands or more
with the identity's matrix (1991), Long and Paton of six (1993), Bigelow of
five (1999). Four strands were long the open case; `Braid.to_matrix` cites
a preprint of 2026 (arXiv:2607.05283) showing the representation faithful
there too. braidpy relies on none of it: two braids are told apart exactly
by handle reduction, or the Garside normal form ({meth}`Braid.__eq__
<braidpy.braid.Braid.__eq__>`), the Burau matrix only proving first, when
it can, that two braids differ. What else it gives the comparison of braids
is its characteristic polynomial, an invariant of a braid's conjugacy class
that tells many apart but not all, faithful or not
([comparing braids](comparing_braids.md#the-burau-polynomial-where-the-alexander-polynomial-vanishes)).

The **Lawrence–Krammer–Bigelow representation** is faithful for every
number of strands (Bigelow 2001, Krammer 2002): matrices `n(n−1)/2` square in
two variables `q` and `t`, Krammer's σₖ moving only the basis vectors
`x_{i,j}` with `i` or `j` at `k` or `k + 1`
({func}`braidpy.properties.lkb_matrix_mod`, modulo a prime at integers `q`
and `t`). braidpy uses it to prove two braids different before deciding
exactly ({doc}`braid_algebra`).

A video on the Burau representation:

```{raw} html
<div class="video">
  <iframe src="https://www.youtube-nocookie.com/embed/2U_34Rs0X-c"
    title="A video on the Burau representation" loading="lazy"
    style="width: 100%; aspect-ratio: 16 / 9; border: 0"
    allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
    allowfullscreen></iframe>
</div>
```

[Watch it on YouTube](https://www.youtube.com/watch?v=2U_34Rs0X-c), where the
page cannot show it.

## A normal form

Of all the words making a braid, the **Garside normal form** picks one: a
power of the half twist `Δ`, then a sequence of permutation braids, each as
long as it can be ({mod}`braidpy.garside_canonical_form`,
`get_canonical_factors()`). Two words make the same braid exactly when their
normal forms are equal.

## A shape in space

A braid word says nothing of a braid's shape; braidpy lays one for it, a
parametric braid, and reads the word back off any shape
({doc}`geometric_braids`).

## A way of making it

A braid is also what a kumihimo disk's moves, a braiding machine's carriers,
a lace machine's punchcard or a sinnet on Ashley's stand make. braidpy reads
the braid word off each, and goes back from a braid to each
({doc}`making`). {doc}`conversions` tables what goes from which braiding
method to which, and how exactly.
