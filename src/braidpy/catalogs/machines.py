# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The braids horn gear braiding machines make, the Jacquard lace machines
(:mod:`braidpy.making.horn_gear.jacquard`) and the hexagonal machines
(:mod:`braidpy.making.horn_gear.hexagonal`), as every catalogue lists its braids
(:mod:`braidpy.catalogs.entry`).

A horn gear machine is one of :mod:`braidpy.making.horn_gear.examples`, written
there as its graph, as a machine of your own is
(:func:`~braidpy.making.horn_gear.described.machine_from_graph`).  The machines
that braid several bands at once are built by
:mod:`braidpy.making.horn_gear.multiband`, as their line folds round and their
bands' colours are more than a graph says yet.

Listing them loads nothing: a machine is only made, and the simulator and
networkx with it, when it is asked for.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from braidpy.catalogs.entry import Entry, Link, extended

if TYPE_CHECKING:
    from braidpy.making.horn_gear.model import BraidingMachine

__all__ = ["CATALOG", "HEXAGONAL", "LACE", "HexagonalPlan", "LaceRing"]


def _multiband(name: str, **settings: Any) -> Callable[[], BraidingMachine]:
    """Makes the machine :mod:`braidpy.making.horn_gear.multiband` names."""

    def make() -> BraidingMachine:
        from braidpy.making.horn_gear import multiband

        return getattr(multiband, name)(**settings)

    return make


def _example(name: str, **settings: Any) -> Callable[[], BraidingMachine]:
    """Makes the machine :mod:`braidpy.making.horn_gear.examples` names, written
    there as its graph."""

    def make() -> BraidingMachine:
        from braidpy.making.horn_gear import examples

        return getattr(examples, name)(**settings)

    return make


# In the order to offer them; not the diamond braid, which is the tubular
# braid of 8 again, nor the mixed gears, which only show that gears may
# differ.
CATALOG: dict[str, Entry[BraidingMachine]] = {
    "flat_3": Entry("Flat braid, 3 carriers", _example("flat_braid_3")),
    "flat_4": Entry("Flat braid, 4 carriers", _example("flat_braid_4")),
    "flat_9": Entry(
        "Flat braid, 9 carriers on a single track", _example("flat_braid_9")
    ),
    "soutache_5": Entry("Soutache, 2 gears of 5", _example("soutache_braid")),
    "soutache_7": Entry(
        "Soutache, 2 gears of 7", _example("soutache_braid", n_slots=7)
    ),
    "princess": Entry("Princess, 5/6/5 gears, 8 carriers", _example("princess_braid")),
    "tubular_8": Entry("Tubular braid, 8 carriers", _example("tubular_braid_8")),
    "tubular_12": Entry("Tubular braid, 12 carriers", _example("tubular_braid_12")),
    "tubular_16": Entry("Tubular braid, 16 carriers", _example("tubular_braid_16")),
    # The tubular braid of 16 again, round an axial yarn up each gear.
    "triaxial_16": Entry(
        "Triaxial braid, 16 carriers round 8 axial yarns",
        _example("triaxial_braid_16"),
        (
            Link(
                "J. H. van Ravenhorst, Design tools for circular overbraiding of "
                "complex mandrels (thesis)",
                "article",
                "https://ris.utwente.nl/ws/portalfiles/portal/46645249/"
                "PhD_thesis_Johan_van_Ravenhorst.pdf",
            ),
        ),
    ),
    # Lines braiding several bands at once, split gears between them: the
    # smallest, two plaits on three gears, then the three-band machine of the
    # Atelier de Tressage whole and its bands one at a time.  A band keeps the
    # whole machine's gear names and slot numbering, so a loading reads the
    # same there as here.
    "twin_plait": Entry(
        "Two plaits at once: 3/6/3 gears, the middle one split",
        _multiband("twin_plait"),
    ),
    "multiband_10_15_10": Entry(
        "Three-band machine, 10-15-10 carriers",
        _multiband("multiband_10_15_10"),
        (
            Link(
                "L'Atelier de Tressage: la tresse plate",
                "page",
                "https://www.atelierdetressage.paris/tresse-plate/",
            ),
        ),
    ),
    "multiband_band_0": Entry(
        "Three-band machine: left band alone, gears G0-G4",
        _multiband("multiband_band", band=0),
    ),
    "multiband_band_1": Entry(
        "Three-band machine: middle band alone, gears G4-G11",
        _multiband("multiband_band", band=1),
    ),
    "multiband_band_2": Entry(
        "Three-band machine: right band alone, gears G11-G15",
        _multiband("multiband_band", band=2),
    ),
}
# Then the braids installed packages add (braidpy.catalogs.entry.extended).
CATALOG = extended("machines", CATALOG)


