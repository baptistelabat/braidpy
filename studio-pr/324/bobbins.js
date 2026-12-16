// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A sinnet's bobbins going round its shape's track plan, as the drawing
// shows them (editor.js) and braidpy makes the braid by them
// (braidpy.making.track_plan, a port of this, step for step, checked
// against it by tests/test_bobbins_js.py).  The shape is braidpy's drawing
// of it (braidpy.apps.web's ashley_shape): its spaces, its lines, each a
// move from its source space to its target, and the strands each space
// starts with.  The drawing's y is up, as the book draws it.

// Straight steps round a turn, a whole turn's worth, for a bobbin going
// round it.
export const TURN_STEPS = 16;

// Drawn with y up, as the book draws it.
export const flip = ([x, y]) => [x, -y];

// Who is in each space of a sinnet once these moves are made, as
// braidpy.making.ashley_solid_sinnet moves them: each space's strands, numbered
// from 0 in the order the spaces start with them, the earliest at a
// space's clockwise end; a move takes an odd space's last strand or an even
// one's first, and puts it first in an odd space or last in an even one.
export function sinnetMoved(counts, moves) {
  const groups = [];
  let next = 0;
  for (const count of counts) {
    groups.push(Array.from({ length: count }, () => next++));
  }
  for (const [from, to] of moves) {
    const leaving = groups[from - 1];
    const joining = groups[to - 1];
    if (!leaving || !joining || !leaving.length || from === to) continue;
    const mover = from % 2 ? leaving.pop() : leaving.shift();
    if (to % 2) joining.unshift(mover);
    else joining.push(mover);
  }
  return { groups, strands: next };
}

// How a shape's track turns at its space k (from 0), on the drawing: from
// where the line coming in ends, round the space's middle on its outer side,
// to where the line going out starts.  ``away`` is the way out of the turn;
// ``sweep`` the way round (1 anticlockwise in the drawing's angles, -1 the
// other); ``at`` the point a share of the way along the turn; ``outer`` the
// turn's farthest from the space's middle.
export function turnOf(shape, k) {
  const [cx, cy] = flip(shape.spaces[k]);
  const out = shape.lines.find((line) => line.source === k + 1);
  const into = shape.lines.find((line) => line.target === k + 1);
  if (!out || !into) return null;
  const polar = ([x, y]) => [Math.hypot(x - cx, y - cy), Math.atan2(y - cy, x - cx)];
  const [r0, from] = polar(flip(into.end));
  const [r1, to] = polar(flip(out.start));
  const [, far0] = polar(flip(into.start));
  const [, far1] = polar(flip(out.end));
  const away = Math.atan2(-(Math.sin(far0) + Math.sin(far1)), -(Math.cos(far0) + Math.cos(far1)));
  const turn = (x) => ((x % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
  // Round the outside: the way from the line in to the line out that
  // passes the way out of the turn.
  const sweep = turn(away - from) < turn(to - from) ? 1 : -1;
  const span = sweep > 0 ? turn(to - from) : turn(from - to);
  const at = (share) => {
    const t = from + sweep * span * share;
    const r = r0 + (r1 - r0) * share;
    return [cx + r * Math.cos(t), cy + r * Math.sin(t)];
  };
  return { cx, cy, away: [Math.cos(away), Math.sin(away)], awayAngle: away, sweep, at, outer: Math.max(r0, r1) };
}

// The bobbins on a shape's drawing, as a track plan's bobbins go: each
// waits on its space's turn, the earliest at the end the strands leave by
// (an odd space's last, an even one's first: sinnetMoved), and a move takes
// it on round that turn, along its line and round the next space's turn to
// its place there, the others sliding along their turns to theirs.  Returns
// where each strand's bobbin is after so many moves, ``shown``, a share of
// the next one made, the moves going round and round; the strand moving,
// if any; and who is in each space before it.
export function bobbinsAt(shape, shown) {
  const moves = shape.lines.map((line) => [line.source, line.target]);
  const n = moves.length;
  const turns = shape.spaces.map((_, k) => turnOf(shape, k));
  const after = (k) => sinnetMoved(shape.counts, Array.from({ length: k }, (_, i) => moves[i % n])).groups;
  // How far along its space's turn, from the way in to the way out, the
  // i-th of so many strands waits.
  const share = (k, i, many) => {
    const from = (i + 0.5) / many;
    return (k + 1) % 2 ? from : 1 - from;
  };
  // Where each strand is, once so many moves are made: its space and share.
  const places = (groups) => {
    const at = new Map();
    groups.forEach((group, k) => group.forEach((strand, i) => at.set(strand, [k, share(k, i, group.length)])));
    return at;
  };
  const point = ([k, t]) => (turns[k] ? turns[k].at(t) : flip(shape.spaces[k]));
  // Points along a turn, between two shares of it, for a path to follow.
  const round = (k, t0, t1) => {
    if (!turns[k]) return [flip(shape.spaces[k])];
    const steps = Math.max(1, Math.ceil(Math.abs(t1 - t0) * TURN_STEPS));
    return Array.from({ length: steps + 1 }, (_, i) => turns[k].at(t0 + ((t1 - t0) * i) / steps));
  };
  // A point a share of the way along a path of points.
  const along = (path, part) => {
    const lengths = path.slice(1).map((p, i) => Math.hypot(p[0] - path[i][0], p[1] - path[i][1]));
    let left = part * lengths.reduce((a, b) => a + b, 0);
    for (const [i, length] of lengths.entries()) {
      if (left <= length && length > 0) {
        const t = left / length;
        return [path[i][0] + (path[i + 1][0] - path[i][0]) * t, path[i][1] + (path[i + 1][1] - path[i][1]) * t];
      }
      left -= length;
    }
    return path[path.length - 1];
  };
  const total = shape.counts.reduce((a, b) => a + b, 0);
  if (!n) return { at: [], mover: null, groups: after(0) };
  // Never before the first move, however the drawing got there.
  const k = Math.max(0, Math.floor(shown));
  const part = Math.max(0, shown - k);
  const now = after(k);
  const from = places(now);
  const to = part > 0 ? places(after(k + 1)) : from;
  const [source] = moves[k % n];
  const leaving = now[source - 1];
  const mover = part > 0 && leaving.length ? (source % 2 ? leaving[leaving.length - 1] : leaving[0]) : null;
  const line = shape.lines[k % n];
  const at = [];
  for (let strand = 0; strand < total; strand++) {
    const [p, q] = [from.get(strand), to.get(strand)];
    if (!p || !q) {
      at.push(null);
    } else if (strand === mover) {
      // On round its turn, along its line, round the next turn to its place.
      const path = [...round(p[0], p[1], 1), flip(line.start), flip(line.end), ...round(q[0], 0, q[1])];
      at.push(along(path, part));
    } else {
      // Along its own turn, to where it now waits.
      at.push(point([p[0], p[1] + (q[1] - p[1]) * part]));
    }
  }
  return { at, mover, groups: now };
}
