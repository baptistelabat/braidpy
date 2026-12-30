# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Each source's settings, as data: what a description may give, its
default when it does not, and the bounds it must keep to.  The builders
read their settings through these, and the catalogue gives the page the
same defaults (``shown``): one place for each, kept in step."""

from __future__ import annotations

from typing import ClassVar

from braidpy.apps.web._spec import Colors, Count, Number, Text
from braidpy.apps.web._types import Default
from braidpy.geometry.weave.geometry import LIFT
from braidpy.making.hexagonal import MOST_RADIUS
from braidpy.utils import SHADE_STEP

# A catalogued braid's name, for the braid typed in instead.
OWN = "custom"

# The steps tightening the yarns sideways takes, by default; 0 lays them
# without tightening them.
ITERATIONS = Count("iterations", 150, low=0, high=2000)

# The colours chosen for the strands, whatever made the braid.  Every braid
# can be recoloured, so this belongs to none of the sources in particular.
COLORS = Colors("colours")

# The most braids of a sliding circuit set looked through, for the info card to
# say which of periodic, reducible or pseudo-Anosov a braid is
# (Braid.is_reducible): past it, the card says it cannot tell.
MOST_BRAIDS_CLASSIFIED = 200

# The most crossings of a braid's normal form that the info card draws, a row
# each, with the half twists and permutation braids set apart.
MOST_NORMAL_FORM_DRAWN = 400

# The most crossings a braid word written to show its tube may have, the
# braid read from where a round curve is round with its conjugator and the
# conjugator back (round_curves.RoundCurve.tube_form).
MOST_TUBE_CROSSINGS = 300
# The same for a braid written to show its bundles (cabling.Cabling): it, read
# from where they lie together, and back (words.bundle_section).

# The most strands, and the most crossings, of a braid whose kind is asked:
# reducibility asks the sliding circuit set, exponential at worst.
MOST_STRANDS_CLASSIFIED = 8
MOST_CROSSINGS_CLASSIFIED = 100

# ------------------------------------------------------------- braid words


class Word:
    """A braid word, flat or round a ring, repeated."""

    layout = Text("layout", "row")
    layouts = ("row", "ring", "band")
    word = Text("word", "")
    # By default, as many strands as the word needs.
    n_strands = Count("n_strands", 2, low=2, high=32)
    repeat = Count("repeat", 1, low=1, high=50)
    yarn_diameter = Number("yarn_diameter", 0.45, low=0.05, high=0.95)
    most_crossings = 2000
    # Laid with so many samples a crossing; a long word with fewer, as few
    # as ``fewest_samples``: the work of laying grows as the square of them,
    # and laid it is only a first sight of the braid, made then on the
    # marudai.
    samples = 24
    samples_up_to = 100
    fewest_samples = 6
    # How a braid word in a row may be rewritten in place (words.rewritten):
    # mirrored across its length, flipped across its width, its handles
    # taken away, in its normal form, repeated until pure, cut to its
    # smallest repeating unit.
    # How a braid word may be rewritten in place (braidpy.apps.web.rewritten),
    # and the layouts of word each is offered for: a normal form is had in
    # a row and in band letters, none round a ring.  A word is also written
    # in another layout, the same braid, as its layout is changed.
    rewrites: ClassVar[dict[str, tuple[str, ...]]] = {
        "mirror": layouts,
        "flip": layouts,
        "turn": layouts,
        "handles": layouts,
        "normal": ("row", "band"),
        "tube": ("row",),
        "bundles": ("row",),
        "pure": layouts,
        "unit": layouts,
    }
    # The most braids, of a super summit set and of the roots to try, the
    # smallest repeating unit is looked for among (conjugacy.largest_root):
    # past them, the word's own unit is taken.
    root_search: ClassVar[int] = 10000
    # What the page starts from; the words it offers are
    # braidpy.catalogs.braids.word_examples().
    starts: ClassVar[dict[str, Default]] = {"word": "1 -2", "n_strands": 3, "repeat": 6}


# ------------------------------------------------------------- cabled braids


class Cabled:
    """A braid of braids (braidpy.cabling): a braid word whose every strand
    is a bundle of strands, side by side, twisted or braided inside."""

    word = Text("word", "1 -2")
    n_strands = Count("n_strands", 3, low=2, high=16)
    repeat = Count("repeat", 6, low=1, high=50)
    # How many strands each bundle has: one number for all, or one each.
    sizes = Text("sizes", "2")
    most_in_bundle = 6
    most_strands = 32
    # What runs inside each bundle: nothing, a twist, or a braid word.
    inside = Text("inside", "twisted")
    insides = ("laid", "twisted", "braided")
    # A twisted bundle turns so many half turns each repeat (a pair's σ₁).
    half_turns = Count("half_turns", 1, low=-12, high=12)
    # A braided bundle's word, each repeat, on its own strands.
    inner = Text("inner", "1 -2")
    # Where the inside is made: through every repeat, or all at one end;
    # the same braid, the inside slid along its bundles.
    where = Text("where", "each")
    wheres = ("each", "start", "end")
    # How far each strand of a bundle is shaded from its bundle's colour,
    # lighter and darker in turn (utils.shaded).
    shade_step = SHADE_STEP
    shown = (word, n_strands, repeat, sizes, inside, half_turns, inner, where)
    starts: ClassVar[dict[str, Default]] = {
        "word": "1 -2",
        "n_strands": 3,
        "repeat": 6,
        "sizes": "2",
        "inside": "twisted",
        "half_turns": 1,
        "inner": "1 -2",
        "where": "each",
    }
    # Braids to start from, each as the form's fields and a title.
    examples: ClassVar[list[dict[str, Default]]] = [
        {
            "title": "Plait laid double (ABOK 2972)",
            "word": "1 -2",
            "n_strands": 3,
            "repeat": 3,
            "sizes": "2",
            "inside": "laid",
        },
        {
            "title": "Plait of twisted pairs",
            "word": "1 -2",
            "n_strands": 3,
            "repeat": 6,
            "sizes": "2",
            "inside": "twisted",
            "half_turns": 2,
        },
        {
            "title": "Plait of plaits",
            "word": "1 -2",
            "n_strands": 3,
            "repeat": 3,
            "sizes": "3",
            "inside": "braided",
            "inner": "1 -2",
        },
        {
            "title": "Plait, one strand laid triple",
            "word": "1 -2",
            "n_strands": 3,
            "repeat": 3,
            "sizes": "1 3 1",
            "inside": "laid",
        },
        {
            "title": "Square sinnet of 4, laid double",
            "word": "-1 -2 -2 3 2 2",
            "n_strands": 4,
            "repeat": 2,
            "sizes": "2",
            "inside": "laid",
        },
        {
            "title": "Plait of pairs twisted the other way",
            "word": "1 -2",
            "n_strands": 3,
            "repeat": 6,
            "sizes": "2",
            "inside": "twisted",
            "half_turns": -2,
        },
    ]


# ------------------------------------------------------------------- cores

# The core a braid is made round: as whatever makes it is built (a
# machine's own cores, of yarn); none; or one of yarn or rigid — a machine's
# own, or one down the hole of a ring of gears.
CORE = Text("core", "own")
CORE_KINDS = ("own", "none", "yarn", "rigid")
CORE_COLOR = "#8a857c"
# A machine driven by a programme has no tracks, only the circles its
# bobbins may go round, each gear's, drawn in a grey of their own.
POSSIBLE_TRACK_COLOR = "#a8a39a"
# Links made before: the stiffness, yarn or rigid, of a machine's own cores.
OLD_CORES = Text("cores", "yarn")
# A disk has no core of its own: none, or one down its middle.
DISK_CORE = Text("core", "none")
DISK_CORE_KINDS = ("none", "yarn", "rigid")

# ------------------------------------------------------------- disk braids

# Every disk braid: its yarn, a fraction of the disk's radius, and the
# tightening steps it takes sideways.
DISK_YARN = Number("yarn_diameter", 0.12, low=0.02, high=0.5)
DISK_ITERATIONS = Count("iterations", 200, low=0, high=2000)
# The disks a braid is shown made on, the smallest that holds it: the
# shops' of 32 slots, or the same with each slot's mark halved, 64.
DISK_SLOTS = (32, 64)


class Kumihimo:
    """Kumihimo's own moves, S and R, repeated."""

    pattern = Text("pattern", "SR")
    # Its moves take the strands in fours: top, bottom, left and right.
    n_strands = Count("n_strands", 8, low=4, high=32)
    repeat = Count("repeat", 8, low=1, high=50)
    core = DISK_CORE
    shown = (pattern, n_strands, repeat, core)


