// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The form: what each source asks for, filled in from braidpy's catalog,
// and the examples a source offers.

import { attachDiagram } from "./diagram.js?v=f455a2cad5";
import { attachEditor, attachShape } from "./editor.js?v=f455a2cad5";
import { attachLoopPlan } from "./loopplan.js?v=f455a2cad5";
import { attachMachine } from "./machine.js?v=f455a2cad5";
import { attachGears } from "./gears.js?v=f455a2cad5";
import { $, helpButton } from "./page.js?v=f455a2cad5";
import { submit } from "./workers.js?v=f455a2cad5";

// The core a braid is made round (braidpy.apps.web._settings.CORE).
const CORE = {
  name: "core",
  label: "Core",
  kind: "choice",
  choices: [
    ["own", "As built: its own cores, of yarn, if it has any"],
    ["none", "None"],
    ["yarn", "Yarn: gives way to the yarns braided round it"],
    ["rigid", "Rigid: stays straight"],
  ],
  hint: "A core goes down the hole a ring of gears encloses, unless the machine has cores of its own.",
};

// A disk's core, down its middle (braidpy.apps.web._settings.DISK_CORE).
const DISK_CORE = {
  name: "core",
  label: "Core",
  kind: "choice",
  choices: [
    ["none", "None"],
    ["yarn", "Yarn: gives way to the yarns braided round it"],
    ["rigid", "Rigid: stays straight"],
  ],
  hint: "A core down the disk's middle, the braid made round it: on a marudai, it rises up the braid's axis and each move passes beside it.",
};

