// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A disk or a sinnet's moves, typed in or clicked on a drawing of the disk.
// The drawing shows the moves made up to a cursor: the last of them, unless
// stepped back and forth with the buttons, as a machine's handle is turned
// (machine.js), or put on a move by the caret in the moves typed.  Stepping
// changes no move; a move clicked goes in after the cursor, and Undo takes
// out the one at it.

import { TURN_STEPS, bobbinsAt, flip, sinnetMoved, turnOf } from "./bobbins.js?v=26ef99aac5";
import { chosenColors, onChosen, trueColor, useColors } from "./colours.js?v=26ef99aac5";
import { movesTyped, pairs, spans } from "./movetext.js?v=26ef99aac5";
import { helpButton, inTime } from "./page.js?v=26ef99aac5";
import { spaceAdded, spaceMoved, spaceTaken, startAdded, startMoved, startRemoved } from "./starts.js?v=26ef99aac5";
import { writeSpec } from "./spec.js?v=26ef99aac5";
import { submit } from "./workers.js?v=26ef99aac5";
import {
  ARROW,
  TRACK_WIDTH,
  TURN_GAP,
  TURN_OPACITY,
  TURN_WIDTH,
  lineArrow,
  turnArrow,
} from "./trackmarks.js?v=26ef99aac5";

function hue(i, n) {
  return `hsl(${(360 * i) / Math.max(n, 1)}, 100%, 50%)`;
}

