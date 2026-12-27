// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/movetext.js reading the moves typed in the file named (a JSON list of
// texts): the steps each makes, and the text its moves are written back as.
// Prints JSON for tests/test_move_text_js.py.

import fs from "node:fs";

const { spans, pairs, movesTyped } = await import("../../web/movetext.js");
const texts = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
console.log(
  JSON.stringify(
    texts.map((text) => ({
      steps: spans(text).map(({ moves }) => moves),
      written: movesTyped(pairs(text)),
    })),
  ),
);
