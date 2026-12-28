# Braid algebra

Braids on `n` strands form a group, the **braid group** `Bₙ`: braids
multiply by following one with the other, the trivial braid (no crossing)
is the identity, and every braid has an inverse, its mirror image.

```python
from braidpy import Braid

b = Braid([1, -2], n_strands=3)
b * b.inverse() == Braid([], n_strands=3)  # True
b**3  # b followed by itself twice more
```

![A braid, its inverse, and the two together: no crossing left](algebra_group.svg)

## Artin's relations

Every braid is a product of the generators `σ₁ … σₙ₋₁` and their inverses,
and two words make the same braid exactly when one can be turned into the
other by these relations (Artin, 1925):

- **Far crossings commute.** `σᵢσⱼ = σⱼσᵢ` when `|i − j| ≥ 2`: crossings of
  four different strands can be done in either order.
- **The braid relation.** `σᵢσᵢ₊₁σᵢ = σᵢ₊₁σᵢσᵢ₊₁`: three strands crossing
  each other once, in two orders, make the same braid.
- And `σᵢσᵢ⁻¹` is no crossing at all.

```python
Braid([1, 3], n_strands=4) == Braid([3, 1], n_strands=4)  # True
Braid([1, 2, 1], n_strands=3) == Braid([2, 1, 2], n_strands=3)  # True
```

