# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The shapes of what :mod:`braidpy.apps.web` takes and gives, as typed
dictionaries: plain JSON-ready data for the page, checked here by mypy.

A description of a braid (:class:`Spec`) comes from the page's form or its
address, so its numbers may come as numbers or as text: each builder reads
what it needs, checking it (:mod:`braidpy.apps.web._settings`).
"""

from __future__ import annotations

from typing import Any, NotRequired, TypedDict

# A number as the page may give it: typed in, it comes as text.
Value = str | float | None

# A point, in the plane or in space.
Point = list[float]


class Spec(TypedDict, total=False):
    """A description of a braid: where it comes from, and its settings."""

    source: str
    # Every source.
    yarn_diameter: Value
    iterations: Value
    # How the page settles it; braidpy reads ``settle`` for words only.
    settle: str
    twist: str
    # A braid word.
    word: str
    layout: str
    n_strands: Value
    repeat: Value
    # Kumihimo.
    pattern: str
    # A catalogued braid: mobidai, sinnet, machine.
    name: str
    cycles: Value
    # Your own mobidai braid or sinnet.
    slots: str
    moves: str
    n_slots: Value
    shift: Value
    counts: str
    # A sinnet from a shape.
    grid: str
    shape: str
    size: Value
    height: Value
    cells: str
    order: str
    turned: str
    extra: str
    corners: Value
    # A machine.
    carriers: str
    core: str
    # A link made before ``core``: how stiff a machine's own cores are.
    cores: str
    # Your own lace machine.
    n_gears: Value
    card: str
    # Your own hexagonal machine: its radius, switches, programme.
    radius: Value
    switches: str
    program: str
    # Your own horn gear machine: the gears that mesh (and n_slots).
    graph: str


# ------------------------------------------------------------------ result


class _Strand(TypedDict):
    name: str
    colour: str
    points: list[Point]


class Strand(_Strand, total=False):
    """One yarn: its name and colour, and its centreline, oldest first."""

    # A flat yarn's: per point, the way its thickness lies, its width across
    # it (a basket's splints lie flat on what they cover).
    normals: list[Point]
    # The group it is in, by kind of group (a track, a cycle, a bundle),
    # counted from 0 and named in the result's ``groupings``: for colouring
    # strands together.
    group: dict[str, int]
    # Its place in that group, by kind, in the order the strands follow each
    # other along the track, the loop: for strands that alternate.
    place: dict[str, int]


class Garside(TypedDict):
    """The Garside normal form, as counts; and, if short enough to draw, as
    a word, with where each half twist and each permutation braid begins."""

    half_twists: int
    factors: int
    full_twists: int
    word: NotRequired[str]
    marks: NotRequired[list[int]]


class Collision(TypedDict):
    """Where carriers met and stopped a machine: the step, and the carriers
    that met, as ``[gear, slot]`` where they started."""

    step: int
    at: list[list[str | int]]


class RoundCurveInfo(TypedDict):
    """A round curve a reducible braid keeps (:mod:`braidpy.round_curves`):
    the strands inside it, as places counted from 1, in the braid read from
    where it is round, as a word, and what conjugates the braid to that."""

    first: int
    last: int
    n: int
    conjugate: str
    conjugator: str
    # The strands of the braid as given that run together as the tube, by
    # the place each starts at, from 1 (RoundCurve.tube).
    strands: list[int]


class TubeSection(TypedDict):
    """A braid word written to show its tube (:func:`braidpy.apps.web.words
    .tube_section`): the same braid as ``c · y · c⁻¹``, the curve round in the
    stretch ``y`` of it."""

    word: str
    n: int
    # The crossings (from 0) before the stretch where the curve is round
    # begins, and before it ends.
    rows: list[int]
    # The places of its first and last strand there, from 0.
    first: int
    last: int
    # The strands of the braid that run as the tube, by where each starts.
    strands: list[int]
    # Which tube this is, of how many the braid has.
    number: int
    of: int


class BundleSection(TypedDict):
    """A braid word written to show its bundles (:func:`braidpy.apps.web.words
    .bundle_section`): the same braid as ``start · cable · start⁻¹``, its
    bundles side by side in the stretch ``cable``."""

    word: str
    n: int
    # The crossings (from 0) before ``cable`` begins, and before it ends.
    rows: list[int]
    # How many strands each bundle has, by the strand it starts as.
    sizes: list[int]


class Cabled(TypedDict):
    """A braid as β ∘ (β₁, …, βₙ) (:mod:`braidpy.cabling`): its outer
    braid's word and strands, how many strands each of its bundles has, and
    the word inside each, by the strand it starts as; laid when none has
    any crossing; and what is inside, laid, twisted or braided
    (:attr:`braidpy.cabling.Cabling.inside`)."""

    outer: str
    n: int
    sizes: list[int]
    inner: list[str]
    laid: bool
    inside: str
    # The braid it is found in, read from where this word ends: "" for the
    # word's own start (Cabling.start).
    start: str


class Info(TypedDict, total=False):
    """What is known of the braid, for the page's info card."""

    n_strands: int
    word: str
    annular_word: str
    # The point the ring word is read round, in the drawing's own units: the
    # carriers are ordered by their angle about it.
    ring_center: list[float]
    # A braid made round a core, as a tube (horn_gear.word.ring_unit): the
    # ring word of what is made over and over, round how many strands, and
    # how many times it was made.
    ring_unit: str
    ring_strands: int
    ring_repeats: int
    crossings: int
    exponent_sum: int
    permutation: list[int]
    # Split: the strands, from 1 by where they start, in groups that never
    # cross each other; only if there are two groups or more.
    split: list[list[int]]
    garside: Garside
    # The same of the word as typed, once, where it is made several times:
    # the lines of its normal form are drawn on that word, not on the repeats.
    garside_typed: Garside
    # How many of its unit — its word, or its moves' cycle — make it pure,
    # None if there is no saying; what the unit is; how many were made, and
    # whether that is pure.
    pure_after: int | None
    repeated: str
    made: int
    pure: bool
    # Pure, and trivial with any one strand out (Braid.is_brunnian): said
    # only of a pure braid small enough to ask.
    brunnian: bool
    # Every strand doing what its neighbour did a fraction of a period
    # before (braidpy.one_track.is_uniform).
    uniform: bool
    # Which of periodic, reducible or pseudo-Anosov the braid is
    # (Nielsen–Thurston): None when the super summit set was too big to
    # look through.
    nielsen_thurston: str | None
    # Each strand of another braid made a bundle (braidpy.cabling).
    cabled: Cabled
    # A round curve it keeps, if reducible (braidpy.round_curves).
    round_curve: RoundCurveInfo
    # Its kind left for later (braidpy.apps.web.classify), by a page drawing the
    # braid first: the strands to classify it on.
    kind_later: int
    closest_approach: float
    expected_shape: str
    collision: Collision


