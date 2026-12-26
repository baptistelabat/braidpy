// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/starts.js, a braid's strands started elsewhere, put in or taken out,
// for the cases in the file named (a JSON list of {op, args}): what each
// gives.  Prints JSON for tests/test_starts_js.py.

import fs from "node:fs";

const starts = await import("../../web/starts.js");
const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify(cases.map(({ op, args }) => starts[op](...args))));
