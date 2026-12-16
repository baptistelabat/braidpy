# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Disk braids for the web page: kumihimo, mobidai, sinnets."""

import math

import pytest
from web_checks import check

from braidpy.apps.web import build, catalog
from braidpy.apps.web._settings import Sinnet


def test_a_kumihimo_pattern():
    result = build(
        {
            "source": "kumihimo",
            "pattern": "SR",
            "n_strands": 8,
            "repeat": 2,
            "iterations": 20,
        }
    )
    check(result, 8)
    assert "annular_word" in result["info"]


@pytest.mark.parametrize(
    "spec, message",
    [
        ({"source": "kumihimo", "pattern": "SX"}, "S \\(swap\\)"),
        ({"source": "kumihimo", "n_strands": 6}, "multiple of four"),
        ({"source": "mobidai", "name": "nope"}, "No mobidai"),
        ({"source": "sinnet", "name": "nope"}, "No sinnet"),
    ],
)
def test_what_cannot_be_made_is_explained(spec, message):
    with pytest.raises(ValueError, match=message):
        build(spec)


def test_a_disk_braid_is_made_in_step_with_its_crossings():
    from braidpy.catalogs.mobidai import KONGO_8
    from braidpy.geometry.take_off import disk_crossing_steps, mobidai_steps

    result = build(
        {"source": "mobidai", "name": "KONGO_8", "cycles": 2, "iterations": 5}
    )
    start, steps = mobidai_steps(KONGO_8.to_config(), 2)
    _, crossings, made_at = disk_crossing_steps(start, steps, 32)
    clock = result["timeline"]["clock"]
    # Each crossing reaches the fell as the disk makes it, half way into its row.
    assert clock["source"][1:-1] == made_at
    assert all(row % 1 == 0.5 for row in clock["braid"][1:-1])
    assert len(clock["braid"]) == len(crossings) + 2


def test_a_cataloged_disk_braid_asked_for_on_another_disk_is_the_same_braid():
    """A braid asked for on a disk of other slots has its slots, moves and
    turn read at the same marks, each keeping the mark it starts from: the
    same braid, creeping as it does on its own disk."""
    own = build(
        {"source": "mobidai", "name": "KONGO_8", "cycles": 2, "iterations": 5},
        tighten=False,
    )
    wide = build(
        {
            "source": "mobidai",
            "name": "KONGO_8",
            "cycles": 2,
            "iterations": 5,
            "n_slots": 64,
        },
        tighten=False,
    )
    assert wide["info"]["word"] == own["info"]["word"]
    # Made on the disk asked for, not the catalogue's own.
    assert len(wide["timeline"]["slots"]) == 64
    assert len(own["timeline"]["slots"]) == 32


@pytest.mark.parametrize("source", ["mobidai", "sinnet"])
def test_a_cataloged_braid_typed_in_is_the_same_braid(source):
    """What the catalog shows of a braid, made as your own, is that braid."""
    entry = catalog()[source]["entries"][0]
    as_listed = build(
        {"source": source, "name": entry["name"], "cycles": 2, "iterations": 5}
    )
    typed = build(
        {
            "source": source,
            "name": "custom",
            **entry["pattern"],
            "cycles": 2,
            "iterations": 5,
        }
    )
    assert typed["info"]["word"] == as_listed["info"]["word"]
    assert typed["strands"][0]["points"] == as_listed["strands"][0]["points"]
    assert catalog()[source]["entries"][-1]["name"] == "custom"


@pytest.mark.parametrize(
    "spec, message",
    [
        ({"slots": "1 1", "moves": "1>2"}, "same slot"),
        ({"slots": "1 40", "moves": "1>2"}, "numbered from 1 to 32"),
        ({"slots": "1 2", "moves": "1>40"}, "between slots"),
    ],
)
def test_your_own_disk_braid_is_checked(spec, message):
    with pytest.raises(ValueError, match=message):
        build({"source": "mobidai", "name": "custom", "n_slots": 32, **spec})


def test_your_own_sinnet_is_checked():
    with pytest.raises(ValueError, match="between spaces"):
        build({"source": "sinnet", "name": "custom", "counts": "2 1 1", "moves": "1>4"})


