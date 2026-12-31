# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""What is known of a braid, for the page's info card: its word and crossings,
its permutation, how many times it is repeated before it is pure, and its
Garside normal form."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from contextvars import ContextVar
from typing import Any

import numpy as np

from braidpy.apps.web._settings import (
    MOST_BRAIDS_CLASSIFIED,
    MOST_CROSSINGS_CLASSIFIED,
    MOST_CROSSINGS_NORMAL,
    MOST_NORMAL_FORM_DRAWN,
    MOST_STRANDS_CLASSIFIED,
    MOST_STRANDS_NORMAL,
)
from braidpy.apps.web._types import Cabled, Garside, Info

#: Whether the braid's kind is left for later (:func:`braidpy.apps.web.classify`),
#: by a page that draws the braid first: some braids of a few dozen crossings
#: take seconds to classify here, a minute in a browser.
_KIND_LATER: ContextVar[bool] = ContextVar("kind_later", default=False)


def _normal_form_drawn(
    half_twists: int, factors: tuple[tuple[int, ...], ...], n_strands: int
) -> tuple[str, list[int]] | None:
    """A normal form as the word to draw and where its half twists and
    permutation braids begin; None if it is empty or too long to draw."""
    from braidpy.garside_canonical_form import normal_form_marks, normal_form_word

    form = (half_twists, factors)
    normal = normal_form_word(form, n_strands)
    if not 0 < len(normal) <= MOST_NORMAL_FORM_DRAWN:
        return None
    return " ".join(str(g) for g in normal), normal_form_marks(form, n_strands)


def _normal_form_typed(word: Sequence[int], n_strands: int) -> Garside | None:
    """The normal form of a word as it is typed, once, to set its parts
    apart in the diagram: a word made several times has the whole braid's
    in its facts (``garside``), not its own.  None where it is not drawn
    (:data:`MOST_NORMAL_FORM_DRAWN`, and the limits of :func:`_braid_info`)."""
    from braidpy.braid import Braid

    if not word or n_strands > MOST_STRANDS_NORMAL or len(word) > MOST_CROSSINGS_NORMAL:
        return None
    factors = Braid([int(g) for g in word], n_strands).get_canonical_factors()
    least = int(factors.n_half_twist)
    drawn = _normal_form_drawn(least, factors.Ai, n_strands)
    if drawn is None:
        return None
    return {
        "half_twists": least,
        "factors": len(factors.Ai),
        "full_twists": 0,
        "word": drawn[0],
        "marks": drawn[1],
    }


def _braid_info(word: Sequence[int], n_strands: int) -> Info:
    """What is known of a flat braid word: its crossings and permutation."""
    from braidpy.braid import Braid
    from braidpy.one_track import is_uniform
    from braidpy.pure_braid import closing_repeats

    word = [int(g) for g in word]
    info: Info = {
        "word": " ".join(str(g) for g in word),
        "crossings": len(word),
        "exponent_sum": int(sum(np.sign(word))),
    }
    if word:
        braid = Braid(word, n_strands)
        info["permutation"] = [int(p) for p in braid.perm()]
        info["pure"] = bool(braid.is_pure())
        info["pure_after"] = closing_repeats(braid, limit=None)
        # Strands that never cross the others: braids side by side.
        groups = braid.strand_groups()
        if len(groups) > 1:
            info["split"] = [[strand + 1 for strand in group] for group in groups]
        # Every strand doing what its neighbour did a fraction of a period
        # before: one curve at even phases, so a period of at least as many
        # yarns as there are strands (braidpy.one_track).
        info["uniform"] = is_uniform(braid)
        # A shorter word, or the braid in band letters, is found on a braid
        # word's own page, when asked (braidpy.apps.web.rewritten).
        # The Garside normal form costs more the more strands there are:
        # beyond this, minutes in a browser; and taking out each strand in
        # turn to see the braid come apart (Brunnian), more again.
        if n_strands <= MOST_STRANDS_NORMAL and len(word) <= MOST_CROSSINGS_NORMAL:
            factors = braid.get_canonical_factors()
            least = int(factors.n_half_twist)
            most = least + len(factors.Ai)
            if info["pure"]:
                info["brunnian"] = bool(braid.is_brunnian())
            info["garside"] = {
                "half_twists": least,
                "factors": len(factors.Ai),
                # As Braid.full_twists has it, without computing it twice.
                "full_twists": math.floor((least + most) / 4 + 0.5),
            }
            # The normal form as a word, to draw with its parts set apart.
            drawn = _normal_form_drawn(least, factors.Ai, n_strands)
            if drawn is not None:
                info["garside"]["word"], info["garside"]["marks"] = drawn
            # Each strand of another braid made a bundle of strands: the
            # braid of the bundles, and what runs inside each.
            cabled = _cabled(braid)
            if cabled is not None:
                info["cabled"] = cabled
        # Which of periodic, reducible or pseudo-Anosov the braid is
        # (Nielsen–Thurston), now or, for a page, later.
        if (
            n_strands <= MOST_STRANDS_CLASSIFIED
            and len(word) <= MOST_CROSSINGS_CLASSIFIED
        ):
            if _KIND_LATER.get():
                info["kind_later"] = n_strands
            else:
                info.update(_kind(braid))
    return info


