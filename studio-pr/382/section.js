// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// How wide the braid is across: at heights along it, the two yarns furthest
// apart, edge to edge; what a marudai's or a disk's hole must let through.

// Heights the braid is cut at, evenly along the length every yarn spans.
const LEVELS = 24;

/**
 * The braid's widest across, the middle of its cuts.
 *
 * @param {{points: number[][]}[]} strands  Each yarn's points, [x, y, z],
 *     in the drawing's units.
 * @param {number} diameter  A yarn's, in the same units.
 * @returns {?{across: number, yarns: number}}  How wide, in the drawing's
 *     units and in yarns; null for a braid too short to cut, or of one yarn.
 */
export function widestAcross(strands, diameter) {
  if (strands.length < 2) return null;
  const spans = strands.map(({ points }) => points.map((p) => p[2]));
  const low = Math.max(...spans.map((z) => Math.min(...z)));
  const high = Math.min(...spans.map((z) => Math.max(...z)));
  if (!(high > low)) return null;
  const widths = [];
  for (let k = 0; k < LEVELS; k++) {
    const z = low + ((k + 0.5) / LEVELS) * (high - low);
    const at = strands.map(({ points }) => cut(points, z)).filter((p) => p);
    let most = 0;
    for (let a = 0; a < at.length; a++) {
      for (let b = a + 1; b < at.length; b++) {
        most = Math.max(most, Math.hypot(at[a][0] - at[b][0], at[a][1] - at[b][1]));
      }
    }
    widths.push(most + diameter);
  }
  widths.sort((a, b) => a - b);
  const across = widths[Math.floor(LEVELS / 2)];
  return { across, yarns: across / diameter };
}

// Where a yarn, from its first point on, first comes to height z.
function cut(points, z) {
  for (let i = 1; i < points.length; i++) {
    const [p, q] = [points[i - 1], points[i]];
    if ((p[2] - z) * (q[2] - z) <= 0 && p[2] !== q[2]) {
      const f = (z - p[2]) / (q[2] - p[2]);
      return [p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1])];
    }
  }
  return null;
}
