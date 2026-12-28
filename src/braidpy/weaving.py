# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A woven fabric as a braid: one weft strand going back and forth over and
under the warp.

The warp threads lie side by side and never cross each other; the weft starts
beside the first, passes across them all, and comes back.  Each time it meets
a thread it goes over or under, a crossing σᵢ or its inverse: so a weave, the
pattern of over and under, is a braid, on one strand more than there are
warp threads.  Its word is read as :func:`weft_word` writes it; the six common
weaves are in :mod:`braidpy.catalogs.weaves`.

A pattern is a list of picks, one string per pass of the weft, each letter a
warp thread, ``o`` if the weft goes over it, ``u`` if under.  Picks go
out and back, the first from left to right: the weft crossing the thread
``k`` is σₖ₊₁ whichever way it goes, positive when the strand on the left is
over, as everywhere in braidpy (σᵢ: the strand in place i − 1 passes over),
so the weft over a thread is σ going out and σ⁻¹ coming back.  After an even
number of picks the weft is home and the braid pure; after an odd number, on
the right (:func:`weft_word` repeats the pattern as often as it asks).
"""

from __future__ import annotations

from collections.abc import Sequence

__all__ = ["warp_count", "weft_word"]

#: Over and under, as a pick writes them.
OVER = "o"
UNDER = "u"


def warp_count(picks: Sequence[str]) -> int:
    """The warp threads a pattern is for: the length of its picks, all the
    same.

    Raises:
        ValueError: If there are no picks, or they differ in length or hold
            other letters than ``o`` and ``u``.
    """
    if not picks:
        raise ValueError("A weave has at least one pick.")
    width = len(picks[0])
    for pick in picks:
        if len(pick) != width or set(pick) - {OVER, UNDER} or not width:
            raise ValueError(
                f"A pick is warp threads, o or u, all of one number: not {pick!r}."
            )
    return width


def weft_word(picks: Sequence[str], times: int = 1) -> list[int]:
    """The braid word of a weave: the weft crossing every warp thread of
    every pick, out, then back, then out again.

    Args:
        picks: The pattern, a string of ``o`` and ``u`` per pass of the weft.
        times: How many times the pattern is woven.

    Returns:
        Signed generators on ``warp_count(picks) + 1`` strands: the weft is
        strand 1 at the start, and the warp threads the others.
    """
    width = warp_count(picks)
    word: list[int] = []
    for k in range(times * len(picks)):
        pick = picks[k % len(picks)]
        out = k % 2 == 0
        threads = range(width) if out else range(width - 1, -1, -1)
        for thread in threads:
            over = pick[thread] == OVER
            word.append((thread + 1) * (1 if over == out else -1))
    return word