class Mobidai:
    """A mobidai braid from the catalogue, or your own."""

    name = Text("name", "KONGO_8")
    # At most enough cycles for a braid creeping round the disk to bring
    # every strand home, as the catalogue by topology makes it: 28-kongo
    # inazuma's 48.
    cycles = Count("cycles", 6, low=1, high=64)
    # Your own: the disk's slots, and how far it turns after each cycle.
    n_slots = Count("n_slots", 32, low=3, high=128)
    shift = Count("shift", 0, low=-128, high=128)
    core = DISK_CORE
    shown = (name, cycles, core)


class Weave:
    """A braid woven over cubes stacked into a shape (braidpy.geometry.weave): one of
    the shapes offered, or your own cubes."""

    name = Text("name", "jack")
    # Points each strand is drawn through, all strands alike, so that they
    # grow together.
    points = 400
    # The strands' thickness, as a share of how far apart two strands
    # crossing pass: just short of touching.
    thickness = 0.9
    # The yarn's diameter, in cube edges: given, the strands pass that far
    # apart where they cross, over a share ``thickness`` of it; by default
    # as thick as passing braidpy.geometry.weave's LIFT off the surface allows.
    yarn_diameter = Number(
        "yarn_diameter", round(2 * thickness * LIFT, 3), low=0.02, high=0.45
    )
    # How much wider than thick a strand is, flat as a basket's splint: 1
    # for a round yarn.
    width_ratio = Number("width_ratio", 3.0, low=1.0, high=8.0)
    # How the strands are drawn: snug, on the surface and touching where they
    # cross (braidpy.geometry.weave.snug), or loose, smoothed through the crossings
    # (braidpy.geometry.weave.geometry), kept to compare.
    drawn = Text("drawn", "snug")
    DRAWN = ("snug", "loose")
    shown = (name, width_ratio, drawn)