class Clock(TypedDict):
    """The source's time at some instants, and the braid's then."""

    source: list[float]
    braid: list[float]


class Track(TypedDict):
    """A carrier track, seen from above: the closed curve the carriers on it
    follow, the colour braidpy draws it in, and the arcs it runs round the
    gears, in the order the carriers go, each ``[cx, cy, radius, start,
    end]``, its angles going the way the gear turns, and each one's colour,
    none if each is the track's."""

    colour: str
    points: list[Point]
    turns: list[list[float]]
    turn_colours: list[str]


class _Timeline(TypedDict):
    kind: str
    times: list[float]
    strands: list[list[Point]]
    outlines: list[list[Point]]
    slots: list[list[float | str]]
    reach: float
    clock: Clock


class Timeline(_Timeline, total=False):
    """What made the braid, seen from above, over time: each carrier's path,
    the outlines under them and the slots, named; for a disk, how far its
    braid turns with it; for a machine, its tracks, and whether they are
    only the paths its carriers may take, for one driven by a programme."""

    turn: list[float]
    tracks: list[Track]
    tracks_possible: bool


class Tightening(TypedDict):
    """What tightening the yarns needs, for a page that does it itself, as
    :func:`braidpy.geometry.take_off.tighten_yarns` would: the samples' ``xy``, yarn
    after yarn, and its settings; ``chosen``, which samples the strands'
    points are, and ``centre``, what was taken off them; ``partner``, the
    yarn each runs into past the fell end, for tightening it endless
    (:class:`braidpy.geometry.take_off.Periodic`), None if the braid does not close."""

    n_yarns: int
    n: int
    spacing: float
    yarn_diameter: float
    iterations: int
    step: float
    tolerance: float
    hold_top: bool
    core_radius: float | None
    centre: list[float]
    xy: list[float]
    rigid: list[bool]
    partner: list[int] | None
    chosen: list[int]


