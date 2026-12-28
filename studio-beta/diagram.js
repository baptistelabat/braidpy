// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

import { PALETTE, strandColor } from "./colours.js?v=3d3243eb03";
import { catalog } from "./fields.js?v=3d3243eb03";
import { helpButton } from "./page.js?v=3d3243eb03";
import { parseBand, parseSteps, writeBand, writeSteps } from "./word.js?v=3d3243eb03";
import { rewrite } from "./workers.js?v=3d3243eb03";

// A braid word drawn as it is typed, before it is made: flat, round a
// ring, or in band letters.

// A ring word reads the strands round a circle, as on a marudai: past the
// braid word's crossings, n crosses the last strand and the first, across
// the seam, and n + 1 turns every strand one place round.
const WORD_HINTS = {
  row: ["Braid word", "Signed generators — 1 -2 — or s1 s2^-1, or letters, aB."],
  ring: [
    "Ring word",
    "As a braid word, round a ring of n strands: n crosses the last strand and the first, across the seam; n + 1 turns every strand one place round. Drawn on a cylinder cut at the seam.",
  ],
  band: [
    "Band word",
    "Band letters: 4:1 crosses strands 4 and 1, behind those between, the strand from 1 in front; 1:4 the other way. Drawn a letter a row.",
  ],
};

// How the drawing's grid is clicked, behind the "?" by its title.
const GRID_HELP = [
  "A row for each step of the word, its σs in front of it, and a column between each two neighbouring strands; round a ring, one more across the seam, half at each edge.",
  "Click a cell to cross its two strands there; again, to cross them the other way; again, for no crossing. The word follows.",
  "The empty rows at the top and the bottom add a crossing before the first and after the last.",
  "A row may hold several crossings made at once, none sharing a strand, written in parentheses: (1 3) -2.",
  "In band letters, a row holds one letter: drag from one cell to another to cross the strands at either end.",
];

// The drawing's sizes, in the page's pixels.  Rows and columns no smaller
// than can be read, and clicked: a long word, or many strands, scrolls
// rather than shrinks.
const ROW_MIN = 18;
const ROW_MAX = 28;
// The height rows share before they shrink to ROW_MIN.
const ROWS_HEIGHT = 360;
const COLUMN_MIN = 14;
const COLUMN_MAX = 44;
// Space each side of the grid, past its labels, and between a row's σs
// and the grid.
const MARGIN = 12;

// The dotted lines that set parts of a word apart, as the documentation's
// figures draw them (scripts/gen_docs_figures.py): dash and gap, in pixels.
const DIVIDER_DASH = [2, 3];
const LABEL_SPACE = 8;
const LABEL_FONT = "12px system-ui, sans-serif";

// σᵢ, or σᵢ⁻¹, as a row's label writes it.
const named = (g) => `σ${Math.abs(g)}${g < 0 ? "⁻¹" : ""}`;

// What a braid word may be rewritten as, in place, a button each
// (braidpy.apps.web.rewritten): its name and what it does; braidpy says
// the layouts of word each is offered for (Word.rewrites, in the catalog).
const REWRITES = [
  ["mirror", "Mirror", "Its mirror image across its length: the word read backwards, each crossing the other way"],
  ["flip", "Flip", "Its mirror image across its width: the strands taken right to left"],
  ["turn", "Turn around", "Turned half a turn about its length, seen from behind: σᵢ becomes σₙ₋ᵢ, the same braid once closed"],
  ["handles", "No handles", "Its handles taken away (Dehornoy's reduction): the same braid"],
  ["normal", "Normal form", "Written in its left normal form: the same braid"],
  ["bundles", "Show the bundles", "A braid whose strands lie together as bundles, written start · cable · start⁻¹, the same braid: in the stretch cable the bundles lie side by side"],
  ["tube", "Show one tube", "A braid that keeps round curves, written c · y · c⁻¹, the same braid: a round curve is drawn round the strands of one tube, in the stretch y; again, the next tube, until every tube is shown"],
  ["pure", "Repeat until pure", "Written out as many times as it takes for every strand to come home, the repeats kept"],
  ["unit", "Smallest repeating unit", "Cut to the unit it repeats, repeated as many times more: the same braid"],
];

