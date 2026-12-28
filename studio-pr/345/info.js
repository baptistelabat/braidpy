// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The card over the braid: what is known of it, its words to copy or make
// again; its strands' colours; the other ways of making it, the braids
// nearest it, and notes — a tab each, folded to their names when not
// wanted.

import { drawDiagram } from "./diagram.js?v=ac84b13953";
import { catalog } from "./fields.js?v=ac84b13953";
import { englishText, tr } from "./i18n.js?v=ac84b13953";
import { $, round } from "./page.js?v=ac84b13953";
import { lastResult } from "./scene.js?v=ac84b13953";
import { widestAcross } from "./section.js?v=ac84b13953";
import { writeSpec } from "./spec.js?v=ac84b13953";
import { pending, submit, worker } from "./workers.js?v=ac84b13953";

// The card's tabs, each with the panel it shows: one shown at a time.
// The tab shown clicked again, or the fold, folds the card to its tabs and
// gives the view the room.
const TABS = ["tab-about", "tab-strands", "tab-more"];
function choose(chosen) {
  const board = $("board");
  const again = $(chosen).getAttribute("aria-selected") === "true";
  board.classList.toggle("folded", again && !board.classList.contains("folded"));
  if (again) return;
  board.classList.remove("folded");
  for (const tab of TABS) {
    $(tab).setAttribute("aria-selected", String(tab === chosen));
    $($(tab).getAttribute("aria-controls")).hidden = tab !== chosen;
  }
}
for (const tab of TABS) $(tab).addEventListener("click", () => choose(tab));
$("board-fold").addEventListener("click", () => $("board").classList.toggle("folded"));

// The braid the card describes, to describe again when its kind comes.
let described = null;
// The form changed since it was described: what was known of it is to be
// found again, each value "--" until it is.
let stale = false;
// A value to be found again, or worked out once the braid is made.
const PENDING = "--";