// Placing a sinnet's strands at its start (attachEditor): the "+" of each
// space is drawn this far in from the rim of the drawing, this big, and a
// click within GHOST_HIT of it puts a strand in that space.
const GHOST_INSET = 36;
const GHOST_RADIUS = 6;
const GHOST_HIT = 10;
// How far a pointer goes, in pixels, before a press on a strand is a drag.
const DRAG_FROM = 4;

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
  // Where the strands start, put back as it was before the last placing.
  const undoPlacing = button(
    "Undo placing",
    "Put the strands back where they started before the last one placed, taken out or moved",
  );
  undoPlacing.hidden = true;
  buttons.append(undo, clear, undoPlacing);
  const { first, back, forward, reading, stepper } = steps();
  const end = button("⏭", "After the last move");
  stepper.insertBefore(end, reading);
  // What a click can do at the very first step, where the strands start.
  const placing = document.createElement("small");
  placing.textContent =
    source === "mobidai"
      ? "At the start: click an empty slot to start a strand there, drag a strand to start it elsewhere, click it to take it off, Shift-click it to start a move from it."
      : "At the start: click a + to start a strand in that space, drag a strand to another space to start it there, click a space to take a strand off, Shift-click it to start a move from it.";
  box.append(canvas, help, placing, stepper, buttons);
  label.after(box);
  // A sinnet made from a shape, once made: that shape, a link as the
  // card's are, opening it (braidpy's shape_of).
  if (source === "sinnet") {
    let shaped = null;
    const fromShape = button("From its shape", "The shape this sinnet is made from, as Ashley draws it: its track plan, to change");
    fromShape.className = "link";
    fromShape.hidden = true;
    fromShape.addEventListener("click", () => {
      if (!shaped) return;
      writeSpec(shaped);
      submit();
    });
    const shapeRow = document.createElement("div");
    shapeRow.append(fromShape);
    // Shown whether or not the moves are: it is the sinnet's, not theirs.
    box.before(shapeRow);
    // Told from its moves before the yarns are laid, or with a braid made
    // with the site, which comes whole.
    const offer = (shape) => {
      if (!holder.isConnected) return;
      shaped = shape ?? null;
      fromShape.hidden = !shaped;
    };
    document.addEventListener("braid-shape-of", ({ detail }) => offer(detail));
    document.addEventListener("braid-laid", ({ detail }) => offer(detail?.shape_of));
  }

  let chosen = null;
  // How many moves are made where the drawing is; null, all of them.  A
  // braid opens at its start, its moves there to step through.
  let cursor = 0;
  const count = () => spans(moves.value).length;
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
    const list = pairs(moves.value).filter(([, , step]) => step !== at - 1);
    moves.value = movesTyped(list);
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
    // The moves of the first steps, each step's together.
    const stepsMade = spans(moves.value).slice(0, upTo);
    upTo = stepsMade.flatMap(({ moves }) => moves);
    if (source === "mobidai") {
      const n = Math.max(3, Number(holder.querySelector("[name=n_slots]").value) || 32);
      const start = (holder.querySelector("[name=slots]").value.match(/\d+/g) || []).map(Number);
      const at = new Map(start.map((slot, i) => [slot, i]));
      for (const { moves } of stepsMade) {
        // Together: each strand leaves before any arrives, as the moves of
        // a step are made at once.
        const going = moves.filter(([from]) => at.has(from));
        const who = going.map(([from]) => at.get(from));
        for (const [from] of going) at.delete(from);
        going.forEach(([, to], i) => {
          if (!at.has(to)) at.set(to, who[i]);
        });
      }
      // Each strand's place among those of the braid made, which lists them
      // from slot 1 round the disk: where its colour is kept (colours.js).
      const order = [...start].sort((a, b) => a - b);
      const rank = start.map((slot) => order.indexOf(slot));
      return { n, at, strands: start.length, rank };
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

  // Where the strands start, edited on the drawing at the very first step
  // (starts.js): the slots they start in, or how many a space holds.
  const startField = holder.querySelector(source === "mobidai" ? "[name=slots]" : "[name=counts]");
  const numbers = (field) => (field.value.match(/\d+/g) || []).map(Number);
  const movesText = movesTyped;
  // At the very first step: none of the moves made.
  const atStart = () => made() === 0;
  // The start, moves and colors as they were before the last placing.
  let placed = null;
  // The description edited as if typed: the braid becomes your own.
  const write = (start, next, colors) => {
    const movesChanged = next !== undefined && next !== moves.value;
    startField.value = start;
    if (movesChanged) moves.value = next;
    if (colors !== undefined) useColors(colors);
    chosen = null;
    startField.dispatchEvent(new Event("input", { bubbles: true }));
    if (movesChanged) moves.dispatchEvent(new Event("input", { bubbles: true }));
  };
  const edited = (start, next, colors) => {
    placed = { start: startField.value, moves: moves.value, colors: chosenColors() };
    undoPlacing.hidden = false;
    write(start, next, colors);
  };
  undoPlacing.addEventListener("click", () => {
    if (!placed) return;
    const before = placed;
    placed = null;
    undoPlacing.hidden = true;
    write(before.start, before.moves, before.colors);
  });
  // A strand started in a slot, somewhere else, or taken out with its moves
  // and its colour; on a sinnet, one more or one fewer in a space, or in
  // another.
  const putStrand = (slot) => edited(startAdded(numbers(startField), slot).join(" "));
  const relocate = (from, to) => {
    const next = startMoved(numbers(startField), pairs(moves.value), from, to);
    edited(next.slots.join(" "), movesText(next.moves));
  };
  const takeOut = (slot) => {
    const slots = numbers(startField);
    const next = startRemoved(slots, pairs(moves.value), slot);
    const colors = chosenColors().split(",");
    const at = slots.indexOf(slot);
    if (at >= 0 && at < colors.length) colors.splice(at, 1);
    edited(next.slots.join(" "), movesText(next.moves), colors.join(","));
  };
  const putIn = (space) => edited(spaceAdded(numbers(startField), space).join(" "));
  const takeFrom = (space) => edited(spaceTaken(numbers(startField), space).join(" "));
  const shift = (from, to) => edited(spaceMoved(numbers(startField), from, to).join(" "));

  // What a point of the drawing is on: the slot or space it is nearest, where
  // it is from the centre, and on a sinnet, whether it is on a space's "+".
  function pointed(event) {
    const box = canvas.getBoundingClientRect();
    const size = box.width;
    const x = event.clientX - box.left - size / 2;
    const y = event.clientY - box.top - size / 2;
    const view = state();
    const outside = Math.abs(x) > size / 2 || Math.abs(y) > size / 2;
    if (source === "mobidai") {
      // The nearest slot to where the click was.
      const angle = Math.atan2(y, x);
      const where =
        ((Math.round(((angle + Math.PI / 2) * view.n) / (2 * Math.PI) - 0.5) % view.n) + view.n) %
          view.n +
        1;
      return { where, x, y, size, view, outside, ghost: false };
    }
    // Anticlockwise from the top, in the plane with y up.
    const angle = Math.atan2(-y, x);
    const round = (((angle - Math.PI / 2) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
    const where = (Math.floor((round * view.n) / (2 * Math.PI)) % view.n) + 1;
    const [gx, gy] = place(where, view.n, size);
    const reach = size / 2 - 22 - GHOST_INSET;
    const ghost = Math.hypot(x - reach * gx, y - reach * gy) <= GHOST_HIT;
    return { where, x, y, size, view, outside, ghost };
  }
  // Whether a strand is there, to take hold of.
  const holds = (point) =>
    source === "mobidai"
      ? point.view.at.has(point.where)
      : !point.ghost && Boolean(point.view.groups[point.where - 1]?.length);

  // A strand pressed at the start, and dragged to another slot or space,
  // starts there; the click that ends a drag is not one.
  let drag = null;
  let dragged = false;
  // The empty slot the pointer is on at the start, where a click puts a strand.
  let hover = null;
  canvas.addEventListener("pointerdown", (event) => {
    dragged = false;
    if (event.button !== 0 || !atStart() || chosen !== null) return;
    const point = pointed(event);
    if (!point.view.n || !holds(point)) return;
    drag = { from: point.where, x: point.x, y: point.y, at: [point.x, point.y], over: point.where, moved: false };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", (event) => {
    const point = pointed(event);
    if (drag) {
      drag.x = point.x;
      drag.y = point.y;
      drag.moved ||= Math.hypot(point.x - drag.at[0], point.y - drag.at[1]) > DRAG_FROM;
      drag.over = point.outside ? null : point.where;
      return draw();
    }
    const over =
      source === "mobidai" && atStart() && chosen === null && point.view.n && !holds(point)
        ? point.where
        : null;
    if (over !== hover) {
      hover = over;
      draw();
    }
  });
  canvas.addEventListener("pointerup", () => {
    if (!drag) return;
    const { from, over, moved } = drag;
    drag = null;
    if (moved) {
      dragged = true;
      if (over !== null && over !== from) {
        if (source !== "mobidai") shift(from, over);
        else if (!state().at.has(over)) relocate(from, over);
      }
    }
    draw();
  });
  canvas.addEventListener("pointercancel", () => {
    drag = null;
    draw();
  });
  canvas.addEventListener("pointerleave", () => {
    if (hover === null) return;
    hover = null;
    draw();
  });
  // The caret in where the strands start: the drawing is at its start, to
  // place them on.
  startField.addEventListener("focus", () => {
    cursor = 0;
    chosen = null;
    draw();
  });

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
        // As the braid is coloured, the strand's own colour once it is made.
        ctx.fillStyle = trueColor(view.rank[strand], hue(strand, view.strands));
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
          ctx.fillStyle = trueColor(strand, hue(strand, view.strands));
          ctx.beginPath();
          ctx.arc(c + (r - 12) * x, c + (r - 12) * y, 5, 0, 2 * Math.PI);
          ctx.fill();
        });
      }
    }
    // At the very first step, where the strands start is edited here: the
    // slot a click would put a strand in, a "+" in each space of a sinnet,
    // and the strand being dragged.
    if (atStart() && chosen === null) {
      ctx.save();
      ctx.strokeStyle = accent;
      ctx.fillStyle = muted;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([2, 2]);
      if (source === "mobidai") {
        if (hover !== null && !drag) {
          const [x, y] = place(hover, view.n, size);
          ctx.beginPath();
          ctx.arc(c + r * x, c + r * y, 7, 0, 2 * Math.PI);
          ctx.stroke();
        }
      } else {
        ctx.font = "12px system-ui, sans-serif";
        for (let space = 1; space <= view.n; space++) {
          const [x, y] = place(space, view.n, size);
          const [gx, gy] = [c + (r - GHOST_INSET) * x, c + (r - GHOST_INSET) * y];
          ctx.strokeStyle = drag && drag.over === space ? accent : muted;
          ctx.beginPath();
          ctx.arc(gx, gy, GHOST_RADIUS, 0, 2 * Math.PI);
          ctx.stroke();
          ctx.fillText("+", gx, gy);
        }
      }
      ctx.restore();
    }
    if (drag?.moved) {
      ctx.save();
      if (source === "mobidai" && drag.over !== null && !view.at.has(drag.over)) {
        const [x, y] = place(drag.over, view.n, size);
        ctx.strokeStyle = accent;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(c + r * x, c + r * y, 8, 0, 2 * Math.PI);
        ctx.stroke();
      }
      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.arc(c + drag.x, c + drag.y, 6, 0, 2 * Math.PI);
      ctx.fill();
      ctx.restore();
    }
    // The last move made, from where the strand left to where it went.
    const shown = made();
    const lastStep = shown ? spans(moves.value)[shown - 1].moves : [];
    for (const last of chosen === null ? lastStep : []) {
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
          left = trueColor(mover, hue(mover, view.strands));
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
    reading.textContent = n
      ? `Move ${shown} of ${n}${lastStep.length ? `: ${lastStep.map(([a, b]) => `${a}>${b}`).join(" + ")}` : ""}`
      : "";
    first.disabled = back.disabled = !shown;
    forward.disabled = end.disabled = shown >= n;
    placing.hidden = !(atStart() && chosen === null);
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
    // The click that ends a drag moves a strand's start; it is not one.
    if (dragged) {
      dragged = false;
      return;
    }
    const point = pointed(event);
    const { view, where } = point;
    if (!view.n) return;
    // At the very first step, with no strand taken hold of for a move, a
    // click is also where the strands start: a strand put in an empty slot
    // or a space's "+", a strand taken off by clicking it; with Shift, taken hold of for a move.
    const starting = atStart() && chosen === null;
    if (source === "mobidai") {
      if (starting && !view.at.has(where)) return putStrand(where);
      if (starting && !event.shiftKey && view.at.has(where)) return takeOut(where);
      if (view.at.has(where)) chosen = where;
      else if (chosen !== null) return add(chosen, where);
    } else {
      if (starting && point.ghost) return putIn(where);
      if (starting && !event.shiftKey && view.groups[where - 1].length) return takeFrom(where);
      if (chosen === null) {
        if (view.groups[where - 1].length) chosen = where;
      } else if (where === chosen) {
        chosen = null;
      } else {
        return add(chosen, where);
      }
    }
    draw();
  });
  for (const input of holder.querySelectorAll("input, textarea")) {
    input.addEventListener("input", draw);
  }
  holder.querySelector("select[name=name]").addEventListener("change", () => {
    chosen = null;
    cursor = 0;
    placed = null;
    undoPlacing.hidden = true;
    requestAnimationFrame(draw);
  });
  const observer = new ResizeObserver(draw);
  observer.observe(canvas);
  // The strands are drawn in the braid's colors: again once it is made, or
  // a color is chosen (the braid's, after this one, is made from the event).
  const recolor = () => canvas.isConnected && draw();
  onChosen(recolor);
  document.addEventListener("braid-laid", () => requestAnimationFrame(recolor));
  draw();
}