def test_a_disk_braid_turns_with_its_disk():
    """Four quarter turns of a kumihimo disk turn its braid once round."""
    result = build(
        {
            "source": "kumihimo",
            "pattern": "SR",
            "n_strands": 8,
            "repeat": 4,
            "iterations": 5,
        }
    )
    turn = result["timeline"]["turn"]
    assert len(turn) == len(result["timeline"]["times"])
    assert abs(abs(turn[-1] - turn[0]) - 2 * math.pi) < 0.2


def test_a_sinnet_disk_is_drawn_with_its_spaces():
    """Seen from above, a sinnet's disk shows its spaces as sectors: a line
    from the middle to the rim between each two, each space's number half
    way between its two lines."""
    result = build(
        {"source": "sinnet", "name": "abok_3044", "cycles": 1}, tighten=False
    )
    view = result["timeline"]
    n_spaces = len(view["slots"])
    rim, *sectors = view["outlines"]
    assert len(sectors) == n_spaces
    for line in sectors:
        (x0, y0), (x1, y1) = line[0], line[-1]
        assert math.hypot(x0, y0) == pytest.approx(0, abs=1e-6)
        assert math.hypot(x1, y1) == pytest.approx(math.hypot(*rim[0]), rel=1e-3)
    boundaries = sorted(
        math.atan2(line[-1][1], line[-1][0]) % (2 * math.pi) for line in sectors
    )
    for x, y, name in view["slots"]:
        angle = math.atan2(y, x) % (2 * math.pi)
        before = max(
            (b for b in boundaries if b < angle), default=boundaries[-1] - 2 * math.pi
        )
        after = min(
            (b for b in boundaries if b > angle), default=boundaries[0] + 2 * math.pi
        )
        assert angle == pytest.approx(
            (before + after) / 2, abs=0.3 * (after - before)
        ), name


@pytest.mark.parametrize(
    "spec",
    [
        {"source": "kumihimo", "pattern": "SR", "n_strands": 8, "repeat": 2},
        {"source": "mobidai", "name": "KONGO_8", "cycles": 2},
        {"source": "sinnet", "name": "abok_3042", "cycles": 2},
    ],
)
def test_how_many_repeats_make_it_pure_counts_its_unit(spec):
    """The repeats asked for are the braid's word, or its moves' cycle: so
    many of them, and no fewer, make a pure braid, whatever was made."""
    unit = build({**spec, "repeat": 1, "cycles": 1}, tighten=False)["info"]
    info = build(spec, tighten=False)["info"]
    assert info["pure_after"] == unit["pure_after"]
    assert info["repeated"] == ("cycle" if "cycles" in spec else "repeat")
    k = unit["pure_after"]
    again = build({**spec, "repeat": k, "cycles": k}, tighten=False)["info"]
    assert again["pure"]
    if k > 1:
        fewer = build({**spec, "repeat": k - 1, "cycles": k - 1}, tighten=False)
        assert not fewer["info"]["pure"]


@pytest.mark.parametrize(
    "spec, made",
    [
        ({"source": "kumihimo", "pattern": "SR", "n_strands": 8, "repeat": 3}, 3),
        ({"source": "mobidai", "name": "KONGO_8", "cycles": 5}, 5),
        ({"source": "sinnet", "name": "abok_3042", "cycles": 2}, 2),
    ],
)
def test_a_braid_says_how_many_repeats_were_made(spec, made):
    """Beside how many repeats make it pure, how many were made — and so
    whether what was made is."""
    info = build(spec, tighten=False)["info"]
    assert info.get("made") == made
    if made:
        assert info["pure"] == (made % info["pure_after"] == 0)


@pytest.mark.parametrize("source", ["kumihimo", "mobidai", "sinnet"])
def test_a_disk_braid_made_from_its_catalog_defaults_is_made_by_default(source):
    """The page starts from the catalog's defaults, and the braid's own where
    it has any (its cycles); a description that gives none of them makes the
    same braid: both read one table."""
    about = catalog()[source]
    name = about["defaults"].get("name")
    own = next(
        (e.get("defaults", {}) for e in about.get("entries", []) if e["name"] == name),
        {},
    )
    given = build(
        {"source": source, **about["defaults"], **own, "iterations": 1},
        tighten=False,
    )
    assumed = build({"source": source, "iterations": 1}, tighten=False)
    assert given == assumed