// How much of its colour a strand outside a tube keeps, to leave the tube
// standing out and the rest still to be followed.
const TUBE_OUTSIDE_ALPHA = 0.3;

// The normal form of the braid last described (braidpy.apps.web), its word and
// where its half twists and permutation braids begin: lines are drawn between
// them while the word typed is that word.
let normal = null;
let redraw = null;
const tokens = (text) => text.trim().split(/\s+/).join(" ");
// The word typed as many times as the braid is made.
const repeatCount = () => Math.max(1, Number(document.querySelector("[name=repeat]")?.value) || 1);
const repeated = (text) => Array(repeatCount()).fill(tokens(text)).join(" ");
export function showNormalForm(garside) {
  normal = garside?.word
    ? {
        word: garside.word,
        marks: Object.assign([...garside.marks], {
          deltas: Math.abs(garside.half_twists),
          // Each part named in the margin: the half twists, then the
          // permutation braids A1, A2…
          names: [
            ...Array(Math.abs(garside.half_twists)).fill(garside.half_twists < 0 ? "Δ⁻¹" : "Δ"),
            ...Array(garside.marks.length - Math.abs(garside.half_twists)).keys().map((k) => `A${k + 1}`),
          ],
        }),
      }
    : null;
  if (redraw) redraw();
}

// The strands of the braid last described that run together as a tube
// (braidpy.round_curves.RoundCurve.tube), by the place each starts at from 0,
// and the word that braid is made of: shown in the diagram while the word
// typed, repeated as it is, is that word.
let tube = null;
export function showTube(strands, word) {
  tube = strands ? { strands: new Set(strands.map((strand) => strand - 1)), word } : null;
  if (redraw) redraw();
}

// A word written to show its tube (braidpy.apps.web.tube_section): where the
// curve is round in it, drawn while the word typed is that word, once.
let section = null;
export function showTubeSection(found) {
  section = found
    ? {
        word: found.word,
        rows: found.rows,
        first: found.first,
        last: found.last,
        strands: new Set(found.strands ?? []),
        number: found.number,
        of: found.of,
        sizes: found.sizes,
      }
    : null;
  if (redraw) redraw();
}

