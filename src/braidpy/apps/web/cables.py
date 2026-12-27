# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braids of braids for Braid Studio (:mod:`braidpy.cabling`): a braid
word whose every strand is a bundle of strands, side by side, twisted or
braided inside, made as the braid word of all of them is
(:mod:`braidpy.apps.web.words`), each bundle in shades of one colour."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

from braidpy.apps.web._result import grouped
from braidpy.apps.web._settings import Cabled
from braidpy.apps.web._types import Example, Result, Source, Spec
from braidpy.braidword import parse_word
from braidpy.utils import bundle_colors


def _sizes(text: str, n_strands: int) -> list[int]:
    """How many strands each bundle has: one number for every strand, or
    one for each."""
    try:
        sizes = [int(token) for token in text.replace(",", " ").split()]
    except ValueError:
        raise ValueError(
            "Give how many strands each bundle has: 2 for every one, or one "
            "number each, as 2 1 3."
        ) from None
    if len(sizes) == 1:
        sizes *= n_strands
    if len(sizes) != n_strands:
        raise ValueError(
            f"{len(sizes)} bundles for {n_strands} strands: give one number, or "
            "one for each strand."
        )
    if not all(1 <= k <= Cabled.most_in_bundle for k in sizes):
        raise ValueError(f"A bundle has 1 to {Cabled.most_in_bundle} strands.")
    if sum(sizes) > Cabled.most_strands:
        raise ValueError(
            f"That is {sum(sizes)} strands in all: {Cabled.most_strands} at most."
        )
    return sizes


def _inside(spec: Spec, size: int) -> Any:
    """What runs in a bundle of ``size`` strands each repeat: nothing; so
    many half turns of the whole bundle; or a braid word of its own, on as
    many of its strands as the word needs."""
    from braidpy.braid import Braid
    from braidpy.catalogs.braids import garside_half_twist_braid

    inside = Cabled.inside.read(spec)
    if inside not in Cabled.insides:
        raise ValueError("A bundle is laid side by side, twisted or braided.")
    if size == 1 or inside == "laid":
        return Braid([], size)
    if inside == "twisted":
        turns = Cabled.half_turns.read(spec)
        half = garside_half_twist_braid(size)
        return half**turns if turns >= 0 else half.inverse() ** -turns
    word = parse_word(Cabled.inner.read(spec))
    needed = max((abs(g) for g in word), default=0) + 1
    if needed > size:
        # A bundle too small for the word is laid.
        return Braid([], size)
    return Braid(word, size)


def cabled_word(spec: Spec) -> tuple[list[int], int, int, list[int]]:
    """The braid of every strand: its word made once, how many strands,
    how many times it is made, and how many strands each bundle has, by
    the strand of the braid word it starts as.

    Made through every repeat, the word made once is the cable of one
    repeat, made over again, where bundles alike or a pure braid bring each
    inner braid back to its own bundle; otherwise, and with the inside all
    at one end, the whole braid is made once.
    """
    from braidpy.braid import Braid
    from braidpy.cabling import cable, cable_each, side_by_side, slid_to_end

    word = parse_word(Cabled.word.read(spec))
    if not word:
        raise ValueError("Give the braid word whose strands are bundles, as 1 -2.")
    needed = max(abs(g) for g in word) + 1
    n = Cabled.n_strands.read(spec, default=needed)
    if n < needed:
        raise ValueError(f"σ{needed - 1} needs at least {needed} strands.")
    repeat = Cabled.repeat.read(spec)
    where = Cabled.where.read(spec)
    if where not in Cabled.wheres:
        raise ValueError("The inside is made through every repeat, or at one end.")
    sizes = _sizes(Cabled.sizes.read(spec), n)
    outer = Braid(word, n)
    inner = [_inside(spec, k) for k in sizes]
    if where == "each":
        once = cable_each(outer, inner, 1)
        if cable_each(outer, inner, repeat).generators == once.generators * repeat:
            return list(once.generators), once.n_strands, repeat, sizes
        made = cable_each(outer, inner, repeat)
        return list(made.generators), made.n_strands, 1, sizes
    whole = outer**repeat
    inside = [b**repeat for b in inner]
    if where == "start":
        made = cable(whole, inside)
    else:
        laid = [Braid([], k) for k in sizes]
        made = cable(whole, laid) * side_by_side(slid_to_end(whole, inside))
    return list(made.generators), made.n_strands, 1, sizes


def _from_cabled(spec: Spec) -> Result:
    from braidpy.apps.web.words import _from_word, _shortened

    word, n, repeat, sizes = cabled_word(spec)
    if not word:
        raise ValueError("Those bundles cross nothing: give a braid word that does.")
    result = _from_word(
        {
            **spec,
            "layout": "row",
            "word": " ".join(str(g) for g in word),
            "n_strands": n,
            "repeat": repeat,
        }
    )
    times = Cabled.repeat.read(spec)
    result["title"] = f"Cabled braid word {_shortened(Cabled.word.read(spec))}" + (
        f", {times} times" if times > 1 else ""
    )
    # Each bundle in shades of its strand's colour, lighter and darker in
    # turn about it.
    colors = bundle_colors(sizes, Cabled.shade_step)
    for strand, color in zip(result["strands"], colors):
        strand["colour"] = color
    grouped(
        result,
        "Bundle",
        [bundle for bundle, size in enumerate(sizes) for _ in range(size)],
        [k for size in sizes for k in range(size)],
    )
    # The bundles come first: what a cable is made of, before the loops of
    # its closure.
    result["groupings"].sort(key=lambda kind: kind["name"] != "Bundle")
    return result


def _cabled_entry() -> Source:
    return {
        "title": "Braid of braids",
        "defaults": dict(Cabled.starts),
        "examples": cast(list[Example], Cabled.examples),
    }


SOURCES: dict[str, tuple[Callable[[], Source], Callable[[Spec], Result]]] = {
    "cabled": (_cabled_entry, _from_cabled)
}
