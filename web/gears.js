// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Your own horn gear machine, drawn: gears placed by hand and meshed by
// putting them next to one another, written into "Gears that mesh" as they
// change, and drawn again from it when it is typed.  Snapped, a gear goes
// only where it touches gears already placed, and only which gears mesh is
// written: braidpy lays the machine out.  Placed freely, it goes where it is
// put and stays there, its place written as A@x,y.  The model is
// gearmodel.js's; whether the machine can be one, braidpy says.

import {
  alone,
  clicked,
  freeName,
  fromGeometry,
  graphText,
  pulled,
  radius,
  remeshed,
  removed,
  split,
  spots,
  touching,
} from "./gearmodel.js";
import { machineShapes, ownGearsName } from "./machine.js";

const SVG = "http://www.w3.org/2000/svg";
// Room round the machine, in gears of four slots' radii.
const MARGIN = 1.5;
// The radius of a gear of four slots, the first one placed's unit.
const UNIT = 2;
// A snapped place is taken when let go within this share of the gear's
// radius of it.
const SNAP_REACH = 0.8;
// A contact's marker, as a share of a unit.
const CONTACT_SIZE = 0.18;
// A drag is a drag once the pointer has moved this many pixels.
const DRAG_PX = 4;
// Lines, dashes and names, as shares of a unit; a gear chosen, tinted so.
const STROKE = 0.04;
const DASH = 0.15;
const LABEL = 0.45;
const CHOSEN_TINT = 0.15;
// A gear's slots, as "Slots per gear" allows them.
const MOST_SLOTS = 24;
const LEAST_SLOTS = 2;

function svg(name, attributes = {}) {
  const element = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  return element;
}