// What each source asks for.  ``entries`` and ``examples`` come from
// braidpy's own catalog once it has loaded.
const FIELDS = {
  word: [
    {
      name: "layout",
      label: "Strands",
      kind: "choice",
      choices: [
        ["row", "In a row: a braid word"],
        ["ring", "Round a ring: a ring word"],
        ["band", "Round a circle, any two crossing: a band word"],
      ],
    },
    // How many strands, beside how they lie, before the word that crosses them.
    { name: "n_strands", label: "Number of strands", kind: "number", min: 2, max: 32 },
    {
      name: "word",
      label: "Braid word",
      kind: "textarea",
      hint: "Signed generators — 1 -2 — or s1 s2^-1, or letters, aB; in band letters, 4:1 crosses strands 4 and 1 behind those between, 1:4 the other way.",
    },
    { name: "repeat", label: "Repeat", kind: "number", min: 1, max: 50, times: true },
  ],
  // A braid of braids (braidpy.apps.web.cables): every strand of a braid word a
  // bundle, laid, twisted or braided inside.
  cabled: [
    { name: "n_strands", label: "Number of bundles", kind: "number", min: 2, max: 16 },
    {
      name: "word",
      label: "Braid word of the bundles",
      kind: "textarea",
      hint: "The braid the bundles make, as a braid word: 1 -2 is a plait of three bundles.",
    },
    { name: "repeat", label: "Repeat", kind: "number", min: 1, max: 50, times: true },
    {
      name: "sizes",
      label: "Strands in each bundle",
      kind: "text",
      hint: "2 for every bundle, or one number each, as 1 3 1: a strand alone, or a bundle of up to 6.",
    },
    {
      name: "inside",
      label: "Inside each bundle",
      kind: "choice",
      choices: [
        ["laid", "Side by side"],
        ["twisted", "Twisted"],
        ["braided", "Braided"],
      ],
    },
    {
      name: "half_turns",
      label: "Half turns each repeat",
      kind: "number",
      min: -12,
      max: 12,
      hint: "How far a twisted bundle turns each repeat, the other way below 0: a pair's single crossing is a half turn.",
      when: { inside: ["twisted"] },
    },
    {
      name: "inner",
      label: "Braid word inside",
      kind: "text",
      hint: "A braided bundle's own braid word each repeat, on its own strands; a bundle too small for it is laid.",
      when: { inside: ["braided"] },
    },
    {
      name: "where",
      label: "Made",
      kind: "choice",
      choices: [
        ["each", "Through every repeat"],
        ["start", "All at the start"],
        ["end", "All at the end"],
      ],
      hint: "The same braid wherever the inside is made, slid along its bundles; the yarns show where.",
      when: { inside: ["twisted", "braided"] },
    },
  ],
  kumihimo: [
    {
      name: "pattern",
      label: "Moves",
      kind: "text",
      hint: "S swaps the top and bottom strands, R turns the disk a quarter.",
    },
    { name: "n_strands", label: "Strands", kind: "number", min: 4, max: 32, step: 4 },
    { name: "repeat", label: "Repeat", kind: "number", min: 1, max: 50, times: true },
    DISK_CORE,
  ],
  mobidai: [
    { name: "name", label: "Braid", kind: "entries" },
    {
      name: "slots",
      label: "Strands start in slots",
      kind: "text",
      custom: true,
      hint: "One slot per strand; slots are numbered clockwise from the top.",
    },
    {
      name: "moves",
      label: "Moves, in order",
      kind: "textarea",
      custom: true,
      hint: "From slot > to slot, for example 1>15, 17>31. A strand goes the short way round, over the strands it passes. Moves in parentheses are made at the same time, as (1>15, 17>31): they are one step, made in the order written, each finding its slot free then. Change them, here or on the disk, to make your own braid: the one chosen stays as it is.",
    },
    { name: "n_slots", label: "Slots", kind: "number", min: 3, max: 128, custom: true },
    {
      name: "shift",
      label: "Turn after a cycle",
      kind: "number",
      min: -128,
      max: 128,
      custom: true,
    },
    { name: "cycles", label: "Cycles", kind: "number", min: 1, max: 40, times: true },
    DISK_CORE,
  ],
  sinnet: [
    { name: "name", label: "Sinnet", kind: "entries" },
    {
      name: "counts",
      label: "Strands in each space",
      kind: "text",
      custom: true,
      hint: "Spaces are numbered anticlockwise from the top, as the top view shows them: the first and the last meet there.",
    },
    {
      name: "moves",
      label: "Moves, in order",
      kind: "textarea",
      custom: true,
      hint: "From space > to space. Odd spaces send their right-hand strand anticlockwise, even spaces their left-hand one clockwise, over all.",
    },
    { name: "cycles", label: "Cycles", kind: "number", min: 1, max: 12, times: true },
  ],
  loop: [
    { name: "name", label: "Track plan", kind: "entries" },
    {
      name: "plan",
      label: "Transfers",
      kind: "textarea",
      custom: true,
      hint: "One letter per column, left to right: X for a turned transfer, O for a straight one, as in Noémi Speiser's track plans. An odd number of X makes one track, an even number two. Several lines are several stretches of the braid, one after the other, each with the number of cycles it is made, as XXXX 2: a braid that parts into two and closes up again.",
    },
    {
      name: "layout",
      label: "Layout",
      kind: "choice",
      custom: true,
      choices: [
        ["flat", "Flat: two layers, with ends"],
        ["ring", "Round: the columns close up, as round a core"],
      ],
    },
    {
      name: "turned",
      label: "Tracks reversed",
      kind: "text",
      hint: "The tracks, by number, whose strands move the other way along them.",
    },
    { name: "cycles", label: "Cycles", kind: "number", min: 1, max: 12, times: true },
  ],
  shape: [
    // A braid chosen sets its grid and shape, locked till another is
    // chosen: the braids are listed grid by grid (attachExamples), and a
    // shape changes by its cells, on the drawing.
    { name: "grid", label: "Grid", kind: "choice", from: "grids", locked: true },
    {
      name: "shape",
      label: "Shape",
      kind: "choice",
      from: "shapes",
      by: "grid",
      locked: true,
    },
    {
      name: "cells",
      label: "Cells",
      kind: "textarea",
      hint: "The shape's own cells, changed by clicking on the drawing: i,j a square, or a rhomb on the skewed grid; on the diamond grid, i,jb, i,jr, i,jt, i,jl the quarter of that square below, right of, above or left of its middle; i,j^ the triangle pointing up from point i,j, i,jv the one down beside it. Empty, the shape chosen. A hole is a hole once a point of the grid is left out, Ashley's lines running through the points.",
    },
    { name: "order", label: "Order of the moves", kind: "choice", from: "orders" },
    {
      name: "direction",
      label: "Way strands go round",
      kind: "choice",
      from: "directions",
      hint: "Which way round the disk a strand is led, over all the others: the book's usual way, odd spaces anticlockwise and even spaces clockwise, or all anticlockwise as for #3058 and #3059. The braid is the same, but the strands go round the other way, and cross other strands on the way.",
    },
    {
      name: "turned",
      label: "Tracks reversed",
      kind: "text",
      hint: "The tracks, by number, whose strands move the other way along them.",
    },
    {
      name: "extra",
      label: "Strands more or less in spaces",
      kind: "text",
      hint: "Each space named holds a strand more from the start, twice named two; named with a minus, as -3, a strand less.",
    },
    {
      name: "size",
      label: "Size",
      kind: "number",
      min: 2,
      max: 12,
      hint: "Lines along each side; an oblong's, an L's, a U's or a hollow square's width.",
    },
    {
      name: "height",
      label: "Height",
      kind: "number",
      min: 2,
      max: 12,
      hint: "An oblong's height, or how thick an L's or a U's arms or a hollow square's sides are, in lines.",
    },
    {
      name: "corners",
      label: "At each corner",
      kind: "number",
      min: 0,
      max: 3,
      hint: "Strands more in each space at a corner, or alone on a side, as the book sharpens a triangle's edges (#3049) or a flat oblong's (#3072).",
    },
    {
      name: "room",
      label: "Room to paint",
      kind: "number",
      min: 1,
      max: 12,
      hint: "How many rings of cells the drawing offers round the shape: more, to paint a shape in many cells at once, dragging over them, or with Shift dragging a rectangle.",
    },
    { name: "cycles", label: "Cycles", kind: "number", min: 1, max: 12, times: true },
  ],
  machine: [
    { name: "name", label: "Machine", kind: "entries" },
    {
      name: "graph",
      label: "Gears that mesh",
      kind: "textarea",
      custom: true,
      hint: "Each pair of gears that mesh, as A-B: A-B B-C C-D D-A is four gears in a ring. A gear with its own number of slots is written A:6 wherever it is named. A split gear is written as its parts, each meshing with its own neighbours, joined on their axle: A-B1 B2-C B1+B2 is two plaits side by side, B split in two; a gear may be split in more parts, as H1+H2+H3. Neighbours turn opposite ways, so a ring of an odd number of gears cannot turn. Every gear may be placed, as A@1.5,-2, a gear of n slots √n across its radius: the machine is then kept as placed, each contact where its neighbour lies. Starts from the machine chosen before.",
    },
    { name: "n_slots", label: "Slots per gear", kind: "number", min: 2, max: 24, custom: true },
    {
      name: "carriers",
      label: "Carriers",
      kind: "text",
      hint: "Each as gear:slot, slots numbered from each gear's first. Click a slot on the machine to put a carrier on it or take it off: carriers that meet stop the braiding there.",
    },
    {
      name: "axials",
      label: "Axial yarns",
      kind: "text",
      hint: "Where straight yarns are fed up through the braid, the carriers braiding round them: a gear, as B, up its hollow spindle; the ring of gears round a hole, as A-B-C-D, down it. Every place there is room for one is marked on the machine: click one to load a spool there or take it off.",
    },
    CORE,
    { name: "cycles", label: "Cycles", kind: "number", min: 1, max: 8, times: true },
  ],
  lace: [
    { name: "name", label: "Lace machine", kind: "entries" },
    { name: "n_gears", label: "Gears", kind: "number", min: 4, max: 72, step: 2, custom: true },
    {
      name: "card",
      label: "Punchcard",
      kind: "textarea",
      custom: true,
      hint: "The gears each step turns, a step after another with / between, for example A C / B / -: A, C, E… turn anticlockwise, first, then B, D, F… clockwise; - is a step turning none, and after Z come AA, AB… Or a step a line in 0 and 1, a digit a gear from A: the gears turning anticlockwise, then those turning clockwise, for example 1010 0100. Change it to make your own: the one chosen stays as it is.",
    },
    {
      name: "carriers",
      label: "Bobbins",
      kind: "text",
      hint: "Each as gear:slot, or by its notch, A-B, as the card names them. A bobbin sits in a notch, where two gears overlap: click one on the machine to put a bobbin in it or take it off. The card turns the gears; bobbins that meet stop the braiding there.",
    },
    CORE,
    {
      // Every cardboard setting, folded away as the yarn's are.
      kind: "group",
      label: "Cardboards to cut",
      hint: "The card is cut as cardboards, a strip for each line of each step. Save them from Save…, Cardboards to cut (SVG): a sheet in millimetres for Inkscape and a laser cutter, with a hole where a gear turns, two pin holes, groups of holes to link the strips, and the numbers on their own layer, to engrave. Lengths are in millimetres; 0 for the width is 21 mm, for the distance between the pin holes or the length that of a machine of this many gears (293 and 340 mm for 32). The holes are cut first, then the outlines, strip by strip: the layers are in that order.",
    },
    { name: "card_width", label: "Cardboard width (mm)", kind: "number", min: 0, max: 200, step: 0.5 },
    { name: "card_length", label: "Cardboard length (mm)", kind: "number", min: 0, max: 2000 },
    { name: "card_hole", label: "Gear hole (mm)", kind: "number", min: 1, max: 100, step: 0.5 },
    { name: "card_gap", label: "Gap between holes (mm)", kind: "number", min: 0, max: 100, step: 0.5 },
    { name: "card_lines", label: "Between the two lines (mm)", kind: "number", min: 0, max: 100, step: 0.5, hint: "0: one hole's pitch, the holes on one grid." },
    { name: "card_pin_hole", label: "Pin hole (mm)", kind: "number", min: 1, max: 100, step: 0.5 },
    { name: "card_pins", label: "Between pin holes (mm)", kind: "number", min: 0, max: 2000 },
    { name: "card_lacing", label: "Lacing hole (mm)", kind: "number", min: 1, max: 50, step: 0.5 },
    { name: "card_empty", label: "Empty places at a group", kind: "number", min: 1, max: 8, hint: "Places of the grid left empty where a group of lacing holes is, between two segments." },
    { name: "card_segments", label: "Gears in each segment", kind: "text", hint: "As 16 16, or 16 18 14 for three segments; two strips apart by /, as 16 16 / 16 16. Empty: the machine's." },
    { name: "card_number_side", label: "Number at", kind: "choice", choices: [["", "the outer end"], ["left", "the left end"], ["right", "the right end"]] },
    { name: "card_spacing", label: "Between strips (mm)", kind: "number", min: 0, max: 100, step: 0.5 },
    { name: "cycles", label: "Passes of the card", kind: "number", min: 1, max: 24, times: true },
  ],
  hexagonal: [
    { name: "name", label: "Hexagonal machine", kind: "entries" },
    {
      name: "radius",
      label: "Gears from the middle",
      kind: "number",
      min: 1,
      max: 4,
      custom: true,
      hint: "The gears from the middle one to an edge of the hexagon: 1 is 7 gears, 2 is 19, 3 is 37, 4 is 61. Each gear has six slots, one facing each neighbour, and its circle cuts theirs: where two circles overlap is a notch, shared by both.",
    },
    {
      name: "switches",
      label: "Switches",
      kind: "choice",
      custom: true,
      choices: [
        ["no", "None: a notch's bobbin goes with whichever gear turns"],
        ["yes", "A switch between each two neighbours and on each edge slot: a rotor of two slots"],
      ],
      hint: "Without switches, as a lace machine, two neighbours may not turn in one step: they would both reach for the bobbin they share. With switches, as the 3D hexagonal braiding machine of RWTH Aachen and Herzog (7 gears, 30 switches), a rotor of two slots stands between each two neighbours: each notch is then a gear's and a rotor's, neighbours may turn together, and a rotor's half turn takes a bobbin across to the other gear.",
    },
    {
      name: "program",
      label: "Programme",
      kind: "textarea",
      custom: true,
      hint: "A line a step, or steps with / between: a character a gear, row by row from the top, + turning a slot anticlockwise, - clockwise, . not. With switches, then | and a character a rotor, the same: those between neighbours first, then those on the edge. A gear and a rotor that meet may not turn in one step. Change it to make your own: the one chosen stays as it is.",
    },
    {
      name: "carriers",
      label: "Bobbins",
      kind: "text",
      hint: "Each as gear:slot. A bobbin sits in a notch, where two circles overlap: click one on the machine to put a bobbin in it or take it off. The programme turns the gears; bobbins that meet stop the braiding there.",
    },
    { name: "cycles", label: "Passes of the programme", kind: "number", min: 1, max: 24, times: true },
  ],
  weave: [
    { name: "name", label: "Shape", kind: "entries" },
    {
      name: "cubes",
      label: "Cubes",
      kind: "textarea",
      custom: true,
      hint: "Each cube as x y z, whole numbers, the cubes separated by commas: 0 0 0, 1 0 0. Cubes may share a face, not an edge alone. The strands cross at the middle of every edge of the shape's surface, each over one and under one in turn.",
    },
    {
      name: "width_ratio",
      label: "Width / thickness",
      kind: "number",
      min: 1,
      max: 8,
      step: 0.5,
      hint: "How much wider than thick a strand is, lying flat on the surface as a basket's splints do: 1 for a round yarn. Its thickness is the yarn diameter.",
    },
    {
      name: "drawn",
      label: "Drawn",
      kind: "choice",
      choices: [
        ["snug", "Snug: on the surface, touching where they cross"],
        ["loose", "Loose: smoothed through the crossings, apart"],
      ],
      hint: "Snug, each strand lies on the shape as a yarn drawn taut over it would, straight across each face, round each edge, the strand over riding on the one under. Loose, as first drawn.",
    },
  ],
};

