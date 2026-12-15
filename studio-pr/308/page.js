// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// What the whole page shares.

export const $ = (id) => document.getElementById(id);

// A press handled this long after it was made — the page busy drawing a big
// braid — is let go rather than acted on late: a stepper pressed a few times
// while the page was busy does not run on by itself once it is free.
const STALE_MS = 1000;
export function inTime(event) {
  return performance.now() - event.timeStamp < STALE_MS;
}

export function round(value) {
  return Number(value.toPrecision(3));
}

// A "?" that shows its help while it is pointed at or has the focus, and
// keeps it shown once clicked (a touch screen points at nothing) until it
// is clicked again.  It has no title, whose own box would cover the help.
export function helpButton(hint, label) {
  hint.hidden = true;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "help";
  button.textContent = "?";
  button.setAttribute("translate", "no");
  button.setAttribute("aria-label", label);
  button.setAttribute("aria-expanded", "false");
  let kept = false;
  const show = (shown) => {
    hint.hidden = !shown;
    button.setAttribute("aria-expanded", String(shown));
  };
  button.addEventListener("pointerenter", () => show(true));
  button.addEventListener("pointerleave", () => show(kept));
  button.addEventListener("focus", () => show(true));
  button.addEventListener("blur", () => {
    kept = false;
    show(false);
  });
  button.addEventListener("click", (event) => {
    // In a label: not a click on its field.
    event.preventDefault();
    kept = !kept;
    show(kept);
  });
  return button;
}
