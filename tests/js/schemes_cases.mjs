// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/schemes.js colouring the cases in the file named (a JSON list of
// {op, args}): what each gives.  Prints JSON for tests/test_schemes_js.py.

import fs from "node:fs";

const schemes = await import("../../web/schemes.js");
const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify(cases.map(({ op, args }) => schemes[op](...args))));