class _DiskProgram(TypedDict):
    n_slots: int
    clockwise: bool
    start: list[int]
    steps: list[list[list[int]]]


class DiskProgram(_DiskProgram, total=False):
    """What a disk does, for the page to make the braid move by move: each
    strand's slot to start with, and per step, the strands that move, by
    index, and by how many slots.  A word's ring program also says whether
    its bobbins' turns twist the yarns in, and whether it is held; and a
    disk braid round a core, the core's kind: yarn or rigid."""

    twists: bool
    held: bool
    core: str


class DrawnLine(TypedDict):
    """A line of Ashley's drawing of a shape: the move along it, from where
    to where, the track it is on, numbered from 1, and the spaces it takes
    a strand from and to, numbered from 1 as the drawing numbers them."""

    start: Point
    end: Point
    track: int
    source: int
    target: int


# A cell of the grid a shape is drawn on: its name, as a link gives it, its
# corners, whether it is in the shape or beside it, to add, and whether a
# click may take it off or add it, the shape left in one piece, and the
# cell it is taken onto by each of the grid's symmetries about the shape's
# centre (making.ashley_grid.cell_images), by name ("in" is a keyword: hence
# the functional form).
GridCell = TypedDict(
    "GridCell",
    {
        "name": str,
        "points": list[Point],
        "in": bool,
        "clickable": bool,
        "images": dict[str, str],
    },
)


class ShapeDrawing(TypedDict):
    """A sinnet's shape as Ashley draws it
    (:func:`braidpy.making.ashley.shape_diagram`): its outline and its
    holes', its lines,
    each a move, its bights, space 1 first, and the strands each starts
    with, the symmetries its grid allows
    (:data:`braidpy.making.ashley_grid.GRID_SYMMETRIES`), to keep it by, and
    the centre they are about; and the sinnet as your own on Ashley's
    stand, to make there (:func:`braidpy.making.ashley.sinnet_spec`)."""

    outline: list[Point]
    holes: list[list[Point]]
    lines: list[DrawnLine]
    spaces: list[Point]
    counts: list[int]
    tracks: int
    # Each track's colour, by number from 1 (making.track_plan.track_color).
    track_colors: list[str]
    cells: list[GridCell]
    symmetries: list[str]
    center: Point
    stand: dict[str, Any]


class _Result(TypedDict):
    title: str
    strands: list[Strand]
    times: list[float]
    yarn_diameter: float
    info: Info
    notes: list[str]


class Facts(TypedDict):
    """What is known of a braid before its yarns are laid, as
    :func:`braidpy.apps.web.facts` gives it: its ``title`` and ``info``,
    as :func:`braidpy.apps.web.build` would give them."""

    title: str
    info: Info