// What is known of a braid made — or, with ``facts``, of a word before
// its yarns are laid (braidpy.apps.web.facts), what needs them pending.
export function describe(result, seconds, facts = false) {
  if (result !== described?.result) stale = false;
  described = { result, seconds, facts };
  $("board").hidden = false;
  $("about").classList.toggle("stale", stale);
  $("about").classList.toggle("facts", facts);
  $("title").textContent = result.title;
  // Which braid this is: the word typed, not made yet, or the braid drawn
  // before the form changed; the braid drawn as asked says nothing.
  const which = facts
    ? "As typed, not made yet: press Braid"
    : stale
      ? "The braid drawn; the form has changed since"
      : "";
  $("which").textContent = which;
  $("which").hidden = !which;
  const info = result.info;
  // What the marudai's or the disk's hole must let through.
  const widest = facts ? null : widestAcross(result.strands, result.yarn_diameter);
  const rows = [
    ["Strands", info.n_strands],
    [
      // Every strand back where it started: after so many of its words, or
      // of its moves' cycles; so many made, and whether that is pure.
      "Pure after",
      info.repeated &&
        (info.pure_after === null
          ? `over 64 ${info.repeated}s`
          : times(info.pure_after, info.repeated)),
    ],
    ["Made", info.made && info.repeated && times(info.made, info.repeated)],
    ["Pure", info.pure === undefined ? undefined : info.pure ? "yes" : "no"],
    // Pure, and trivial with any one strand out, as the Borromean rings.
    ["Brunnian", info.brunnian === undefined ? undefined : info.brunnian ? "yes" : "no"],
    [
      // Every strand doing what its neighbour did a fraction of a period
      // before: one curve at even phases, which no period shorter than a
      // yarn per strand can hold (braidpy.one_track).
      "Uniform",
      info.uniform === undefined
        ? undefined
        : info.uniform
          ? `yes: period at least ${info.n_strands} yarns`
          : "no",
    ],
    [
      // Which of periodic, reducible or pseudo-Anosov it is
      // (Nielsen–Thurston); null when the search was too long.
      "Kind",
      facts
        ? PENDING
        : info.nielsen_thurston === undefined
        ? info.kind_later
          ? "working it out…"
          : undefined
        : info.nielsen_thurston === null
          ? "too much to tell"
          : info.nielsen_thurston,
    ],
    ["Should look", info.expected_shape && `${info.expected_shape} in cross-section`],
    ["Crossings", info.crossings],
    ["Exponent sum", info.exponent_sum],
    ["Permutation", info.permutation && info.permutation.join(" ")],
    // Braids side by side, on strands that never cross: a split braid.
    [
      "Splits",
      info.split &&
        `into ${info.split.length} parts that never cross: strands ${info.split
          .map((group) => group.join(" "))
          .join(" | ")}`,
    ],
    [
      "Normal form",
      info.garside &&
        `Δ^${info.garside.half_twists} and ${info.garside.factors} permutation braids`,
    ],
    // The normal form drawn, a row a crossing, its half twists and its
    // permutation braids each set apart by a line (braidpy.garside_canonical_form).
    ["Normal form drawn", info.garside?.word && true, { figure: () => normalFormFigure(info) }],
    ["Full twists", info.garside && info.garside.full_twists],
    // A reducible braid's strands that run together as a tube: a round curve
    // it keeps, in the braid read from where it is round (braidpy.round_curves).
    ["Round curve", info.round_curve && true, { figure: () => roundCurveFigure(info.round_curve) }],
    ["Read from", info.round_curve?.conjugate, { layout: "row" }],
    // Each strand of another braid made a bundle (braidpy.cabling): the
    // braid of the bundles, to make on its own, and what runs inside each.
    ["Cabled", info.cabled && cabledText(info.cabled)],
    ["Outer braid", info.cabled?.outer, { layout: "row", strands: info.cabled?.n }],
    // Its bundles together only read from another point of the braid: the
    // crossings to start after (braidpy.cabling.Cabling.start).
    ["Bundles together after", info.cabled?.start || undefined, { layout: "row" }],
    [
      "Inner braids",
      info.cabled && !info.cabled.laid ? info.cabled.inner.map((w) => w || "–").join(" | ") : undefined,
    ],
    ["Word", info.word, { layout: "row" }],
    ["Ring word", info.annular_word, { layout: "ring" }],
    [
      "Closest yarns",
      info.closest_approach === undefined
        ? undefined
        : `${info.closest_approach} for a yarn of ${round(result.yarn_diameter)}`,
    ],
    [
      "Widest across",
      facts ? PENDING : widest && `${round(widest.across)} (${widest.yarns.toFixed(1)} yarns)`,
    ],
    ["Computed in", seconds ? `${seconds.toFixed(1)} s` : undefined],
    ["", seconds === null ? "As laid — tightening…" : undefined],
  ];
  const list = $("info");
  list.replaceChildren();
  for (const [name, value, code] of rows) {
    if (value === undefined || value === null || value === "") continue;
    const term = document.createElement("dt");
    term.textContent = name;
    const detail = document.createElement("dd");
    if (code?.figure) {
      const { figure, draw } = code.figure();
      detail.append(figure);
      // Measured once it is on the page.
      requestAnimationFrame(draw);
    } else if (code) {
      const text = String(value);
      const element = document.createElement("code");
      element.textContent = text;
      element.title = text;
      detail.append(element);
      if (code.layout) detail.append(wordActions(text, code.layout, code.strands ?? info.n_strands));
    } else {
      detail.textContent = value;
    }
    if (stale) detail.replaceChildren(PENDING);
    list.append(term, detail);
  }
  const notes = $("notes");
  notes.replaceChildren(
    ...(result.notes ?? []).map((note) => {
      const item = document.createElement("li");
      item.textContent = note;
      return item;
    }),
  );
}

// The braid's kind, worked out after it was drawn (braidpy.apps.web.classify):
// the card described again with it.
export function showKind(kind) {
  // A word's facts are not the braid whose kind this is.
  if (!described || described.facts || !kind) return;
  Object.assign(described.result.info, kind);
  delete described.result.info.kind_later;
  describe(described.result, described.seconds);
}

