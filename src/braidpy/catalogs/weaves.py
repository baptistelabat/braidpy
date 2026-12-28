# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A catalog of common weaves, each as the braid of one weft going back and
forth over and under the warp (:mod:`braidpy.weaving`).

A weave is data: its picks, one string of ``o`` (the weft goes over this warp
thread) and ``u`` (under) for each pass of the weft, as many threads as the
pattern takes to repeat; :func:`pattern` lays it across as many as asked.
Plain, twill, satin and basket weaves; herringbone is a twill whose lines
reverse across the warp.  Honeycomb, whose ridges and hollows come of longer
floats, wants a verified draft and is not here yet.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import Any

from braidpy.braid import Braid
from braidpy.catalogs.entry import Entry, Link
from braidpy.weaving import weft_word

__all__ = ["CATALOG", "WEAVES", "Weave", "pattern", "word_examples"]


@dataclass(frozen=True)
class Weave:
    """A weave.

    Args:
        title: What it is called, to show.
        picks: One string per pass of the weft, ``o`` over a warp thread and
            ``u`` under: the pattern's repeat, or the whole width if it
            does not repeat across.
        warps: How many warp threads it is woven across: a whole number of
            repeats.
        repeats_across: Whether the pattern repeats across the warp, or is
            as wide as it is.
    """

    title: str
    picks: tuple[str, ...]
    warps: int
    repeats_across: bool = True


# The weaves: how a weaver draws them, picks from the first up.
WEAVES: dict[str, Weave] = {
    # Over one, under one: each pick the one before, the other way.
    "plain": Weave("Plain weave", ("ou", "uo"), 8),
    # Over two, under two, each pick shifted one thread: diagonal ribs.
    "twill": Weave("Twill 2/2", ("oouu", "uoou", "uuoo", "ouuo"), 8),
    # Five threads: over four, under one, the one shifted two threads a pick,
    # so no two meet: a smooth face.
    "satin": Weave("Satin, 5-end", ("uoooo", "oouoo", "oooou", "ouooo", "ooouo"), 10),
    # Plain weave in pairs of threads and of picks.
    "basket": Weave("Basket weave 2×2", ("oouu", "oouu", "uuoo", "uuoo"), 8),
    # A twill whose diagonals reverse half way across: chevrons.
    "herringbone": Weave(
        "Herringbone twill",
        ("oouuuuoo", "uoouuoou", "uuoooouu", "ouuoouuo"),
        8,
        False,
    ),
}

WEAVING = Link(
    "Weaving: basic weaves (Wikipedia)", "page", "https://en.wikipedia.org/wiki/Weaving"
)


def pattern(weave: Weave) -> tuple[str, ...]:
    """A weave's picks, laid across as many warp threads as it is woven on:
    the repeat as often as it takes."""
    if not weave.repeats_across:
        return weave.picks
    width = len(weave.picks[0])
    return tuple(
        (pick * -(-weave.warps // width))[: weave.warps] for pick in weave.picks
    )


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