// A sinnet made from a shape, drawn as Ashley draws it once braidpy has
// made it (braidpy.apps.web's ashley_shape): its grid's cells, its lines,
// coloured by track, each with an arrow the way its strands go, an arrow
// round each space the way its track turns there, and its spaces, numbered.
// Clicking a cell adds it to the shape or takes it off, a bobbin takes its
// strand off and an empty one gives a strand, a curved arrow turns its
// track the other way.  The braid is made again.
const SVG = "http://www.w3.org/2000/svg";
// Margin round the shape, in the drawing's spacings between lines.
const SHAPE_MARGIN = 1.1;
// A track's width, its curved arrow the way it turns round each space,
// outside the turn, centred on the way out of it, and its arrow along each
// line, the way its strands go, are a track's wherever it is drawn
// (trackmarks.js), in spacings.  The width round a curved arrow that takes
// a click, in spacings: wider than the arrow, which is thin.
const TURN_CLICK_WIDTH = 0.25;
// The shares of a line its arrow may stand between, tried a step at a
// time from the middle out, each line's put where it is farthest from the
// crossings of lines, the spaces, and the arrows already put.
const ARROW_FROM = 0.2;
const ARROW_TO = 0.8;
const ARROW_STEP = 0.05;
const RIM_WIDTH = 0.04;
// The sinnet made on the drawing, move by move: each bobbin a bead, so far
// apart on its space's turn; a move takes so long, its bobbin going along
// the track (bobbins.js).
const BEAD = 0.1;
// How far outside a space's turn its empty bobbin stands, which gives it a
// strand more, in spacings: a bobbin's width and a little, clear of the
// bobbins going along the track.
const EMPTY_OUT = 0.25;
const BEAD_GAP = 0.22;
const MOVE_SECONDS = 0.5;
// A space's number, outside the figure: how far beyond its turn's arrow.
const NUMBER_OUT = 0.3;
// The outline, faint beside the lines, and the grid's cells fainter still.
const OUTLINE_OPACITY = 0.4;
// The symmetries kept, drawn over the shape: a mirror's axis as a dashed
// line through the centre, a turn as an arc round it, outside the shape,
// this far past its farthest corner, in spacings, with an arrowhead this
// long at its end; turns chosen together, each this much further out.
const TURN_CLEAR = 0.5;
const TURN_ARROW = 0.25;
const TURN_APART = 0.3;
const AXIS_DASH = "0.12 0.08";
// Their lines, as thick as two rims.
const MARK_WIDTH = 2 * RIM_WIDTH;
const CELL_OPACITY = 0.12;
// A cell of the shape that can't be taken off alone, darker than the others;
// a cell beside that can't be added alone, its thin rim dashed so long, in
// pixels.
const FIXED_CELL_OPACITY = 0.35;
const ALONE_DASH_PX = 3;
// A cell beside the shape, that a click adds: its rim's width, in pixels on
// the screen whatever the drawing's size, very thin.
const BESIDE_WIDTH_PX = 1;
// What can be done on the drawing, behind a "?" above it.
const SHAPE_ACTIONS = [
  "Click cells to mark them: in the shape, to take them off; drawn thin beside it, to add them. Then Change the shape makes it once for them all.",
  "Drag over cells to paint them all as the first one pressed became, marked or unmarked; hold Shift and drag a rectangle to mark, or unmark, every cell in it. Room to paint offers more rings of cells round the shape.",
  "A darker cell, or one dashed beside the shape, can't change alone: the cells would meet at a point only. Mark it with another.",
  "With symmetries chosen under Keep it symmetric, a cell is marked with its images: by each, about the shape's centre, and by all they make together.",
  "Click a curved arrow to turn its track the other way.",
  "Click a bobbin to take its strand off.",
  "Click an empty bobbin, outside a turn, to give its space a strand.",
  "▶ Play makes the moves round after round; ⏮ ◀ ▶ go through them a move at a time.",
];
// A space's number's size, in spacings.
const NUMBER_SIZE = 0.32;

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