export function attachGears(holder) {
  const graph = holder.querySelector("[name=graph]");
  const slotsField = holder.querySelector("[name=n_slots]");
  if (!graph || !slotsField) return;
  const box = document.createElement("div");
  box.className = "editor gears";
  box.dataset.custom = "";
  box.hidden = graph.closest("label").hidden;
  const drawing = svg("svg", { role: "img", tabindex: "0" });
  drawing.setAttribute("aria-label", "The machine's gears, to place and mesh by hand");
  drawing.style.width = "100%";
  const snapBox = document.createElement("label");
  snapBox.className = "check";
  const snap = document.createElement("input");
  snap.type = "checkbox";
  snap.checked = true;
  const snapText = document.createElement("span");
  snapText.textContent = "Snap next to the gears placed";
  snapBox.append(snap, snapText);
  const button = (text, title) => {
    const made = document.createElement("button");
    made.type = "button";
    made.textContent = text;
    made.title = title;
    return made;
  };
  const fewer = button("−", "One slot fewer on the gear chosen");
  const more = button("+", "One slot more on the gear chosen");
  const halve = button("Split", "Split the gear chosen in two parts on one axle, or join its parts again");
  const drop = button("Remove", "Take the gear chosen off");
  const tools = document.createElement("div");
  tools.className = "examples";
  tools.append(snapBox, fewer, more, halve, drop);
  const help = document.createElement("small");
  box.append(drawing, tools, help);
  graph.closest("label").after(box);

  let model = { axles: [], links: [] };
  let chosen = null; // the axle chosen, to change or take off
  let written = null; // the text the editor last wrote
  let dragging = null; // {axle, from: {x, y}, start: [px, py], moved}
  let view = null; // {left, top, width, height}: what is drawn, in layout units

  const nSlots = () => Number(slotsField.value);
  const shape = () => machineShapes.get(ownGearsName(graph.value, slotsField.value));

  // Written into the text, as the form's own input: the machine drawn again
  // below, and the link with it.
  function write() {
    written = graphText(model, nSlots(), !snap.checked);
    graph.value = written;
    graph.dispatchEvent(new Event("input", { bubbles: true }));
    draw();
  }

  // Read again from what braidpy drew of the text, when it was typed rather
  // than written here.
  function adopt() {
    const known = shape();
    if (!known || known.error || graph.value === written) return draw();
    model = fromGeometry(known);
    written = graph.value;
    chosen = null;
    draw();
  }

  // From the page's pixels to the layout's units, y up.
  function at(event) {
    const box = drawing.getBoundingClientRect();
    const x = view.left + ((event.clientX - box.left) / box.width) * view.width;
    const y = view.top + view.height - ((event.clientY - box.top) / box.height) * view.height;
    return { x, y };
  }

  function nearestSpot(axle, x, y) {
    let best = null;
    for (const p of spots(model, radius(axle), axle)) {
      const d = Math.hypot(p.x - x, p.y - y);
      if (d <= SNAP_REACH * radius(axle) && (!best || d < best.d)) best = { ...p, d };
    }
    return best;
  }

  function add(x, y) {
    const axle = { x, y, slots: nSlots(), parts: [freeName(model)] };
    model = remeshed({ ...model, axles: [...model.axles, axle] }, axle);
    chosen = axle;
    write();
  }

  function draw() {
    const style = getComputedStyle(document.documentElement);
    const line = style.getPropertyValue("--line").trim();
    const muted = style.getPropertyValue("--muted").trim();
    const accent = style.getPropertyValue("--accent").trim() || muted;
    drawing.replaceChildren();
    const r = Math.sqrt(nSlots());
    const ghosts = snap.checked ? spots(model, r) : [];
    const shown = [
      ...model.axles.map((a) => ({ x: a.x, y: a.y, r: radius(a) })),
      ...ghosts.map((p) => ({ ...p, r })),
    ];
    if (!shown.length) shown.push({ x: 0, y: 0, r: UNIT });
    const left = Math.min(...shown.map((c) => c.x - c.r)) - MARGIN * UNIT;
    const right = Math.max(...shown.map((c) => c.x + c.r)) + MARGIN * UNIT;
    const bottom = Math.min(...shown.map((c) => c.y - c.r)) - MARGIN * UNIT;
    const top = Math.max(...shown.map((c) => c.y + c.r)) + MARGIN * UNIT;
    view = { left, top: bottom, width: right - left, height: top - bottom };
    drawing.setAttribute("viewBox", `${left} ${-top} ${right - left} ${top - bottom}`);
    const flip = (y) => -y;
    const stroke = UNIT * STROKE;
    // Where a gear could go, snapped: a click puts one there.
    for (const p of ghosts) {
      const ghost = svg("circle", {
        cx: p.x,
        cy: flip(p.y),
        r,
        fill: "transparent",
        stroke: muted,
        "stroke-width": stroke,
        "stroke-dasharray": `${UNIT * DASH}`,
      });
      ghost.style.cursor = "copy";
      const title = svg("title");
      title.textContent = "Click to put a gear here";
      ghost.append(title);
      ghost.addEventListener("click", () => add(p.x, p.y));
      drawing.append(ghost);
    }
    for (const axle of model.axles) {
      const group = svg("g");
      const circle = svg("circle", {
        cx: axle.x,
        cy: flip(axle.y),
        r: radius(axle),
        fill: axle === chosen ? accent : "transparent",
        "fill-opacity": axle === chosen ? CHOSEN_TINT : 0,
        stroke: axle === chosen ? accent : line,
        "stroke-width": axle === chosen ? 2 * stroke : stroke,
      });
      circle.style.cursor = "grab";
      circle.addEventListener("pointerdown", (event) => {
        event.preventDefault();
        drawing.setPointerCapture?.(event.pointerId);
        dragging = { axle, from: { x: axle.x, y: axle.y }, start: [event.clientX, event.clientY], moved: false };
      });
      const label = svg("text", {
        x: axle.x,
        y: flip(axle.y),
        "text-anchor": "middle",
        "dominant-baseline": "middle",
        "font-size": UNIT * LABEL,
        fill: muted,
      });
      label.textContent =
        axle.parts.join("+") + (axle.slots === nSlots() ? "" : `:${axle.slots}`);
      label.style.pointerEvents = "none";
      group.append(circle, label);
      drawing.append(group);
    }
    // Every pair of axles that touch: where they mesh, filled; where they
    // touch but do not, hollow.  A click changes which parts mesh there.
    for (let i = 0; i < model.axles.length; i++) {
      for (let j = i + 1; j < model.axles.length; j++) {
        const [a, b] = [model.axles[i], model.axles[j]];
        if (!touching(a, b)) continue;
        const ra = radius(a), d = Math.hypot(b.x - a.x, b.y - a.y);
        const x = a.x + ((b.x - a.x) * ra) / d, y = a.y + ((b.y - a.y) * ra) / d;
        const link = model.links.find(
          ([p, q]) => (a.parts.includes(p) && b.parts.includes(q)) || (a.parts.includes(q) && b.parts.includes(p)),
        );
        const dot = svg("circle", {
          cx: x,
          cy: flip(y),
          r: CONTACT_SIZE * UNIT,
          stroke: line,
          "stroke-width": stroke,
        });
        dot.style.fill = link ? line : style.getPropertyValue("--bg").trim();
        dot.style.cursor = "pointer";
        const title = svg("title");
        title.textContent = link ? `${link[0]} meshes with ${link[1]}: click to change` : "Touching, not meshing: click to mesh";
        dot.append(title);
        dot.addEventListener("click", (event) => {
          event.stopPropagation();
          model = clicked(model, a, b);
          write();
        });
        drawing.append(dot);
      }
    }
    for (const control of [fewer, more, halve, drop]) control.disabled = !chosen;
    halve.textContent = chosen && chosen.parts.length > 1 ? "Join" : "Split";
    const known = shape();
    const lonely = alone(model);
    help.textContent = !model.axles.length
      ? "Click to place the first gear."
      : known?.error && graph.value === written
        ? known.error
        : lonely.length
          ? `${lonely.join(" ")} meshes with no gear: move it next to another.`
          : snap.checked
            ? "Click a dashed circle to put a gear there, drag a gear to another place, click a contact to change what meshes, click a gear to choose it."
            : "Click to put a gear anywhere, drag one anywhere: it is kept where it is put, and drawn in against a gear it nearly touches.";
  }

  drawing.addEventListener("pointermove", (event) => {
    if (!dragging) return;
    const [sx, sy] = dragging.start;
    if (!dragging.moved && Math.hypot(event.clientX - sx, event.clientY - sy) < DRAG_PX) return;
    dragging.moved = true;
    const p = at(event);
    dragging.axle.x = p.x;
    dragging.axle.y = p.y;
    draw();
  });
  drawing.addEventListener("pointerup", (event) => {
    if (!dragging) return;
    const { axle, from, moved } = dragging;
    dragging = null;
    if (!moved) {
      chosen = chosen === axle ? null : axle;
      return draw();
    }
    const p = at(event);
    const placed = snap.checked ? nearestSpot(axle, p.x, p.y) : pulled(model, axle, p.x, p.y);
    if (snap.checked && !placed) {
      // Snapped, a gear goes only where it touches others: back it goes.
      axle.x = from.x;
      axle.y = from.y;
      return draw();
    }
    axle.x = placed.x;
    axle.y = placed.y;
    model = remeshed(model, axle);
    write();
  });
  // A click on the empty drawing: the first gear, or, placed freely, a gear
  // there.
  drawing.addEventListener("click", (event) => {
    if (event.target !== drawing) return;
    const p = at(event);
    if (!model.axles.length) return add(0, 0);
    if (snap.checked) {
      chosen = null;
      return draw();
    }
    const axle = { x: p.x, y: p.y, slots: nSlots(), parts: ["?"] };
    const here = pulled({ ...model, axles: [...model.axles, axle] }, axle, p.x, p.y);
    add(here.x, here.y);
  });
  const resized = (by) => {
    const slots = Math.max(LEAST_SLOTS, Math.min(MOST_SLOTS, chosen.slots + by));
    if (slots === chosen.slots) return;
    chosen.slots = slots;
    model = remeshed(model, chosen);
    write();
  };
  fewer.addEventListener("click", () => chosen && resized(-1));
  more.addEventListener("click", () => chosen && resized(1));
  halve.addEventListener("click", () => {
    if (!chosen) return;
    const index = model.axles.indexOf(chosen);
    model = split(model, chosen);
    chosen = model.axles[index];
    write();
  });
  drop.addEventListener("click", () => {
    if (!chosen) return;
    model = removed(model, chosen);
    chosen = null;
    write();
  });
  drawing.addEventListener("keydown", (event) => {
    if (!chosen) return;
    if (event.key === "Delete" || event.key === "Backspace") drop.click();
    else if (event.key === "+") more.click();
    else if (event.key === "-") fewer.click();
    else return;
    event.preventDefault();
  });
  // Snapped, only which gears mesh is written; placed freely, where each is.
  snap.addEventListener("change", () => model.axles.length && write());
  graph.addEventListener("input", () => {
    if (graph.value !== written) written = null;
  });
  document.addEventListener("machine-shape", () => {
    if (drawing.isConnected) adopt();
  });
  adopt();
}