class Sinnet:
    """An Ashley solid sinnet from the catalogue, or your own."""

    name = Text("name", "abok_3042")
    cycles = Count("cycles", 3, low=1, high=12)
    # Your own, at most.
    most_strands = 64
    shown = (name, cycles)


class Loop:
    """A loop braid's track plan (:mod:`braidpy.making.loop_plan`), from the
    transfers of its columns — turned ``X`` or straight ``O`` — made as a
    sinnet on Ashley's stand: a braid named, or your own plan, flat or round
    a core.  Several lines are several sections, each its transfers and how
    many cycles, one after the other: a braid that parts and closes up."""

    name = Text("name", "solid_rectangle")
    plan = Text("plan", "XXXX")
    layout = Text("layout", "flat")
    cycles = Count("cycles", 3, low=1, high=12)
    turned = Text("turned", "")
    shown = (name, plan, layout, cycles, turned)
    most_strands = Sinnet.most_strands
    layouts: ClassVar[dict[str, str]] = {
        "flat": "Flat: two layers, with ends",
        "ring": "Round: the columns close up, as round a core",
    }
    # The plans Noémi Speiser draws (https://loopbraider.com/track-plans/):
    # each named, its transfers in columns, and its layout and cycles if
    # not the usual.  The title is what the book calls it.
    plans: ClassVar[list[dict[str, str]]] = [
        {"name": "solid_rectangle", "title": "Solid rectangle", "plan": "XXXX"},
        {"name": "half_hollow", "title": "Half-hollow rectangle", "plan": "XXOX"},
        {
            "name": "semi_flat",
            "title": "Semi-flat, humped (deep single side-slit)",
            "plan": "XXOO",
        },
        {"name": "single_side_slit", "title": "Single side-slit", "plan": "XXXO"},
        {"name": "side_slit", "title": "Side-slit", "plan": "OXXO"},
        {"name": "flat_double", "title": "Flat double braid", "plan": "XOOO"},
        {"name": "hollow_double", "title": "Hollow double braid", "plan": "XOOX"},
        {"name": "divided", "title": "Divided braid: two flat braids", "plan": "OOOO"},
        {
            "name": "double_tubular",
            "title": "Double-tubular braid: a tube in a tube",
            "plan": "OOOO",
            "layout": "ring",
        },
        {
            "name": "solid_and_a_half",
            "title": "Solid, square and a half",
            "plan": "XXX",
        },
        {
            "name": "hollow_and_a_half",
            "title": "Hollow, square and a half",
            "plan": "XOX",
        },
        {
            "name": "side_slit_and_a_half",
            "title": "Side-slit, square and a half",
            "plan": "OXO",
        },
        {"name": "flat_and_a_half", "title": "Flat, square and a half", "plan": "XOO"},
        {
            "name": "single_slit_and_a_half",
            "title": "Single side-slit, square and a half",
            "plan": "XXO",
        },
        {
            "name": "slit_in_a_solid",
            "title": "A solid braid that parts in two for a stretch, and closes",
            "plan": "XXXX 2\nOOOO 2\nXXXX 2",
        },
        {
            "name": "solid_to_hollow",
            "title": "A solid braid that turns hollow",
            "plan": "XXXX 3\nXOOX 3",
        },
    ]


