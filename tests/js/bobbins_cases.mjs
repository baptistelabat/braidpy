// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/bobbins.js, a shape's bobbins going round its track plan, for the
// shapes and moments in the file named (a JSON list of [shape, shown]):
// where each bobbin is.  Prints JSON for tests/test_bobbins_js.py.

import fs from "node:fs";

const { bobbinsAt } = await import("../../web/bobbins.js");
const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify(cases.map(([shape, shown]) => bobbinsAt(shape, shown).at)));
