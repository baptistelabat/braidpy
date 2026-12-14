// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A disk or a sinnet's moves, typed in or clicked on a drawing of the disk.
// The drawing shows the moves made up to a cursor: the last of them, unless
// stepped back and forth with the buttons, as a machine's handle is turned
// (machine.js), or put on a move by the caret in the moves typed.  Stepping
// changes no move; a move clicked goes in after the cursor, and Undo takes
// out the one at it.

import { inTime } from "./page.js";

function hue(i, n) {
  return `hsl(${(360 * i) / Math.max(n, 1)}, 100%, 50%)`;
}

function pairs(text) {
  return spans(text).map(({ move }) => move);
}

// Each move typed, and where it is in the text: from its first number to
// the end of its second.
function spans(text) {
  const numbers = [...String(text).matchAll(/\d+/g)];
  const out = [];
  for (let i = 0; i + 1 < numbers.length; i += 2) {
    const [a, b] = [numbers[i], numbers[i + 1]];
    out.push({ move: [Number(a[0]), Number(b[0])], start: a.index, end: b.index + b[0].length });
  }
  return out;
}

// Who is in each space of a sinnet once these moves are made, as
// braidpy.ashley_solid_sinnet moves them: each space's strands, numbered
// from 0 in the order the spaces start with them, the earliest at a
// space's clockwise end; a move takes an odd space's last strand or an even
// one's first, and puts it first in an odd space or last in an even one.
function sinnetMoved(counts, moves) {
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

function button(text, title) {
  const made = document.createElement("button");
  made.type = "button";
  made.textContent = text;
  made.title = title;
  return made;
}

// Buttons to step through moves, and what they read: to before the first,
// a move back, a move on.
function steps() {
  const first = button("⏮", "Before the first move");
  const back = button("◀", "A move back");
  const forward = button("▶", "A move on");
  const reading = document.createElement("span");
  reading.className = "step";
  const stepper = document.createElement("div");
  stepper.className = "examples handle";
  stepper.append(first, back, forward, reading);
  return { first, back, forward, reading, stepper };
}

export function attachEditor(source, holder) {
  const moves = holder.querySelector("[name=moves]");
  const label = moves.closest("label");
  const box = document.createElement("div");
  box.className = "editor";
  box.dataset.custom = "";
  box.hidden = label.hidden;
  const canvas = document.createElement("canvas");
  canvas.setAttribute(
    "aria-label",
    source === "mobidai"
      ? "The disk: click a strand, then the slot it goes to"
      : "The spaces: click a space to move from, then one to move to",
  );
  const help = document.createElement("small");
  const undo = document.createElement("button");
  undo.type = "button";
  undo.textContent = "Undo move";
  const clear = document.createElement("button");
  clear.type = "button";
  clear.textContent = "Clear moves";
  const buttons = document.createElement("div");
  buttons.className = "examples";
  buttons.append(undo, clear);
  const { first, back, forward, reading, stepper } = steps();
  const end = button("⏭", "After the last move");
  stepper.insertBefore(end, reading);
  box.append(canvas, help, stepper, buttons);
  label.after(box);

  let chosen = null;
  // How many moves are made where the drawing is; null, all of them.
  let cursor = null;
  const count = () => pairs(moves.value).length;
  const made = () => Math.min(cursor ?? Infinity, count());
  // Moves changed here are changed as if typed: the braid becomes your own.
  const changed = () => {
    chosen = null;
    moves.dispatchEvent(new Event("input", { bubbles: true }));
  };
  // A move clicked goes in after the cursor, the moves after it kept.
  const add = (from, to) => {
    const at = made();
    const typed = spans(moves.value);
    if (at >= typed.length) {
      const list = moves.value.trim();
      moves.value = (list ? list + ", " : "") + `${from}>${to}`;
    } else {
      const where = at ? typed[at - 1].end : typed[0].start;
      const text = at ? `, ${from}>${to}` : `${from}>${to}, `;
      moves.value = moves.value.slice(0, where) + text + moves.value.slice(where);
    }
    if (cursor !== null) cursor = at + 1;
    changed();
  };
  undo.addEventListener("click", () => {
    const at = made();
    if (!at) return;
    const list = pairs(moves.value);
    list.splice(at - 1, 1);
    moves.value = list.map(([a, b]) => `${a}>${b}`).join(", ");
    if (cursor !== null) cursor = at - 1;
    changed();
  });
  clear.addEventListener("click", () => {
    moves.value = "";
    cursor = null;
    changed();
  });

  // Stepped to a move: it is drawn made, the last, and picked out in the
  // moves typed.  Past the last, the drawing follows the moves as they grow.
  function stepTo(at) {
    const n = count();
    cursor = Math.max(0, Math.min(at, n));
    if (cursor === n) cursor = null;
    chosen = null;
    const typed = spans(moves.value);
    const shown = made();
    if (document.activeElement !== moves) moves.focus({ preventScroll: true });
    if (shown) moves.setSelectionRange(typed[shown - 1].start, typed[shown - 1].end);
    else moves.setSelectionRange(0, 0);
    draw();
  }
  first.addEventListener("click", (event) => inTime(event) && stepTo(0));
  back.addEventListener("click", (event) => inTime(event) && stepTo(made() - 1));
  forward.addEventListener("click", (event) => inTime(event) && stepTo(made() + 1));
  end.addEventListener("click", (event) => inTime(event) && stepTo(count()));
  // The caret on a move, or just after it, puts the cursor there; a move
  // selected, as stepping selects it, too.
  function fromCaret() {
    const caret = moves.selectionEnd;
    const before = spans(moves.value).filter(({ start }) => start < caret).length;
    const atEnd = !moves.value.slice(caret).match(/\d/);
    cursor = atEnd ? null : before;
    draw();
  }
  for (const heard of ["click", "keyup", "select"]) moves.addEventListener(heard, fromCaret);

  // What there is to draw and click: places round a circle, and who is
  // where once the moves up to the cursor are made (or the first ``upTo``).
  function state(upTo = made()) {
    upTo = pairs(moves.value).slice(0, upTo);
    if (source === "mobidai") {
      const n = Math.max(3, Number(holder.querySelector("[name=n_slots]").value) || 32);
      const start = (holder.querySelector("[name=slots]").value.match(/\d+/g) || []).map(Number);
      const at = new Map(start.map((slot, i) => [slot, i]));
      for (const [from, to] of upTo) {
        if (!at.has(from) || at.has(to)) continue;
        at.set(to, at.get(from));
        at.delete(from);
      }
      return { n, at, strands: start.length };
    }
    const counts = (holder.querySelector("[name=counts]").value.match(/\d+/g) || []).map(Number);
    return { n: counts.length, ...sinnetMoved(counts, upTo) };
  }

  // Where a place is on the canvas: a disk's slots clockwise from the top,
  // half a slot round, as the page draws it; a sinnet's spaces
  // anticlockwise from the top, the first and the last meeting there, as
  // the top view shows them.
  function place(index, n, size, fraction = 0.5) {
    const turn =
      source === "mobidai"
        ? -Math.PI / 2 + (2 * Math.PI * (index - 1 + fraction)) / n
        : -Math.PI / 2 - (2 * Math.PI * (index - 1 + fraction)) / n;
    return [Math.cos(turn), Math.sin(turn)];
  }

  // How far round its space a sinnet's strand is drawn, the i-th of so
  // many: anticlockwise from its clockwise end, the earliest the right-hand.
  const inSpace = (i, many) => 0.15 + (0.7 * (i + 0.5)) / many;

  function draw() {
    // Gone with its fields, when another source was chosen.
    if (!canvas.isConnected) return observer.disconnect();
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const size = canvas.clientWidth || 260;
    canvas.width = canvas.height = Math.round(size * ratio);
    const ctx = canvas.getContext("2d");
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, size, size);
    const style = getComputedStyle(document.documentElement);
    const muted = style.getPropertyValue("--muted").trim();
    const accent = style.getPropertyValue("--accent").trim();
    const c = size / 2;
    const r = size / 2 - 22;
    const view = state();
    ctx.strokeStyle = muted;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(c, c, r, 0, 2 * Math.PI);
    ctx.stroke();
    ctx.font = "10px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    if (source === "mobidai") {
      const every = Math.max(1, Math.ceil(view.n / 16));
      for (let slot = 1; slot <= view.n; slot++) {
        const [x, y] = place(slot, view.n, size);
        ctx.fillStyle = muted;
        ctx.beginPath();
        ctx.arc(c + r * x, c + r * y, 2, 0, 2 * Math.PI);
        ctx.fill();
        if ((slot - 1) % every === 0) ctx.fillText(slot, c + (r + 12) * x, c + (r + 12) * y);
      }
      for (const [slot, strand] of view.at) {
        const [x, y] = place(slot, view.n, size);
        ctx.fillStyle = hue(strand, view.strands);
        ctx.beginPath();
        ctx.arc(c + r * x, c + r * y, slot === chosen ? 8 : 5.5, 0, 2 * Math.PI);
        ctx.fill();
        if (slot === chosen) {
          ctx.strokeStyle = accent;
          ctx.lineWidth = 2;
          ctx.stroke();
        }
      }
    } else {
      for (let space = 1; space <= view.n; space++) {
        const [x0, y0] = place(space, view.n, size, 0);
        ctx.strokeStyle = muted;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(c + (r - 26) * x0, c + (r - 26) * y0);
        ctx.lineTo(c + (r + 4) * x0, c + (r + 4) * y0);
        ctx.stroke();
        const [lx, ly] = place(space, view.n, size);
        ctx.fillStyle = space === chosen ? accent : muted;
        ctx.font = space === chosen ? "bold 12px system-ui, sans-serif" : "11px system-ui, sans-serif";
        ctx.fillText(space, c + (r + 13) * lx, c + (r + 13) * ly);
        const group = view.groups[space - 1];
        group.forEach((strand, i) => {
          const [x, y] = place(space, view.n, size, inSpace(i, group.length));
          ctx.fillStyle = hue(strand, view.strands);
          ctx.beginPath();
          ctx.arc(c + (r - 12) * x, c + (r - 12) * y, 5, 0, 2 * Math.PI);
          ctx.fill();
        });
      }
    }
    // The last move made, from where the strand left to where it went.
    const shown = made();
    const last = shown ? pairs(moves.value)[shown - 1] : null;
    if (last && chosen === null) {
      const reach = source === "mobidai" ? r - 9 : r - 22;
      const at = (where) => {
        const [x, y] = place(where, view.n, size);
        return [c + reach * x, c + reach * y];
      };
      let [x0, y0] = at(last[0]);
      let [x1, y1] = at(last[1]);
      // Where the strand moved was, ringed in its colour: the place it left.
      let left = null;
      // On a sinnet, from the strand moved, where it was in its space —
      // an odd space's right-hand, an even one's left — to where it went
      // in — an odd space's left end, an even one's right — not from the
      // middle of one space to the middle of the other.
      if (source !== "mobidai") {
        const before = state(shown - 1).groups;
        const [from, to] = last;
        const leaving = before[from - 1] || [];
        if (leaving.length && from !== to && view.groups[to - 1]) {
          const end = from % 2 ? leaving.length - 1 : 0;
          const mover = leaving[end];
          const joined = view.groups[to - 1];
          const strand = (space, i, many) => {
            const [x, y] = place(space, view.n, size, inSpace(i, many));
            return [c + (r - 12) * x, c + (r - 12) * y];
          };
          [x0, y0] = strand(from, end, leaving.length);
          [x1, y1] = strand(to, joined.indexOf(mover), joined.length);
          left = hue(mover, view.strands);
        }
      }
      const bend = 0.35;
      const [mx, my] = [c + (x0 + x1 - 2 * c) * bend, c + (y0 + y1 - 2 * c) * bend];
      if (left) {
        ctx.strokeStyle = left;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(x0, y0, 5, 0, 2 * Math.PI);
        ctx.stroke();
      }
      ctx.strokeStyle = accent;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.quadraticCurveTo(mx, my, x1, y1);
      ctx.stroke();
      const angle = Math.atan2(y1 - my, x1 - mx);
      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x1 - 9 * Math.cos(angle - 0.4), y1 - 9 * Math.sin(angle - 0.4));
      ctx.lineTo(x1 - 9 * Math.cos(angle + 0.4), y1 - 9 * Math.sin(angle + 0.4));
      ctx.closePath();
      ctx.fill();
    }
    const n = count();
    reading.textContent = n ? `Move ${shown} of ${n}${last ? `: ${last[0]}>${last[1]}` : ""}` : "";
    first.disabled = back.disabled = !shown;
    forward.disabled = end.disabled = shown >= n;
    help.textContent =
      chosen === null
        ? source === "mobidai"
          ? `Click a strand, then the slot it goes to${shown < n ? `: it goes in after move ${shown}` : ""}.`
          : `Click the space a strand leaves, then the one it goes to${shown < n ? `: it goes in after move ${shown}` : ""}.`
        : source === "mobidai"
          ? `Now the slot strand at ${chosen} goes to.`
          : `Now the space it goes to, from space ${chosen}.`;
  }

  canvas.addEventListener("click", (event) => {
    const box = canvas.getBoundingClientRect();
    const size = box.width;
    const x = event.clientX - box.left - size / 2;
    const y = event.clientY - box.top - size / 2;
    const view = state();
    if (source === "mobidai") {
      // The nearest slot to where the click was.
      const angle = Math.atan2(y, x);
      const slot =
        ((Math.round(((angle + Math.PI / 2) * view.n) / (2 * Math.PI) - 0.5) % view.n) + view.n) %
          view.n +
        1;
      if (view.at.has(slot)) chosen = slot;
      else if (chosen !== null) return add(chosen, slot);
    } else {
      // Anticlockwise from the top, in the plane with y up.
      const angle = Math.atan2(-y, x);
      const round = (((angle - Math.PI / 2) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
      const space = (Math.floor((round * view.n) / (2 * Math.PI)) % view.n) + 1;
      if (chosen === null) {
        if (view.groups[space - 1].length) chosen = space;
      } else if (space === chosen) {
        chosen = null;
      } else {
        return add(chosen, space);
      }
    }
    draw();
  });
  for (const input of holder.querySelectorAll("input, textarea")) {
    input.addEventListener("input", draw);
  }
  holder.querySelector("select[name=name]").addEventListener("change", () => {
    chosen = null;
    cursor = null;
    requestAnimationFrame(draw);
  });
  const observer = new ResizeObserver(draw);
  observer.observe(canvas);
  draw();
}

// A sinnet made from a shape, drawn as Ashley draws it once braidpy has
// made it (braidpy.web's ashley_shape): its grid's cells, its lines,
// coloured by track, each with an arrow the way its strands go, an arrow
// round each space the way its track turns there, and its spaces, numbered, sized by the strands they start with.  As chosen,
// clicking a track reverses it; clicking a space gives it a strand
// more, shift-clicking takes one off; clicking a cell adds it to the shape
// or takes it off.  The braid is made again.
const SVG = "http://www.w3.org/2000/svg";
// Margin round the shape, and the radius of a space with one strand, in
// the drawing's spacings between lines.
const SHAPE_MARGIN = 0.8;
const SPACE_RADIUS = 0.28;
// Widths of a line, of the wider line unseen round it that takes a click,
// and of the outline and the spaces' rims, in spacings.
const LINE_WIDTH = 0.08;
// The way a track turns at each space, in its colour, as a curved arrow
// round the space, outside the turn, the way from the line coming in to
// the line going out: how far out from the space's rim, how wide, its
// head's length and width (a share of the length), the angle it spans
// (radians), centred on the way out of the turn, and how faint.
const TURN_GAP = 0.1;
const TURN_WIDTH = 0.06;
const TURN_HEAD = 0.2;
const TURN_HEAD_WIDTH = 0.7;
const TURN_SPAN = 1.7;
const TURN_OPACITY = 0.8;
// An arrow along each line, the way its strands go: its length and width
// (a share of the length), in spacings, and the shares of the line it may
// stand between, tried a step at a time from the middle out, each line's
// put where it is farthest from the crossings of lines, the spaces, and
// the arrows already put.
const ARROW = 0.3;
const ARROW_WIDTH = 0.6;
const ARROW_FROM = 0.2;
const ARROW_TO = 0.8;
const ARROW_STEP = 0.05;
const CLICK_WIDTH = 0.4;
const RIM_WIDTH = 0.04;
// The sinnet made on the drawing, move by move: each bobbin a bead in its
// space, so far apart along the rim and so far in from its middle (out,
// below 0), its space's number in, as a share of the space's radius, and
// its yarn running up to the braid over the
// shape's middle, faint; a move takes so long, its bobbin going along its
// line.
const BEAD = 0.1;
const BEAD_GAP = 0.22;
const BEAD_IN = -0.1;
const NUMBER_IN = 0.5;
const YARN_WIDTH = 0.03;
const YARN_OPACITY = 0.35;
const MOVE_SECONDS = 0.5;
// The outline, faint beside the lines, and the grid's cells fainter still.
const OUTLINE_OPACITY = 0.4;
const CELL_OPACITY = 0.12;
// What a click on a shape's drawing does.
const CLICKS = [
  ["tracks", "Click a track to reverse the way its strands move"],
  ["strands", "Click a space for a strand more, shift-click for one less"],
  ["shape", "Click a cell to add it or take it off"],
];
// A space's number, as a share of its radius.
const NUMBER_SIZE = 0.6;

// Where segments a–b and c–d cross, or null.
function meet(a, b, c, d) {
  const [rx, ry] = [b[0] - a[0], b[1] - a[1]];
  const [sx, sy] = [d[0] - c[0], d[1] - c[1]];
  const cross = rx * sy - ry * sx;
  if (Math.abs(cross) < 1e-12) return null;
  const t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / cross;
  const u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / cross;
  return t > 0 && t < 1 && u > 0 && u < 1 ? [a[0] + rx * t, a[1] + ry * t] : null;
}

// How far a point is from the nearest thing kept clear of, each a circle:
// its centre and radius.
function clearance(kept, [x, y]) {
  return Math.min(Infinity, ...kept.map(({ at: [px, py], r }) => Math.hypot(x - px, y - py) - r));
}

// The shares of a line an arrow may stand at, from the middle out.
function shares() {
  const out = [];
  for (let d = 0; 0.5 + d <= ARROW_TO + 1e-9 || 0.5 - d >= ARROW_FROM - 1e-9; d += ARROW_STEP) {
    if (0.5 + d <= ARROW_TO + 1e-9) out.push(0.5 + d);
    if (d > 0 && 0.5 - d >= ARROW_FROM - 1e-9) out.push(0.5 - d);
  }
  return out;
}

// Drawn with y up, as the book draws it.
const flip = ([x, y]) => [x, -y];

// Which way is out of a shape's space k (from 0), on the drawing: away from
// the lines that come in and go out there; and which way along its rim its
// strands lie, the one leaving an odd space at the end towards the line
// going out, an even one's at the other.
function spaceWays(shape, k) {
  const at = flip(shape.spaces[k]);
  const toward = (p) => {
    const [dx, dy] = [p[0] - at[0], p[1] - at[1]];
    const d = Math.hypot(dx, dy) || 1;
    return [dx / d, dy / d];
  };
  const out = shape.lines.find((line) => line.source === k + 1);
  const into = shape.lines.find((line) => line.target === k + 1);
  const goes = out ? toward(flip(out.end)) : [0, 0];
  const comes = into ? toward(flip(into.start)) : [0, 0];
  let away = [-(goes[0] + comes[0]), -(goes[1] + comes[1])];
  const d = Math.hypot(...away);
  away = d ? [away[0] / d, away[1] / d] : [0, -1];
  let along = [-away[1], away[0]];
  if ((along[0] * goes[0] + along[1] * goes[1] > 0) !== ((k + 1) % 2 === 1)) along = [-along[0], -along[1]];
  return { away, along };
}

const outward = (shape, k) => spaceWays(shape, k).away;

// The most strands any space of a shape's sinnet holds, over a round.
function mostInSpace(shape) {
  const moves = shape.lines.map((line) => [line.source, line.target]);
  let most = Math.max(1, ...shape.counts);
  for (let k = 1; k <= moves.length; k++) {
    const { groups } = sinnetMoved(shape.counts, moves.slice(0, k));
    most = Math.max(most, ...groups.map((group) => group.length));
  }
  return most;
}

// The sinnet made on a shape's drawing: each bobbin a bead in its space,
// its yarn up to the braid over the shape's middle, and, between two
// moves, everything on its way, the bobbin moved along its line.  Returns
// what draws it after so many moves, a fraction of the next one made.
function beadsOn(shape, drawing, yarns, say) {
  const layer = svg("g", { "pointer-events": "none" });
  drawing.append(layer);
  const moves = shape.lines.map((line) => [line.source, line.target]);
  const n = moves.length;
  const total = shape.counts.reduce((a, b) => a + b, 0);
  const ways = shape.spaces.map((_, k) => spaceWays(shape, k));
  const middle = shape.spaces
    .map(flip)
    .reduce(([x, y], [px, py]) => [x + px / shape.spaces.length, y + py / shape.spaces.length], [0, 0]);
  const after = (k) => sinnetMoved(shape.counts, Array.from({ length: k }, (_, i) => moves[i % n])).groups;
  // Where each strand is, once so many moves are made.
  const places = (groups) => {
    const at = new Map();
    groups.forEach((group, k) => {
      const [cx, cy] = flip(shape.spaces[k]);
      const { away, along } = ways[k];
      group.forEach((strand, i) => {
        const slide = (i - (group.length - 1) / 2) * BEAD_GAP;
        at.set(strand, [cx + along[0] * slide - away[0] * BEAD_IN, cy + along[1] * slide - away[1] * BEAD_IN]);
      });
    });
    return at;
  };
  // A point a share of the way along a path of points.
  const along = (path, share) => {
    const lengths = path.slice(1).map((p, i) => Math.hypot(p[0] - path[i][0], p[1] - path[i][1]));
    let left = share * lengths.reduce((a, b) => a + b, 0);
    for (const [i, length] of lengths.entries()) {
      if (left <= length && length > 0) {
        const t = left / length;
        return [path[i][0] + (path[i + 1][0] - path[i][0]) * t, path[i][1] + (path[i + 1][1] - path[i][1]) * t];
      }
      left -= length;
    }
    return path[path.length - 1];
  };
  return (shown) => {
    if (!n) return;
    const k = Math.floor(shown);
    const share = shown - k;
    const now = after(k);
    const from = places(now);
    const to = share > 0 ? places(after(k + 1)) : from;
    const [source, target] = moves[k % n];
    const leaving = now[source - 1];
    const mover = share > 0 && leaving.length ? (source % 2 ? leaving[leaving.length - 1] : leaving[0]) : null;
    const line = shape.lines[k % n];
    layer.replaceChildren();
    yarns.replaceChildren();
    for (let strand = 0; strand < total; strand++) {
      const [p, q] = [from.get(strand), to.get(strand)];
      if (!p || !q) continue;
      const at =
        strand === mover
          ? along([p, flip(line.start), flip(line.end), q], share)
          : [p[0] + (q[0] - p[0]) * share, p[1] + (q[1] - p[1]) * share];
      const color = hue(strand, total);
      yarns.append(
        svg("line", {
          x1: at[0],
          y1: at[1],
          x2: middle[0],
          y2: middle[1],
          stroke: color,
          "stroke-width": YARN_WIDTH,
          "stroke-opacity": YARN_OPACITY,
        }),
      );
      layer.append(
        svg("circle", { cx: at[0], cy: at[1], r: BEAD, fill: color, stroke: "currentColor", "stroke-width": RIM_WIDTH / 2 }),
      );
    }
    const done = Math.round(shown);
    const last = done ? moves[(done - 1) % n] : null;
    say(last ? `Move ${((done - 1) % n) + 1} of ${n}: ${last[0]}>${last[1]}` : "");
  };
}

function svg(name, attributes = {}) {
  const element = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  return element;
}

export function attachShape(holder) {
  const turned = holder.querySelector("[name=turned]");
  const extra = holder.querySelector("[name=extra]");
  const cells = holder.querySelector("[name=cells]");
  const box = document.createElement("div");
  box.className = "editor";
  // What a click does: its own control, no part of the braid asked for.
  const mode = document.createElement("select");
  mode.setAttribute("aria-label", "A click on the drawing");
  for (const [value, text] of CLICKS) mode.append(new Option(text, value));
  const drawing = svg("svg", { role: "img" });
  drawing.setAttribute("aria-label", "The shape, its tracks and spaces, and its grid");
  drawing.style.width = "100%";
  const help = document.createElement("small");
  help.textContent = "Made, the shape is drawn here.";
  // The moves made on the drawing, a step at a time or played round after
  // round, as a disk's are stepped (attachEditor).
  const { first, back, forward, reading, stepper } = steps();
  const play = button("▶ Play", "Make the moves, round after round");
  stepper.insertBefore(play, reading);
  box.append(mode, drawing, stepper, help);
  holder.querySelector("[name=shape]").closest("label").after(box);
  // A shape started from afresh, or resized, is no longer the cells changed.
  for (const name of ["grid", "shape", "size", "height"]) {
    holder.querySelector(`[name=${name}]`).addEventListener("change", () => {
      cells.value = "";
      turned.value = "";
      extra.value = "";
    });
  }
  let last = null;
  mode.addEventListener("change", () => last && draw(last));

  const again = () => document.getElementById("build").click();
  const listed = (field) => (field.value.match(/\d+/g) || []).map(Number);
  const toggle = (track) => {
    const now = listed(turned);
    turned.value = (now.includes(track) ? now.filter((t) => t !== track) : [...now, track])
      .sort((a, b) => a - b)
      .join(" ");
    again();
  };
  const give = (space, more) => {
    const now = listed(extra);
    if (more) now.push(space);
    else if (now.includes(space)) now.splice(now.indexOf(space), 1);
    else return;
    extra.value = now.sort((a, b) => a - b).join(" ");
    again();
  };

  // A cell clicked comes in, or goes out: the cells written out whole, the
  // tracks and strands, numbered on the shape as it was, forgotten.
  const reshape = (cell, shape) => {
    const now = shape.cells.filter((c) => c.in).map((c) => c.name);
    cells.value = (now.includes(cell.name) ? now.filter((n) => n !== cell.name) : [...now, cell.name]).join(" ");
    turned.value = "";
    extra.value = "";
    again();
  };

  // The moves made so far, the shown being as far as the drawing has got:
  // a move made is drawn going, its bobbin along its line.
  let made = 0;
  let shownAt = 0;
  let playing = false;
  let frameAsked = false;
  let beads = null;
  const ask = () => {
    if (!frameAsked) {
      frameAsked = true;
      requestAnimationFrame(frame);
    }
  };
  let before = performance.now();
  function frame(now) {
    frameAsked = false;
    const seconds = Math.min((now - before) / 1000, MOVE_SECONDS);
    before = now;
    if (playing) made = Math.max(made, Math.floor(shownAt) + 1);
    const step = seconds / MOVE_SECONDS;
    shownAt = shownAt < made ? Math.min(made, shownAt + step) : Math.max(made, shownAt - step);
    if (beads) beads(shownAt);
    if (playing || shownAt !== made) ask();
  }
  const go = (to) => {
    playing = false;
    play.textContent = "▶ Play";
    made = Math.max(0, to);
    before = performance.now();
    ask();
  };
  first.addEventListener("click", (event) => {
    if (!inTime(event)) return;
    go(0);
    shownAt = 0;
  });
  back.addEventListener("click", (event) => inTime(event) && go(made - 1));
  forward.addEventListener("click", (event) => inTime(event) && go(made + 1));
  play.addEventListener("click", (event) => {
    if (!inTime(event)) return;
    playing = !playing;
    play.textContent = playing ? "⏸ Pause" : "▶ Play";
    made = Math.round(shownAt);
    before = performance.now();
    ask();
  });

  function draw(shape) {
    last = shape;
    // Every space as large, as the most strands a space holds in a round
    // need: the bobbins drawn in it say how many it has.
    const radius = SPACE_RADIUS * Math.sqrt(mostInSpace(shape));
    const clicking = mode.value;
    drawing.replaceChildren();
    const shown = mode.value === "shape" ? shape.cells.flatMap((c) => c.points) : [];
    const xs = [...shape.outline, ...shown].map(([x]) => x);
    const ys = [...shape.outline, ...shown].map(([, y]) => y);
    const [left, right] = [Math.min(...xs) - SHAPE_MARGIN, Math.max(...xs) + SHAPE_MARGIN];
    const [low, high] = [Math.min(...ys) - SHAPE_MARGIN, Math.max(...ys) + SHAPE_MARGIN];
    drawing.setAttribute("viewBox", `${left} ${-high} ${right - left} ${high - low}`);
    for (const cell of shape.cells) {
      const area = svg("polygon", {
        points: cell.points.map((p) => flip(p).join(",")).join(" "),
        fill: cell.in ? "currentColor" : "transparent",
        "fill-opacity": cell.in ? CELL_OPACITY : 0,
        stroke: "currentColor",
        "stroke-opacity": cell.in ? CELL_OPACITY : OUTLINE_OPACITY,
        "stroke-width": RIM_WIDTH / 2,
        "stroke-dasharray": cell.in ? "" : `${RIM_WIDTH * 2}`,
      });
      if (clicking === "shape") {
        area.style.cursor = "pointer";
        const title = svg("title");
        title.textContent = cell.in ? "Click to take this cell off" : "Click to add this cell";
        area.append(title);
        area.addEventListener("click", () => reshape(cell, shape));
      } else if (!cell.in) {
        continue;
      }
      drawing.append(area);
    }
    for (const loop of [shape.outline, ...(shape.holes || [])]) {
      drawing.append(
        svg("polygon", {
          points: loop.map((p) => flip(p).join(",")).join(" "),
          fill: "none",
          stroke: "currentColor",
          "stroke-opacity": OUTLINE_OPACITY,
          "stroke-width": RIM_WIDTH,
        }),
      );
    }
    // At each space, the far ends of the line coming in and of the line
    // going out: the ways the track comes from and goes on to.
    const arrives = {};
    const leaves = {};
    const turning = {};
    const segments = shape.lines.map((line) => [flip(line.start), flip(line.end)]);
    // What an arrow along a line keeps clear of: where lines cross, the
    // spaces, and the arrows put before it.
    const kept = [];
    segments.forEach(([a, b], i) => {
      segments.slice(i + 1).forEach(([c, d]) => {
        const at = meet(a, b, c, d);
        if (at) kept.push({ at, r: 0 });
      });
    });
    shape.spaces.forEach((point, k) =>
      kept.push({ at: flip(point), r: radius }),
    );
    for (const [i, line] of shape.lines.entries()) {
      const color = hue(line.track - 1, shape.tracks);
      const [a, b] = segments[i];
      leaves[line.source] = b;
      arrives[line.target] = a;
      turning[line.source] = color;
      const group = svg("g", clicking === "tracks" ? { cursor: "pointer" } : { "pointer-events": "none" });
      const title = svg("title");
      title.textContent = `Track ${line.track}: click to reverse the way its strands move`;
      group.append(title);
      group.append(
        svg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: color, "stroke-width": LINE_WIDTH }),

        // A wider line, unseen, easier to click.
        svg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "transparent", "stroke-width": CLICK_WIDTH }),
      );
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (length > 0) {
        const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
        const at = (t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
        let best = at(0.5);
        for (const t of shares()) {
          if (clearance(kept, at(t)) > clearance(kept, best)) best = at(t);
        }
        kept.push({ at: best, r: ARROW / 2 });
        const tip = [best[0] + (ux * ARROW) / 2, best[1] + (uy * ARROW) / 2];
        const back = [best[0] - (ux * ARROW) / 2, best[1] - (uy * ARROW) / 2];
        const side = [-uy * ARROW * ARROW_WIDTH, ux * ARROW * ARROW_WIDTH];
        group.append(
          svg("polygon", {
            points: [tip, [back[0] + side[0], back[1] + side[1]], [back[0] - side[0], back[1] - side[1]]]
              .map((p) => p.join(","))
              .join(" "),
            fill: color,
          }),
        );
      }
      if (clicking === "tracks") group.addEventListener("click", () => toggle(line.track));
      drawing.append(group);
    }
    // The yarns, under the spaces, from each bobbin up to the braid.
    const yarns = svg("g", { "pointer-events": "none" });
    drawing.append(yarns);
    shape.spaces.forEach((point, k) => {
      const [x, y] = flip(point);
      const strands = shape.counts[k];
      const group = svg("g", clicking === "strands" ? { cursor: "pointer" } : { "pointer-events": "none" });
      const title = svg("title");
      title.textContent = `Space ${k + 1}: ${strands} strand${strands === 1 ? "" : "s"}; click for one more, shift-click for one less`;
      group.append(
        title,
        svg("circle", {
          cx: x,
          cy: y,
          r: radius,
          style: "fill: var(--panel)",
          stroke: "currentColor",
          "stroke-width": RIM_WIDTH,
        }),
      );
      const out = outward(shape, k);
      const shift = radius * NUMBER_IN;
      const number = svg("text", {
        x: x - out[0] * shift,
        y: y - out[1] * shift,
        "font-size": radius * NUMBER_SIZE,
        "text-anchor": "middle",
        "dominant-baseline": "central",
        fill: "currentColor",
      });
      number.textContent = String(k + 1);
      group.append(number);
      if (clicking === "strands") group.addEventListener("click", (event) => give(k + 1, !event.shiftKey));
      drawing.append(group);
    });
    // Over the spaces, the way each track turns there, as the cover of
    // Claudia Wollny's book draws it: a curved arrow round the space,
    // outside the turn, from the line coming in to the line going out.
    shape.spaces.forEach((point, k) => {
      const [into, out] = [arrives[k + 1], leaves[k + 1]];
      if (!into || !out) return;
      const [cx, cy] = flip(point);
      const r = radius + TURN_GAP;
      const angle = ([x, y]) => Math.atan2(y - cy, x - cx);
      const [from, to] = [angle(into), angle(out)];
      // Outside the turn: away from where the two lines go.
      const away = Math.atan2(
        -(Math.sin(from) + Math.sin(to)),
        -(Math.cos(from) + Math.cos(to)),
      );
      const turn = (x) => ((x % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
      const sweep = turn(away - from) < turn(to - from) ? 1 : -1;
      const [start, end] = [away - (sweep * TURN_SPAN) / 2, away + (sweep * TURN_SPAN) / 2];
      const at = (t) => [cx + r * Math.cos(t), cy + r * Math.sin(t)];
      // The arc stops where the head starts, the head on round to its tip.
      const tail = end - (sweep * TURN_HEAD) / r;
      const [p0, p1, tip] = [at(start), at(tail), at(end)];
      const [tx, ty] = [-Math.sin(tail) * sweep, Math.cos(tail) * sweep];
      const wide = [-ty * TURN_HEAD * TURN_HEAD_WIDTH, tx * TURN_HEAD * TURN_HEAD_WIDTH];
      const color = turning[k + 1];
      const group = svg("g", { "pointer-events": "none", "fill-opacity": TURN_OPACITY, "stroke-opacity": TURN_OPACITY });
      group.append(
        svg("path", {
          d: `M ${p0[0]} ${p0[1]} A ${r} ${r} 0 0 ${sweep > 0 ? 1 : 0} ${p1[0]} ${p1[1]}`,
          fill: "none",
          stroke: color,
          "stroke-width": TURN_WIDTH,
          "stroke-linecap": "round",
        }),
        svg("polygon", {
          points: [tip, [p1[0] + wide[0], p1[1] + wide[1]], [p1[0] - wide[0], p1[1] - wide[1]]]
            .map((p) => p.join(","))
            .join(" "),
          fill: color,
        }),
      );
      drawing.append(group);
    });
    beads = beadsOn(shape, drawing, yarns, (text) => (reading.textContent = text));
    beads(shownAt);
    help.textContent = `${shape.tracks} track${shape.tracks === 1 ? "" : "s"}, ${shape.spaces.length} spaces, ${shape.counts.reduce((a, b) => a + b, 0)} strands.`;
  }

  document.addEventListener("braid-laid", ({ detail }) => {
    if (detail?.ashley_shape && holder.isConnected) draw(detail.ashley_shape);
  });
  // Drawn as soon as braidpy has the shape, before the yarns are laid.
  document.addEventListener("braid-shape", ({ detail }) => {
    if (detail && holder.isConnected) draw(detail);
  });
}