export let catalog = null;

// Set once braidpy has loaded and said what it can make.
export function setCatalog(value) {
  catalog = value;
}
// Sources left out of the "Made by" menu for now.
export const UNLISTED = new Set(["kumihimo"]);
// Sources whose catalogued braids always show what they are made of.
const ALWAYS_SHOWN = new Set(["mobidai", "sinnet", "lace", "hexagonal", "loop"]);

// A catalogued braid's own settings where not its source's (its cycles).
export function entryDefaults(source, name) {
  const about = catalog?.[source];
  if (!about?.entries) return {};
  const chosen = name ?? about.defaults.name;
  return about.entries.find((entry) => entry.name === chosen)?.defaults ?? {};
}

// How to fill a field in, shown at full size between its name and its
// field while its "?" (helpButton) is pointed at or clicked: always shown,
// small, it took much room and was hard to read.  In its place, not over
// the form: over it, it hid the field to fill in.  Each field's once, the
// form's own written in make.html among them.
export function attachHelp(root) {
  for (const hint of root.querySelectorAll(".field > small.hint")) {
    const label = hint.parentElement;
    const name = label.querySelector(":scope > span");
    if (!name || name.querySelector(".help")) continue;
    name.append(helpButton(hint, "How to fill it in"));
    // Under the name, before the field it says how to fill in.
    name.after(hint);
  }
}

