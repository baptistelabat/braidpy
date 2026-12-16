// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A braid word read as it is typed, and written back.

// braidpy.braidword.parse_process, in JavaScript: 1 -2, s1 s2^-1 or aB,
// crossings made at once in parentheses, (1 3) -2, one level deep.  The
// steps, each a generator or a list of them; tests/test_word_js.py runs
// both.
const TOKEN =
  /\(|\)|[sσ](\d+|[₀-₉]+)(\^\(?-1\)?|⁻¹)?|[+-]?\d+|[\s,;.]+/y;
const SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉";

export function parseSteps(text) {
  text = text.trim();
  if (!text) return [];
  if (/^[A-Za-z]+$/.test(text) && !/[sσ]\d/.test(text)) {
    return [...text].map((c) =>
      c === c.toLowerCase() ? c.charCodeAt(0) - 96 : -(c.charCodeAt(0) - 64),
    );
  }
  const steps = [];
  let group = null;
  TOKEN.lastIndex = 0;
  while (TOKEN.lastIndex < text.length) {
    const at = TOKEN.lastIndex;
    const match = TOKEN.exec(text);
    if (!match) throw new Error(`Cannot read “${text.slice(at)}” as a generator.`);
    const [token, index, inverse] = match;
    if (/^[\s,;.]/.test(token)) continue;
    if (token === "(") {
      if (group) throw new Error("Steps are grouped one level deep.");
      group = [];
      continue;
    }
    if (token === ")") {
      if (!group) throw new Error("A parenthesis closes no group.");
      steps.push(group);
      group = null;
      continue;
    }
    const digits = index && [...index].map((c) => (SUBSCRIPTS.includes(c) ? SUBSCRIPTS.indexOf(c) : c));
    const g = index ? (inverse ? -1 : 1) * Number(digits.join("")) : Number(token);
    if (g === 0) throw new Error("Generators are numbered from 1.");
    (group || steps).push(g);
  }
  if (group) throw new Error("A group is left open.");
  return steps;
}

// Steps written back as a word, a step of several crossings in parentheses,
// as parseSteps reads them.
export function writeSteps(steps) {
  return steps
    .map((step) => (Array.isArray(step) ? (step.length > 1 ? `(${step.join(" ")})` : `${step[0]}`) : `${step}`))
    .join(" ");
}

// braidpy.braidword.parse_band_word, in JavaScript: 4:1 2:1 1:3, t:s for
// a_ts, strands t > s crossing, and s:t for its inverse; a letter a step.
// The letters, each [first, second]; tests/test_word_js.py runs both.
export function parseBand(text) {
  const letters = [];
  for (const token of text.trim().split(/[\s,;]+/)) {
    if (!token) continue;
    const pair = /^(\d+):(\d+)$/.exec(token);
    if (!pair) throw new Error(`Cannot read “${token}” as a band letter: write 4:1.`);
    const [first, second] = [Number(pair[1]), Number(pair[2])];
    if (first === second || Math.min(first, second) < 1) {
      throw new Error(`A band letter crosses two strands from 1 on, not “${token}”.`);
    }
    letters.push([first, second]);
  }
  return letters;
}

// Band letters written back, as parseBand reads them
// (braidpy.band_canonical_form.band_text).
export function writeBand(letters) {
  return letters.map(([first, second]) => `${first}:${second}`).join(" ");
}
