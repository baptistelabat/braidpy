# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A catalog of common weaves, each as the braid of one weft going back and
forth over and under the warp (:mod:`braidpy.weaving`).

A weave is a weaver's draft, data: the threading, the tie-up and the
treadling, from which :func:`pattern` works out the picks, one string of ``o``
(the weft goes over this warp thread) and ``u`` (under) for each pass of the
weft.  Plain, twill, satin and basket weaves; herringbone is a twill threaded
to a point, whose lines reverse across the warp.  Honeycomb, whose ridges and
hollows come of longer floats, wants a draft checked against a source and is
not here yet.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Any

from braidpy.braid import Braid
from braidpy.catalogs.entry import Entry, Link
from braidpy.weaving import drawdown, weft_word

__all__ = ["CATALOG", "WEAVES", "Weave", "pattern", "word_examples"]


@dataclass(frozen=True)
class Weave:
    """A weave, as a weaver's draft (:func:`braidpy.weaving.drawdown`).

    Args:
        title: What it is called, to show.
        threading: The shaft each warp thread goes through, across a repeat.
        tie_up: The shafts each treadle lifts (a rising shed).
        treadling: The treadle trodden for each pick, across a repeat.
        warps: How many warp threads it is woven across: a whole number of
            repeats of the threading.
    """

    title: str
    threading: tuple[int, ...]
    tie_up: Mapping[int, Sequence[int]]
    treadling: tuple[int, ...]
    warps: int


# Four treadles lifting two shafts side by side, in turn: a twill's tie-up.
_TWILL_TIE_UP = {1: (1, 2), 2: (2, 3), 3: (3, 4), 4: (4, 1)}

# The weaves, as drafts.
WEAVES: dict[str, Weave] = {
    # Two shafts, one up and the other down, then the other way: over one,
    # under one.
    "plain": Weave("Plain weave", (1, 2), {1: (1,), 2: (2,)}, (2, 1), 8),
    # Over two, under two, each pick one thread on: diagonal ribs.
    "twill": Weave("Twill 2/2", (1, 2, 3, 4), _TWILL_TIE_UP, (3, 4, 1, 2), 8),
    # Five threads: each pick lifts one shaft, the next two on, so no two
    # meet: over four, under one, a smooth face.
    "satin": Weave(
        "Satin, 5-end",
        (1, 2, 3, 4, 5),
        {k: (k,) for k in range(1, 6)},
        (1, 3, 5, 2, 4),
        10,
    ),
    # Plain weave in pairs of threads and of picks.
    "basket": Weave(
        "Basket weave 2×2", (1, 2, 3, 4), {1: (1, 2), 2: (3, 4)}, (2, 2, 1, 1), 8
    ),
    # A twill threaded to a point, whose diagonals reverse half way across:
    # chevrons.
    "herringbone": Weave(
        "Herringbone twill",
        (1, 2, 3, 4, 4, 3, 2, 1),
        _TWILL_TIE_UP,
        (3, 4, 1, 2),
        8,
    ),
}

WEAVING = Link(
    "Weaving: basic weaves (Wikipedia)", "page", "https://en.wikipedia.org/wiki/Weaving"
)


def pattern(weave: Weave) -> tuple[str, ...]:
    """A weave's picks, as many warp threads wide as it is woven on."""
    return drawdown(weave.threading, weave.tie_up, weave.treadling, weave.warps)


def _braid(weave: Weave) -> Braid:
    """The weave as a braid: its picks woven, twice if they are an odd number
    so that the weft ends where it began."""
    picks = pattern(weave)
    word = weft_word(picks, 1 if len(picks) % 2 == 0 else 2)
    return Braid(tuple(word), len(picks[0]) + 1)


CATALOG: dict[str, Entry[Braid]] = {
    f"weave_{name}": Entry(
        weave.title,
        partial(_braid, weave),
        (WEAVING,),
    )
    for name, weave in WEAVES.items()
}

# An example is woven this many times, as many as show the pattern.
_TIMES = 2


def word_examples() -> list[dict[str, Any]]:
    """The weaves as braid words to try (Braid Studio's examples): each
    entry's word as it is woven, repeated ``_TIMES``.

    Returns:
        Per weave, its ``word``, ``n_strands``, ``repeat`` and ``title``.
    """
    examples = []
    for entry in CATALOG.values():
        braid = entry.make()
        examples.append(
            {
                "word": " ".join(str(g) for g in braid.generators),
                "n_strands": braid.n_strands,
                "repeat": _TIMES,
                "title": entry.title,
            }
        )
    return examples
