// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Reads {fields, botcheck} from stdin, writes what web/suggestion.js makes of them.
import { readFileSync } from "node:fs";
import { suggestionBody, issueAddress, FORM_KEY } from "../../web/suggestion.js";

const { fields, botcheck } = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify({ body: suggestionBody(fields, botcheck), issue: issueAddress(fields), key: FORM_KEY }));
