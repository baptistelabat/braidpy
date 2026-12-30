// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A link that makes another braid, as the card's "Make it as…" and "Also made
// as" are: a real link, to the address that makes it, so that the browser's
// own menu can open it in a new tab or window and its address shows; and a
// plain click makes it here, as a button did, without loading the page again.

import { writeSpec } from "./spec.js?v=9c4cef97a1";
import { submit } from "./workers.js?v=9c4cef97a1";

// The address that makes a braid: the page's own, with the braid in its
// fragment, as workers.js writes it.
export function braidAddress(spec) {
  return "#" + new URLSearchParams(Object.entries(spec).map(([key, value]) => [key, String(value)])).toString();
}

export function makeLink(text, spec, title) {
  const link = document.createElement("a");
  link.className = "link";
  link.href = braidAddress(spec);
  link.textContent = text;
  if (title) link.title = title;
  link.addEventListener("click", (event) => {
    // Another button, or a key held, is the browser's: a new tab, a download.
    if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    writeSpec(spec);
    submit();
  });
  return link;
}
