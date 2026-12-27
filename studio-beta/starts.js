// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Where a braid's strands start, edited on the drawing at its very first
// step (editor.js): a strand put in a slot, started somewhere else, taken
// out; a sinnet's spaces holding one more strand, or one fewer.
//
// Not braid maths, only the text of a description edited as "Undo move"
// edits it, so nothing here is braidpy's to say twice; tests/test_starts_js.py
// runs these on the catalogued braids, and has braidpy make what comes out.
//
// A disk's moves go from slot to slot, and a strand's first move leaves
// the slot it starts in: started somewhere else, that move leaves from
// there; taken out, the moves it makes go with it.

/** The slots the strands start in, one more strand started in `slot`. */
export function startAdded(slots, slot) {
  return [...slots, slot];
}

/**
 * The strand starting in `from` starts in `to`.
 *
 * Its first move leaves `to` now: no other strand comes to `from` before
 * the one in it leaves, so the first move leaving it is its own.
 *
 * @returns {{slots: number[], moves: number[][]}}
 */
export function startMoved(slots, moves, from, to) {
  const first = moves.findIndex(([source]) => source === from);
  return {
    slots: slots.map((slot) => (slot === from ? to : slot)),
    moves: moves.map((move, i) => (i === first ? [to, ...move.slice(1)] : move)),
  };
}

/**
 * The strand starting in `slot` taken out, with the moves it makes: it is
 * followed from slot to slot, a move leaving the slot it is in its own.
 *
 * @returns {{slots: number[], moves: number[][]}}
 */
export function startRemoved(slots, moves, slot) {
  let at = slot;
  return {
    slots: slots.filter((each) => each !== slot),
    moves: moves.filter(([source, target]) => {
      if (source !== at) return true;
      at = target;
      return false;
    }),
  };
}

/** How many strands each of a sinnet's spaces holds, with one more in `space`. */
export function spaceAdded(counts, space) {
  return counts.map((count, i) => (i === space - 1 ? count + 1 : count));
}

/** A strand fewer in `space`, never less than none. */
export function spaceTaken(counts, space) {
  return counts.map((count, i) => (i === space - 1 ? Math.max(0, count - 1) : count));
}

/** A strand started in `to` rather than `from`. */
export function spaceMoved(counts, from, to) {
  return spaceAdded(spaceTaken(counts, from), to);
}