def _round_a_core(result):
    import numpy as np

    (core,) = [s for s in result["strands"] if s["name"] == "Core"]
    points = np.array(core["points"])
    middle = len(points) // 2
    angles = sorted(
        np.arctan2(*(np.array(s["points"])[middle, 1::-1] - points[middle, 1::-1]))
        for s in result["strands"]
        if s is not core
    )
    return points, np.diff([*angles, angles[0] + 2 * np.pi]).max()


@pytest.mark.parametrize("source", ["kumihimo", "mobidai"])
@pytest.mark.parametrize("core", ["yarn", "rigid"])
def test_a_disk_braids_round_a_core_down_its_middle(source, core):
    """The core stands on the axis, grey, the yarns all round it and none
    through it; a rigid one stays straight.  The word is the yarns' own,
    and the marudai is told of the core, after the yarns."""
    import numpy as np

    from braidpy.apps.web._settings import CORE_COLOR

    plain = build({"source": source})
    result = build({"source": source, "core": core})
    assert len(result["strands"]) == len(plain["strands"]) + 1
    assert result["info"]["word"] == plain["info"]["word"]
    assert result["info"]["closest_approach"] >= 0.99 * result["yarn_diameter"]
    points, widest = _round_a_core(result)
    assert widest < np.pi, "the yarns all round the core"
    assert result["strands"][-1]["colour"] == CORE_COLOR
    if core == "rigid":
        assert np.ptp(points[:, :2], axis=0).max() < 1e-9
    assert result["disk"] == {**plain["disk"], "core": core}
    assert "core" in result["notes"][-1]


def test_a_disk_has_no_core_unless_asked():
    with pytest.raises(ValueError, match="none, yarn, rigid"):
        build({"source": "kumihimo", "core": "own"})


@pytest.mark.parametrize("name", ["lace_dutch", "lace_tubular_8"])
def test_a_lace_braid_made_on_a_marudai_can_have_a_core(name):
    """Made from its card on a marudai, any lace braid can be made round a
    core, even one of four gears, which has no room for one on the machine:
    the core comes after its bobbins, grey, and the marudai is told of it."""
    from braidpy.apps.web._settings import CORE_COLOR

    spec = {"source": "lace", "name": name, "settle": "marudai"}
    plain = build(spec)
    result = build({**spec, "core": "rigid"})
    assert result["strands"][-1]["name"] == "Core"
    assert result["strands"][-1]["colour"] == CORE_COLOR
    assert result["disk"] == {**plain["disk"], "core": "rigid"}
    assert result["info"]["word"] == plain["info"]["word"]


def test_a_sinnet_from_a_shape_is_the_book_s_and_drawn():
    """A triangle of four lines a side, from the page, is the book's #3047,
    its strands and moves, and comes drawn: its lines, each a move on a
    track, and its spaces."""
    from braidpy.catalogs.solid_sinnets import abok_3047

    spec = {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 4}
    result = build({**spec, "cycles": 1, "iterations": 0})
    check(result, abok_3047.n_strands)
    drawn = result["ashley_shape"]
    assert drawn["counts"] == abok_3047.initial_counts_per_space
    assert len(drawn["lines"]) == len(drawn["spaces"]) == 12
    assert drawn["tracks"] == 3
    # Each line the move from its space to the other, as the sinnet makes them.
    moves = [(line["source"], line["target"]) for line in drawn["lines"]]
    assert sorted(moves) == sorted(abok_3047.moves)
    shapes = catalog()["shape"]["shapes"]
    assert set(shapes) == {"square", "diagonal", "triangle", "skew"}
    assert set(shapes["square"]) >= {"oblong", "L", "U", "frame"}


def test_a_parallelogram_from_the_page_draws_3078_s_lines():
    """A parallelogram of 3 by 5 lines on the skewed grid, from the page,
    is drawn with #3078's 14 lines, a third of them halfway between the
    others' crossings."""
    spec = {"source": "shape", "grid": "skew", "shape": "oblong", "size": 3}
    result = build({**spec, "height": 5, "cycles": 1, "iterations": 0})
    drawn = result["ashley_shape"]
    assert len(drawn["lines"]) == len(drawn["spaces"]) == 14
    assert len(drawn["outline"]) == 4


