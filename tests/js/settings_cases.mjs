// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/settings.js with a stand-in for localStorage, printing what it did.
import { pathToFileURL } from "node:url";

const kept = new Map();
globalThis.localStorage = {
  getItem: (key) => (kept.has(key) ? kept.get(key) : null),
  setItem: (key, value) => kept.set(key, value),
  removeItem: (key) => kept.delete(key),
};
const events = [];
globalThis.CustomEvent = class {
  constructor(type, init) {
    this.type = type;
    this.detail = init.detail;
  }
};
globalThis.document = { dispatchEvent: (event) => events.push(event.detail) };

const mod = await import(pathToFileURL(process.argv[2]).href);
const out = { start: mod.laceGears() };
mod.setSetting("lace_gears", "32");
out.set = mod.laceGears();
out.saved = mod.savedDefaults(["lace_gears", "nothing"]);
out.keys = [...kept.keys()];
mod.setSetting("lace_gears", "");
out.forgotten = mod.laceGears();
mod.setSetting("lace_gears", "odd");
out.odd = mod.laceGears();
out.events = events;
out.choices = [mod.GEAR_CHOICES[0], mod.GEAR_CHOICES.at(-1)];
// No storage at all: nothing breaks.
delete globalThis.localStorage;
out.nostorage = mod.setting("lace_gears") ?? null;
console.log(JSON.stringify(out));