// The form changed: each value shown "--" until the braid is described
// again.
export function markStale() {
  stale = true;
  if (described) describe(described.result, described.seconds, described.facts);
}

// The braid's kin (braidpy.apps.topology_catalog.for_page): every other way of
// making the same braid, and the braids nearest it, each a button to make
// it.  None: nothing known yet, nothing shown.
export function showKin(kin) {
  const box = $("kin");
  box.replaceChildren();
  if (!kin) return;
  const lists = [
    [
      "Also made as",
      kin.same,
      "The same braid, made another way: nothing measured here tells them apart",
    ],
    [
      "Nearest braids",
      kin.near,
      "Braids of the catalogs most like this one, by their topology — strands, loops, crossings, linking and Alexander polynomial — whatever way each is made",
    ],
  ];
  for (const [heading, methods, about] of lists) {
    if (!methods.length) continue;
    const title = document.createElement("h3");
    title.textContent = heading;
    title.title = about;
    const list = document.createElement("ul");
    for (const method of methods) {
      const item = document.createElement("li");
      const make = document.createElement("button");
      make.type = "button";
      make.className = "link";
      make.textContent = method.title;
      make.title = `Make it: ${method.title}`;
      make.addEventListener("click", () => {
        writeSpec(method.spec);
        submit();
      });
      const from = document.createElement("span");
      from.className = "muted";
      const source = catalog[method.source]?.title ?? method.source;
      from.textContent =
        method.distance === undefined ? ` ${source}` : ` ${source} · ${method.distance}`;
      if (method.distance !== undefined) from.title = "How unlike: 0 the same, up to 5";
      item.append(make, from);
      list.append(item);
    }
    box.append(title, list);
  }
}

