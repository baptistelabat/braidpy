// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/section.js, how wide a braid is across, on the yarns given in the
// file named: {strands, diameter}.  Prints JSON for tests/test_section_js.py.

import fs from "node:fs";

const { widestAcross } = await import("../../web/section.js");
const { strands, diameter } = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify(widestAcross(strands, diameter)));
