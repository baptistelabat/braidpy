# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braid Studio's braids of braids (braidpy.apps.web.cables)."""

import pytest

from braidpy.apps.web import build
from braidpy.apps.web._settings import Cabled
from braidpy.apps.web.cables import cabled_word
from braidpy.braid import Braid
from braidpy.cabling import cable, cable_each
from braidpy.utils import PALETTE, shaded

PLAIT = Braid([1, -2], 3)


def _spec(**given):
    return {"source": "cabled", **Cabled.starts, **given}


def test_a_plait_of_twisted_pairs_is_the_plait_cabled_a_twist_each_repeat():
    word, n, repeat, sizes = cabled_word(_spec())
    twist = Braid([1], 2)
    assert (n, repeat, sizes) == (6, 6, [2, 2, 2])
    assert Braid(word * repeat, n) == cable_each(PLAIT, [twist] * 3, 6)


@pytest.mark.parametrize("sizes", ["2", "2 1 3"])
def test_the_inside_made_anywhere_along_is_the_same_braid(sizes):
    """Through every repeat, all at the start or all at the end: the inside
    slides along its bundles, and the braid is one."""
    braids = []
    for where in Cabled.wheres:
        word, n, repeat, _ = cabled_word(_spec(sizes=sizes, where=where, repeat=3))
        braids.append(Braid(word * repeat, n))
    assert braids[0] == braids[1] == braids[2]


def test_a_braided_bundle_too_small_for_its_word_is_laid():
    word, n, repeat, _ = cabled_word(
        _spec(sizes="3 2 3", inside="braided", inner="1 -2", repeat=1)
    )
    inner = [Braid([1, -2], 3), Braid([], 2), Braid([1, -2], 3)]
    assert Braid(word * repeat, n) == cable(PLAIT, inner)


@pytest.mark.parametrize(
    "given, said",
    [
        ({"sizes": "2 2"}, "2 bundles for 3 strands"),
        ({"sizes": "7"}, "1 to 6 strands"),
        ({"sizes": "two"}, "how many strands each bundle has"),
        ({"inside": "knotted"}, "laid side by side, twisted or braided"),
        ({"where": "middle"}, "every repeat, or at one end"),
        ({"word": ""}, "Give the braid word"),
    ],
)
def test_a_braid_of_braids_that_cannot_be_is_refused_saying_why(given, said):
    with pytest.raises(ValueError, match=said):
        cabled_word(_spec(**given))


def test_each_bundle_is_in_shades_of_one_color():
    result = build(_spec(repeat=2), tighten=False)
    colors = [s["colour"] for s in result["strands"]]
    # Each pair: its bundle's colour, then a lighter shade of it.
    for bundle in range(3):
        base = PALETTE[bundle]
        assert colors[2 * bundle : 2 * bundle + 2] == [
            base,
            shaded(base, Cabled.shade_step),
        ]
    assert result["title"] == "Cabled braid word 1 -2, 2 times"


@pytest.mark.slow
@pytest.mark.parametrize("example", Cabled.examples, ids=lambda e: e["title"])
def test_every_example_is_a_cable_the_card_finds(example):
    """Each braid the page offers, made: the card finds its bundles, as many
    strands each as asked, and says whether they are laid."""
    spec = {"source": "cabled", **{k: v for k, v in example.items() if k != "title"}}
    info = build(spec, tighten=False)["info"]
    sizes = example["sizes"].split()
    n = example["n_strands"]
    asked = [int(k) for k in sizes] * (n if len(sizes) == 1 else 1)
    assert info["cabled"]["sizes"] == asked
    assert info["cabled"]["laid"] == (example["inside"] == "laid")
    assert info["cabled"]["inside"] == example["inside"]