![Artin's relations drawn: far crossings commute; the braid relation](algebra_relations.svg)

## Deciding whether two words are the same braid

This is the **word problem**. `a == b` asks whether `a·b⁻¹` is the trivial
braid (`is_trivial()`). braidpy first asks what can only answer "not
trivial", cheapest first, then decides exactly:

- **Its strands, and its crossings' signs.** A trivial braid's strands end
  where they began, and its crossings' signs add up to none, however it is
  written: one pass over the word each.
- **Its matrices**, modulo a prime: its Burau matrix
  ({doc}`braid_representations`) must be the identity, and its
  **Lawrence–Krammer–Bigelow** matrix must leave a vector where it is
  ({func}`braidpy.properties.lkb_image_mod`). Equal braids always have equal
  matrices, so neither ever calls a trivial braid otherwise. The second is
  faithful (Bigelow 2001, Krammer 2002): a braid that is not trivial moves
  the vector, but for a chance of one in tens of millions, and is then
  decided exactly all the same. It costs a pass over the word, each crossing
  a pass over the vector, `n(n−1)/2` long, the matrix never made (the vector
  stands for it, as in Freivalds' check of a matrix product).
- **Exactly**, for a braid that passes them all, as a trivial one does:
  **handle reduction** (Dehornoy) for a short word, which removes *handles*
  — a `σᵢ` and a `σᵢ⁻¹` (or the other way round) with neither `σᵢ` nor
  `σᵢ₋₁` between them — until none is left, a word being the trivial braid
  exactly when it reduces to nothing ({mod}`braidpy.handles_reduction`);
  and the **Garside normal form** for a longer one, or one handle reduction
  is slow on ({doc}`braid_representations`, braidpy's own
  {mod}`braidpy.garside_canonical_form`): the word read with its half twists
  kept at its end, each factor made left-weighted with those before it in
  one pass back. No good bound on handle reduction is proven; measured on
  random words of 4 to 16 strands, it is the quicker only on short words of
  many strands, and from a few hundred crossings the normal form is the
  quicker by far (1000 crossings of 8 strands: 26 seconds against 0.6).
  ABOK #3082, 61 strands, against itself rewritten, takes a few seconds by
  its normal form, and nearly two minutes by handle reduction.

| Measured, `is_trivial()`, random words | 4 strands, 5000 crossings | 8 strands, 5000 | 16 strands, 5000 |
|---|---|---|---|
| trivial, before | 33 s | 40 s | 50 s |
| trivial, now | 3.1 s | 8.0 s | 19.8 s |
| not trivial but pure, signs adding to none, before | 33 s | 42 s | 50 s |
| the same, now | 0.03 s | 0.04 s | 0.05 s |

![A handle and the same braid with it reduced](algebra_handle.svg)

## Shortening a word

A braid has many words, and the shorter is the fewer moves to make, by hand
or on a machine. `braid.shortened()` ({mod}`braidpy.shortening`) gives the
same braid, exactly, in as few crossings as it finds:

- a crossing followed at once by its inverse is taken out;
- a crossing and its inverse kept apart are brought together where the
  braid relations allow: crossings of strands far apart commute, and three
  crossings of three strands can be made the other way round, signs mixed
  too. Each piece of the word is rewritten every way they allow, up to a
  budget, for one where two crossings cancel;
- handle reduction's word is kept if it is shorter, after the same search.
  Removing every handle is not shortening: the book's #3072 has 114
  crossings, and 150 once its handles are reduced.

A word whose crossings all have one sign is as short as it gets, since the
relations keep the sum of a word's signs. A shortest word is not promised:
finding one is hard in general. `Braid.shortened` looks for one: the
catalogue's rectangular braid of 14 goes from 448 crossings to 364.

![A word of four crossings shortened to two](algebra_shortening.svg)

## Twists and conjugates

- **The half twist** `Δ` turns the whole braid over by half a turn
  (`half_twist()`), and **the full twist** `Δ²` by a whole turn
  (`full_twist()`). The full twist commutes with every braid: it generates
  the centre of the group. `full_twists()` counts how many a braid holds.

![The half twist and the full twist on four strands](algebra_twists.svg)
- **Conjugates.** `c b c⁻¹` is `b` seen after `c`
  (`c * b * c.inverse()`). Conjugate braids close into the
  same knot or link, which is why braids are compared up to conjugacy
  ({func}`braidpy.properties.conjugates` lists some,
  {class}`~braidpy.conjugacy_classes.ConjugacyClass` stands for all).

![A braid and a conjugate of it](algebra_conjugate.svg)

A conjugate is also the same braid seen from another side. A braid's word
is read off its shadow on a plane across the view
({doc}`braid_representations`); turn the view round the braid's axis and,
each time two ends pass one behind the other, at the top and the bottom
alike, the crossing they make leaves one end of the word and comes in at the
other: the word is conjugated by that crossing.

![The plait seen from two sides, either side of where two of its ends line up](conjugate_view_turned.svg)

A conjugate repeated is the braid repeated, seen after the same `c`:
`(c b c⁻¹)ᵏ = c bᵏ c⁻¹`, each `c⁻¹` meeting the next `c`. Worked round
and round, a braid read from another point is the same pattern, only its
two ends differ.

![A conjugate repeated three times, and the same braid with the inner pairs cancelled](algebra_conjugate_repeated.svg)

## Cabling: braids of braids

A plait whose every strand is a pair is a plait of six. Each strand of a
braid β made a bundle, with a braid βᵢ inside it, is written
`β ∘ (β₁, …, βₙ)`: braids plug into the strands of braids. The pairs may lie
side by side, twist, or be braids of their own, and the bundles need not be
alike. An inner braid slides along its bundle to the start or the end, so
the outer braid and the inner ones come apart, and the braid is
*reducible*: round curves about the bundles come back round them.
{mod}`braidpy.cabling` makes such a braid (`cable`) and finds the bundles
of one (`find_cabling`); Braid Studio's card says when a braid is a cable,
and of what, and its *Braid of braids* makes one
({studio}`a plait of twisted pairs <cabled_plait>`). As braids, Ashley's double flat sinnets #2971 and #2972 are one:
the plait laid double. #2971 turns each pair over at one edge and back at
the other, which the ribbon shows and the braid does not.

![The plait, and the plait laid double, each pair in shades of one colour](algebra_cabling.svg)

A bundle's strands need not lie together where the word begins: the plait
laid double, read from a crossing that parts a pair, is the same braid
seen after another, a conjugate `c · (β ∘ (β₁, …, βₙ)) · c⁻¹`.
`find_cabling` first looks for the point in the word where strands that
cross every other strand alike lie side by side, and reads the braid from
there; with `conjugates=True`, it then looks through the braid's
conjugates, its super summit set ({func}`braidpy.conjugacy.summit_conjugators`
gives each with the braid taking it there), for one whose bundles lie
together. Either way the cabling found says where it was read from
(`Cabling.start`), and `Cabling.whole()` is the braid again. Braid
Studio's card says it: *bundles together after* that braid.

## Further

- {doc}`comparing_braids`: whether two braids are alike however written,
  up to conjugacy, repeats and the order of their strands.
- Patrick Dehornoy, *Braids and Self-Distributivity* (Birkhäuser, 2000), and
  his [TressApp](https://dehornoy.lmno.cnrs.fr/Softwares/TressApp/AppletInfo.html),
  which draws the relations.