class Shape:
    """A sinnet from the shape it is to take, as Ashley draws it
    (:mod:`braidpy.making.ashley`): its grid, a shape to start from on it
    and its size, in lines, or its own cells; the order of the moves; the
    tracks made the other way round, by number; and the spaces given a
    strand more, by number, a space named twice given two, and the strands
    added at each corner."""

    grid = Text("grid", "triangle")
    shape = Text("shape", "triangle")
    size = Count("size", 4, low=2, high=12)
    height = Count("height", 2, low=2, high=12)
    cells = Text("cells", "")
    order = Text("order", "book")
    direction = Text("direction", "alternate")
    turned = Text("turned", "")
    extra = Text("extra", "")
    corners = Count("corners", 0, low=0, high=3)
    # How many rings of cells round the shape the drawing offers, to paint
    # a shape in many at once; it changes how the shape is drawn, not the
    # braid.
    room = Count("room", 1, low=1, high=12)
    # As the book makes #3047, the 19-strand triangle these defaults draw:
    # the page opens on it, chosen in the list of the book's braids.
    cycles = Count("cycles", 8, low=1, high=12)
    most_strands = Sinnet.most_strands
    # The grids (making.ashley_grid.GRIDS) and the shapes to start from on each
    # (making.ashley_grid.grid_shape), and the orders of the moves
    # (making.ashley.ORDERS), with their titles.
    grids: ClassVar[dict[str, str]] = {
        "square": "Square: lines at 0° and 90°",
        "diagonal": "Diamond: lines at 0° and 90°, sides at 45° too",
        "triangle": "Triangular: lines at 0°, 60° and 120°",
        "skew": "Skewed: lines at 0° and 120°, and at 60° between their crossings",
    }
    shapes: ClassVar[dict[str, dict[str, str]]] = {
        "square": {
            "oblong": "Oblong",
            "L": "L",
            "U": "U",
            "frame": "Hollow square",
        },
        "diagonal": {"square": "Square", "oblong": "Oblong"},
        "triangle": {"triangle": "Triangle", "hexagon": "Hexagon"},
        "skew": {
            "oblong": "Parallelogram",
            "L": "L",
            "U": "U",
            "frame": "Hollow rhomb",
        },
    }
    orders: ClassVar[dict[str, str]] = {
        "book": "Alternating along the shape, as the book usually does",
        "spaces": "Space by space, as the book does where it cannot alternate",
        "opposite": "Opposite strands together, as the book does for a square on a corner",
    }
    # The way strands are led round the disk (AshleySolidSinnet.all_right).
    directions: ClassVar[dict[str, str]] = {
        "alternate": "Odd spaces anticlockwise, even spaces clockwise",
        "anticlockwise": "All anticlockwise, as the book has it for 'all strands move to the right'",
    }
    shown = (grid, shape, size, height, order, direction, corners, room, cycles)
    # What makes the braid what it is: two descriptions alike in these are
    # of one braid (braidpy.apps.topology_catalog).
    defining = (
        grid,
        shape,
        size,
        height,
        cells,
        order,
        direction,
        turned,
        extra,
        corners,
    )
    # Braids made so, offered as they come, each as it is described,
    # after the book's that a shape draws (catalogs.solid_sinnets.DRAWN).
    examples: ClassVar[list[dict[str, Default]]] = [
        {
            "title": "Hexagon, 3 lines a side",
            "grid": "triangle",
            "shape": "hexagon",
            "size": 3,
            "cycles": 7,
        },
        {
            "title": "Square, 4 lines a side",
            "grid": "square",
            "shape": "oblong",
            "size": 4,
            "height": 4,
            "cycles": 5,
        },
        {
            "title": "Parallelogram, 4 by 6 lines, #3078 made larger",
            "grid": "skew",
            "shape": "oblong",
            "size": 4,
            "height": 6,
            "cycles": 8,
        },
        {
            "title": "Parallelogram, 3 by 8 lines, #3078 made longer",
            "grid": "skew",
            "shape": "oblong",
            "size": 3,
            "height": 8,
            "cycles": 8,
        },
        {
            "title": "L, 5 lines, its arms 2 thick",
            "grid": "square",
            "shape": "L",
            "size": 5,
            "height": 2,
            "cycles": 11,
        },
        {
            "title": "U, 6 lines, its arms 2 thick",
            "grid": "square",
            "shape": "U",
            "size": 6,
            "height": 2,
            "cycles": 12,
        },
        {
            "title": "Hollow square, 6 lines, its sides 2 thick",
            "grid": "square",
            "shape": "frame",
            "size": 6,
            "height": 2,
        },
        {
            "title": "Hollow square, 7 lines, its sides 3 thick",
            "grid": "square",
            "shape": "frame",
            "size": 7,
            "height": 3,
            "cycles": 8,
        },
        {
            "title": "Slanted L, 4 lines, its arms 2 thick",
            "grid": "skew",
            "shape": "L",
            "size": 4,
            "height": 2,
        },
        {
            "title": "Slanted U, 5 lines, its arms 2 thick",
            "grid": "skew",
            "shape": "U",
            "size": 5,
            "height": 2,
        },
        {
            "title": "Hollow rhomb, 5 lines, its sides 2 thick",
            "grid": "skew",
            "shape": "frame",
            "size": 5,
            "height": 2,
        },
    ]
    # The braids of each grid are offered together, the grid and the shape
    # set by the braid chosen; first on each, the smallest shape, a single
    # cell, to draw your own from: a shape of the fewest lines, or on the
    # diamond grid, whose smallest square holds eight, a cell by its name
    # (as making.ashley names it).
    grouped_by = "grid"
    one_cell: ClassVar[dict[str, dict[str, Default]]] = {
        "square": {"title": "One square", "shape": "oblong", "size": 2, "height": 2},
        "diagonal": {
            "title": "A quarter of a square",
            "shape": "square",
            "cells": "0,0b",
        },
        "triangle": {"title": "One triangle", "shape": "triangle", "size": 2},
        "skew": {"title": "One rhomb", "shape": "oblong", "size": 2, "height": 2},
    }


