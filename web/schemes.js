// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Colour schemes for a braid's strands: all of them at once, by a rule,
// where colours.js lets them be chosen one by one.  A scheme is only a
// list of colours, one per strand, so it is as immediate as a colour
// chosen: the braid is not made again.
//
// The family scheme is braidpy.utils.bundle_colors, as a cable's bundles
// and a multiband machine's bands are coloured; tests/test_schemes_js.py
// has both colour the same sizes.

// The colours braidpy gives a braid's strands (braidpy.utils.PALETTE).
export const PALETTE = [
  "#e41a1c", "#377eb8", "#4daf4a", "#984ea3", "#ff7f00", "#a65628",
  "#f781bf", "#999999", "#66c2a5", "#fc8d62", "#8da0cb", "#e78ac3",
];

// How much lighter or darker each strand of a group is than the one before,
// as a share of the way to white or black, and the farthest the shades go
// from the group's colour (braidpy.utils.SHADE_STEP, SHADE_MOST).
export const SHADE_STEP = 0.28;
export const SHADE_MOST = 0.6;

// How much lighter and darker, towards white and black, the two strands of
// an alternating pair are than their group's colour.
export const ALTERNATE_SHARE = 0.35;

/** The schemes, in the order they are offered: name and what it says. */
export const SCHEMES = [
  { name: "made", label: "As made", needsGroups: false },
  { name: "random", label: "Random", needsGroups: false },
  { name: "rainbow", label: "Rainbow", needsGroups: false },
  { name: "group", label: "A color for each group", needsGroups: true },
  { name: "family", label: "Shades of each group's color", needsGroups: true },
  { name: "alternate", label: "Alternating light and dark in each group", needsGroups: false },
];

// A number rounded to a whole one, halves to the even, as Python rounds
// (braidpy.utils.shaded), so the same colour comes out.
function roundEven(x) {
  const floor = Math.floor(x);
  const diff = x - floor;
  if (diff !== 0.5) return Math.round(x);
  return floor % 2 === 0 ? floor : floor + 1;
}

/** A colour `#rrggbb` lighter, towards white, by `share` of the way (0 to 1),
 * or darker, towards black, for a negative share (braidpy.utils.shaded). */
export function shaded(color, share) {
  const channels = [1, 3, 5].map((k) => parseInt(color.slice(k, k + 2), 16));
  const end = share > 0 ? 255 : 0;
  return (
    "#" +
    channels
      .map((c) => roundEven(c + (end - c) * Math.abs(share)).toString(16).padStart(2, "0"))
      .join("")
  );
}

/** A colour for each strand of bundles of these sizes, bundle by bundle,
 * each in shades of one colour of the palette (braidpy.utils.bundle_colors). */
export function bundleColors(sizes, step = SHADE_STEP) {
  const colors = [];
  sizes.forEach((size, bundle) => {
    const base = PALETTE[bundle % PALETTE.length];
    const here = Math.min(step, SHADE_MOST / Math.max(Math.floor(size / 2), 1));
    for (let k = 0; k < size; k++) {
      const share = Math.floor((k + 1) / 2) * here;
      colors.push(shaded(base, k % 2 ? share : -share));
    }
  });
  return colors;
}

// A pseudo-random generator from a whole number: the same seed, the same
// colours, so a random scheme can be written in a link and made again.
function generator(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hsl(hue) {
  // Full strength and middling light, as the rainbow of the braid's own
  // strands (braidpy.making.ashley_solid_sinnet.strand_colors) is.
  const h = hue / 60;
  const x = 1 - Math.abs((h % 2) - 1);
  const [r, g, b] = [[1, x, 0], [x, 1, 0], [0, 1, x], [0, x, 1], [x, 0, 1], [1, 0, x]][Math.floor(h) % 6];
  return "#" + [r, g, b].map((v) => Math.round(255 * v).toString(16).padStart(2, "0")).join("");
}

/**
 * The colours a scheme gives strands.
 *
 * @param {string} name One of SCHEMES.
 * @param {(number|null)[]} groups Per strand, its group (a track, a band, a
 *   bundle), counted from 0, or null for a strand in none; every strand
 *   alike where the braid has no groups.
 * @param {number} seed For a random scheme.
 * @returns {(string|null)[]} A colour per strand; null where the scheme
 *   leaves it as it was made; an empty list for "As made".
 */
export function colorsFor(name, groups, seed = 1) {
  const n = groups.length;
  if (name === "random") {
    // The rainbow's colours, each strand given one at random, so they are
    // all told apart whatever the draw.
    const next = generator(seed);
    const places = Array.from({ length: n }, (_, i) => i);
    for (let i = n - 1; i > 0; i--) {
      const j = Math.floor(next() * (i + 1));
      [places[i], places[j]] = [places[j], places[i]];
    }
    return places.map((place, i) => (groups[i] === null ? null : hsl((360 * place) / Math.max(n, 1))));
  }
  if (name === "rainbow") return groups.map((g, i) => (g === null ? null : hsl((360 * i) / Math.max(n, 1))));
  if (name === "group") return groups.map((g) => (g === null ? null : PALETTE[g % PALETTE.length]));
  if (name === "family") return family(groups);
  if (name === "alternate") {
    const taken = new Map();
    return groups.map((g) => {
      if (g === null) return null;
      const k = taken.get(g) ?? 0;
      taken.set(g, k + 1);
      return shaded(PALETTE[g % PALETTE.length], k % 2 ? ALTERNATE_SHARE : -ALTERNATE_SHARE);
    });
  }
  return [];
}

/** The strands' colours in shades of their group's colour, a group by group
 * as a cable's bundles are (bundleColors), given the group of each strand. */
export function family(groups) {
  const sizes = [];
  for (const g of groups) {
    if (g === null) continue;
    while (sizes.length <= g) sizes.push(0);
    sizes[g] += 1;
  }
  const shades = bundleColors(sizes);
  const first = sizes.map((_, g) => sizes.slice(0, g).reduce((a, b) => a + b, 0));
  const taken = new Map();
  return groups.map((g) => {
    if (g === null) return null;
    const k = taken.get(g) ?? 0;
    taken.set(g, k + 1);
    return shades[first[g] + k];
  });
}
