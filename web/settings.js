// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The visitor's own defaults for Braid Studio, kept in the browser
// (localStorage): nothing is sent anywhere, and no cookie is set.  A setting
// is a default only: a link's value wins over it, and it over the page's own.
// Where localStorage is not to be had (a private window, blocked site data),
// there are no saved settings and the page is as it always was.

const PREFIX = "braidpy-setting:";

// What can be set: its name, how it is asked, and where it is used.
// ``gears`` is the lace machine "Make it as…" makes its card for.  A setting
// named like a form field fills that field's default (fields.js).
export const SETTINGS = [
  {
    name: "lace_gears",
    label: "Lace machine gears, for Make it as…",
    kind: "gears",
    hint: "The gears of the lace machine a braid's card is made for: the fewest that make it, or the machine you have.",
  },
];

// A setting saved, as text; undefined if none (or no storage).
export function setting(name) {
  try {
    const value = globalThis.localStorage?.getItem(PREFIX + name);
    return value === null || value === undefined || value === "" ? undefined : value;
  } catch {
    return undefined;
  }
}

// Saved, or forgotten with an empty value; the page is told (``setting``),
// whatever the storage says, so that what uses it can follow.
export function setSetting(name, value) {
  const empty = value === undefined || value === null || String(value).trim() === "";
  try {
    if (empty) globalThis.localStorage?.removeItem(PREFIX + name);
    else globalThis.localStorage?.setItem(PREFIX + name, String(value).trim());
  } catch {
    // Not kept: used for this visit only.
  }
  globalThis.document?.dispatchEvent(
    new CustomEvent("setting", { detail: { name, value: empty ? undefined : String(value).trim() } }),
  );
}

// The saved values of some names, as an object: for a form's defaults.
export function savedDefaults(names) {
  const saved = {};
  for (const name of names) {
    const value = setting(name);
    if (value !== undefined) saved[name] = value;
  }
  return saved;
}

// The gears saved for the lace machine, or null for the fewest.
export function laceGears() {
  const gears = Number(setting("lace_gears"));
  return Number.isInteger(gears) && gears > 0 ? gears : null;
}

// The even numbers of gears a lace machine may have.
export const GEAR_CHOICES = Array.from({ length: 33 }, (_, k) => 8 + 2 * k);
