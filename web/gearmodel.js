// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A horn gear machine as the drawn editor holds it (gears.js): its axles,
// each a gear or the parts of a split gear, where they stand, and which
// parts mesh.  Read from what braidpy says of a machine
// (braidpy.apps.web.machines.machine_geometry), and written as the gears that
// mesh (braidpy.making.horn_gear.described), places and all where they are kept.
// Nothing here draws.
//
// Places are in the layout's units, where a gear of n slots has radius √n,
// a split gear as large as all its parts' slots together, as braidpy draws
// them (horn_gear.layout.gear_radii).

// The ways round a gear a gear may be put against it, snapped: a quarter
// turn apart, the square grid of a matrix of gears, whose rings are all
// even and turn.
export const SNAP_DIRECTIONS = 4;
// Gears this share of their two radii apart, or nearer, from touching are
// taken as touching: a layout's rounding, or a hand's.
export const TOUCH = 0.02;
// A gear let go this share of its radius from where it would touch another
// is drawn in against it, placed freely.
export const PULL = 0.25;
// The decimals a place is written to (horn_gear.described.PLACE_DIGITS).
export const PLACE_DIGITS = 4;
// Gears nearer than this, in the layout's units, are at one centre: the
// parts of one split gear.
const SAME_PLACE = 1e-6;
// The letters a split gear's parts take after its name: A3a, A3b…
const PART_LETTERS = "abcdefgh";

// A gear's or a split gear's radius: as large as all its parts' slots.
export function radius(axle) {
  return Math.sqrt(axle.slots * axle.parts.length);
}

// The model of what braidpy drew: gears at one centre are the parts of one
// split gear, and every contact is a pair of parts that mesh.
export function fromGeometry(shape) {
  const axles = [];
  for (const gear of shape.gears) {
    const same = axles.find((a) => Math.hypot(a.x - gear.x, a.y - gear.y) < SAME_PLACE);
    if (same) same.parts.push(gear.name);
    else axles.push({ x: gear.x, y: gear.y, slots: gear.slots, parts: [gear.name] });
  }
  return { axles, links: shape.contacts.map((c) => [c.a, c.b]) };
}

const axleOf = (model, part) => model.axles.find((a) => a.parts.includes(part));

// The name a new gear takes: the first of A… Z, AA, AB… that no gear or
// part has.
export function freeName(model) {
  const used = new Set(model.axles.flatMap((a) => a.parts));
  for (let k = 0; ; k++) {
    let name = "";
    for (let n = k; n >= 0; n = Math.floor(n / 26) - 1) name = String.fromCharCode(65 + (n % 26)) + name;
    if (!used.has(name) && !used.has(name + PART_LETTERS[0])) return name;
  }
}

// Whether two axles touch, as far as TOUCH tells.
export function touching(a, b) {
  const sum = radius(a) + radius(b);
  return Math.abs(Math.hypot(a.x - b.x, a.y - b.y) - sum) <= TOUCH * sum;
}

// Which way each axle turns, 0 or 1: gears that mesh turn opposite ways,
// so this is the parity of the mesh graph, each separate machine of the
// drawing begun as it pleases.  An axle meshing nothing turns as 0.  A
// ring of an odd number of gears cannot turn; drawn so, its colours say
// so only where the eye looks, and braidpy refuses the machine.
export function turned(model) {
  const turn = new Map();
  const neighbors = new Map(model.axles.map((a) => [a, []]));
  for (const [p, q] of model.links) {
    const a = model.axles.find((x) => x.parts.includes(p));
    const b = model.axles.find((x) => x.parts.includes(q));
    if (a && b && a !== b) {
      neighbors.get(a).push(b);
      neighbors.get(b).push(a);
    }
  }
  for (const start of model.axles) {
    if (turn.has(start)) continue;
    turn.set(start, 0);
    for (const queue = [start]; queue.length; ) {
      const axle = queue.shift();
      for (const n of neighbors.get(axle)) {
        if (!turn.has(n)) {
          turn.set(n, 1 - turn.get(axle));
          queue.push(n);
        }
      }
    }
  }
  return turn;
}

// Where a gear of radius r could stand, snapped: against any gear, a
// quarter turn apart round it, or against two at once, as a ring or a
// matrix closes; none where it would overlap a gear.  ``skip`` is an axle
// left out, the one being moved.
export function spots(model, r, skip = null) {
  const others = model.axles.filter((a) => a !== skip);
  const found = [];
  const fits = (x, y) =>
    others.every((a) => Math.hypot(a.x - x, a.y - y) >= (radius(a) + r) * (1 - TOUCH)) &&
    found.every((p) => Math.hypot(p.x - x, p.y - y) > TOUCH * r);
  for (const a of others) {
    const reach = radius(a) + r;
    for (let k = 0; k < SNAP_DIRECTIONS; k++) {
      const angle = (2 * Math.PI * k) / SNAP_DIRECTIONS;
      const x = a.x + reach * Math.cos(angle), y = a.y + reach * Math.sin(angle);
      if (fits(x, y)) found.push({ x, y });
    }
  }
  // Against two gears at once: where the two circles of centres it could
  // have meet.
  for (let i = 0; i < others.length; i++) {
    for (let j = i + 1; j < others.length; j++) {
      const [a, b] = [others[i], others[j]];
      const ra = radius(a) + r, rb = radius(b) + r;
      const d = Math.hypot(b.x - a.x, b.y - a.y);
      if (d === 0 || d > ra + rb || d < Math.abs(ra - rb)) continue;
      const along = (ra * ra - rb * rb + d * d) / (2 * d);
      const off = Math.sqrt(Math.max(0, ra * ra - along * along));
      const ux = (b.x - a.x) / d, uy = (b.y - a.y) / d;
      for (const side of [1, -1]) {
        const x = a.x + along * ux - side * off * uy, y = a.y + along * uy + side * off * ux;
        if (fits(x, y)) found.push({ x, y });
      }
    }
  }
  return found;
}