class Result(_Result, total=False):
    """A braid, as :func:`braidpy.apps.web.build` gives it."""

    timeline: Timeline
    tighten: Tightening
    disk: DiskProgram
    # A lace machine's card, as the cardboards to cut: an SVG, in millimetres.
    planform: str
    # The same on A4 pages to print, as a web page: pages to join, or a strip
    # to a page on the diagonal.
    planform_print: str
    planform_diagonal: str
    # A disk's or a sinnet's moves, one by one, as a page to read or print (HTML).
    moves_page: str
    # A sinnet made from a shape, drawn as Ashley draws it.
    ashley_shape: ShapeDrawing
    # A sinnet made on Ashley's stand: the shape it is made from, asked for
    # as Braid Studio asks for it (shapes._shape_of), if it has one.
    shape_of: Spec
    # To make it by its carriers: braidpy.making.carried.carriers_job.
    carriers: dict[str, Any]
    # A flat yarn's width, its thickness being yarn_diameter: drawn
    # elliptical, lying as each strand's normals say.
    yarn_width: float
    # The ways the strands are put into groups, each a kind and the names of
    # its groups by number: "Track" and "Track 1", "Track 2".
    groupings: list[dict[str, Any]]


# --------------------------------------------------------------- catalogue

# A setting's value, as the catalogue gives it.
Default = str | int | float


class Example(TypedDict, total=False):
    """A braid worth trying, with a title: a braid word, or a sinnet from a
    shape."""

    title: str
    word: str
    layout: str
    n_strands: int
    repeat: int
    grid: str
    shape: str
    size: int
    height: int
    cells: str
    order: str
    corners: int


class Entry(TypedDict, total=False):
    """A catalogued braid, named, and what it is made of, to show or change."""

    name: str
    title: str
    shape: str | None
    pattern: dict[str, Default]
    # Its own settings where not its source's: its cycles, enough for it to
    # be longer than wide.
    defaults: dict[str, Default]


class _Source(TypedDict):
    title: str
    defaults: dict[str, Default]


class Source(_Source, total=False):
    """A source of braids: its title, its defaults, and what it offers."""

    entries: list[Entry]
    examples: list[Example]
    # How a braid word may be rewritten in place, and the layouts of word
    # each is offered for (Word.rewrites).
    rewrites: dict[str, list[str]]
    # The grids a sinnet's shape is drawn on, the shapes on each, and the
    # orders of its moves, by name, with their titles.
    grids: dict[str, str]
    shapes: dict[str, dict[str, str]]
    orders: dict[str, str]
    directions: dict[str, str]
    # The field its examples are grouped by, in the order of its choices.
    grouped_by: str


# ---------------------------------------------------------------- machines


class Gear(TypedDict):
    """A gear seen from above: where it is, how big, the circle its carriers
    ride, its slots, the way it turns and where each slot is at step 0."""

    name: str
    x: float
    y: float
    radius: float
    ride: float
    slots: int
    direction: int
    # Each slot's angle at step 0, as braidpy draws it
    # (braidpy.making.horn_gear.layout.GearAngles).
    angles: list[float]


class Contact(TypedDict):
    """Where two gears meet."""

    a: str
    b: str
    x: float
    y: float


class TurnedFrame(TypedDict):
    """One picture of a machine turning: every slot's and carrier's place."""

    slots: list[list[float]]
    carriers: list[list[float]]


class MachineTurned(TypedDict):
    """A machine's handle turned by hand, as the page shows it."""

    time: int
    carriers: list[list[str | int]]
    met: list[list[str | int]]
    slots: list[list[str | int]]
    frames: list[TurnedFrame]


class MachineGeometry(TypedDict):
    """A machine as the page draws it from above, to load it by hand."""

    name: str
    # The point the ring word is read round, the middle of a ring of gears;
    # None if they are not in one ring.
    center: list[float] | None
    gears: list[Gear]
    contacts: list[Contact]
    loading: list[list[str | int]]
    # Every place it could feed an axial yarn, as written and where; those
    # it feeds; and the colour cores are drawn in.
    axials: list[dict[str, Any]]
    own_axials: list[str]
    core_colour: str
    # The gears that mesh, and the slots most have; None for a machine of
    # split gears, or a lace machine.
    graph: dict[str, Any] | None
    # The carriers' tracks; for a machine driven by a programme, the paths
    # they may take, round each gear (tracks_possible).
    tracks: list[Track]
    tracks_possible: bool