export function attachDiagram(holder) {
  const wordField = holder.querySelector("[name=word]");
  const strandsField = holder.querySelector("[name=n_strands]");
  const layoutField = holder.querySelector("[name=layout]");
  const wordLabel = wordField.closest("label");
  // The strands of the tube the word was last written to show, if the word
  // typed is that word: the next tube is shown after it.
  const tubeShown = () =>
    section && section.sizes === undefined && tokens(wordField.value) === section.word
      ? [...section.strands]
      : null;
  const titled = () => {
    const [title, hint] = WORD_HINTS[layoutField.value] || WORD_HINTS.row;
    // Only the name's words: its help's "?" (fields.js) stays beside it.
    wordLabel.querySelector("span").firstChild.data = title;
    wordLabel.querySelector("small").textContent = hint;
  };
  // Another layout chosen, the word is written in it, the same braid
  // (braidpy.apps.web.rewritten): asked of braidpy with the word as it is
  // written now, and the form filled again with what comes back. An empty
  // word is only read in the layout chosen.
  let layoutNow = layoutField.value;
  layoutField.addEventListener(
    "change",
    (event) => {
      const chosen = layoutField.value;
      if (!wordField.value.trim() || chosen === layoutNow) {
        layoutNow = chosen;
        return;
      }
      event.stopImmediatePropagation();
      layoutField.value = layoutNow;
      rewrite(chosen);
    },
    { capture: true },
  );
  layoutField.addEventListener("change", () => {
    titled();
    draw();
  });
  document.addEventListener("strand-colours", () => draw());
  titled();
  const figure = document.createElement("div");
  figure.className = "diagram";
  // However long the word, rows stay readable: the drawing scrolls.
  const scroller = document.createElement("div");
  scroller.className = "diagram-scroll";
  const canvas = document.createElement("canvas");
  scroller.append(canvas);
  const caption = document.createElement("small");
  // Its title, as a field's name, and how its grid is clicked behind a "?".
  const title = document.createElement("span");
  title.className = "diagram-title";
  title.textContent = "Braid diagram";
  const help = document.createElement("ul");
  help.className = "hint shape-actions";
  for (const line of GRID_HELP) {
    const item = document.createElement("li");
    item.textContent = line;
    help.append(item);
  }
  title.append(helpButton(help, "How the diagram is clicked"));
  figure.append(title, help, scroller, caption);
  wordField.closest("label").after(figure);
  // The word rewritten in place, as braidpy rewrites it, and made again,
  // in its own layout.
  const rewrites = document.createElement("div");
  rewrites.className = "examples word-rewrites";
  const offered = [];
  for (const [how, text, title] of REWRITES) {
    const layouts = catalog?.word?.rewrites?.[how] ?? [];
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.title = title;
    button.addEventListener("click", () => rewrite(how, how === "tube" ? tubeShown() : null));
    rewrites.append(button);
    offered.push([button, layouts]);
  }
  figure.after(rewrites);
  // Each button for the words it rewrites, as braidpy says.
  const showRewrites = () => {
    for (const [button, layouts] of offered) button.hidden = !layouts.includes(layoutField.value);
    rewrites.hidden = offered.every(([button]) => button.hidden);
  };
  layoutField.addEventListener("change", showRewrites);
  showRewrites();
  // The grid as last drawn, and the cell under the pointer.
  let grid = null;
  let hover = null;
  // What the word typed is known to be, as the normal form of the braid, or
  // written to show its tube, or whose strands run as a tube: drawn only while
  // the word is the very one.
  const shown = () => {
    if (layoutField.value !== "row") return null;
    const typed = tokens(wordField.value);
    if (section && typed === section.word) {
      const [start, end] = section.rows;
      const total = section.word.split(" ").length;
      // The parts with crossings: c, then y where a curve is round, then c⁻¹;
      // or start, then the cable, where the bundles lie together, then start⁻¹.
      const bundles = section.sizes !== undefined;
      const names = bundles ? ["start", "cable", "start⁻¹"] : ["c", "y", "c⁻¹"];
      const parts = [[0, start, names[0]], [start, end, names[1]], [end, total, names[2]]].filter(([a, b]) => b > a);
      return {
        marks: [],
        parts,
        strands: bundles ? null : section.strands,
        rings: bundles ? [] : [start, end].map((row) => [row, section.first, section.last]),
        said: bundles
          ? `The braid is start · cable · start⁻¹: in cable its bundles, of ${section.sizes.join(" ")} strands, lie side by side`
          : `Tube ${section.number} of ${section.of}: strands ${[...section.strands].map((k) => k + 1).join(" ")}. The braid is c · y · c⁻¹: the curve is round in y`,
      };
    }
    if (normal && typed === normal.word) return { marks: normal.marks, strands: tubeNow() };
    return { marks: [], strands: tubeNow() };
  };
  // The strands of the braid described that run as a tube, while the word
  // typed, repeated as it is, is that braid's.
  const tubeNow = () => (tube && repeated(wordField.value) === tube.word ? tube.strands : null);
  const draw = () => {
    const shownNow = shown();
    grid = drawDiagram(
      canvas,
      caption,
      wordField.value,
      Number(strandsField.value),
      layoutField.value,
      hover,
      shownNow?.marks ?? [],
      shownNow?.strands ?? null,
      shownNow?.rings ?? [],
      shownNow?.parts ?? [],
    );
    if (shownNow?.said) caption.textContent = shownNow.said;
  };
  redraw = () => draw();
  const cellAt = (event) => grid && grid.cellAt(event.offsetX, event.offsetY);
  // In band letters, the cell a drag started from: the letter crosses the
  // strands at either end of the cells dragged across.
  let pressed = null;
  canvas.addEventListener("pointerdown", (event) => {
    pressed = grid?.band ? cellAt(event) : null;
  });
  canvas.addEventListener("pointermove", (event) => {
    const cell = cellAt(event);
    const from = event.buttons && pressed?.row === cell?.row ? pressed.gap : cell?.gap;
    if (cell?.row === hover?.row && cell?.gap === hover?.gap && from === hover?.from) return;
    hover = cell && { ...cell, from };
    draw();
  });
  canvas.addEventListener("pointerleave", () => {
    hover = null;
    pressed = null;
    draw();
  });
  // A cell clicked: σᵢ there, then σᵢ⁻¹, then nothing; the word follows.
  canvas.addEventListener("click", (event) => {
    let cell = cellAt(event);
    const from = pressed;
    pressed = null;
    if (!cell) return;
    if (grid.band) {
      clickBand(cell, from?.row === cell.row ? from.gap : cell.gap);
      return;
    }
    const { rows, n, ring } = grid;
    const changed = rows.map((row) => [...row]);
    if (cell.row === changed.length) changed.push([]);
    // The empty row above the first: a crossing before it.
    if (cell.row < 0) {
      changed.unshift([]);
      cell = { ...cell, row: 0 };
    }
    const row = changed[cell.row];
    if (ring && row.some((g) => Math.abs(g) === n + 1)) {
      caption.textContent = "A turn moves every strand: its row takes no crossing.";
      return;
    }
    const at = row.findIndex((g) => Math.abs(g) === cell.gap);
    if (at >= 0 && row[at] > 0) row[at] = -cell.gap;
    else if (at >= 0) row.splice(at, 1);
    else {
      const other = row.find((g) => grid.sharing(Math.abs(g), cell.gap));
      if (other) {
        caption.textContent = `σ${cell.gap} would share a strand with σ${Math.abs(other)}: put it in another row.`;
        return;
      }
      row.push(cell.gap);
      row.sort((x, y) => Math.abs(x) - Math.abs(y));
    }
    wordField.value = writeSteps(
      changed.filter((step) => step.length).map((step) => (step.length === 1 ? step[0] : step)),
    );
    wordField.dispatchEvent(new Event("input", { bubbles: true }));
  });
  // In band letters: a cell between neighbours crosses them, a drag the
  // strands at either end; the letter clicked again crosses them the other
  // way, and again, is taken out.
  const clickBand = (clicked, from) => {
    let cell = clicked;
    const letters = grid.rows.map((letter) => [...letter]);
    if (cell.row === letters.length) letters.push(null);
    // The empty row above the first: a letter before it.
    if (cell.row < 0) {
      letters.unshift(null);
      cell = { ...cell, row: 0 };
    }
    const letter = letters[cell.row];
    const [low, high] = [Math.min(from, cell.gap), Math.max(from, cell.gap) + 1];
    const spans = letter && Math.min(...letter) === low && Math.max(...letter) === high;
    if (spans && from === cell.gap) {
      letters[cell.row] = letter[0] > letter[1] ? [letter[1], letter[0]] : null;
    } else {
      letters[cell.row] = [high, low];
    }
    wordField.value = writeBand(letters.filter(Boolean));
    wordField.dispatchEvent(new Event("input", { bubbles: true }));
  };
  wordField.addEventListener("input", draw);
  strandsField.addEventListener("input", draw);
  new ResizeObserver(() => {
    if (!canvas.isConnected) return;
    draw();
  }).observe(figure);
  draw();
}