// The braid made other ways (braidpy.making): its repeating unit as a
// kumihimo disk's moves, to make here; as a lace machine's punchcard and as
// a hexagonal machine's programme, to make here, copy or download; and,
// when asked, as a sinnet on Ashley's stand, which is searched for unless
// the braid was made as one (making.stand).  None:
// nothing shown.
export function showMaking(making) {
  const box = $("making");
  box.replaceChildren();
  if (!making || !making.lace) return;
  const title = document.createElement("h3");
  title.textContent = "Make it as…";
  title.title = "The same braid, made another way: each checked by reading the braid back off what makes it";
  const list = document.createElement("ul");
  const item = (...parts) => {
    const li = document.createElement("li");
    li.append(...parts);
    list.append(li);
    return li;
  };
  const muted = (text) => {
    const span = document.createElement("span");
    span.className = "muted";
    span.textContent = text;
    return span;
  };
  const link = (text, spec) => {
    const make = document.createElement("button");
    make.type = "button";
    make.className = "link";
    make.textContent = text;
    make.addEventListener("click", () => {
      writeSpec(spec);
      submit();
    });
    return make;
  };
  const small = (text, act) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "small";
    button.textContent = text;
    button.addEventListener("click", () => act(button));
    return button;
  };

  if (making.disk) {
    const moves = making.disk.moves.split(", ").length;
    item(
      link("Kumihimo disk", making.disk.spec),
      muted(` ${making.disk.spec.n_slots} slots, ${moves} moves a repeat `),
      small("Copy moves", (button) => copyText(making.disk.moves, button)),
    );
  }

  // A cable of bundles laid side by side: its outer braid, each bobbin
  // wound with its bundle's yarns together (braidpy.making._bundled).
  if (making.bundled) {
    const bundled = making.bundled;
    const moves = bundled.moves.split(", ").length;
    const yarns = bundled.yarns;
    const alike = yarns.every((k) => k === yarns[0]);
    item(
      link("Kumihimo disk, yarns wound together", bundled.spec),
      muted(
        alike
          ? ` ${yarns.length} bobbins, each wound with ${yarns[0]} yarns, ${moves} moves a repeat `
          : ` ${yarns.length} bobbins, wound with ${yarns.join(" ")} yarns, ${moves} moves a repeat `,
      ),
      small("Copy moves", (button) => copyText(bundled.moves, button)),
    );
  }

  // A braid made as a sinnet is that sinnet on the stand, not searched for.
  const stand = making.stand;
  if (stand) {
    const said = stand.counts ? ` this sinnet: spaces of ${stand.counts}, moves ${stand.moves}` : " this sinnet";
    item(link("Ashley's stand", stand), muted(said));
  }
  const sinnet = stand ? null : item(
    document.createTextNode("Ashley's stand "),
    small("Find a sinnet", (button) => {
      button.disabled = true;
      button.textContent = "Searching…";
      const asked = pending;
      const heard = ({ detail }) => {
        if (detail.id !== asked) return;
        document.removeEventListener("braid-sinnet", heard);
        const found = detail.sinnet;
        sinnet.replaceChildren();
        if (found?.spec) {
          sinnet.append(
            link("Ashley's stand", found.spec),
            muted(` a sinnet: spaces of ${found.spec.counts}, moves ${found.spec.moves}`),
          );
        } else if (found?.exact) {
          // No sinnet of the book's kind: the braid itself, one strand a space.
          const moves = found.exact.moves.split(", ").length;
          sinnet.append(
            link("Ashley's stand", found.exact),
            muted(` one strand a space, ${moves} moves a repeat: no sinnet of the book's kind makes it`),
          );
        } else {
          sinnet.append(muted("Ashley's stand: no sinnet found"));
        }
      };
      document.addEventListener("braid-sinnet", heard);
      worker.postMessage({ type: "sinnet", id: asked });
    }),
  );

  const lace = making.lace;
  const card =
    `Lace machine of ${lace.gears} gears; bobbins in notches ${lace.threading}.\n` +
    "Two lines a step, ● punched: the gears turning anticlockwise ↺, then clockwise ↻.\n" +
    lace.card +
    "\n";
  item(
    lace.spec ? link("Lace machine", lace.spec) : document.createTextNode("Lace machine"),
    muted(
      lace.tube
        ? ` ${lace.gears} gears, ${lace.steps} steps a repeat, made as a tube `
        : ` ${lace.gears} gears, ${lace.steps} steps a repeat `,
    ),
    small("Copy card", (button) => copyText(card, button)),
    small("Download", () => {
      const file = new Blob([card], { type: "text/plain" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(file);
      a.download = "lace-card.txt";
      a.click();
      URL.revokeObjectURL(a.href);
    }),
  );

  // A hexagonal machine with switches, its bobbins routed across the grid,
  // one to a gear (braidpy.making.hexagonal.routed_program): to make here,
  // copy or download.
  const hexagonal = making.hexagonal;
  if (hexagonal) {
    const program =
      `Hexagonal machine of ${hexagonal.gears} gears, with switches; bobbins at ${hexagonal.threading}.\n` +
      "A line a step: + a gear turning anticlockwise, - clockwise, . not; after |, each rotor, the same.\n" +
      hexagonal.program +
      "\n";
    item(
      link("Hexagonal machine", hexagonal.spec),
      muted(` ${hexagonal.gears} gears, ${hexagonal.steps} steps a repeat, a bobbin a gear `),
      small("Copy programme", (button) => copyText(program, button)),
      small("Download", () => {
        const file = new Blob([program], { type: "text/plain" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(file);
        a.download = "hexagonal-programme.txt";
        a.click();
        URL.revokeObjectURL(a.href);
      }),
    );
  }
  box.append(title, list);
}

// A braid's own word, to make again as a braid word — the same braid — or
// to copy.
// A cable in words: its outer braid's strands, each made of how many,
// side by side or braided inside.
function cabledText({ n, sizes, laid, inside }) {
  const alike = sizes.every((k) => k === sizes[0]);
  const how = { laid: "side by side", twisted: "twisted", braided: "braided" }[inside ?? (laid ? "laid" : "braided")];
  return alike
    ? `${n} strands, each made of ${sizes[0]} ${how}`
    : `${n} strands, made of ${sizes.join(" ")} ${how}`;
}

// The normal form of the braid as a drawing, its parts set apart: the half
// twists Δ first, each a heavier line, then the permutation braids.
function normalFormFigure(info) {
  const figure = document.createElement("div");
  figure.className = "diagram normal-form";
  const scroller = document.createElement("div");
  scroller.className = "diagram-scroll";
  const canvas = document.createElement("canvas");
  scroller.append(canvas);
  const caption = document.createElement("small");
  figure.append(scroller, caption);
  const marks = [...info.garside.marks];
  marks.deltas = Math.abs(info.garside.half_twists);
  const draw = () => drawDiagram(canvas, caption, info.garside.word, info.n_strands, "row", null, marks);
  return { figure, draw };
}

// The punctures of the disk in a row, the strands, and a curve round those
// that run together as a tube.
const CURVE_FIGURE = { width: 240, height: 56, dot: 4, reach: 14 };
function roundCurveFigure({ first, last, n }) {
  const figure = document.createElement("div");
  figure.className = "round-curve";
  const canvas = document.createElement("canvas");
  const caption = document.createElement("small");
  caption.textContent = `strands ${first} to ${last} of ${n} run together as a tube: a round curve about them is kept`;
  figure.append(canvas, caption);
  const draw = () => {
    const { height, dot, reach } = CURVE_FIGURE;
    // As wide as the card lets it, no wider than it needs.
    const width = Math.max(120, Math.min(CURVE_FIGURE.width, figure.clientWidth || CURVE_FIGURE.width));
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    const ctx = canvas.getContext("2d");
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    const color = getComputedStyle(canvas).color;
    const step = (width - 2 * reach) / Math.max(n - 1, 1);
    const X = (place) => reach + (place - 1) * step;
    ctx.fillStyle = color;
    for (let place = 1; place <= n; place++) {
      ctx.beginPath();
      ctx.arc(X(place), height / 2, dot, 0, 2 * Math.PI);
      ctx.fill();
    }
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.ellipse((X(first) + X(last)) / 2, height / 2, (X(last) - X(first)) / 2 + reach * 0.7, height / 2 - 6, 0, 0, 2 * Math.PI);
    ctx.stroke();
  };
  return { figure, draw };
}

function wordActions(word, layout, strands) {
  const actions = document.createElement("span");
  actions.className = "actions";
  const make = document.createElement("button");
  make.type = "button";
  make.textContent = "Make from it";
  const kind = { ring: "ring word", band: "band word" }[layout] ?? "braid word";
  make.title = `Make this ${kind} as a braid word, once`;
  make.addEventListener("click", () => {
    // The same yarn, for the same look.
    const yarn = lastResult?.yarn_diameter;
    writeSpec({ source: "word", layout, word, n_strands: strands, repeat: 1 });
    if (yarn) $("yarn_diameter").value = round(yarn);
    submit();
  });
  const copy = document.createElement("button");
  copy.type = "button";
  copy.textContent = "Copy";
  copy.addEventListener("click", () => copyText(word, copy));
  actions.append(make, copy);
  return actions;
}

// Text to the clipboard, said so on the button that asked; where the
// browser will not, the text shown to copy by hand.
export async function copyText(text, button) {
  let copied = false;
  try {
    await navigator.clipboard.writeText(text);
    copied = true;
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.append(area);
    area.select();
    try {
      copied = document.execCommand("copy");
    } catch {
      copied = false;
    }
    area.remove();
  }
  if (!copied) {
    window.prompt(tr("Copy it from here:"), text);
    return;
  }
  const was = englishText(button);
  button.textContent = "Copied ✓";
  setTimeout(() => (button.textContent = was), 1500);
}

function times(count, what) {
  return `${count} ${what}${count > 1 ? "s" : ""}`;
}