// How a shape's track turns at its space k (bobbins.js), and the arc of
// the curved arrow beside it, TURN_LENGTH (trackmarks.js) long centred on ``away``, just
// outside the bobbins: ``arrow``, its radius.
function turnWithArrow(shape, k) {
  const way = turnOf(shape, k);
  return way && { ...way, arrow: way.outer + EMPTY_OUT + BEAD + TURN_GAP };
}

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

// The sinnet made on a shape's drawing, as a track plan's bobbins go
// (bobbins.js): each a bead, where it is after so many moves, a share of
// the next one made; and each space's empty bobbin, which gives it a strand
// more.  Returns what draws it.
function beadsOn(shape, drawing, radius, say, take, add) {
  const layer = svg("g");
  drawing.append(layer);
  const moves = shape.lines.map((line) => [line.source, line.target]);
  const n = moves.length;
  const total = shape.counts.reduce((a, b) => a + b, 0);
  const turns = shape.spaces.map((_, k) => turnOf(shape, k));
  // The space each strand starts in, strands numbered as sinnetMoved
  // numbers them: a click on it takes a strand off that space.
  const startsIn = shape.counts.flatMap((count, k) => Array(count).fill(k + 1));
  return (shown) => {
    if (!n) return;
    const { at: places } = bobbinsAt(shape, shown);
    layer.replaceChildren();
    // Each space's empty bobbin, just outside its turn, in the middle:
    // where it stays, whatever the bobbins on the track do.
    turns.forEach((turn, k) => {
      if (!turn) return;
      const [mx, my] = turn.at(0.5);
      const at = [mx + turn.away[0] * EMPTY_OUT, my + turn.away[1] * EMPTY_OUT];
      const empty = svg("circle", {
        cx: at[0],
        cy: at[1],
        r: BEAD,
        style: "fill: var(--panel)",
        stroke: "currentColor",
        "stroke-opacity": OUTLINE_OPACITY,
        "stroke-width": RIM_WIDTH / 2,
        "stroke-dasharray": `${RIM_WIDTH} ${RIM_WIDTH}`,
      });
      empty.style.cursor = "pointer";
      const tip = svg("title");
      tip.textContent = `A strand more in space ${k + 1}`;
      empty.append(tip);
      empty.addEventListener("click", () => add(k + 1));
      layer.append(empty);
    });
    places.forEach((at, strand) => {
      if (!at) return;
      const bead = svg("circle", {
        cx: at[0],
        cy: at[1],
        r: BEAD,
        // As the braid is coloured: the colors chosen for its strands.
        fill: trueColor(strand, hue(strand, total)),
        stroke: "currentColor",
        "stroke-width": RIM_WIDTH / 2,
      });
      const space = startsIn[strand];
      const tip = svg("title");
      tip.textContent = `Click to take a strand off space ${space}`;
      bead.style.cursor = "pointer";
      bead.addEventListener("click", () => take(space));
      bead.append(tip);
      layer.append(bead);
    });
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
  // Its title, as a field's name, and all a click can do behind a "?" just
  // right of it, as a field's help.
  const actions = document.createElement("ul");
  actions.className = "hint shape-actions";
  for (const action of SHAPE_ACTIONS) {
    const item = document.createElement("li");
    item.textContent = action;
    actions.append(item);
  }
  const top = document.createElement("div");
  top.className = "field";
  const title = document.createElement("span");
  title.textContent = "Track plan";
  title.append(helpButton(actions, "What a click does"));
  // The cells marked, to take off or add all at once: one braid made for
  // them, not one for each.
  const marking = document.createElement("div");
  marking.className = "examples shape-marking";
  const apply = button("Change the shape", "Take off and add the cells marked");
  const clear = button("Clear", "Unmark the cells");
  const markedSay = document.createElement("span");
  markedSay.className = "step";
  marking.append(apply, clear, markedSay);
  marking.hidden = true;
  // The shape kept symmetric: of the symmetries its grid allows, those
  // chosen, a cell marked, or unmarked, with its images under them, and
  // theirs, again and again (each cell's image under each, braidpy's).
  const symmetries = document.createElement("div");
  symmetries.className = "examples chips shape-symmetries";
  const chosen = new Set();
  top.append(title, actions, symmetries, marking);
  // The shape's sinnet on Ashley's stand, at once: the same braid, as your
  // own sinnet, its moves to make and change there (the drawing's stand).
  // A link, as the card's are: it opens another page of the studio.
  const onStand = button("On Ashley's stand", "This sinnet as your own on Ashley's stand: its moves, to make there and change");
  onStand.className = "link";
  onStand.disabled = true;
  onStand.addEventListener("click", () => {
    if (!last?.stand) return;
    writeSpec(last.stand);
    submit();
  });
  const standRow = document.createElement("div");
  standRow.append(onStand);
  box.append(top, drawing, stepper, standRow, help);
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

  const again = () => document.getElementById("build").click();
  const listed = (field) => (field.value.match(/-?\d+/g) || []).map(Number);
  const toggle = (track) => {
    const now = listed(turned);
    turned.value = (now.includes(track) ? now.filter((t) => t !== track) : [...now, track])
      .sort((a, b) => a - b)
      .join(" ");
    again();
  };
  // A strand more in a space, or less: a strand given there taken back, or
  // else one of the shape's own taken off, written as the space with a minus.
  // Either way the braid becomes your own.
  const give = (space, more) => {
    const now = listed(extra);
    const undone = more ? -space : space;
    if (now.includes(undone)) now.splice(now.indexOf(undone), 1);
    else now.push(more ? space : -space);
    extra.value = now.sort((a, b) => Math.abs(a) - Math.abs(b) || a - b).join(" ");
    again();
  };

  // The cells marked, by name: those of the shape to go, those beside to
  // come in, all at once.  Applied, the cells are written out whole, the
  // tracks and strands, numbered on the shape as it was, forgotten; should
  // braidpy refuse the cells, the fields are as they were and the marks
  // stay, to be changed.
  const marked = new Set();
  // Each cell's polygon, to find the cell a pointer is over.
  const byCell = new Map();
  let undo = null;
  const showMarks = () => {
    for (const area of drawing.querySelectorAll(".shape-cell")) {
      area.classList.toggle("marked", marked.has(area.dataset.name));
    }
    marking.hidden = !marked.size;
    markedSay.textContent = `${marked.size} cell${marked.size === 1 ? "" : "s"} marked`;
  };
  // The symmetries chosen, drawn on the shape: each mirror's axis, each
  // turn's arc, about the shape's centre (braidpy's).
  const axes = svg("g", { class: "shape-symmetry-marks", "stroke-width": MARK_WIDTH });
  // The drawing's frame as draw() made it: left, top, width, height.
  let framed = [0, 0, 1, 1];
  axes.style.pointerEvents = "none";
  const showAxes = () => {
    axes.replaceChildren();
    if (!last?.center) return;
    const [cx, cy] = last.center;
    // The drawing as draw() framed it, grown to hold the turns' arcs.
    const [left, top, width, height] = framed;
    const reach = Math.hypot(width, height);
    const away = last.outline.map(([x, y]) => [Math.hypot(x - cx, y - cy), Math.atan2(y - cy, x - cx)]);
    const farthest = Math.max(...away.map(([d]) => d));
    // A turn's arc starts on a mirror's axis, the first chosen, or else on
    // the line to the shape's farthest corner.
    const mirror = [...chosen].find((symmetry) => symmetry.startsWith("mirror"));
    const from = mirror
      ? (Number(mirror.split(" ")[1]) * Math.PI) / 180
      : away.find(([d]) => d === farthest)[1];
    const turns = [...chosen].filter((symmetry) => symmetry.startsWith("turn"));
    const outer = farthest + TURN_CLEAR + TURN_APART * Math.max(turns.length - 1, 0) + TURN_ARROW;
    const [x0, y0] = [Math.min(left, cx - outer), Math.min(top, -cy - outer)];
    const [x1, y1] = turns.length
      ? [Math.max(left + width, cx + outer), Math.max(top + height, -cy + outer)]
      : [left + width, top + height];
    drawing.setAttribute("viewBox", `${turns.length ? x0 : left} ${turns.length ? y0 : top} ${x1 - (turns.length ? x0 : left)} ${y1 - (turns.length ? y0 : top)}`);
    for (const symmetry of chosen) {
      const [kind, degrees] = symmetry.split(" ");
      const t = (Number(degrees) * Math.PI) / 180;
      if (kind === "mirror") {
        const [dx, dy] = [Math.cos(t) * reach, Math.sin(t) * reach];
        const [a, b] = [flip([cx - dx, cy - dy]), flip([cx + dx, cy + dy])];
        axes.append(
          svg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], "stroke-dasharray": AXIS_DASH }),
        );
        continue;
      }
      // Anticlockwise, as far as the turn goes, outside the shape.
      const radius = farthest + TURN_CLEAR + TURN_APART * turns.indexOf(symmetry);
      const at = (u, r = radius) => flip([cx + r * Math.cos(u), cy + r * Math.sin(u)]);
      const [start, end] = [at(from), at(from + t)];
      axes.append(
        svg("path", {
          d: `M ${start[0]} ${start[1]} A ${radius} ${radius} 0 ${t > Math.PI ? 1 : 0} 0 ${end[0]} ${end[1]}`,
          fill: "none",
        }),
      );
      // The arrowhead: back from the end along the arc, either side of it.
      const back = TURN_ARROW / radius;
      const [outside, inside] = [
        at(from + t - back, radius + TURN_ARROW / 2),
        at(from + t - back, radius - TURN_ARROW / 2),
      ];
      axes.append(svg("polygon", { points: [end, outside, inside].map((p) => p.join(",")).join(" "), stroke: "none" }));
    }
  };

  // A cell's images under the symmetries chosen and all they make together.
  const orbit = (cell) => {
    const byName = new Map(last.cells.map((c) => [c.name, c]));
    const found = new Set([cell.name]);
    const queue = [cell];
    while (queue.length) {
      const from = queue.pop();
      for (const symmetry of chosen) {
        const to = from.images?.[symmetry];
        if (!to || found.has(to) || !byName.has(to)) continue;
        found.add(to);
        queue.push(byName.get(to));
      }
    }
    return found;
  };
  // A cell, and its images under the symmetries chosen, marked or not.
  const setMark = (cell, on) => {
    for (const name of orbit(cell)) {
      if (on) marked.add(name);
      else marked.delete(name);
    }
  };
  // Painting: a press on a cell marks it, or unmarks it if it was marked,
  // and every cell dragged over after it is made the same; a click is the
  // shortest painting.  With Shift, a rectangle is dragged out instead, and
  // every cell whose middle it holds is made so, as it is dragged.
  let painting = null;
  const cellAt = (event) => {
    const area = document.elementFromPoint(event.clientX, event.clientY)?.closest?.(".shape-cell");
    return area && drawing.contains(area) ? byCell.get(area) : null;
  };
  const drawingPoint = (event) => {
    const at = drawing.createSVGPoint();
    at.x = event.clientX;
    at.y = event.clientY;
    const m = drawing.getScreenCTM();
    return m ? at.matrixTransform(m.inverse()) : at;
  };
  const marquee = svg("rect", { class: "shape-marquee", "stroke-width": MARK_WIDTH });
  marquee.style.pointerEvents = "none";
  const sweep = (event) => {
    const here = drawingPoint(event);
    const [x0, y0] = painting.from;
    const [x1, x2] = [Math.min(x0, here.x), Math.max(x0, here.x)];
    const [y1, y2] = [Math.min(y0, here.y), Math.max(y0, here.y)];
    marquee.setAttribute("x", x1);
    marquee.setAttribute("y", y1);
    marquee.setAttribute("width", x2 - x1);
    marquee.setAttribute("height", y2 - y1);
    marked.clear();
    for (const name of painting.before) marked.add(name);
    for (const [area, cell] of byCell) {
      const [cx, cy] = area._middle;
      if (cx >= x1 && cx <= x2 && cy >= y1 && cy <= y2) setMark(cell, painting.on);
    }
    showMarks();
  };
  drawing.addEventListener("pointerdown", (event) => {
    if (event.button !== 0 || !last) return;
    const cell = cellAt(event);
    if (event.shiftKey) {
      const at = drawingPoint(event);
      painting = {
        from: [at.x, at.y],
        before: new Set(marked),
        // Unmarking if it starts on a cell marked, marking if not.
        on: !(cell && marked.has(cell.name)),
        sweeping: true,
      };
      drawing.append(marquee);
      sweep(event);
    } else if (cell) {
      painting = { on: !marked.has(cell.name) };
      setMark(cell, painting.on);
      showMarks();
    } else return;
    drawing.setPointerCapture?.(event.pointerId);
    event.preventDefault();
  });
  drawing.addEventListener("pointermove", (event) => {
    if (!painting) return;
    if (painting.sweeping) return sweep(event);
    const cell = cellAt(event);
    if (cell && marked.has(cell.name) !== painting.on) {
      setMark(cell, painting.on);
      showMarks();
    }
  });
  const stopPainting = () => {
    painting = null;
    marquee.remove();
  };
  drawing.addEventListener("pointerup", stopPainting);
  drawing.addEventListener("pointercancel", stopPainting);
  apply.addEventListener("click", () => {
    if (!last || !marked.size) return;
    const now = last.cells.filter((c) => c.in && !marked.has(c.name)).map((c) => c.name);
    const added = last.cells.filter((c) => !c.in && marked.has(c.name)).map((c) => c.name);
    undo = { cells: cells.value, turned: turned.value, extra: extra.value, marked: [...marked] };
    cells.value = [...now, ...added].join(" ");
    turned.value = "";
    extra.value = "";
    marked.clear();
    showMarks();
    again();
  });
  clear.addEventListener("click", () => {
    marked.clear();
    showMarks();
  });
  document.addEventListener("braid-error", ({ detail }) => {
    if (!undo || !holder.isConnected) return;
    cells.value = undo.cells;
    turned.value = undo.turned;
    extra.value = undo.extra;
    for (const name of undo.marked) marked.add(name);
    undo = null;
    showMarks();
    help.textContent = `Those cells can't change together: ${detail}`;
  });

  // The moves made so far, the shown being as far as the drawing has got:
  // a move made is drawn going, its bobbin along its line.
  let made = 0;
  let shownAt = 0;
  let playing = false;
  // How many moves a round of the shape drawn has: none, nothing to step.
  let moveCount = 0;
  // Greyed where they would do nothing: back at the start, everything with
  // no moves.  On, it goes round after round, and never comes to an end.
  const enabled = () => {
    first.disabled = back.disabled = !moveCount || (made === 0 && !playing);
    forward.disabled = play.disabled = !moveCount;
  };
  enabled();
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
    // A frame's time is when it began, which can be before the click that
    // asked for it: never a step back.
    const seconds = Math.max(0, Math.min((now - before) / 1000, MOVE_SECONDS));
    before = now;
    if (playing) made = Math.max(made, Math.floor(shownAt) + 1);
    const step = seconds / MOVE_SECONDS;
    shownAt = shownAt < made ? Math.min(made, shownAt + step) : Math.max(made, shownAt - step);
    if (beads) beads(shownAt);
    enabled();
    if (playing || shownAt !== made) ask();
  }
  const go = (to) => {
    playing = false;
    play.textContent = "▶ Play";
    made = Math.max(0, to);
    before = performance.now();
    enabled();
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

  // A turn by so many degrees, or a mirror whose axis is at so many from
  // across, as braidpy names them.
  const symmetryName = (symmetry) => {
    const [kind, degrees] = symmetry.split(" ");
    return kind === "turn" ? `Turn ${degrees}°` : `Mirror at ${degrees}°`;
  };
  const showSymmetries = (shape) => {
    for (const symmetry of [...chosen]) if (!shape.symmetries.includes(symmetry)) chosen.delete(symmetry);
    const say = document.createElement("span");
    say.className = "step";
    say.textContent = "Keep it symmetric:";
    symmetries.replaceChildren(say);
    for (const symmetry of shape.symmetries) {
      const chip = button(
        symmetryName(symmetry),
        "Mark each cell with its image by this symmetry, about the shape's centre, and by those chosen with it",
      );
      // About this shape's centre, a symmetry may take no cell onto
      // another of the grid's: a quarter turn of an oblong.
      chip.disabled = !shape.cells.some((c) => c.images?.[symmetry]);
      if (chip.disabled) {
        chosen.delete(symmetry);
        chip.title = "About this shape's centre, it takes no cell onto another of the grid";
      }
      chip.setAttribute("aria-pressed", String(chosen.has(symmetry)));
      chip.addEventListener("click", () => {
        if (chosen.has(symmetry)) chosen.delete(symmetry);
        else chosen.add(symmetry);
        chip.setAttribute("aria-pressed", String(chosen.has(symmetry)));
        showAxes();
      });
      symmetries.append(chip);
    }
  };

  function draw(shape) {
    last = shape;
    onStand.disabled = !shape.stand;
    showSymmetries(shape);
    // Every space as large, as far as the most bobbins a space holds in a
    // round reach along its rim, unseen: the bobbins say how many it has.
    const radius = ((mostInSpace(shape) - 1) / 2) * BEAD_GAP + BEAD;
    drawing.replaceChildren();
    byCell.clear();
    // The cells beside the shape too, to be added by a click.
    const shown = shape.cells.flatMap((c) => c.points);
    const xs = [...shape.outline, ...shown].map(([x]) => x);
    const ys = [...shape.outline, ...shown].map(([, y]) => y);
    const [left, right] = [Math.min(...xs) - SHAPE_MARGIN, Math.max(...xs) + SHAPE_MARGIN];
    const [low, high] = [Math.min(...ys) - SHAPE_MARGIN, Math.max(...ys) + SHAPE_MARGIN];
    framed = [left, -high, right - left, high - low];
    drawing.setAttribute("viewBox", framed.join(" "));
    // Made: what was marked is done.
    undo = null;
    for (const name of [...marked]) if (!shape.cells.some((c) => c.name === name)) marked.delete(name);
    // A cell that can't change alone, the cells then meeting at a point
    // only, is marked all the same, to change with another.
    for (const cell of shape.cells) {
      const area = svg("polygon", {
        points: cell.points.map((p) => flip(p).join(",")).join(" "),
        fill: cell.in ? "currentColor" : "transparent",
        "fill-opacity": cell.in ? (cell.clickable ? CELL_OPACITY : FIXED_CELL_OPACITY) : 0,
        stroke: "currentColor",
        "stroke-opacity": cell.in ? CELL_OPACITY : OUTLINE_OPACITY,
        "stroke-width": cell.in ? RIM_WIDTH / 2 : 0,
      });
      const title = svg("title");
      if (cell.clickable) {
        title.textContent = cell.in ? "Click to mark this cell, to take it off" : "Click to mark this cell, to add it";
      } else {
        title.textContent = cell.in
          ? "This cell can't be taken off alone: mark it with another"
          : "This cell can't be added alone: mark it with another";
      }
      area.append(title);
      area.dataset.name = cell.name;
      area.classList.add("shape-cell");
      area.style.cursor = "pointer";
      // The middle of the cell, for a rectangle to hold.
      const here = cell.points.map(flip);
      area._middle = [
        here.reduce((sum, [x]) => sum + x, 0) / here.length,
        here.reduce((sum, [, y]) => sum + y, 0) / here.length,
      ];
      byCell.set(area, cell);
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
    drawing.append(axes);
    showAxes();
    // Each space's colour and track, those of the line leaving it.
    const turning = {};
    const trackFrom = {};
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
      const color = shape.track_colors[line.track - 1];
      const [a, b] = segments[i];
      turning[line.source] = color;
      trackFrom[line.source] = line.track;
      // Not clicked: a click goes through to the cell beneath.
      const group = svg("g", { "pointer-events": "none" });
      group.append(svg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: color, "stroke-width": TRACK_WIDTH }));
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (length > 0) {
        const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
        const at = (t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
        let best = at(0.5);
        for (const t of shares()) {
          if (clearance(kept, at(t)) > clearance(kept, best)) best = at(t);
        }
        kept.push({ at: best, r: ARROW / 2 });
        group.append(
          svg("polygon", {
            points: lineArrow(best, [ux, uy])
              .map((p) => p.join(","))
              .join(" "),
            fill: color,
          }),
        );
      }
      drawing.append(group);
    }
    // The cells beside the shape, that a click marks to add, over the
    // tracks, which would hide them: their rims only, a click going through
    // to the cell; dashed, one that can't be added alone.
    for (const cell of shape.cells.filter((c) => !c.in)) {
      drawing.append(
        svg("polygon", {
          points: cell.points.map((p) => flip(p).join(",")).join(" "),
          fill: "none",
          stroke: "currentColor",
          "stroke-opacity": OUTLINE_OPACITY,
          "stroke-width": BESIDE_WIDTH_PX,
          "stroke-dasharray": cell.clickable ? "none" : `${ALONE_DASH_PX}`,
          "vector-effect": "non-scaling-stroke",
          "pointer-events": "none",
        }),
      );
    }
    shape.spaces.forEach((point, k) => {
      const [x, y] = flip(point);
      const strands = shape.counts[k];
      const group = svg("g", { "pointer-events": "none" });
      const title = svg("title");
      title.textContent = `Space ${k + 1}: ${strands} strand${strands === 1 ? "" : "s"}`;
      group.append(title);
      // Outside the figure, beyond the space's turn and its arrow.
      const way = turnWithArrow(shape, k);
      const out = way?.away ?? [0, 1];
      const shift = (way ? way.arrow : radius) + NUMBER_OUT;
      const [nx, ny] = [x + out[0] * shift, y + out[1] * shift];
      const number = svg("text", {
        x: nx,
        y: ny,
        "font-size": NUMBER_SIZE,
        "text-anchor": "middle",
        "dominant-baseline": "central",
        fill: "currentColor",
      });
      number.textContent = String(k + 1);
      group.append(number);
      drawing.append(group);
    });
    // Over the spaces, the way each track turns there, as the cover of
    // Claudia Wollny's book draws it: a curved arrow round the space,
    // outside the turn, from the line coming in to the line going out.
    shape.spaces.forEach((point, k) => {
      const way = turnWithArrow(shape, k);
      if (!way) return;
      const color = turning[k + 1];
      // The turn itself, part of the track, in its colour: the bobbins wait
      // on it.
      const steps = Array.from({ length: TURN_STEPS + 1 }, (_, i) => way.at(i / TURN_STEPS));
      drawing.append(
        svg("polyline", {
          points: steps.map((p) => p.join(",")).join(" "),
          fill: "none",
          stroke: color,
          "stroke-width": TRACK_WIDTH,
          "pointer-events": "none",
        }),
      );
      // The arc stops where the head starts, the head on round to its tip.
      const { arc, head } = turnArrow(way.cx, way.cy, way.arrow, way.awayAngle, way.sweep);
      const along = arc.map((p) => p.join(",")).join(" ");
      // A click on it turns its track the other way.
      const track = trackFrom[k + 1];
      const group = svg("g", { "fill-opacity": TURN_OPACITY, "stroke-opacity": TURN_OPACITY });
      group.style.cursor = "pointer";
      const title = svg("title");
      title.textContent = `Click to turn track ${track} the other way`;
      group.addEventListener("click", () => toggle(track));
      group.append(
        title,
        svg("polyline", {
          points: along,
          fill: "none",
          stroke: "transparent",
          "stroke-width": TURN_CLICK_WIDTH,
        }),
        svg("polyline", {
          points: along,
          fill: "none",
          stroke: color,
          "stroke-width": TURN_WIDTH,
          "stroke-linecap": "round",
        }),
        svg("polygon", {
          points: head.map((p) => p.join(",")).join(" "),
          fill: color,
        }),
      );
      drawing.append(group);
    });
    beads = beadsOn(
      shape,
      drawing,
      radius,
      (text) => (reading.textContent = text),
      (space) => give(space, false),
      (space) => give(space, true),
    );
    beads(shownAt);
    moveCount = shape.lines.length;
    enabled();
    help.textContent = `${shape.tracks} track${shape.tracks === 1 ? "" : "s"}, ${shape.spaces.length} spaces, ${shape.counts.reduce((a, b) => a + b, 0)} strands.`;
    showMarks();
  }

  document.addEventListener("braid-laid", ({ detail }) => {
    if (detail?.ashley_shape && holder.isConnected) draw(detail.ashley_shape);
  });
  // The bobbins are in the braid's colors: drawn again when one is chosen.
  onChosen(() => holder.isConnected && beads && beads(shownAt));
  // Drawn as soon as braidpy has the shape, before the yarns are laid.
  document.addEventListener("braid-shape", ({ detail }) => {
    if (detail && holder.isConnected) draw(detail);
  });
}