@dataclass(frozen=True)
class LaceRing:
    """A lace machine as data: its gears, its card — per step, whether each
    gear turns anticlockwise, then clockwise — and the notches threaded,
    every one if None.  Listed without making the machine, which needs
    networkx."""

    n_gears: int
    steps: tuple[tuple[tuple[bool, ...], tuple[bool, ...]], ...]
    threaded: tuple[int, ...] | None = None
    # Made round a core, as a tube: the Studio's ``core`` setting for it.
    core: str | None = None

    def machine(self) -> BraidingMachine:
        """The machine, its gears driven by the card."""
        from braidpy.making.horn_gear.jacquard import jacquard_lace_ring

        return jacquard_lace_ring(
            self.n_gears, list(self.steps), threaded=self.threaded
        )


def _ring(n_gears: int) -> Callable[[], LaceRing]:
    """A lace ring with every gear turning, a bobbin in every notch."""

    def make() -> LaceRing:
        ccw = tuple(g % 2 == 0 for g in range(n_gears))
        cw = tuple(g % 2 == 1 for g in range(n_gears))
        return LaceRing(n_gears, ((ccw, cw),))

    return make


def _card(braid: str, n_gears: int) -> Callable[[], LaceRing]:
    """A lace ring of ``n_gears`` gears driven by the punchcard for a braid
    of :data:`braidpy.catalogs.braids.CATALOG`, its repeating unit
    (:func:`~braidpy.making.lace_search.lace_card`), threaded as the card says."""

    def make() -> LaceRing:
        from braidpy.braid import Braid
        from braidpy.catalogs.braids import CATALOG as BRAIDS
        from braidpy.making.lace_search import lace_card
        from braidpy.pure_braid import repeating_unit

        made = BRAIDS[braid].make()
        unit = repeating_unit([int(g) for g in made.generators])
        card = lace_card(Braid(tuple(unit), made.n_strands).shortened(), n_gears)
        return LaceRing(card.n_gears, card.steps, tuple(card.threaded()))

    return make


def _tubular_card_made(
    name: str, n_gears: int, *, flat: bool
) -> Callable[[], LaceRing]:
    """The tubular machine ``name`` of :data:`CATALOG` made on a lace machine
    of ``n_gears`` gears: round a core as the tube it is, its ring word's
    shortest stretch (:func:`~braidpy.making.lace_search.ring_card`); or, if
    ``flat``, as its braid word, the ring word's middle filled in
    (:func:`~braidpy.annulus_braid.solid_word`), its repeating unit as a
    flat card (:func:`~braidpy.making.lace_search.lace_card`), a conjugate of
    the tube's braid."""

    def make() -> LaceRing:
        from braidpy.annulus_braid import solid_word
        from braidpy.braid import Braid
        from braidpy.making.horn_gear.word import annular_word, ring_unit
        from braidpy.making.lace import card_conjugate
        from braidpy.making.lace_search import lace_card, ring_card
        from braidpy.pure_braid import repeating_unit

        machine = CATALOG[name].make()
        if not flat:
            unit, _ = ring_unit(machine)
            card = ring_card(list(unit.moves), unit.n_strands, n_gears=n_gears)
            return LaceRing(card.n_gears, card.steps, tuple(card.threaded()), "yarn")
        moves = [int(g) for g in annular_word(machine).generators]
        n = max(abs(g) for g in moves)
        word = Braid(tuple(solid_word(moves, n)), n)
        once = Braid(tuple(repeating_unit(list(word.generators))), n)
        card = lace_card(card_conjugate(once.shortened()), n_gears)
        return LaceRing(card.n_gears, card.steps, tuple(card.threaded()))

    return make


