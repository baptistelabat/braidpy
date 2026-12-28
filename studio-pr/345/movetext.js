// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The moves of a disk or a sinnet as typed, and back: ``1>15, (17>31, 25>7)``,
// the moves in a parenthesis made at the same time.  Reading them is
// braidpy's (apps.web._spec.parse_move_groups); this reads the same, to step
// through them on the page, and tests/test_move_text_js.py has both read the
// same texts.

// The moves typed, each [from, to, step]: the step it is made in, the
// moves of a parenthesis being made at the same time (see spans).
export function pairs(text) {
  return spans(text).flatMap(({ moves }, step) => moves.map(([a, b]) => [a, b, step]));
}

// Each step typed, and where it is in the text: a move, from its first number
// to the end of its second, or two moves or more made at the same time, in a
// parenthesis, as braidpy reads them (apps.web._spec.parse_move_groups); a
// parenthesis round one move is that move.
export function spans(text) {
  const out = [];
  let held = [];
  const take = (number, index) => {
    held.push({ value: Number(number), index, end: index + number.length });
    if (held.length < 2) return;
    const [a, b] = held;
    out.push({ moves: [[a.value, b.value]], start: a.index, end: b.end });
    held = [];
  };
  for (const found of String(text).matchAll(/\(([^()]*)\)|\d+/g)) {
    if (found[0][0] !== "(") {
      take(found[0], found.index);
      continue;
    }
    const inside = [...found[1].matchAll(/\d+/g)];
    if (inside.length >= 4 && inside.length % 2 === 0) {
      const numbers = inside.map(Number);
      const moves = [];
      for (let i = 0; i < numbers.length; i += 2) moves.push([numbers[i], numbers[i + 1]]);
      out.push({ moves, start: found.index, end: found.index + found[0].length });
    } else {
      for (const number of inside) take(number[0], found.index + 1 + number.index);
    }
  }
  return out;
}

// Moves, each [from, to, step], as typed: those of a step of several in a
// parenthesis, as spans reads them.
export function movesTyped(list) {
  const steps = [];
  for (const move of list) {
    const last = steps[steps.length - 1];
    if (last && move[2] !== undefined && last[0][2] === move[2]) last.push(move);
    else steps.push([move]);
  }
  return steps
    .map((step) => {
      const text = step.map(([a, b]) => `${a}>${b}`).join(", ");
      return step.length > 1 ? `(${text})` : text;
    })
    .join(", ");
}