def test_a_shape_s_track_turned_round_and_strands_added():
    """A track turned round runs the other way, each space still giving
    once and taking once; a space named twice holds two strands more."""
    spec = {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 4}
    plain = build({**spec, "cycles": 1, "iterations": 0})["ashley_shape"]
    turned = build({**spec, "turned": "1", "cycles": 1, "iterations": 0})
    turned = turned["ashley_shape"]
    for before, after in zip(plain["lines"], turned["lines"]):
        if before["track"] == 1:
            assert after["start"] == before["end"]
    more = build({**spec, "turned": "1", "extra": "1 1", "cycles": 1, "iterations": 0})
    assert more["ashley_shape"]["counts"][0] == turned["counts"][0] + 2


def test_a_shape_s_own_strands_taken_off():
    """A space named with a minus holds a strand less: one of the shape's
    own taken off, down to none, the moves from it then making nothing."""
    spec = {"source": "shape", "cycles": 1, "iterations": 0}
    plain = build(spec)
    less = build({**spec, "extra": "-3"})
    assert less["ashley_shape"]["counts"][2] == plain["ashley_shape"]["counts"][2] - 1
    assert len(less["strands"]) == len(plain["strands"]) - 1
    # A strand given and one taken off the same space leave it as it was.
    assert (
        build({**spec, "extra": "2 -2"})["ashley_shape"]["counts"]
        == plain["ashley_shape"]["counts"]
    )


@pytest.mark.parametrize(
    "spec, message",
    [
        ({"shape": "circle"}, "No shape"),
        ({"cells": "0,0^ 1,1^"}, "meet at a point|more than one piece"),
        ({"grid": "square", "shape": "triangle"}, "No shape"),
        ({"grid": "hexagonal"}, "No grid"),
        ({"turned": "9"}, "No track"),
        ({"extra": "99"}, "numbered 1 to"),
        ({"extra": "-3 -3 -3"}, "no strand left"),
    ],
)
def test_a_sinnet_from_a_shape_is_checked(spec, message):
    with pytest.raises(ValueError, match=message):
        build({"source": "shape", "iterations": 0, **spec})


def test_a_shape_s_corners_take_strands_more():
    """A strand more at each corner of a triangle of four lines a side is
    the book's #3049."""
    from braidpy.catalogs.solid_sinnets import abok_3049

    spec = {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 4}
    result = build({**spec, "corners": 1, "cycles": 1, "iterations": 0})
    assert result["ashley_shape"]["counts"] == abok_3049.initial_counts_per_space


def test_a_shape_s_cells_are_its_own():
    """A shape is its grid's cells: given, they make it, and it comes with
    them and the cells beside, to add; an L is cut in two triangles' less
    than its oblong, and its lines in pieces where it turns."""
    spec = {
        "source": "shape",
        "grid": "square",
        "shape": "oblong",
        "size": 3,
        "height": 3,
    }
    whole = build({**spec, "cycles": 1, "iterations": 0})["ashley_shape"]
    assert sorted(c["name"] for c in whole["cells"] if c["in"]) == [
        "0,0",
        "0,1",
        "1,0",
        "1,1",
    ]
    notched = build({**spec, "cells": "0,0 1,0 0,1", "cycles": 1, "iterations": 0})
    drawn = notched["ashley_shape"]
    assert sum(c["in"] for c in drawn["cells"]) == 3
    assert "1,1" in [c["name"] for c in drawn["cells"] if not c["in"]]
    assert len(drawn["outline"]) == 6