# Those cards as made by :func:`_tubular_card_made`, kept as they are: listing
# the catalogue must not load the machines (networkx), and a test makes them
# again to check these are still what is made.  A step a line each way.
_TUBULAR_12_ROUND = """
    00000000100000101010001000100000 00000100000000000000000000000100
    00001000000000000000000000001000 00000001000000010000000001000000
    00000010000000101000000010100000 00010000000000000000000000000000
    00101000000000000000000000000000 00000000000001000100000100010000
    00000000000010001000001010100000 01000100000000000000000000000000
    10101000000000000000000000000000 00000000000100010000010001000000
    00000000001010100000100010000000 00010000000000000000000000000001
    00100000000000000000000000000010 00000000010001000001000100000000
    00000000100010000010001000000000 01000000000000000000000000000100
    10000000000000000000000000001000 00000001000100000101010000000000
    00000010001000001000100000000000 00000000000000000000000000010101
    00000000000000000000000000100010 00000101010000010001010000000000
    00001000100000100010001000000000 00000000000000000000000000010101
    10000000000000000000000000101000 00000101010000010100000100000000
    00001010001000101000000010000000 01000000000000000000000000000100
    00100000000000000000000000001010 00000001000100000100000000000000
    00000010100010001010000000000000 00000000000000000000000000000101
    10000000000000000000000000000000 00000101010001010101000000000000
    00000000101000001010100000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000000000000000010000000000
"""
_TUBULAR_12_FLAT = """
    00000000000010100000000000000000 00010101010000000101000000000000
    00100010001000001000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00010000010000010100000000000000
    00001000101000100010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00010000000001000001000000000000
    00001000000010100010100000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000000101000001000000000000
    00000000001000100000100000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000010101010001000000000000
    00000000100000000010100000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000001010000000100000000000000
    00000010000000001000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000100000000010100000000000000
    00001010000000100010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00010100000001010001000000000000
    00000010000010000010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000101000101000000000000000000
    00001000001000000000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00010100010100000000000000000000
    00100010100000000000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 01010101010000000000000000000000
    00101010100000000000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00010101010000000000000000000000
    00001010001000000000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00010101010100000000000000000000
    00100000100010000000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 01000001010101000000000000000000
    00100010001000100000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000001000100010000000000000000
    00000010001000101000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000101010101000100000000000000
    00000000100010101010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000001000100010001000000000000
    00000010001010100010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000100010101000001000000000000
    00001000100010100010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000000100000101000000000000
    00000000000000001000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000000000010100000000000000
    00000000000000001000000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000000000000100000000000000
    00000000000000001010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000000000000001000000000000
    00000000000000000010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000000000000001000000000000
    00000000000000000010000000000000 00000000000000000000000000000000
    00000000000000000010000000000000 00000000000000000000000000000000
    00000000000000000000000000000000 00000000000000000001000000000000
"""


def _stored(
    card: str, n_gears: int, threaded: tuple[int, ...], core: Optional[str] = None
) -> Callable[[], LaceRing]:
    """A lace ring from its card as text, as :func:`~braidpy.making.lace.card_digits`
    writes it, and its threading."""

    def make() -> LaceRing:
        from braidpy.making.lace import read_card

        return LaceRing(n_gears, tuple(read_card(card, n_gears)), threaded, core)

    return make


