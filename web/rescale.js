// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Rescaling a disk braid from one disk to another, the one implementation
// behind the page's fields (braidpy.catalogs.mobidai.CatalogedMobidai.rescaled
// is its Python twin, and a test runs both and compares them).
//
// Slot ``s`` of ``n`` runs from mark ``s - 1`` to mark ``s``, clockwise from
// the top: slot 1 starts at the top mark, slot ``n`` ends there, and the top
// lies between them.  On the other disk each slot keeps the mark it starts
// from — 1 of 32 stays 1 of 64, 17 of 32 is 33 of 64, 32 of 32 is 63 of 64.

/**
 * The slot of a disk of `to` slots starting at the mark slot of `from`
 * slots starts from.
 */
export function keptMark(slot, from, to) {
  return (
    1 + (((Math.floor(((slot - 1) * to) / from) % to) + to) % to)
  );
}

/**
 * How far the turn after a cycle goes on the other disk, in slots: as far
 * again, in the same share of the rim, to the closest slot — and when the
 * two are as far, to the even one, as Python's round gives.
 */
export function turned(shift, from, to) {
  const asFar = (shift * to) / from;
  const below = Math.floor(asFar);
  if (asFar - below === 0.5) return below % 2 === 0 ? below : below + 1;
  return Math.round(asFar);
}
