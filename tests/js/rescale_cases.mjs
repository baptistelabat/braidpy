// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/rescale.js, the page's rescaling of a disk braid: each case read as
// JSON on stdin, a disk of `from` slots taken to one of `to`.  The module
// is imported from the directory given, where tests/test_rescale_js.py put
// it.  Prints JSON: each case's slots, moves and turn on the other disk.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const { keptMark, turned } = await import(pathToFileURL(`${process.argv[2]}/rescale.mjs`));
const cases = JSON.parse(readFileSync(0, "utf8"));
const taken = cases.map(({ slots, moves, shift, from, to }) => ({
  slots: (slots ?? []).map((slot) => keptMark(slot, from, to)),
  moves: (moves ?? []).map(([a, b]) => [keptMark(a, from, to), keptMark(b, from, to)]),
  shift: turned(shift ?? 0, from, to),
}));
console.log(JSON.stringify(taken));
