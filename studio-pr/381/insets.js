// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The insets over the 3D view: the braid's cross-section, and what made it
// seen from above.

import { tr } from "./i18n.js?v=7be1fb66b0";
import { $ } from "./page.js?v=7be1fb66b0";
import { braid } from "./scene.js?v=7be1fb66b0";
import {
  MACHINE_UNIT,
  POSSIBLE_DASH,
  POSSIBLE_WIDTH,
  TRACK_WIDTH,
  TURN_OPACITY,
  TURN_WIDTH,
  machineTurns,
} from "./trackmarks.js?v=7be1fb66b0";

// The arm of the cross marking the middle of a ring of gears, in pixels, and
// how thick it is drawn.
const CENTER_ARM = 6;
const CENTER_WIDTH = 2;
const CENTER_COLOR = "#e0457b";

// A cross, with ``label`` by it if given: the point a ring word is read
// round, where the carriers' angles are measured from.
export function drawCenter(ctx, x, y, label = "") {
  ctx.save();
  ctx.strokeStyle = CENTER_COLOR;
  ctx.lineWidth = CENTER_WIDTH;
  ctx.beginPath();
  ctx.moveTo(x - CENTER_ARM, y);
  ctx.lineTo(x + CENTER_ARM, y);
  ctx.moveTo(x, y - CENTER_ARM);
  ctx.lineTo(x, y + CENTER_ARM);
  ctx.stroke();
  ctx.fillStyle = CENTER_COLOR;
  ctx.textAlign = "left";
  ctx.font = "11px system-ui, sans-serif";
  ctx.textBaseline = "middle";
  if (label) ctx.fillText(tr(label), x + CENTER_ARM + 3, y);
  ctx.restore();
}

// The carriers' tracks, each a closed curve in its colour, its points put
// where they are drawn by ``at``, as a shape's track plan draws its tracks
// (trackmarks.js): as thick, with a curved arrow outside each gear it turns
// round, the way it turns, in its own colour if braidpy gives one; only
// those a machine's carriers may take, ``possible``, thin and dashed.
export function drawTracks(ctx, tracks, at, possible = false) {
  if (!tracks?.length) return;
  // The drawing's pixels to braidpy's unit, as ``at`` puts them.
  const [x0, y0] = at([0, 0]);
  const [x1, y1] = at([1, 0]);
  const pixels = Math.hypot(x1 - x0, y1 - y0);
  const line = (points) => {
    ctx.beginPath();
    points.forEach((p, i) => {
      const [x, y] = at(p);
      if (i) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
    });
  };
  ctx.save();
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  for (const track of tracks) {
    const turns = track.turns ?? [];
    // The track's unit: half the radius its carriers ride at.
    const radius = turns.length ? turns.reduce((sum, t) => sum + t[2], 0) / turns.length : 1;
    const unit = MACHINE_UNIT * radius * pixels;
    ctx.strokeStyle = ctx.fillStyle = track.colour;
    ctx.globalAlpha = 1;
    ctx.lineWidth = TRACK_WIDTH * unit * (possible ? POSSIBLE_WIDTH : 1);
    ctx.setLineDash(possible ? [POSSIBLE_DASH * ctx.lineWidth, POSSIBLE_DASH * ctx.lineWidth] : []);
    line(track.points);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.globalAlpha = TURN_OPACITY;
    ctx.lineWidth = TURN_WIDTH * unit;
    for (const [k, { arc, head }] of machineTurns(turns).entries()) {
      ctx.strokeStyle = ctx.fillStyle = track.turn_colours?.[k] ?? track.colour;
      line(arc);
      ctx.stroke();
      line(head);
      ctx.closePath();
      ctx.fill();
    }
  }
  ctx.restore();
}

// The braid seen along its axis, once made: each strand's track over the
// middle of the braid — far from the fell and the held top — and a slice
// half way up, each yarn a disc as thick as it is.  A regular braid has
// settled when its strands share one track, each a step along it.
export const section = $("section");

