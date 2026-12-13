// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/gearmodel.js, the drawn editor's model of a horn gear machine, on
// the job in the file named, for tests/test_gears_js.py:
//
// - {shape, n_slots, placed}: braidpy's drawing of a machine
//   (machine_geometry) read as a model and written as text;
// - {steps, n_slots, placed}: a machine built step by step, as the editor's
//   clicks build it — ["add", x, y, slots], ["move", name, x, y],
//   ["split", name], ["click", name, name], ["remove", name] — and written;
//   with where a gear of the last step's radius could snap to, and which
//   way each axle turns, gears that mesh turning opposite ways.
//
// Prints JSON: {text, spots, alone, radii, turn}.

import fs from "node:fs";

const model_ = await import("../../web/gearmodel.js");
const { clicked, freeName, fromGeometry, graphText, radius, remeshed, removed, split, spots, alone, turned } = model_;

const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
let model = job.shape ? fromGeometry(job.shape) : { axles: [], links: [] };
const named = (name) => model.axles.find((a) => a.parts.includes(name));
for (const [op, ...args] of job.steps ?? []) {
  if (op === "add") {
    const [x, y, slots] = args;
    const axle = { x, y, slots, parts: [freeName(model)] };
    model = remeshed({ ...model, axles: [...model.axles, axle] }, axle);
  } else if (op === "move") {
    const axle = named(args[0]);
    axle.x = args[1];
    axle.y = args[2];
    model = remeshed(model, axle);
  } else if (op === "split") {
    model = split(model, named(args[0]));
  } else if (op === "click") {
    model = clicked(model, named(args[0]), named(args[1]));
  } else if (op === "remove") {
    model = removed(model, named(args[0]));
  }
}
const r = Math.sqrt(job.n_slots);
const turn = turned(model);
console.log(
  JSON.stringify({
    text: graphText(model, job.n_slots, job.placed),
    spots: spots(model, r).map((p) => [p.x, p.y]),
    alone: alone(model),
    radii: Object.fromEntries(model.axles.map((a) => [a.parts.join("+"), radius(a)])),
    turn: Object.fromEntries(model.axles.map((a) => [a.parts.join("+"), turn.get(a)])),
  }),
);