// The word drawn, a row per step, on a grid of cells, a column between each
// two neighbouring strands (and, round a ring, one across the seam): what
// it takes to click one, or null when the word cannot be read.  In band
// letters, a row per letter, [first, second].
export function drawDiagram(canvas, caption, text, strands, layout = "row", hover = null, marks = [], tube = null, rings = [], parts = []) {
  const ring = layout === "ring";
  const band = layout === "band";
  let rows;
  try {
    rows = band
      ? parseBand(text)
      : parseSteps(text).map((step) => (Array.isArray(step) ? step : [step]));
    caption.textContent = "";
  } catch (error) {
    caption.textContent = error.message;
    canvas.hidden = true;
    return null;
  }
  const word = rows.flat();
  const given = Number.isFinite(strands) && strands > 0 ? strands : 0;
  const top = word.length ? Math.max(...word.map(Math.abs)) : 1;
  // Round a ring, n + 1 is the greatest move there is: a turn.  A band
  // letter names its strands.
  const needed = band ? top : ring ? top - 1 : top + 1;
  const n = Math.max(needed, given || (ring ? top : needed), 2);
  // Two crossings sharing a strand, one gap beside the other or the same.
  const sharing = (a, b) => {
    const apart = Math.abs(a - b);
    return apart <= 1 || (ring && apart === n - 1);
  };
  for (const row of band ? [] : rows) {
    if (row.length < 2) continue;
    if (ring && row.some((g) => Math.abs(g) === n + 1)) {
      caption.textContent = "A turn moves every strand: it is made on its own.";
      canvas.hidden = true;
      return null;
    }
    for (const [k, a] of row.entries()) {
      const b = row.slice(k + 1).find((other) => sharing(Math.abs(a), Math.abs(other)));
      if (b) {
        caption.textContent = `${named(a)} and ${named(b)} share a strand: they cannot cross at once.`;
        canvas.hidden = true;
        return null;
      }
    }
  }
  canvas.hidden = false;
  if (given && n > given) {
    caption.textContent = band
      ? `Band letters go up to strand ${needed}: drawn with ${n}.`
      : ring
        ? `On a ring of ${given} strands, moves go up to ${given + 1}: drawn with ${n}.`
        : `σ${needed - 1} needs ${needed} strands: drawn with ${n}.`;
  }
  const ctx = canvas.getContext("2d");
  // Each row's σs, in front of it.
  const labels = rows.map((row) => (band ? writeBand([row]) : row.map(named).join(" ")));
  ctx.font = LABEL_FONT;
  const labelRoom = Math.max(0, ...labels.map((label) => ctx.measureText(label).width)) + LABEL_SPACE;
  // A row more each end, empty, to put a crossing in before the first and
  // after the last: the steps are drawn from the second row.
  const shown = rows.length + 2;
  const room = canvas.parentElement.clientWidth;
  const row = Math.max(ROW_MIN, Math.min(ROW_MAX, ROWS_HEIGHT / shown));
  const height = row * (shown + 1);
  const across = ring ? n : n - 1;
  // The grid in the middle, whatever its labels: a click does not move it.
  const aside = labelRoom + MARGIN;
  const width = Math.max(room, 2 * aside + COLUMN_MIN * across);
  const ratio = Math.min(window.devicePixelRatio || 1, 2);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  // A ring is drawn on a cylinder cut at its seam: half a column each side,
  // where a strand leaving one edge comes back at the other.
  const column = Math.min(COLUMN_MAX, (width - 2 * aside) / Math.max(across, 1));
  const gridLeft = (width - column * across) / 2;
  const left = gridLeft + (ring ? column / 2 : 0);
  const X = (slot) => left + slot * column;
  const Y = (k) => row / 2 + k * row;
  const lineWidth = Math.max(1.5, Math.min(3, column / 8));
  const style = getComputedStyle(canvas);
  const background = style.backgroundColor;
  // The grid: a cell between each two neighbouring slots, row by row; round
  // a ring, the seam's is half at each edge.
  ctx.save();
  ctx.beginPath();
  ctx.rect(gridLeft, 0, column * across, height);
  ctx.clip();
  ctx.strokeStyle = style.borderTopColor;
  ctx.fillStyle = style.borderTopColor;
  ctx.lineWidth = 1;
  for (let k = 0; k < shown; k++) {
    for (let gap = 1; gap <= across; gap++) {
      const at = ring && gap === n ? [n - 1, -1] : [gap - 1];
      for (const slot of at) {
        const from = hover?.from ?? hover?.gap;
        const lit =
          hover && hover.row === k - 1 && gap >= Math.min(from, hover.gap) && gap <= Math.max(from, hover.gap);
        ctx.globalAlpha = lit ? 0.5 : 0.25;
        if (lit) ctx.fillRect(X(slot), Y(k), column, row);
        ctx.strokeRect(X(slot) + 0.5, Y(k) + 0.5, column - 1, row - 1);
      }
    }
  }
  ctx.restore();
  ctx.font = LABEL_FONT;
  ctx.fillStyle = style.color;
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  labels.forEach((label, k) => ctx.fillText(label, gridLeft - LABEL_SPACE, Y(k + 1) + row / 2));
  // Which strand is in each slot, row by row.
  let order = [...Array(n).keys()];
  ctx.lineCap = "round";
  if (ring) {
    ctx.save();
    ctx.setLineDash([3, 4]);
    ctx.strokeStyle = style.borderTopColor;
    ctx.lineWidth = 1;
    for (const x of [X(-0.5), X(n - 0.5)]) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, height);
      ctx.stroke();
    }
    ctx.restore();
    ctx.beginPath();
    ctx.rect(X(-0.5), 0, X(n - 0.5) - X(-0.5), height);
    ctx.clip();
  }
  // From one slot to another, a row down.  Round a ring, slot n is slot 0
  // seen past the right-hand edge, and slot -1 the last past the left: what
  // goes off one edge comes back in at the other.
  const stroke = (strand, from, to, y, wide) => {
    const shifts = [0];
    if (ring && Math.max(from, to) >= n) shifts.push(n);
    if (ring && Math.min(from, to) < 0) shifts.push(-n);
    for (const shift of shifts) {
      const a = X(from - shift);
      const b = X(to - shift);
      ctx.beginPath();
      ctx.moveTo(a, y);
      ctx.bezierCurveTo(a, y + row / 2, b, y + row / 2, b, y + row);
      ctx.strokeStyle = wide
        ? background
        : strandColor(strand, PALETTE[strand % PALETTE.length]);
      ctx.globalAlpha = !wide && tube && !tube.has(strand) ? TUBE_OUTSIDE_ALPHA : 1;
      ctx.lineWidth = wide ? lineWidth * 3.5 : lineWidth;
      // The gap round a strand in front ends flat, at its own row: round,
      // it would rub out the end of the strand coming down into it.
      ctx.lineCap = wide ? "butt" : "round";
      ctx.stroke();
      ctx.globalAlpha = 1;
    }
  };
  [[], ...rows, []].forEach((step, k) => {
    const y = Y(k);
    if (band && step.length) {
      // a_ts, σ_{t-1} ⋯ σ_{s+1} σ_s σ_{s+1}⁻¹ ⋯ σ_{t-1}⁻¹: the strands in
      // slots s and t swap, the one from s in front as in σ_s (its inverse,
      // the one from t), both behind the strands between, which go
      // straight on.
      const [s, t] = [Math.min(...step) - 1, Math.max(...step) - 1];
      const [under, over] = step[0] > step[1] ? [t, s] : [s, t];
      for (let slot = 0; slot < n; slot++) {
        if (slot < s || slot > t) stroke(order[slot], slot, slot, y);
      }
      stroke(order[under], under, under === s ? t : s, y);
      stroke(order[over], over, over === s ? t : s, y, true);
      stroke(order[over], over, over === s ? t : s, y);
      for (let slot = s + 1; slot < t; slot++) {
        stroke(order[slot], slot, slot, y, true);
        stroke(order[slot], slot, slot, y);
      }
      [order[s], order[t]] = [order[t], order[s]];
      return;
    }
    if (ring && step.length === 1 && Math.abs(step[0]) === n + 1) {
      // A turn: every strand one place round, passing nobody.
      const way = step[0] > 0 ? 1 : -1;
      for (let slot = 0; slot < n; slot++) stroke(order[slot], slot, slot + way, y);
      order = way > 0 ? [order[n - 1], ...order.slice(0, -1)] : [...order.slice(1), order[0]];
      return;
    }
    // σᵢ: the strand in slot i - 1 passes over — outside, round a ring —
    // its inverse, under.  Round a ring, σₙ crosses the last slot and the
    // first, drawn as slot n.
    const crossed = new Set(step.flatMap((g) => [Math.abs(g) - 1, Math.abs(g) % n]));
    for (let slot = 0; slot < n; slot++) {
      if (!crossed.has(slot)) stroke(order[slot], slot, slot, y);
    }
    for (const g of step) {
      const i = Math.abs(g) - 1;
      const j = (i + 1) % n;
      const [under, over] = g > 0 ? [order[j], order[i]] : [order[i], order[j]];
      const [underWay, overWay] = g > 0 ? [[i + 1, i], [i, i + 1]] : [[i, i + 1], [i + 1, i]];
      stroke(under, ...underWay, y);
      stroke(over, ...overWay, y, true);
      stroke(over, ...overWay, y);
    }
    for (const g of step) {
      const i = Math.abs(g) - 1;
      const j = (i + 1) % n;
      [order[i], order[j]] = [order[j], order[i]];
    }
  });
  // Where the parts of a normal form begin, set apart by a line across the
  // grid, the half twists' (the first, "marks.deltas") heavier.
  if (marks.length) {
    ctx.save();
    ctx.strokeStyle = style.color;
    ctx.globalAlpha = 0.7;
    ctx.setLineDash(DIVIDER_DASH);
    marks.forEach((at, index) => {
      ctx.lineWidth = index < marks.deltas ? 2 : 1.25;
      ctx.beginPath();
      ctx.moveTo(gridLeft, Y(at + 1));
      ctx.lineTo(gridLeft + column * across, Y(at + 1));
      ctx.stroke();
    });
    // And named beside the grid, as the parts below are.
    if (marks.names) {
      ctx.font = `italic ${LABEL_FONT}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.globalAlpha = 1;
      marks.forEach((at, index) => {
        const next = index + 1 < marks.length ? marks[index + 1] : rows.length;
        ctx.fillText(marks.names[index], gridLeft + column * across + MARGIN, (Y(at + 1) + Y(next + 1)) / 2);
      });
    }
    ctx.restore();
  }
  // A curve round the strands of a tube, where the word has it round: an
  // ellipse across the places it goes round, at the line between two rows.
  if (rings.length) {
    ctx.save();
    ctx.strokeStyle = style.color;
    ctx.lineWidth = 2;
    for (const [at, first, last] of rings) {
      const left = X(first);
      const right = X(last);
      ctx.beginPath();
      ctx.ellipse((left + right) / 2, Y(at + 1), (right - left) / 2 + column * 0.45, row * 0.4, 0, 0, 2 * Math.PI);
      ctx.stroke();
    }
    ctx.restore();
  }
  // The parts a word is written in, each set apart by a line across the grid
  // and named in the margin: a braid written c · y · c⁻¹.
  if (parts.length) {
    ctx.save();
    ctx.strokeStyle = style.color;
    ctx.fillStyle = style.color;
    ctx.lineWidth = 1.5;
    ctx.setLineDash(DIVIDER_DASH);
    ctx.font = `italic ${LABEL_FONT}`;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    parts.forEach(([from, to, name], k) => {
      if (k > 0) {
        ctx.beginPath();
        ctx.moveTo(gridLeft, Y(from + 1));
        ctx.lineTo(gridLeft + column * across, Y(from + 1));
        ctx.stroke();
      }
      ctx.fillText(name, gridLeft + column * across + MARGIN, (Y(from + 1) + Y(to + 1)) / 2);
    });
    ctx.restore();
  }
  // The cell at a point of the drawing: its step, -1 for the empty row
  // above the first, and its gap, σ's index.
  const cellAt = (x, y) => {
    const k = Math.floor((y - row / 2) / row);
    if (k < 0 || k >= shown || x < gridLeft || x >= gridLeft + column * across) return null;
    const slot = (x - left) / column;
    const gap = ring && slot < 0 ? n : Math.min(Math.floor(slot), across - 1) + 1;
    return { row: k - 1, gap };
  };
  return { rows, n, ring, band, sharing, cellAt };
}