# ------------------------------------------------------------------ machines


class Machine:
    """A horn gear braiding machine, run so many cycles, round the core
    asked for (``CORE``); loaded as it loads itself, unless ``carriers``
    says otherwise."""

    name = Text("name", "tubular_8")
    cycles = Count("cycles", 2, low=1, high=8)
    core = CORE
    # By default, a fifth of a gear radius: a plausible yarn.
    yarn_diameter = Number("yarn_diameter", 0.2, low=0.01, high=10.0)
    of_gear_radius = 0.2
    # The bobbins it carries, in mm: the machine is sized so that the two
    # carriers coming closest still pass (braidpy.making.horn_gear.take_off
    # .Clearance), and its size said in a note.
    bobbin_diameter_mm = Number("bobbin_diameter_mm", 20.0, low=1.0, high=500.0)
    # How it is to be settled: by its carriers (Carried).
    settle = Text("settle", "")
    # Your own: the gears that mesh, as A-B B-C, and the slots of a gear
    # the graph does not give its own (braidpy.making.horn_gear.described).
    graph = Text("graph", "")
    n_slots = Count("n_slots", 4, low=2, high=24)
    # Where it feeds axial yarns, as B or A-B-C-D: its own if not given,
    # none if "none" (braidpy.making.horn_gear.described.read_axials).
    axials = Text("axials", "")
    no_axials = "none"
    shown = (name, core, cycles)


