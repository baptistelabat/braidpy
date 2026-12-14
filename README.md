# Merging two braids: the four seam patterns

Drawn during the discussion "merge two rectangular braids with one crossing per
visit, no twist". Blue strands are braid A's, orange are braid B's; a crossing's
sign (+/−) is which strand passes in front. Balanced signs = no accumulated twist.

## 1 — Your machine's junction: every meeting the same way

![Your junction](1_your_junction_same_sign.png)

A strand that visits the other braid meets **two** of its strands, and every
meeting has the **same sign**. Same-sign crossings pile up: the two bundles wind
round each other — the twist and the crowding you see at the junction. Your
graph is two disconnected rings sharing the A3/B3 axles, so nothing is exchanged
there; the crossings are the two braids overlapping, with net twist.

## 2 — The seam word W_m: one partner, one full wrap

![W_m wrap](2_wm_wrap.png)

The word `1 2 2 3` (general form σ₁…σ_m σ_m…σ_{2m−1}, repeated m times; for your
14+14 case `1 2 3 4 5 6 7 7 8 9 10 11 12 13` × 7). Every strand crosses **exactly
one** strand of the other braid — but the two crossings are back to back: a full
wrap round the same strand. One partner, yes; one crossing per visit, no (both
fall on one visit); and the ++ signs mean twist.

## 3 — The Borromean pattern: no twist, inseparable

![Borromean](3_borromean.png)

The word `(1 −2)³`: every pair of strands crosses once each way (+ and −), so
there is **no twist**, yet the closure is the Borromean rings — the braids cannot
be taken apart. This proves "balanced but interlaced" exists. Its flaw: the work
is uneven (one strand of B never crosses), and exhaustive searches for an even
version — every strand one crossing per visit, all balanced — found nothing
(≈7.3M words for 2+2 strands up to length 10, ≈332k for 3+3 up to length 6).

## 4 — The connected ladder machine (plain weave)

![Ladder weave](4_ladder_weave.png)

The real word of braidpy's 2×2 ladder (`A0-A1 A0-B0 A1-B1 B0-B1`), one period of
28 crossings. Every strand crosses both strands of the other braid, once each
way: **no twist, inseparable** — but each visit to the seam costs **two**
crossings, not one. This is what a horn-gear machine gives when the two braids
are truly meshed.

---

**Summary:** your wish — one crossing per visit *and* no twist — sits strictly
between the Borromean pattern (balanced but uneven) and the plain weave (balanced
but two crossings per visit). The searches say that exact middle point does not
exist as a small repeating seam word. Practical choices: W_m (one partner, with
twist), the ladder (no twist, two crossings per visit), or the multiband split
(no crossings at all).

## 5 — A machine recipe: 7 + 7 carriers, one partner each

![One partner merge](5_one_partner_merge.png)

Two rings of 112 slots each (16 gears: twelve 8-slot, four 4-slot) sharing the
two split axles A7 and B7. Loaded with **seven carriers per ring**, evenly
spaced (16 slots apart), the simulation gives every strand **exactly one
partner** in the other braid — the goal of "one cross partner per strand". One
period is 56 steps, 114 crossings, and the pattern repeats unchanged; the braid
is not trivial (Artin left normal form Δ⁻² · 9 permutation factors), so the two
braids really are interlaced.

Machine graph (Braid Studio, source = machine, custom):

```
A0:8-A1:8 A1:8-A2:8 A2:8-A3:8 A3:8-A4:8 A4:8-A5:8 A5:8-A6:4 A6:4-A7a:4
A7a:4-B7a:4 B7a:4-B6:4 B6:4-B5:8 B5:8-B4:8 B4:8-B3:8 B3:8-B2:8 B2:8-B1:8
B1:8-B0:8 B0:8-A0:8 A7b:4-A8:4 A8:4-A9:8 A9:8-A10:8 A10:8-A11:8 A11:8-A12:8
A12:8-A13:8 A13:8-A14:8 A14:8-B14:8 B14:8-B13:8 B13:8-B12:8 B12:8-B11:8
B11:8-B10:8 B10:8-B9:8 B9:8-B8:4 B8:4-B7b:4 B7b:4-A7b:4 A7a+A7b B7a+B7b
```