// A row of numbers with none of them shown is hidden too, taking no room.
function fitRows(holder) {
  for (const row of holder.querySelectorAll(".row")) {
    row.hidden = [...row.children].every((label) => label.hidden);
  }
}

// A field of the form by its name, wherever it sits: among the source's
// fields, or by the button, as how many times the braid is made.
// A field of the form by its name, the one by the button too.
const named = (name) => [...$("form").elements].find((element) => element.name === name);

export function renderFields(source, values = {}) {
  const about = catalog[source];
  // As asked, else the braid's own, else the source's.
  const defaults = { ...about.defaults, ...entryDefaults(source, values.name), ...values };
  const holder = $("fields");
  holder.replaceChildren();
  // How many times it is made sits by the button, for every source that
  // repeats: none shows it, until one does.
  const timesField = $("times-field");
  timesField.replaceChildren();
  // Numbers side by side, a row of those that come one after another, where
  // they come; and the fields shown only for another's values.
  let row = null;
  // Where the fields go: the form, or a folded group's.
  let target = holder;
  const shownWhen = [];
  for (const field of FIELDS[source]) {
    if (field.kind === "group") {
      // Some of a source's fields folded away, as the yarn's are, under a
      // title and the help of them all.
      const group = document.createElement("details");
      group.className = "advanced";
      const summary = document.createElement("summary");
      summary.textContent = field.label;
      const hint = document.createElement("small");
      hint.className = "hint";
      hint.textContent = field.hint;
      group.append(summary, hint);
      row = null;
      holder.append(group);
      target = group;
      continue;
    }
    if (field.kind === "heading") {
      // A title over some of a source's fields, with their help as any
      // field's: a "?" beside it (attachHelp), over the form's whole width.
      const section = document.createElement("label");
      section.className = "field titled";
      const title = document.createElement("span");
      title.textContent = field.label;
      const hint = document.createElement("small");
      hint.className = "hint";
      hint.textContent = field.hint;
      section.append(title, hint);
      row = null;
      target.append(section);
      continue;
    }
    const label = document.createElement("label");
    label.className = "field";
    const title = document.createElement("span");
    title.textContent = field.label;
    label.append(title);
    let input;
    if (field.kind === "entries") {
      input = document.createElement("select");
      for (const entry of about.entries) {
        const option = new Option(entry.title, entry.name);
        input.append(option);
      }
      ownFirst(input);
    } else if (field.kind === "choice") {
      input = document.createElement("select");
      // A choice offered by another's value, as a grid's shapes by the grid.
      const offered = field.by ? about[field.from][defaults[field.by]] || {} : about[field.from];
      const choices = field.from ? Object.entries(offered) : field.choices;
      for (const [value, text] of choices) input.append(new Option(text, value));
    } else if (field.kind === "textarea") {
      input = document.createElement("textarea");
      input.rows = 2;
      input.spellcheck = false;
    } else {
      input = document.createElement("input");
      input.type = field.kind;
      if (field.kind === "text") input.spellcheck = false;
      for (const key of ["min", "max", "step"]) {
        if (field[key] !== undefined) input[key] = field[key];
      }
    }
    if (field.name) {
      input.name = field.name;
      input.id = `field-${field.name}`;
    }
    if (defaults[field.name] !== undefined) input.value = defaults[field.name];
    label.append(input);
    if (field.locked) {
      // Said, not asked: the choice kept, unseen, for the braid asked for,
      // and its title written out in its place.
      input.style.display = "none";
      label.classList.add("locked");
      const said = document.createElement("div");
      said.textContent = input.selectedOptions[0]?.text ?? input.value;
      said.title = "Set by the braid chosen: choose another to change it";
      label.append(said);
    }
    if (field.hint) {
      const hint = document.createElement("small");
      hint.className = "hint";
      hint.textContent = field.hint;
      label.append(hint);
    }
    if (field.custom) label.dataset.custom = "";
    if (field.when) shownWhen.push([label, field.when]);
    if (field.times) {
      // How many times the braid is made, by the button: "Braid 6 times".
      input.title = field.label;
      // By the button, under the form, still one of its fields.
      input.setAttribute("form", "form");
      timesField.replaceChildren(input);
      continue;
    }
    if (field.kind === "number") {
      if (!row) {
        row = document.createElement("div");
        row.className = "row";
        target.append(row);
      }
      row.append(label);
    } else {
      row = null;
      target.append(label);
    }
  }
  $("times").hidden = !timesField.children.length;
  // A field shown only while others have the values it is for, as a twisted
  // bundle's half turns: hidden, it means nothing to the braid.
  const showWhen = () => {
    for (const [label, when] of shownWhen) {
      label.hidden = !Object.entries(when).every(([name, values]) =>
        values.includes(named(name)?.value),
      );
    }
    fitRows(holder);
  };
  for (const name of new Set(shownWhen.flatMap(([, when]) => Object.keys(when)))) {
    named(name)?.addEventListener("change", showWhen);
  }
  showWhen();
  attachHelp(document);
  // Choices offered by another's value follow it as it changes.
  for (const field of FIELDS[source].filter((f) => f.by)) {
    const by = named(field.by);
    const input = named(field.name);
    by.addEventListener("change", () => {
      const kept = input.value;
      input.replaceChildren(
        ...Object.entries(about[field.from][by.value] || {}).map(([v, t]) => new Option(t, v)),
      );
      if ([...input.options].some((o) => o.value === kept)) input.value = kept;
      input.dispatchEvent(new Event("change"));
    });
  }
  // "Your own moves…" shows what a catalogued braid is made of, ready to
  // change: it starts from the braid chosen before.  A kumihimo disk's
  // braid, or an Ashley sinnet, shows its moves always, ready to change: changing them makes it
  // your own, and the catalogued braid stays as it was, to choose again.
  const entries = holder.querySelector("select[name=name]");
  if (entries) {
    const always = ALWAYS_SHOWN.has(source);
    let previous = entries.value;
    let filling = false;
    const fill = (name) => {
      const entry = about.entries.find((e) => e.name === name);
      filling = true;
      for (const [key, value] of Object.entries(entry?.pattern || {})) {
        const input = named(key);
        if (input) input.value = value;
      }
      filling = false;
    };
    const showCustom = (shown) => {
      for (const label of holder.querySelectorAll("[data-custom]")) label.hidden = !shown;
      fitRows(holder);
    };
    entries.addEventListener("change", () => {
      const custom = entries.value === "custom";
      showCustom(custom || always);
      if (custom) {
        // From the braid chosen before, unless it is already showing.
        if (!always) {
          const from = about.entries.find((entry) => entry.name === previous);
          for (const [key, value] of Object.entries(from?.pattern || {})) {
            const input = named(key);
            if (input && (input.value === "" || from)) input.value = value;
          }
        }
      } else {
        previous = entries.value;
        if (always) fill(entries.value);
      }
      // Each catalogued braid with its own settings, its cycles.
      for (const [key, value] of Object.entries(entryDefaults(source, entries.value))) {
        const input = named(key);
        if (input) input.value = value;
      }
    });
    showCustom(entries.value === "custom" || always);
    if (always && entries.value !== "custom") fill(entries.value);
    if (always) {
      for (const label of holder.querySelectorAll("[data-custom]")) {
        label.addEventListener("input", () => {
          if (!filling && entries.value !== "custom") entries.value = "custom";
        });
      }
    }
  }
  if (source === "mobidai" || source === "sinnet") attachEditor(source, holder);
  if (source === "shape") attachShape(holder);
  if (source === "word") attachDiagram(holder);
  if (source === "loop") attachLoopPlan(holder);
  if (source === "machine") attachGears(holder);
  if (source === "machine" || source === "lace" || source === "hexagonal") attachMachine(holder);
  if (about.examples) attachExamples(source, about.examples, holder);
}

