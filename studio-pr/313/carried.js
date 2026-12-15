// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A braid made by its carriers: each yarn drawn by its carrier going round
// the machine, through a forming ring, into the braid taken off above.
//
// braidpy.making.carried's make, step for step: braidpy (carriers_job) works out
// where each carrier's eye is at each moment, the yarns as they start, the
// ring and every setting; this makes the braid from them, faster, in the
// page.  The method is described there and in docs/source/rope_physics.md;
// tests/test_carried_js.py runs both and compares them, bead for bead.
//
// The mechanics are rope.js's (stretching, bending, contact, FIRE) and
// form.js's friction, as braidpy.making.carried uses braidpy.geometry.rope's and
// braidpy.geometry.form's.

(function (root) {
  "use strict";

  const { nearPairs, stale, touching, spread, stretchAndBend, fireSums, fireMix, steer, moveBeads } =
    root.yarnMechanics || require("./rope.js?v=0f250b6b9d").yarnMechanics;
  const frictionForce = root.frictionForce || require("./form.js?v=0f250b6b9d").frictionForce;

  /**
   * The braid made from a job.
   *
   * @param {Object} job  As braidpy.making.carried.carriers_job gives it: eyes,
   *     per moment each carrier's [x, y]; start, each yarn's beads flat, the
   *     first made; substeps; ring; settings.
   * @param {Object} [hooks]
   * @param {number} [hooks.frameEvery]  Keep a moment every so many
   *     settlings; 0 for none.
   * @param {function(Object):void} [hooks.progress]  Told after each step
   *     of the machine: {step, of, yarns, moment}, yarns() the yarns as they
   *     are, as returned; moment() those and how many of each are made, and
   *     where the carriers' eyes are, {yarns, made, eyes}.
   * @returns {{yarns: number[][], made: number[], deepest: number,
   *     deepest_at: ?Object, frames: Object[]}} Each yarn, oldest first,
   *     flat: the braid made, then the free beads; how many of each are
   *     made; how deep any two yarns' cores pressed into each other, and
   *     when and where, {step, yarns, height}, null if none ever did; and
   *     the moments kept, each {sample, yarns, made}.
   */
  function make(job, hooks = {}) {
    const st = job.settings;
    const ring = job.ring;
    const substeps = job.substeps;
    const zLow = ring.height - st.below;
    const zMade = ring.height + st.above;
    const vSub = st.take_off / substeps;
    let nextId = 0;
    const bead = (p) => ({ p: [p[0], p[1], p[2]], id: nextId++ });

    const chains = job.start.map((flat) => {
      const beads = [];
      for (let i = 0; i < flat.length; i += 3) beads.push(bead(flat.slice(i, i + 3)));
      return { made: beads.slice(0, 1), free: beads.slice(1) };
    });
    const state = { offset: 0, deepest: 0, deepestAt: null };
    const grips = new Map();
    const frames = [];

    function snapshot() {
      return {
        yarns: chains.map((y) => {
          const flat = [];
          for (const b of y.made) flat.push(b.p[0], b.p[1], b.p[2] + state.offset);
          for (const b of y.free) flat.push(...b.p);
          return flat;
        }),
        made: chains.map((y) => y.made.length),
      };
    }

    const samples = job.eyes.length;
    for (let sample = 1; sample < samples; sample++) {
      state.offset += vSub;
      const eyes = job.eyes[sample];
      const [deepest, where] = settle(chains, state.offset, eyes, grips, st, ring);
      if (where !== null && deepest > state.deepest) {
        state.deepest = deepest;
        state.deepestAt = { step: sample / substeps, yarns: where.slice(0, 2), height: where[2] };
      }
      feed(chains, eyes, zLow, st.spacing, bead);
      for (const y of chains) {
        while (y.free.length > 2 && y.free[0].p[2] > zMade) {
          const b = y.free.shift();
          b.p[2] -= state.offset;
          y.made.push(b);
        }
      }
      if (hooks.frameEvery && sample % hooks.frameEvery === 0) frames.push({ sample, ...snapshot() });
      if (hooks.progress && sample % substeps === 0) {
        hooks.progress({
          step: sample / substeps,
          of: Math.floor((samples - 1) / substeps),
          yarns: () => snapshot().yarns,
          moment: () => ({ ...snapshot(), eyes: eyes }),
        });
      }
    }
    return { ...snapshot(), deepest: state.deepest, deepest_at: state.deepestAt, frames };
  }

  // Each carrier pays yarn out, a bead at the bottom, while the braid has
  // drawn its lowest bead up over zLow; and takes it back while the yarn has
  // slackened down under it.
  function feed(chains, eyes, zLow, spacing, bead) {
    chains.forEach((y, k) => {
      for (;;) {
        const low = y.free[y.free.length - 1].p;
        if (low[2] > zLow) {
          const dx = eyes[k][0] - low[0], dy = eyes[k][1] - low[1], dz = -low[2];
          const f = spacing / Math.sqrt(dx * dx + dy * dy + dz * dz);
          y.free.push(bead([low[0] + dx * f, low[1] + dy * f, low[2] + dz * f]));
        } else if (low[2] < zLow - spacing && y.free.length > 2) {
          y.free.pop();
        } else {
          break;
        }
      }
    });
  }

  // The free beads settled by FIRE: stretching and bending, contacts and
  // their friction, each carrier's pull, the straight runs and the ring.  Returns how deep any
  // two yarns' cores pressed into each other, and where: [the two yarns,
  // the height], null where none pressed in.
  function settle(chains, offset, eyes, grips, st, ring) {
    const spacing = st.spacing;
    const core = 1 - st.shell;
    const mu = st.friction, kt = st.grip, keyOf = st.key;
    const fire = st.fire;
    // Near enough to touch before beads move a quarter diameter, as form.js
    // finds them.
    const gap = Math.ceil(2 / spacing) + 1;
    const reach = 1 + 2 * spacing + 0.5;
    const xs = [], ids = [], moves = [], yarnOf = [], spans = [];
    let low = Infinity;
    for (const y of chains) for (const b of y.free) low = Math.min(low, b.p[2]);
    chains.forEach((y, a) => {
      const first = ids.length;
      // The made braid near the free yarns, then the free beads.
      let near = y.made.slice(-st.near_made).filter((b) => b.p[2] + offset > low - reach);
      if (!near.length) near = y.made.slice(-1);
      for (const b of near) {
        xs.push(b.p[0], b.p[1], b.p[2] + offset);
        ids.push(b.id);
        moves.push(0);
        yarnOf.push(a);
      }
      for (const b of y.free) {
        xs.push(b.p[0], b.p[1], b.p[2]);
        ids.push(b.id);
        moves.push(1);
        yarnOf.push(a);
      }
      spans.push([first, ids.length - 1]);
    });
    const n = ids.length;
    const x = xs;
    const segs = [];
    for (const [first, last] of spans) for (let g = first; g < last; g++) segs.push(g);
    const cells = new Array(3 * n).fill(0);
    let built = x.slice();
    let pairs = [];
    let keysHere = new Set();
    const accept = (g, h) => !!(moves[g] || moves[g + 1] || moves[h] || moves[h + 1]);

    function neighbors() {
      pairs = nearPairs(x, segs, yarnOf, gap, reach, cells, accept);
      built = x.slice();
      keysHere = new Set();
      for (let e = 0; e < pairs.length; e += 2) keysHere.add(ids[pairs[e]] * keyOf + ids[pairs[e + 1]]);
    }

    const f = new Array(3 * n).fill(0);
    let v = new Array(3 * n).fill(0);
    const touched = new Set();
    const now = { dt: fire.dt, deepest: 0, where: null };

    function touch(e, u, w, px, py, pz, r2) {
      const g = pairs[e], h = pairs[e + 1];
      const i = 3 * g, j = 3 * h;
      const r = Math.sqrt(r2);
      let push = st.soft * (1 - r);
      if (r < core) {
        if (core - r > now.deepest) {
          now.deepest = core - r;
          now.where = [yarnOf[g], yarnOf[h], x[i + 2]];
        }
        push += st.contact * (core - r);
      }
      const nx = px / Math.max(r, 1e-9), ny = py / Math.max(r, 1e-9), nz = pz / Math.max(r, 1e-9);
      let qx = push * nx, qy = push * ny, qz = push * nz;
      if (mu > 0) {
        const key = ids[g] * keyOf + ids[h];
        touched.add(key);
        const [tx, ty, tz] = frictionForce(grips, key, v, i, j, u, w, nx, ny, nz, push, now.dt, mu, kt);
        qx = qx + tx;
        qy = qy + ty;
        qz = qz + tz;
      }
      spread(f, i, j, u, w, qx, qy, qz);
    }

    const clear = ring.wire + st.radius;

    function forces() {
      f.fill(0);
      for (const [first, last] of spans) stretchAndBend(x, f, first, last, spacing, st.stretch, st.bend);
      // Each carrier's pull on its lowest bead.
      spans.forEach(([, last], a) => {
        const i = 3 * last;
        const dx = eyes[a][0] - x[i], dy = eyes[a][1] - x[i + 1], dz = -x[i + 2];
        const r = Math.sqrt(dx * dx + dy * dy + dz * dz);
        f[i] += (st.tension * dx) / r;
        f[i + 1] += (st.tension * dy) / r;
        f[i + 2] += (st.tension * dz) / r;
      });
      // The ring's wire: a bead closer to it than its radius and a yarn's
      // is pushed off it.
      for (let g = 0; g < n; g++) {
        if (!moves[g]) continue;
        const i = 3 * g;
        const r = Math.hypot(x[i], x[i + 1]);
        const qr = r - ring.radius, qz = x[i + 2] - ring.height;
        const dist = Math.hypot(qr, qz);
        if (dist < clear) {
          const push = (st.contact * (clear - dist)) / Math.max(dist, 1e-9);
          f[i] += (push * qr * x[i]) / Math.max(r, 1e-9);
          f[i + 1] += (push * qr * x[i + 1]) / Math.max(r, 1e-9);
          f[i + 2] += push * qz;
        }
      }
      now.deepest = 0;
      now.where = null;
      runsTouch(x, f, spans, eyes, st, now);
      touched.clear();
      touching(x, pairs, touch);
      for (const key of keysHere) if (!touched.has(key)) grips.delete(key);
    }

    let dt = fire.dt, alpha = fire.alpha, downhill = 0;
    const none = [];
    neighbors();
    let deepest = 0, where = null;
    for (let step = 0; step < st.most_steps; step++) {
      if (stale(x, built)) neighbors();
      now.dt = dt;
      forces();
      if (now.deepest > deepest) {
        deepest = now.deepest;
        where = now.where;
      }
      const sums = [0, 0, 0, 0];
      fireSums(f, v, moves, none, none, none, sums);
      if (sums[3] < st.tolerance) break;
      const mix = fireMix(sums, alpha);
      steer(v, f, moves, [], none, alpha, mix);
      if (sums[0] > 0) {
        downhill += 1;
        if (downhill > fire.after) {
          dt = Math.min(dt * fire.grow, fire.dt_most);
          alpha *= fire.damp;
        }
      } else {
        downhill = 0;
        dt *= fire.shrink;
        alpha = fire.alpha;
        v.fill(0);
      }
      moveBeads(x, v, f, dt, moves);
    }
    chains.forEach((y, a) => {
      const last = spans[a][1];
      y.free.forEach((b, k) => {
        const g = last - y.free.length + 1 + k;
        b.p = [x[3 * g], x[3 * g + 1], x[3 * g + 2]];
      });
    });
    return [deepest, where];
  }

  // The yarns' straight runs, each from its lowest bead down to its
  // carrier's eye, pressing on each other and on the other yarns' lowest
  // beads, as braidpy.making.carried's _runs_touch has them: the push on a run
  // borne by its lowest bead as much as the eye does not bear it.  Notes in
  // now how deep their cores pressed, and where.
  function runsTouch(x, f, spans, eyes, st, now) {
    const ends = spans.map(([, last], a) => [3 * last, eyes[a]]);
    const runs = ends.map(([i, eye]) => {
      const p = [x[i], x[i + 1], x[i + 2]];
      return [p, [eye[0] - p[0], eye[1] - p[1], -p[2]]];
    });
    for (let a = 0; a < ends.length; a++) {
      const i = ends[a][0];
      const [p1, d1] = runs[a];
      for (let b = a + 1; b < ends.length; b++) {
        const j = ends[b][0];
        const pressed = press(p1, d1, runs[b][0], runs[b][1], st, now, a, b);
        if (pressed !== null) {
          const [s, t, q] = pressed;
          for (let k = 0; k < 3; k++) {
            f[i + k] += (1 - s) * q[k];
            f[j + k] -= (1 - t) * q[k];
          }
        }
      }
      for (let b = 0; b < spans.length; b++) {
        if (b === a) continue;
        const [first, last] = spans[b];
        for (let g = Math.max(first, last - st.run_reach); g < last; g++) {
          const j = 3 * g, h = 3 * g + 3;
          const p2 = [x[j], x[j + 1], x[j + 2]];
          const d2 = [x[h] - p2[0], x[h + 1] - p2[1], x[h + 2] - p2[2]];
          const pressed = press(p1, d1, p2, d2, st, now, a, b);
          if (pressed !== null) {
            const [s, t, q] = pressed;
            for (let k = 0; k < 3; k++) {
              f[i + k] += (1 - s) * q[k];
              f[j + k] -= (1 - t) * q[k];
              f[h + k] -= t * q[k];
            }
          }
        }
      }
    }
  }

  // How two segments, of yarns a and b, push each other apart, as two beads
  // would: [s, t, the push on the first], null if a diameter apart or more,
  // as braidpy.making.carried's _pressed finds it.
  function press(p1, d1, p2, d2, st, now, a, b) {
    const core = 1 - st.shell;
    const [s, t] = nearestOnSegments(p1, d1, p2, d2);
    const px = p1[0] + s * d1[0] - p2[0] - t * d2[0];
    const py = p1[1] + s * d1[1] - p2[1] - t * d2[1];
    const pz = p1[2] + s * d1[2] - p2[2] - t * d2[2];
    const r = Math.sqrt(px * px + py * py + pz * pz);
    if (r >= 1) return null;
    let push = st.soft * (1 - r);
    if (r < core) {
      if (core - r > now.deepest) {
        now.deepest = core - r;
        now.where = [a, b, p1[2] + s * d1[2]];
      }
      push += st.contact * (core - r);
    }
    push /= Math.max(r, 1e-9);
    return [s, t, [push * px, push * py, push * pz]];
  }

  // Where two segments, p + s d for s from 0 to 1, come nearest: [s, t], as
  // braidpy.making.carried's _nearest_on_segments finds them.
  function nearestOnSegments(p1, d1, p2, d2) {
    const r = [p1[0] - p2[0], p1[1] - p2[1], p1[2] - p2[2]];
    const a = d1[0] * d1[0] + d1[1] * d1[1] + d1[2] * d1[2];
    const e = d2[0] * d2[0] + d2[1] * d2[1] + d2[2] * d2[2];
    const b = d1[0] * d2[0] + d1[1] * d2[1] + d1[2] * d2[2];
    const c = d1[0] * r[0] + d1[1] * r[1] + d1[2] * r[2];
    const g = d2[0] * r[0] + d2[1] * r[1] + d2[2] * r[2];
    const denom = a * e - b * b;
    let s = denom > 1e-12 * a * e ? Math.min(1, Math.max(0, (b * g - c * e) / denom)) : 0;
    let t = (b * s + g) / e;
    if (t < 0) {
      t = 0;
      s = Math.min(1, Math.max(0, -c / a));
    } else if (t > 1) {
      t = 1;
      s = Math.min(1, Math.max(0, (b - c) / a));
    }
    return [s, t];
  }

  root.makeByCarriers = make;
  if (typeof module !== "undefined" && module.exports) module.exports = { make };
})(typeof self !== "undefined" ? self : globalThis);