def test_a_shape_s_cell_is_clickable_only_if_the_shape_stays_one():
    """A cell a click would take off, or add, leaving cells that meet at a
    point only is not offered: in a triangle, its middle cells pointing
    down; each other cell is, and toggling it makes a shape."""
    from braidpy.apps.web import shape_drawing

    spec = {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 4}
    cells = shape_drawing(spec)["cells"]
    taken = [c["name"] for c in cells if c["in"]]
    assert sorted(c["name"] for c in cells if not c["clickable"]) == [
        "0,0v",
        "0,1v",
        "1,0v",
    ]
    for cell in cells:
        now = (
            [n for n in taken if n != cell["name"]]
            if cell["in"]
            else [*taken, cell["name"]]
        )
        if cell["clickable"]:
            shape_drawing({**spec, "cells": " ".join(now)})
        else:
            with pytest.raises(ValueError, match="point only"):
                shape_drawing({**spec, "cells": " ".join(now)})


def test_a_braid_of_the_catalog_is_shown_long_enough_unless_asked_otherwise():
    """A catalogued sinnet short for its width comes with cycles of its own,
    enough to be longer than wide, offered with it to the page; asked for
    other cycles, it is made so."""
    from braidpy.catalogs.solid_sinnets import CATALOG

    own = CATALOG["abok_3072"].cycles
    assert own and own > Sinnet.cycles.default
    entry = next(e for e in catalog()["sinnet"]["entries"] if e["name"] == "abok_3072")
    assert entry["defaults"] == {"cycles": own}
    assert (
        build({"source": "sinnet", "name": "abok_3072"}, tighten=False)["info"]["made"]
        == own
    )
    asked = build({"source": "sinnet", "name": "abok_3072", "cycles": 3}, tighten=False)
    assert asked["info"]["made"] == 3


def test_a_shape_is_drawn_without_its_braid():
    """The drawing Braid Studio shows at once, before the yarns are laid,
    is the one the whole braid comes with."""
    from braidpy.apps.web import shape_drawing

    spec = {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 4}
    spec = {**spec, "cycles": 1, "iterations": 0}
    whole = build(spec, tighten=False)
    assert shape_drawing(spec) == whole["ashley_shape"]


def test_a_shape_s_sinnet_on_ashley_s_stand_is_the_same_braid():
    """The drawing carries the shape's sinnet as your own on Ashley's stand:
    made there, as many cycles, it is the shape's braid."""
    from braidpy.apps.web import shape_drawing

    spec = {
        "source": "shape",
        "grid": "square",
        "shape": "oblong",
        "size": 3,
        "height": 4,
    }
    stand = shape_drawing(spec)["stand"]
    assert (stand["source"], stand["name"]) == ("sinnet", "custom")
    shaped = build({**spec, "cycles": stand["cycles"]}, tighten=False)["info"]
    made = build(stand, tighten=False)["info"]
    assert (made["word"], made["n_strands"]) == (shaped["word"], shaped["n_strands"])


def test_a_shape_s_cells_come_with_their_images_under_its_grid_s_symmetries():
    """A triangle's corner cell is taken onto another corner by a third of a
    turn, onto each of the others by the mirrors through them, and onto
    itself by the mirror through it, left out; by the grid's other
    symmetries, not the triangle's, onto a cell beside it.  An
    oblong's corner onto its three others, across and up and by a half
    turn, but not by a quarter turn nor a diagonal mirror, which take it
    off the grid's cells about the oblong's centre; each image a cell of
    the drawing, by name."""
    from braidpy.apps.web import shape_drawing
    from braidpy.making.ashley import GRID_SYMMETRIES

    triangle = shape_drawing(
        {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 4}
    )
    assert triangle["symmetries"] == list(GRID_SYMMETRIES["triangle"])
    images = {cell["name"]: cell["images"] for cell in triangle["cells"]}
    corner = images["0,0^"]
    assert "mirror 30" not in corner
    assert [corner[name] for name in ("turn 120", "mirror 90", "mirror 150")] == [
        "2,0^",
        "2,0^",
        "0,2^",
    ]
    inside = {cell["name"] for cell in triangle["cells"] if cell["in"]}
    assert corner["turn 60"] not in inside
    assert all(image in images for named in images.values() for image in named.values())
    oblong = shape_drawing(
        {"source": "shape", "grid": "square", "shape": "oblong", "size": 3, "height": 4}
    )
    corner = next(cell for cell in oblong["cells"] if cell["name"] == "0,0")["images"]
    assert sorted(corner) == ["mirror 0", "mirror 90", "turn 180"]
    assert len(set(corner.values())) == 3