// "Your own…", the choice to write your own, at the top of a list of braids and
// set apart, in bold, from the catalog's: the choice made before stays chosen.
function ownFirst(select) {
  const own = [...select.options].find((option) => option.value === "custom");
  if (!own) return;
  const chosen = select.value;
  own.classList.add("own");
  select.prepend(own, document.createElement("hr"));
  select.value = chosen;
}

// A source's examples, chosen from a list at the top of its fields, as a
// catalog's braids are: choosing one makes it.  Changing what it is made
// of makes it your own.
function attachExamples(source, examples, holder) {
  const label = document.createElement("label");
  label.className = "field";
  const title = document.createElement("span");
  title.textContent = "Braid";
  const list = document.createElement("select");
  list.id = "field-example";
  // Grouped as the source says, under the titles of that field's choices,
  // as a sinnet from a shape's braids grid by grid.
  const by = catalog[source].grouped_by;
  const options = examples.map((example, k) => new Option(example.title, String(k)));
  const groups = new Map();
  if (by) {
    const titles = catalog[source][FIELDS[source].find((f) => f.name === by).from];
    examples.forEach((example, k) => {
      const value = example[by];
      if (!groups.has(value)) {
        const group = document.createElement("optgroup");
        group.label = titles[value] ?? value;
        groups.set(value, group);
      }
      groups.get(value).append(options[k]);
    });
  }
  list.replaceChildren(...(by ? groups.values() : options), new Option("Your own…", "custom"));
  ownFirst(list);
  label.append(title, list);
  // First: the braid chosen sets the fields below it.
  holder.prepend(label);
  const shown = () => {
    const value = (name) => named(name)?.value ?? "";
    const same = (example) =>
      Object.entries(example).every(
        ([key, wanted]) =>
          key === "title" ||
          String(wanted).replace(/\s+/g, " ").trim() === value(key).replace(/\s+/g, " ").trim(),
      ) && (example.layout ?? "row") === (value("layout") || "row");
    const k = examples.findIndex(same);
    list.value = k < 0 ? "custom" : String(k);
  };
  list.addEventListener("change", () => {
    if (list.value === "custom") return;
    renderFields(source, examples[Number(list.value)]);
    submit();
  });
  for (const input of [
    ...holder.querySelectorAll("input, select:not(#field-example), textarea"),
    ...$("times-field").querySelectorAll("input"),
  ]) {
    input.addEventListener("input", shown);
    input.addEventListener("change", shown);
  }
  shown();
}