# Jacquard lace machines, in the order to offer them: punchcards for braids
# of the braid catalogue, each a pass of the card a repeat of the braid,
# then a ring turning every gear, as a tubular braider does.
LACE: dict[str, Entry[LaceRing]] = {
    "lace_dutch": Entry(
        "Dutch braid of 3 (ABOK 2966), 4 gears", _card("inverted_flat3", 4)
    ),
    "lace_plait": Entry(
        "Plait, or flat sinnet of 3 (ABOK 2965), 4 gears", _card("flat3", 4)
    ),
    "lace_weave3": Entry("Weave of 3 (ABOK 2973), 4 gears", _card("weave3", 4)),
    "lace_sinnet4": Entry(
        "Four-strand sinnet (ABOK 2974), 6 gears", _card("abok_2974", 6)
    ),
    "lace_square4": Entry(
        "Square sinnet of 4 (ABOK 2999), 6 gears", _card("square4", 6)
    ),
    "lace_flat6": Entry("Regular flat braid of 6, 8 gears", _card("regular_flat6", 8)),
    "lace_tubular_8": Entry("Every gear turning, 8 gears and bobbins", _ring(8)),
    # The same tubular braid of 12 two ways, on a lace machine of 32 gears:
    # as the tube it is, going round the ring, and as its flat braid word.
    "lace_tubular_12_round": Entry(
        "Tubular braid of 12 made round a core, 32 gears",
        _stored(
            _TUBULAR_12_ROUND, 32, (0, 2, 5, 8, 10, 13, 16, 18, 21, 24, 26, 29), "yarn"
        ),
        cycles=12,
    ),
    "lace_tubular_12_flat": Entry(
        "Tubular braid of 12 as its flat braid word, 32 gears",
        _stored(_TUBULAR_12_FLAT, 32, (0, 1, 3, 5, 7, 8, 10, 12, 14, 15, 17, 19)),
        cycles=6,
    ),
}
# Then the lace machines installed packages add (braidpy.catalogs.entry.extended),
# by the entry point name "lace_machines": a dict of Entry of LaceRing.
LACE = extended("lace_machines", LACE)


@dataclass(frozen=True)
class HexagonalPlan:
    """A hexagonal machine as data (:mod:`braidpy.making.horn_gear.hexagonal`):
    its radius in gears from the middle one, its programme a line a step,
    whether it has a rotor at each switch, and the notches threaded, every
    one if None.  Listed without making the machine, which needs networkx."""

    radius: int
    program: tuple[str, ...]
    switches: bool = False
    threaded: tuple[int, ...] | None = None

    def machine(self) -> BraidingMachine:
        """The machine, its gears driven by the programme."""
        from braidpy.making.horn_gear.hexagonal import HexagonalMachine

        return HexagonalMachine(
            self.radius, list(self.program), self.switches, self.threaded
        )


def _hex_classes(radius: int) -> Callable[[], HexagonalPlan]:
    """A hexagonal machine without switches, its three classes of gears
    turning in turn (:func:`~braidpy.making.horn_gear.hexagonal.turn_classes`), a
    bobbin in every notch."""

    def make() -> HexagonalPlan:
        from braidpy.making.hexagonal import turn_classes

        return HexagonalPlan(radius, tuple(turn_classes(radius)))

    return make


def _hex_switched(radius: int) -> Callable[[], HexagonalPlan]:
    """A hexagonal machine with switches, every gear turning, then a
    direction's rotors (:func:`~braidpy.making.hexagonal.rotor_program`)."""

    def make() -> HexagonalPlan:
        from braidpy.making.hexagonal import rotor_program

        lines, threaded = rotor_program(radius)
        return HexagonalPlan(radius, tuple(lines), True, tuple(threaded))

    return make


# Hexagonal machines, six-slot gears on a hexagonal grid driven from a
# programme: without switches, as a lace machine on a grid, then with a
# rotor at each switch, as RWTH Aachen's and Herzog's, whose seven gears
# have thirty.  Seven gears each: the programmes are examples of the
# machines, not of braids worth their size, and larger grids run them the
# same way (examples/demo_hexagonal.py).
HEXAGONAL: dict[str, Entry[HexagonalPlan]] = {
    "hex_lace_7": Entry(
        "Hexagonal, 7 gears, no switches: a class of gears turning at a time",
        _hex_classes(1),
    ),
    "hex_switched_7": Entry(
        "Hexagonal, 7 gears and 30 switches: every gear turning, then a row of switches",
        _hex_switched(1),
    ),
}
# Then the hexagonal machines installed packages add (braidpy.catalogs.entry
# .extended), by the entry point name "hexagonal_machines": a dict of Entry
# of HexagonalPlan.
HEXAGONAL = extended("hexagonal_machines", HEXAGONAL)


# The catalogue's name as 0.3.0 shipped it, kept working.
from braidpy._renamed import renamed_globals

__getattr__ = renamed_globals(__name__, {"CATALOGUE": "CATALOG"})