Loading (one carrier per token, in order):

```
A0:5 A2:5 A4:5 A7a:1 B5:5 B3:5 B1:5 A7b:1 A10:1 A12:1 A14:1 B13:1 B11:1 B9:1
```

Caveat, measured crossing by crossing: of the seven pairs, six cross four times
per period **clustered at one axle** (signs + + − +), and one pair does the
wished-for **two at the A axle, then two at the B axle**. The gear sizes round
each ring are mirror-symmetric, so every carrier repeats its cycle in 56 steps
and both rings share one seam timetable; whether a pair meets at both gates is
decided by the fine offset between the two carriers' seam arrivals, and only one
of the seven offsets lands on it. Breaking that mirror symmetry (moving the
4-slot gears so the ring cannot fold onto itself) should give every pair the
two-gate structure — but a layout that both relieves the seam crowding and
keeps the handovers aligned is still to be found. Fourteen carriers per ring do
not fit on 112 slots at all: that needs a longer ring (~224 slots).

## 6. Word surgery: suppressing one crossing of each wrap

The other approach tried on the 16-gear merge machine: read the braid word along
the long axis (the default view angle is already the long-axis projection, 476
crossings per 14-step period), find the 28 place-pairs whose two crossings have
the same sign (the wraps: go round the partner and come back), and delete the
second crossing of each.

![original period word](6_original_merge.png)

![thinned period word](6_thinned_merge.png)

What it achieves, measured on the rebuilt word (448 crossings):

- every one of the 28 wrapped pairs now crosses its partner exactly once;
- the braid is still inseparable (Artin left normal form &#916;&#8315;&#8310; &#183; 11
  permutation factors, first factor spanning all 28 strands).

What it costs:

- the braid is no longer pure: after one period no strand is home. The
  permutation is two 12-strand cycles chaining the two bundles plus two
  2-strand cycles &#8212; the surgery splices the two braids into one fabric, strand
  by strand. Repeated as a machine pattern, strands keep trading bundles.
- the displacement cascades: four of the 28 balanced pairs (which should have
  been untouched) now wander &#8212; one pair meets 13 times, spread over the whole
  period, and single strands end up crossing up to 27 different partners once
  each;
- inter-bundle crossings rise from 112 to 215 per period. The junction
  concentration is not reduced, it is smeared along the braid.

Why: a deleted crossing is a swap that no longer happens, so its two strands
stay on the wrong side, and every wrap has other strands passing between its
two crossings (28 of 28), so even deleting *both* crossings of a wrap (or a
greedy search over which crossing to drop) cannot bring the strands home. On
this machine's word, scissors move entanglement around; they do not remove it.
The one-partner-per-visit structure has to be built into the carrier tracks
(gate timing and phases), not cut out of the word afterwards.

## 7. Sign flip: the same word with over/under switched on one crossing of each wrap

The better reading of "suppressing a crossing": keep both passes of every wrap
but switch one of them from over/under to under/over, so &#963;&#963; becomes
&#963;&#963;&#8315;&#185; &#8212; the two strands touch and come back instead of winding round
each other. Flipping the second crossing of each of the 28 same-sign doubles
does exactly this, and since a sign flip moves no strand:

- the word keeps its length (476) and stays pure &#8212; the machine pattern still
  repeats;
- every one of the 56 partner pairs now meets twice with algebraic sum 0: the
  local interlacing at the junction is gone;
- yet the fabric is still one piece: the Artin left normal form is
  &#916;&#8315;&#8310; &#183; 12 permutation factors, the first spanning all 28 strands, so the
  closure is not split &#8212; the bundles are held together by clasps (zero
  linking number, like a Whitehead link) rather than by wraps.

![flipped period word](7_flipped_merge.png)

Caveat: in the horn-gear machine both passes of a wrap happen at the same gate,
where the depth order of the two carriers is fixed by the layout, so the
machine as drawn cannot produce the flip by itself &#8212; the second pass would
need a different depth (a bridge, an eyelet, or a re-routed track). As a braid
design, though, this is the de-interlaced merge: 476 crossings, pure, held
together only by the clasps.