class Carried:
    """A machine's braid made by its carriers going round, in the page
    (braidpy.making.carried, web/carried.js): asked for as how to settle it."""

    settle = "carriers"
    # The most steps of the machine it is made over: a step takes about a
    # second for a few carriers, in the page.
    most_steps = 24


class Hexagonal:
    """A hexagonal braiding machine (:mod:`braidpy.making.horn_gear.hexagonal`), its
    programme run so many passes; threaded as it is, unless ``carriers`` says
    otherwise.  Yarns are a fifth of a gear radius, as on a horn gear machine
    (:class:`Machine`)."""

    name = Text("name", "hex_lace_7")
    cycles = Count("cycles", 6, low=1, high=24)
    # Your own: the gears from the middle one to an edge, whether its notches
    # have switches ("yes" or "no"), and its programme, a line a step.
    radius = Count("radius", 1, low=1, high=MOST_RADIUS)
    switches = Text("switches", "no")
    program = Text("program", "")
    # How it is to be settled: by its carriers (Carried).
    settle = Text("settle", "")
    shown = (name, cycles)


class Lace:
    """A Jacquard lace machine, its card run so many passes; threaded as it
    is, unless ``carriers`` says otherwise.  Yarns are a fifth of a gear
    radius, as on a horn gear machine (:class:`Machine`)."""

    name = Text("name", "lace_dutch")
    cycles = Count("cycles", 6, low=1, high=24)
    # Your own card: the gears round the ring, an even number, and per step
    # the gears turning anticlockwise, then clockwise, as 0 and 1.
    # As many gears as the largest lace machines have, 72.
    n_gears = Count("n_gears", 6, low=4, high=72)
    card = Text("card", "")
    # How it is to be settled: on a marudai, made from its card alone.
    settle = Text("settle", "")
    core = CORE
    # The cardboards the card is cut as (making.lace_planform), in
    # millimetres: a strip's width, a gear's hole, the gap between holes, the
    # distance between the pin holes and the strip's length (0: those of a
    # machine of so many gears), and the room between strips; and, to fit any
    # machine: the pin holes' and the lacing holes' diameters, the distance
    # between the two lines of holes (0: a pitch), the positions left empty at
    # each group of lacing holes, the gears in each segment of each strip
    # (``16 16`` or ``16 18 14``; strips apart by ``/``; none: the machine's)
    # and which end of a strip its number is at (none: the outer one).
    card_width = Number("card_width", 0.0, low=0.0, high=200.0)
    card_hole = Number("card_hole", 8.0, low=1.0, high=100.0)
    card_gap = Number("card_gap", 0.0, low=0.0, high=100.0)
    card_pins = Number("card_pins", 0.0, low=0.0, high=2000.0)
    card_length = Number("card_length", 0.0, low=0.0, high=2000.0)
    card_spacing = Number("card_spacing", 0.0, low=0.0, high=100.0)
    card_pin_hole = Number("card_pin_hole", 8.0, low=1.0, high=100.0)
    card_lacing = Number("card_lacing", 5.0, low=1.0, high=50.0)
    card_lines = Number("card_lines", 0.0, low=0.0, high=100.0)
    card_empty = Count("card_empty", 2, low=1, high=8)
    card_segments = Text("card_segments", "")
    card_number_side = Text("card_number_side", "")
    card_number_sides = ("", "left", "right")
    shown = (
        name,
        core,
        cycles,
        card_width,
        card_hole,
        card_gap,
        card_pins,
        card_length,
        card_spacing,
        card_pin_hole,
        card_lacing,
        card_lines,
        card_empty,
        card_segments,
        card_number_side,
    )
