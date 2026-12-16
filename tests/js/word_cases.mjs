// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// web/word.js, braid words read in steps, for the texts in the file
// named (a JSON list): each one's steps, or its error's message; with
// "band" after it, read as band letters.  Prints JSON for
// tests/test_word_js.py.

import fs from "node:fs";

const { parseBand, parseSteps, writeBand, writeSteps } = await import("../../web/word.js");
const [parse, write] = process.argv[3] === "band" ? [parseBand, writeBand] : [parseSteps, writeSteps];
const texts = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
console.log(
  JSON.stringify(
    texts.map((text) => {
      try {
        const steps = parse(text);
        return { steps, again: parse(write(steps)) };
      } catch (error) {
        return { error: error.message };
      }
    }),
  ),
);
