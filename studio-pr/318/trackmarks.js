// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// How a track is drawn, wherever it is: on a shape's track plan
// (editor.js) and under a machine's slots (insets.js).  A thick line in its
// colour, an arrow along it the way its strands go, and, where it turns
// round a space or a gear, a curved arrow outside the turn the way it
// turns, as the cover of Claudia Wollny's book draws a track plan.  Sizes
// are in the drawing's unit: a shape's spacing between lines, a machine's
// half carrier radius (MACHINE_UNIT).

// The track's width; a path a machine's carriers may take, where it has
// no track of its own, so thin a share of it, dashed so many widths on and
// off, under the gears it goes round.
export const TRACK_WIDTH = 0.08;
export const POSSIBLE_WIDTH = 0.4;
export const POSSIBLE_DASH = 4;
// The curved arrow at a turn: how far out from the turn, how wide, its
// head's length and width (a share of the length), its length along its
// arc, centred on the turn's middle, and how faint.
export const TURN_GAP = 0.1;
export const TURN_WIDTH = 0.06;
export const TURN_HEAD = 0.2;
export const TURN_HEAD_WIDTH = 0.7;
export const TURN_LENGTH = 0.75;
export const TURN_OPACITY = 0.8;
// An arrow along a straight track: its length and width (a share of the
// length).
export const ARROW = 0.3;
export const ARROW_WIDTH = 0.6;
// A machine's unit, as a share of the radius its carriers ride at round a
// gear: a gear about as wide as two of a shape's spacings.
export const MACHINE_UNIT = 0.5;
// Points along a curved arrow's arc.
const TURN_POINTS = 16;

// The curved arrow round (cx, cy), ``r`` out, TURN_LENGTH long centred on
// the angle ``mid``, going round the way ``sweep`` says (1 anticlockwise in
// the drawing's angles, -1 the other), so many units to the drawing's
// unit: its arc, stopping where its head starts, and its head, the tip
// first.
export function turnArrow(cx, cy, r, mid, sweep, unit = 1) {
  const span = (TURN_LENGTH * unit) / r;
  const start = mid - (sweep * span) / 2;
  const end = start + sweep * span;
  const at = (t, out = r) => [cx + out * Math.cos(t), cy + out * Math.sin(t)];
  const tail = end - (sweep * TURN_HEAD * unit) / r;
  const arc = Array.from({ length: TURN_POINTS + 1 }, (_, i) => at(start + ((tail - start) * i) / TURN_POINTS));
  const wide = TURN_HEAD * TURN_HEAD_WIDTH * unit;
  return { arc, head: [at(end), at(tail, r + wide), at(tail, r - wide)] };
}

// The arrow along a straight track at ``at``, pointing the unit way ``u``:
// its tip first.
export function lineArrow(at, u, unit = 1) {
  const half = (ARROW * unit) / 2;
  const tip = [at[0] + u[0] * half, at[1] + u[1] * half];
  const back = [at[0] - u[0] * half, at[1] - u[1] * half];
  const side = [-u[1] * ARROW * ARROW_WIDTH * unit, u[0] * ARROW * ARROW_WIDTH * unit];
  return [tip, [back[0] + side[0], back[1] + side[1]], [back[0] - side[0], back[1] - side[1]]];
}

// A machine's track's curved arrows: one outside each arc it runs round a
// gear (braidpy's turns, [cx, cy, radius, start, end]), at its middle, the
// way the gear turns it, in the track's unit.
export function machineTurns(turns) {
  return turns.map(([cx, cy, r, start, end]) => {
    const unit = MACHINE_UNIT * r;
    return turnArrow(cx, cy, r + TURN_GAP * unit, (start + end) / 2, Math.sign(end - start) || 1, unit);
  });
}