def _cabled(braid) -> Cabled | None:
    """The braid as a cable of another, as written or from another point of
    its repeat (:func:`braidpy.cabling.find_cabling`), or None."""
    from braidpy.cabling import find_cabling

    found = find_cabling(braid)
    return None if found is None else _cabled_info(found)


def _cabled_info(found) -> Cabled:
    """A cabling as the card shows it: the start it is read from, if it is
    not the word's own, as a word."""
    return {
        # As short as it is found: a crossing and its inverse is no outer braid.
        "outer": " ".join(str(int(g)) for g in found.outer.shortened().generators),
        "n": found.outer.n_strands,
        "sizes": list(found.sizes),
        "inner": [" ".join(str(int(g)) for g in b.generators) for b in found.inner],
        "laid": found.laid,
        "inside": found.inside,
        "start": (
            ""
            if found.start is None
            else " ".join(str(int(g)) for g in found.start.generators)
        ),
    }


def _kind(braid) -> Info:
    """Which of periodic, reducible or pseudo-Anosov a braid is
    (Nielsen–Thurston): periodicity is cheap, but reducibility asks the
    sliding circuit set, which can still be exponential — no more braids
    looked through than MOST_BRAIDS_CLASSIFIED; past that, no saying (None)."""
    from braidpy.conjugacy import SuperSummitSetTooLarge

    if braid.is_periodic():
        return {"nielsen_thurston": "periodic"}
    from braidpy.round_curves import kept_round_curve

    try:
        curve = kept_round_curve(braid, limit=MOST_BRAIDS_CLASSIFIED)
    except SuperSummitSetTooLarge:
        return {"nielsen_thurston": None}
    if curve is None:
        return {"nielsen_thurston": "pseudo-Anosov"}
    # Reducible: its bundles, wherever in the braid they come together
    # (find_cabling's conjugates), the super summit set looked through again.
    from braidpy.cabling import find_cabling

    kind: Info = {"nielsen_thurston": "reducible"}
    kind["round_curve"] = {
        "first": curve.first + 1,
        "last": curve.last + 1,
        "n": curve.n_strands,
        "conjugate": " ".join(str(int(g)) for g in curve.conjugate.generators),
        "conjugator": " ".join(str(int(g)) for g in curve.conjugator.generators),
        "strands": [q + 1 for q in curve.tube()],
    }
    try:
        found = find_cabling(braid, conjugates=True, limit=MOST_BRAIDS_CLASSIFIED)
    except SuperSummitSetTooLarge:
        found = None
    if found is not None:
        kind["cabled"] = _cabled_info(found)
    return kind


def _unit(info: Info, word: Sequence[int], n_strands: int, repeated: str) -> Info:
    """Says in ``info`` how many of the braid's unit — its word repeated, or
    its moves' cycle, as ``repeated`` names it — make a pure braid."""
    from braidpy.braid import Braid
    from braidpy.pure_braid import closing_repeats

    word = [int(g) for g in word]
    info["pure_after"] = (
        closing_repeats(Braid(word, n_strands), limit=None) if word else 1
    )
    info["repeated"] = repeated
    return info


def _disk_unit(
    info: Info,
    cycles: Callable[[int], tuple[Any, Any, int]],
    clockwise: bool,
    repeated: str = "cycle",
) -> Info:
    """:func:`_unit` for a disk braid, whose ``cycles(k)`` are the start,
    steps and slots of ``k`` cycles of its moves.  A braid that creeps round the disk
    from cycle to cycle, as kongo gumi does, is not its first cycle repeated:
    its cycles are counted until the braid is pure, up to
    :data:`_MOST_CYCLES`."""
    from braidpy.annulus_braid import solid_word
    from braidpy.braid import Braid
    from braidpy.geometry.take_off import disk_annular_word
    from braidpy.pure_braid import closing_repeats

    def repeats(k: int) -> int | None:
        """How many of ``k`` cycles make a pure braid."""
        start, steps, n_slots = cycles(k)
        annular, n = disk_annular_word(start, steps, n_slots, clockwise=clockwise)
        word = solid_word(annular, n)
        return closing_repeats(Braid(word, n), limit=None) if word else 1

    k: int | None = repeats(1)
    if k and k > 1 and repeats(k) != 1:
        k = next((k for k in range(2, _MOST_CYCLES + 1) if repeats(k) == 1), None)
    info["pure_after"] = k
    info["repeated"] = repeated
    return info


# Cycles counted, at most, to find when a creeping disk braid is pure.
_MOST_CYCLES = 64


def _disk_info(start, steps, n_slots: int, clockwise: bool) -> Info:
    """A disk braid's word, read round the ring and with the middle solid."""
    from braidpy.annulus_braid import solid_word
    from braidpy.geometry.take_off import disk_annular_word

    annular, n = disk_annular_word(start, steps, n_slots, clockwise=clockwise)
    info = _braid_info(solid_word(annular, n), n)
    info["annular_word"] = " ".join(str(g) for g in annular)
    # Read round the disk's middle, the origin of its drawing.
    info["ring_center"] = [0.0, 0.0]
    return info