def test_a_shapes_braids_are_listed_grid_by_grid_from_a_single_cell():
    """The grid and the shape are set by the braid chosen, locked: so the
    braids come grid by grid, each grid's first a single cell, and every
    shape a grid offers has one."""
    from braidpy.apps.web._settings import Shape
    from braidpy.apps.web.disks import _cells_in

    about = catalog()["shape"]
    examples = about["examples"]
    assert about["grouped_by"] == "grid"
    grids = [e["grid"] for e in examples]
    assert list(dict.fromkeys(grids)) == list(Shape.grids)
    assert grids == sorted(grids, key=list(Shape.grids).index)
    for grid in Shape.grids:
        first = next(e for e in examples if e["grid"] == grid)
        assert len(_cells_in(first)) == 1
    offered = {(e["grid"], e["shape"]) for e in examples}
    assert offered == {(g, s) for g, shapes in Shape.shapes.items() for s in shapes}


def test_a_sinnet_made_from_a_shape_gives_its_shape():
    """The book's sinnets a shape draws give that shape, as the catalogue
    says; moves of your own that a shape makes give it too, with strands
    more or less in its spaces, and that shape's sinnet is the one asked
    for, move for move; a sinnet no shape makes gives none."""
    from braidpy.apps.web.disks import _shape_sinnet
    from braidpy.catalogs.solid_sinnets import DRAWN

    made = build({"source": "sinnet", "name": "abok_3047"}, tighten=False)
    drawn = {k: v for k, v in DRAWN["abok_3047"].items() if k != "makes"}
    assert {k: v for k, v in made["shape_of"].items() if k in drawn} == drawn
    own = {
        "source": "sinnet",
        "name": "custom",
        "counts": "3 2 1 2 1 1",
        "moves": "1>3, 2>6, 3>5, 4>1, 5>2, 6>4",
        "cycles": 2,
    }
    shape = build(own, tighten=False)["shape_of"]
    assert shape["extra"] == "1"
    sinnet, _, _ = _shape_sinnet(shape)
    assert list(sinnet.initial_counts_per_space) == [3, 2, 1, 2, 1, 1]
    assert [list(m) for m in sinnet.moves] == [
        [1, 3],
        [2, 6],
        [3, 5],
        [4, 1],
        [5, 2],
        [6, 4],
    ]
    assert "shape_of" not in build(
        {"source": "sinnet", "name": "abok_3079"}, tighten=False
    )


def test_a_sinnet_s_shape_is_told_from_its_moves_before_it_is_made():
    """``shape_of`` answers from the moves alone, as the made braid carries
    it: for the page to offer the shape at once."""
    from braidpy.apps.web import shape_of

    spec = {"source": "sinnet", "name": "abok_3045"}
    assert shape_of(spec) == build(spec, tighten=False)["shape_of"]
    assert shape_of({"source": "sinnet", "name": "abok_3079"}) is None


def test_a_disk_braid_rescaled_as_the_page_asks():
    """A disk braid asked for on another disk keeps the braid: its slots,
    moves and turn follow, each slot keeping the mark it starts from —
    1 of 32 stays 1 of 64, 17 of 32 is 33 of 64, the turn as far again.
    The rest of its description is kept."""
    from braidpy.apps.web import rescaled

    spec = {
        "source": "mobidai",
        "name": "own",
        "n_slots": 64,
        "slots": "1 17",
        "moves": "1>17",
        "shift": 3,
        "cycles": 4,
    }
    moved = rescaled(spec, 32)
    assert moved["slots"] == "1 33"
    assert moved["moves"] == "1>33"
    assert moved["shift"] == "6"
    assert moved["cycles"] == 4


def test_a_disk_braid_that_cannot_be_rescaled_says_so():
    """A disk too small for the strands, where two of their slots would
    become one, is refused."""
    from braidpy.apps.web import rescaled

    spec = {
        "source": "mobidai",
        "n_slots": 16,
        "slots": " ".join(str(slot) for slot in range(1, 33)),
        "moves": "1>2",
        "shift": 0,
    }
    with pytest.raises(ValueError, match="too small"):
        rescaled(spec, 32)