export function drawSection(result) {
  if (!result || section.hidden) return;
  const ratio = Math.min(window.devicePixelRatio || 1, 2);
  const size = section.clientWidth;
  if (!size) return;
  section.width = section.height = Math.round(size * ratio);
  const ctx = section.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, size, size);
  const n = result.strands[0].points.length;
  const from = Math.floor(0.3 * n);
  const to = Math.max(from + 2, Math.ceil(0.7 * n));
  const middle = result.strands.map((strand) => strand.points.slice(from, to));
  let cx = 0;
  let cy = 0;
  let count = 0;
  for (const points of middle) {
    for (const [x, y] of points) {
      cx += x;
      cy += y;
      count++;
    }
  }
  cx /= count;
  cy /= count;
  const radius = result.yarn_diameter / 2;
  let reach = radius;
  for (const points of middle) {
    for (const [x, y] of points) reach = Math.max(reach, Math.hypot(x - cx, y - cy) + radius);
  }
  const scale = (size / 2 - 14) / reach;
  // Seen from above: a hanging braid is turned over about the x axis.
  const up = braid && braid.stand.rotation.x ? -1 : 1;
  // As the 3D view has it from above: turned with the braid.
  const turn = braid ? braid.turner.rotation.z : 0;
  const tc = Math.cos(turn);
  const ts = Math.sin(turn);
  const X = (x, y) => size / 2 + (tc * (x - cx) - ts * up * (y - cy)) * scale;
  const Y = (y, x) => size / 2 - (ts * (x - cx) + tc * up * (y - cy)) * scale;
  const style = getComputedStyle(document.documentElement);
  ctx.fillStyle = style.getPropertyValue("--muted").trim();
  ctx.font = "10px system-ui, sans-serif";
  ctx.fillText(tr("Cross-section"), 8, 14);
  ctx.globalAlpha = 0.55;
  ctx.lineWidth = 1;
  middle.forEach((points, i) => {
    ctx.strokeStyle = result.strands[i].colour;
    ctx.beginPath();
    points.forEach(([x, y], j) => (j ? ctx.lineTo(X(x, y), Y(y, x)) : ctx.moveTo(X(x, y), Y(y, x))));
    ctx.stroke();
  });
  ctx.globalAlpha = 0.9;
  const half = Math.floor((to - from) / 2);
  middle.forEach((points, i) => {
    const [x, y] = points[half];
    ctx.fillStyle = result.strands[i].colour;
    ctx.beginPath();
    ctx.arc(X(x, y), Y(y, x), radius * scale, 0, 2 * Math.PI);
    ctx.fill();
  });
  ctx.globalAlpha = 1;
  // The axis its ring word is read round, seen along it: where it is among the
  // strands, which lean from it as the braid is pulled.
  const center = result.info?.ring_center;
  if (center && $("showaxis").checked) drawCenter(ctx, X(center[0], center[1]), Y(center[1], center[0]));
}

export const top = $("topview");
const topContext = top.getContext("2d");

// ``partly``, during a move made yarn by yarn: the time it started, and the
// yarns already carried, shown at ``now``; the others are shown where they
// were when it started.
export function drawTop(now, partly) {
  if (!braid || !braid.timeline || top.hidden) return;
  const view = braid.timeline;
  const ratio = Math.min(window.devicePixelRatio || 1, 2);
  const size = top.clientWidth;
  if (top.width !== Math.round(size * ratio)) {
    top.width = top.height = Math.round(size * ratio);
  }
  const ctx = topContext;
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, size, size);
  const style = getComputedStyle(document.documentElement);
  const ink = style.getPropertyValue("--muted").trim();
  const scale = (size / 2 - 18) / (view.reach || 1);
  // Turned so the disk's seam is up, away from the viewer.
  const c = Math.cos(braid.topTurn || 0);
  const s = Math.sin(braid.topTurn || 0);
  const x = (p) => size / 2 + (c * p[0] - s * p[1]) * scale;
  const y = (p) => size / 2 - (s * p[0] + c * p[1]) * scale;

  ctx.lineWidth = 1;
  ctx.strokeStyle = ink;
  for (const outline of view.outlines) {
    ctx.beginPath();
    outline.forEach((p, i) => (i ? ctx.lineTo(x(p), y(p)) : ctx.moveTo(x(p), y(p))));
    ctx.stroke();
  }
  // A machine's tracks, under its carriers, as in the panel.
  drawTracks(ctx, view.tracks, (p) => [x(p), y(p)], view.tracks_possible);
  ctx.fillStyle = ink;
  ctx.font = "10px system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  // As many names as there is room for round the rim.
  const every = Math.max(1, Math.ceil(view.slots.length / (size / 16)));
  for (const [index, [sx, sy, name]] of view.slots.entries()) {
    if (index % every) continue;
    const out = 1 + 11 / (Math.hypot(sx, sy) * scale || 1);
    ctx.fillText(name, x([sx * out, sy * out]), y([sx * out, sy * out]));
  }

  // Where each carrier is now; on a disk, the strands lifted over the others
  // are drawn last, on top.
  const last = view.times.length - 1;
  const span = view.times[last] - view.times[0];
  const index = (time) => Math.min(last, Math.max(0, span > 0 ? ((time - view.times[0]) / span) * last : 0));
  const after = index(now);
  const before = partly ? index(partly.before) : after;
  const where = view.strands.map((path, i) => {
    const at = !partly || partly.moved.has(i) ? after : before;
    const low = Math.floor(at);
    const high = Math.min(low + 1, path.length - 1);
    const t = at - low;
    return [
      path[low][0] + t * (path[high][0] - path[low][0]),
      path[low][1] + t * (path[high][1] - path[low][1]),
    ];
  });
  const order = where
    .map((p, i) => [Math.hypot(p[0], p[1]), i])
    .sort((a, b) => b[0] - a[0])
    .map(([, i]) => i);
  for (const i of order) {
    const p = where[i];
    ctx.strokeStyle = ctx.fillStyle = braid.colours[i % braid.colours.length];
    if (view.kind === "disk") {
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(size / 2, size / 2);
      ctx.lineTo(x(p), y(p));
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.arc(x(p), y(p), view.kind === "disk" ? 3.5 : 4.5, 0, 2 * Math.PI);
    ctx.fill();
  }
  // The point its ring word is read round.
  const center = braid.ringCenter;
  if (center && $("showaxis").checked) drawCenter(ctx, x(center), y(center));
}