// A gear let go at (x, y), placed freely: drawn in against the nearest gear
// it nearly touches, along the line between them, or left where it is.
export function pulled(model, axle, x, y) {
  let best = null;
  for (const other of model.axles) {
    if (other === axle) continue;
    const d = Math.hypot(x - other.x, y - other.y);
    const reach = radius(other) + radius(axle);
    if (d > 0 && Math.abs(d - reach) <= PULL * radius(axle) && (!best || Math.abs(d - reach) < best.miss)) {
      best = { miss: Math.abs(d - reach), x: other.x + ((x - other.x) * reach) / d, y: other.y + ((y - other.y) * reach) / d };
    }
  }
  return best ? { x: best.x, y: best.y } : { x, y };
}

// The axle's meshing, once it has moved: with every axle it touches now,
// as before where it did before, its first part with the other's first
// where it is new; with none it no longer touches.
export function remeshed(model, axle) {
  const mine = new Set(axle.parts);
  const kept = model.links.filter(([a, b]) => {
    if (!mine.has(a) && !mine.has(b)) return true;
    return touching(axle, axleOf(model, mine.has(a) ? b : a));
  });
  for (const other of model.axles) {
    if (other === axle || !touching(axle, other)) continue;
    const theirs = new Set(other.parts);
    const meets = kept.some(([a, b]) => (mine.has(a) && theirs.has(b)) || (mine.has(b) && theirs.has(a)));
    // The gear already there named first: it keeps the way it turns.
    if (!meets) kept.push([other.parts[0], axle.parts[0]]);
  }
  return { ...model, links: kept };
}

// Where two touching axles meet, and which of their parts mesh there, in
// turn as the contact is clicked: each part of one with each of the
// other's, then none.  Two whole gears mesh or not.
export function pairings(a, b) {
  const all = a.parts.flatMap((p) => b.parts.map((q) => [p, q]));
  return [...all, null];
}

// The next pairing at the contact of two touching axles.
export function clicked(model, a, b) {
  const mine = new Set(a.parts), theirs = new Set(b.parts);
  const at = (l) => (mine.has(l[0]) && theirs.has(l[1])) || (mine.has(l[1]) && theirs.has(l[0]));
  const now = model.links.find(at) ?? null;
  const choices = pairings(a, b);
  const i = choices.findIndex((c) => (c === null ? now === null : now && new Set([...c, ...now]).size === 2));
  const next = choices[(i + 1) % choices.length];
  const links = model.links.filter((l) => !at(l));
  if (next) links.push(next);
  return { ...model, links };
}

// A gear split in two, or a split gear made whole again: its parts named
// after it, A into Aa and Ab, and its meshing kept on its first part.
export function split(model, axle) {
  const base = axle.parts[0].replace(/[a-h]$/, "");
  const parts = axle.parts.length > 1 ? [base] : [base + PART_LETTERS[0], base + PART_LETTERS[1]];
  const rename = (p) => (axle.parts.includes(p) ? parts[0] : p);
  const links = [];
  for (const [a, b] of model.links) {
    const link = [rename(a), rename(b)];
    if (!links.some(([x, y]) => x === link[0] && y === link[1])) links.push(link);
  }
  const axles = model.axles.map((a) => (a === axle ? { ...a, parts } : a));
  return { axles, links };
}

// An axle taken off, and its meshing with it.
export function removed(model, axle) {
  const gone = new Set(axle.parts);
  return {
    axles: model.axles.filter((a) => a !== axle),
    links: model.links.filter(([a, b]) => !gone.has(a) && !gone.has(b)),
  };
}

// A place's coordinate, as braidpy writes one (horn_gear.described._number).
function written(value) {
  const text = value.toFixed(PLACE_DIGITS).replace(/0+$/, "").replace(/\.$/, "");
  return text === "" || text === "-0" ? "0" : text;
}

// The machine written as the gears that mesh: its pairs, a gear with
// another number of slots than ``nSlots`` as A:6 where first named, its
// split gears joined on their axles, and, if ``placed``, every axle where
// it stands, at its first part.  Axles that mesh with nothing cannot be
// written, and are left out.
export function graphText(model, nSlots, placed) {
  const named = new Set();
  const gear = (part) => {
    const slots = axleOf(model, part).slots;
    const text = slots === nSlots || named.has(part) ? part : `${part}:${slots}`;
    named.add(part);
    return text;
  };
  const pairs = model.links.map(([a, b]) => `${gear(a)}-${gear(b)}`);
  const meshing = new Set(model.links.flat());
  const shown = model.axles.filter((a) => a.parts.some((p) => meshing.has(p)));
  const axles = shown.filter((a) => a.parts.length > 1).map((a) => a.parts.join("+"));
  const places = placed ? shown.map((a) => `${a.parts[0]}@${written(a.x)},${written(a.y)}`) : [];
  return [...pairs, ...axles, ...places].join(" ");
}

// The axles that mesh with nothing, by their first part's name.
export function alone(model) {
  const meshing = new Set(model.links.flat());
  return model.axles.filter((a) => !a.parts.some((p) => meshing.has(p))).map((a) => a.parts[0]);
}
