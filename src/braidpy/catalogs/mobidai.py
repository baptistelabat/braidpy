# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""
braidpy.catalogs.mobidai
========================

Kumihimo braids transcribed from *Bracelets Kumihimo, technique des bracelets
japonais* by Agnès Delage-Calvet, braids shared by Richard Buenger in the
Kumihimo Braiders International group on Facebook, and the disk patterns of
mojikou.sakura.ne.jp,
read from ``data/kumihimo_disk_patterns.csv`` (:func:`mojikou`) (each entry
says which).

Each entry carries everything a :class:`~braidpy.making.mobidai.Mobidai` needs: how
many slots the disk has, which colour starts in which slot, the moves of one
cycle, and how far the disk is turned before the cycle repeats.  Call
:meth:`CatalogedMobidai.to_config` to run one.  :data:`CATALOG` lists
them, as every catalogue does (:mod:`braidpy.catalogs.entry`).
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, replace
from importlib.resources import files

from braidpy.catalogs.entry import Entry, Link, extended
from braidpy.utils import PALETTE

__all__ = ["CATALOG", "CatalogedBraid", "CatalogedMobidai"]


# The book most of these braids come from.
DELAGE_CALVET = "Delage-Calvet, Bracelets Kumihimo"


@dataclass(frozen=True)
class CatalogedMobidai:
    """One disk braid from the book, ready to run on a mobidai.

    Args:
        name: How the braid is referred to here.
        n_slots: Slots round the disk.
        initial_slots: ``(slot, colour)`` for each strand at the start.
        moves: ``(from_slot, to_slot)`` in the order they are made, for one
            cycle.
        n_shift_after_cycle: How far the disk turns before repeating; some
            braids are a cycle of moves plus a rotation.
        source: Where in the book it comes from.
    """

    name: str
    n_slots: int
    initial_slots: tuple[tuple[int, str], ...]
    moves: tuple[tuple[int, int], ...]
    n_shift_after_cycle: int = 0
    source: str = DELAGE_CALVET

    @property
    def n_strands(self) -> int:
        """How many strands are threaded."""
        return len(self.initial_slots)

    def rescaled(self, n_slots: int) -> CatalogedMobidai:
        """The same braid on a disk of ``n_slots`` slots.

        Slot ``s`` of ``n`` runs from mark ``s - 1`` to mark ``s``, clockwise
        from the top: slot 1 starts at the top mark, slot ``n`` ends there,
        and the top lies between them.  On the other disk a slot keeps the
        mark it starts from — 1 of 32 stays 1 of 64, 17 of 32 is 33 of 64,
        32 of 32 is 63 of 64, and the top still lies between the 32's and
        the 1's.  The turn after a cycle turns as far again, in slots, to
        the closest slot when one disk does not hold a whole number of the
        other's turns.

        Args:
            n_slots: Slots round the other disk.

        Raises:
            ValueError: The other disk is so much smaller that two of the
                strands' slots would become one.

        Returns:
            The braid, its starting slots, moves and shift on that disk.
        """

        def at(slot: int) -> int:
            """The slot of the other disk starting at the same mark."""
            return (slot - 1) * n_slots // self.n_slots % n_slots + 1

        mapped = {at(slot) for slot, _ in self.initial_slots}
        if len(mapped) < len(self.initial_slots):
            raise ValueError(
                f"A disk of {n_slots} slots is too small for this braid: "
                "two of its strands' slots would be one."
            )

        return replace(
            self,
            n_slots=n_slots,
            initial_slots=tuple(
                (at(slot), color) for slot, color in self.initial_slots
            ),
            moves=tuple((at(from_), at(to)) for from_, to in self.moves),
            n_shift_after_cycle=round(
                self.n_shift_after_cycle * n_slots / self.n_slots
            ),
        )

    def to_config(self, **overrides):
        """A :class:`~braidpy.making.mobidai.MobidaiConfig` for this braid.

        Args:
            **overrides: Passed to the config, to vary a braid without
                editing the catalogue.

        Returns:
            MobidaiConfig: Ready to hand to :class:`~braidpy.making.mobidai.Mobidai`.
        """
        from braidpy.making.mobidai import MobidaiConfig, Move, Strand

        settings = {
            "n_slots": self.n_slots,
            "strands": [Strand(color, slot) for slot, color in self.initial_slots],
            "moves": [Move(source, target) for source, target in self.moves],
            "n_shift_after_cycle": self.n_shift_after_cycle,
        }
        settings.update(overrides)
        return MobidaiConfig(**settings)


KONGO_8 = CatalogedMobidai(
    name="kongo gumi, 8 strands",
    n_slots=32,
    initial_slots=(
        (32, "red"),
        (1, "red"),
        (17, "red"),
        (16, "red"),
        (25, "green"),
        (24, "green"),
        (8, "green"),
        (9, "green"),
    ),
    # One cycle.  It brings every pair back one slot round — 32/1 to 31/32 —
    # and the next is the same four moves from there: the book's next two,
    # (16, 30) and (32, 14), are this cycle's first two made a slot back.
    moves=((1, 15), (17, 31), (25, 7), (9, 23)),
)

SEVEN_ON_EIGHT = CatalogedMobidai(
    name="7 strands on a small disk",
    n_slots=8,
    initial_slots=(
        (1, "red"),
        (2, "yellow"),
        (3, "purple"),
        (4, "red"),
        (5, "green"),
        (6, "orange"),
        (7, "blue"),
    ),
    moves=((3, 0),),
    n_shift_after_cycle=-3,
)

TWELVE_STRANDS = CatalogedMobidai(
    name="12 strands",
    n_slots=32,
    initial_slots=(
        (1, "yellow"),
        (5, "pink"),
        (6, "pink"),
        (17, "pink"),
        (21, "pink"),
        (22, "pink"),
        (27, "pink"),
        (11, "blue"),
        (12, "red"),
        (16, "purple"),
        (28, "green"),
        (32, "cyan"),
    ),
    moves=((1, 15), (17, 31), (28, 10), (12, 26), (22, 4), (6, 20)),
)

SIXTEEN_STRANDS = CatalogedMobidai(
    name="16 strands",
    n_slots=32,
    initial_slots=(
        (32, "green"),
        (1, "red"),
        (17, "green"),
        (16, "green"),
        (25, "red"),
        (24, "green"),
        (8, "red"),
        (9, "red"),
        (4, "red"),
        (5, "red"),
        (12, "red"),
        (13, "red"),
        (20, "green"),
        (21, "green"),
        (28, "red"),
        (29, "red"),
    ),
    moves=((1, 15), (17, 31), (29, 11), (13, 27), (25, 7), (9, 23), (21, 3), (5, 19)),
)

# Shared by Richard Buenger in the Kumihimo Braiders International group on
# Facebook, as Braid Studio links: the slots, moves and colours he set up there.
BUENGER = "Richard Buenger, Kumihimo Braiders International (Facebook)"

EDO_YATSU = CatalogedMobidai(
    name="edo yatsu",
    n_slots=32,
    initial_slots=(
        (32, "#ff0000"),
        (1, "#ffbf00"),
        (17, "#80ff00"),
        (16, "#00ff40"),
        (25, "#00ffff"),
        (24, "#0040ff"),
        (8, "#8000ff"),
        (9, "#ff00bf"),
    ),
    moves=(
        (32, 7),
        (8, 15),
        (16, 23),
        (24, 32),
        (7, 8),
        (15, 16),
        (23, 24),
        (1, 26),
        (25, 18),
        (17, 10),
        (9, 1),
        (26, 25),
        (18, 17),
        (10, 9),
    ),
    source=BUENGER,
)

NAIKI = CatalogedMobidai(
    name="naiki",
    n_slots=32,
    initial_slots=(
        (32, "#ff0000"),
        (1, "#ff6000"),
        (4, "#ffbf00"),
        (5, "#dfff00"),
        (12, "#80ff00"),
        (13, "#20ff00"),
        (17, "#00ff40"),
        (16, "#00ff9f"),
        (20, "#00ffff"),
        (21, "#009fff"),
        (25, "#0040ff"),
        (24, "#2000ff"),
        (28, "#8000ff"),
        (29, "#df00ff"),
        (8, "#ff00bf"),
        (9, "#ff0060"),
    ),
    moves=(
        (32, 3),
        (4, 7),
        (8, 11),
        (12, 15),
        (16, 19),
        (20, 23),
        (24, 27),
        (28, 32),
        (3, 4),
        (7, 8),
        (11, 12),
        (15, 16),
        (19, 20),
        (23, 24),
        (27, 28),
        (1, 30),
        (29, 26),
        (25, 22),
        (21, 18),
        (17, 14),
        (13, 10),
        (9, 6),
        (5, 1),
        (30, 29),
        (26, 25),
        (22, 21),
        (18, 17),
        (14, 13),
        (10, 9),
        (6, 5),
    ),
    source=BUENGER,
)

HIRA_NAIKI = CatalogedMobidai(
    name="hira-naiki",
    n_slots=32,
    initial_slots=(
        (31, "#e41a1c"),
        (2, "#e41a1c"),
        (4, "#ffffff"),
        (5, "#ffffff"),
        (8, "#ffffff"),
        (9, "#ffffff"),
        (12, "#ffffff"),
        (13, "#ffffff"),
        (16, "#e41a1c"),
        (17, "#e41a1c"),
        (20, "#ffffff"),
        (21, "#ffffff"),
        (24, "#ffffff"),
        (25, "#ffffff"),
        (28, "#ffffff"),
        (29, "#ffffff"),
    ),
    moves=(
        (17, 32),
        (16, 1),
        (2, 16),
        (31, 17),
        (1, 2),
        (32, 31),
        (28, 3),
        (12, 19),
        (4, 7),
        (20, 23),
        (3, 4),
        (19, 20),
        (8, 12),
        (24, 28),
        (7, 8),
        (23, 24),
        (29, 26),
        (13, 10),
        (25, 22),
        (26, 25),
        (9, 6),
        (10, 9),
        (5, 29),
        (6, 5),
        (21, 13),
        (22, 21),
    ),
    source=BUENGER,
)

UNERI_MARU_GENJI = CatalogedMobidai(
    name="uneri-maru-genji",
    n_slots=32,
    initial_slots=(
        (31, "#66c2a5"),
        (2, "#66c2a5"),
        (3, "#4daf4a"),
        (5, "#ffffff"),
        (6, "#ffffff"),
        (8, "#ffffff"),
        (9, "#ffffff"),
        (11, "#ffffff"),
        (12, "#ffffff"),
        (14, "#377eb8"),
        (15, "#555555"),
        (18, "#555555"),
        (19, "#377eb8"),
        (21, "#ffffff"),
        (22, "#ffffff"),
        (24, "#ffffff"),
        (25, "#ffffff"),
        (27, "#ffffff"),
        (28, "#ffffff"),
        (30, "#4daf4a"),
    ),
    moves=(
        (19, 32),
        (14, 1),
        (3, 16),
        (30, 17),
        (22, 4),
        (6, 20),
        (21, 22),
        (20, 21),
        (5, 6),
        (4, 5),
        (25, 7),
        (9, 23),
        (24, 25),
        (23, 24),
        (8, 9),
        (7, 8),
        (28, 10),
        (12, 26),
        (27, 28),
        (26, 27),
        (11, 12),
        (10, 11),
        (15, 14),
        (16, 15),
        (18, 19),
        (17, 18),
        (2, 3),
        (1, 2),
        (31, 30),
        (32, 31),
    ),
    source=BUENGER,
)

# Other braids, from pictures found on the internet, not transcribed yet:
# https://i.pinimg.com/736x/56/49/d5/5649d5a7781677b7fb61538bc0a7ccb5.jpg
# https://i.pinimg.com/736x/2c/16/ba/2c16bacb81b1b4a7bdda9e2f24e5b6eb.jpg

# Its name until it said what kind of braid it is.
CatalogedBraid = CatalogedMobidai


# How many cycles of a braid Braid Studio shows, where more than its source's
# six: enough that, settled on a marudai, it is half as long again as it is
# wide (measured on the braids made with the site).
CYCLES: dict[str, int] = {
    "HIRA_NAIKI": 7,
    "NAIKI": 7,
    "SEVEN_ON_EIGHT": 14,
    "SIXTEEN_STRANDS": 7,
    "TWELVE_STRANDS": 7,
}


def _entry(
    braid: CatalogedMobidai, name: str, link: Link | None = None
) -> Entry[CatalogedMobidai]:
    """A braid's entry: its source a book or a post, unless its link is given."""
    return Entry(
        title=braid.name[0].upper() + braid.name[1:],
        make=lambda: braid,
        links=(
            link
            or Link(braid.source, "book" if braid.source == DELAGE_CALVET else "post"),
        ),
        cycles=CYCLES.get(name),
    )


# The disk patterns of mojikou.sakura.ne.jp, as data: where they come from,
# the file, and how it writes a pattern's threads, its moves (``a-b``, the
# thread in slot a to slot b, in steps ``1: … ; 2: …``, notes in brackets
# and after a ``|``), a step's repeats, and a colour's slots.
MOJIKOU = "https://mojikou.sakura.ne.jp/kumihimoFile.htm"
MOJIKOU_FILE = "kumihimo_disk_patterns.csv"
_THREADS = re.compile(r"threads in slots ([\d,]+)")
_MOVE = re.compile(r"\b(\d{1,2})-(\d{1,2})\b")
_REPEAT = re.compile(r"Repeat (\d+) times\W*(\d+) and (\d+)", re.IGNORECASE)
_COLOR = re.compile(r"([^:;]+):\s*([\d,]+)")


def _mojikou_cycle(text: str) -> tuple[tuple[int, int], ...]:
    """A pattern's moves, as the file writes them, made one cycle: each
    step's in turn, a step saying ``Repeat n times a and b`` followed by
    steps a to b again till they are made n times."""
    steps: dict[str, list[tuple[int, int]]] = {}
    cycle: list[tuple[int, int]] = []
    for part in text.split("|")[0].split(";"):
        label, _, moves = part.rpartition(":")
        label = label.strip()
        repeat = _REPEAT.search(moves)
        steps[label] = [
            (int(a), int(b)) for a, b in _MOVE.findall(re.sub(r"\([^)]*\)", "", moves))
        ]
        cycle += steps[label]
        if repeat:
            times, first, last = (int(n) for n in repeat.groups())
            again = [m for k in range(first, last + 1) for m in steps.get(str(k), [])]
            cycle += again * (times - 1)
    return tuple(cycle)


def _comes_round(
    slots: list[int], moves: tuple[tuple[int, int], ...], n_slots: int
) -> bool:
    """Whether a cycle of moves can be made, each from a thread's slot to an
    empty one, and leaves the threads where they began, or turned round the
    disk so many slots, as a creeping braid's."""
    held = set(slots)
    for source, target in moves:
        if source not in held or target in held:
            return False
        held = (held - {source}) | {target}
    return any(
        held == {(slot - 1 + turn) % n_slots + 1 for slot in slots}
        for turn in range(n_slots)
    )


def mojikou() -> dict[str, Entry[CatalogedMobidai]]:
    """The disk patterns of mojikou.sakura.ne.jp that run on a mobidai as the
    file gives them: those whose threads' slots it gives, each cycle of
    moves made from a thread's slot to an empty one and coming round to
    where it began, or turned round the disk, as a kongo spiral's.  A pattern
    the file leaves to its diagram is not among them, nor one the same as
    one before but for its colours, which the file gives for one only
    (Rikyu-arare's): the others' threads take :data:`~braidpy.utils.PALETTE`
    in turn.  Threads that never move, which the file leaves to the
    diagram, are not threaded.

    Returns:
        Each pattern's entry, by a name made from its own.
    """
    found: dict[str, Entry[CatalogedMobidai]] = {}
    made: set[tuple] = set()
    text = (
        files("braidpy.catalogs").joinpath("data", MOJIKOU_FILE).read_text("utf-8-sig")
    )
    for row in csv.DictReader(text.splitlines()):
        threads = _THREADS.search(row["initial_position"])
        if not threads:
            continue
        slots = [int(slot) for slot in threads.group(1).split(",")]
        n_slots = int(row["slots"])
        moves = _mojikou_cycle(row["moves"])
        colors = {
            int(slot): color.strip()
            for color, listed in _COLOR.findall(row["colors"])
            for slot in listed.split(",")
        }
        initial = tuple(
            (slot, colors.get(slot, PALETTE[k % len(PALETTE)]))
            for k, slot in enumerate(slots)
        )
        if (initial, moves) in made or not _comes_round(slots, moves, n_slots):
            continue
        made.add((initial, moves))
        number = row["pattern_id"].strip()
        source = f"mojikou.sakura.ne.jp, {number or row['name']}"
        braid = CatalogedMobidai(row["name"], n_slots, initial, moves, source=source)
        name = "MOJIKOU_" + re.sub(r"\W+", "_", row["name"]).strip("_").upper()
        found[name] = _entry(braid, name, Link(source, "page", MOJIKOU))
    return found


CATALOG: dict[str, Entry[CatalogedMobidai]] = {
    "KONGO_8": _entry(KONGO_8, "KONGO_8"),
    "SEVEN_ON_EIGHT": _entry(SEVEN_ON_EIGHT, "SEVEN_ON_EIGHT"),
    "TWELVE_STRANDS": _entry(TWELVE_STRANDS, "TWELVE_STRANDS"),
    "SIXTEEN_STRANDS": _entry(SIXTEEN_STRANDS, "SIXTEEN_STRANDS"),
    "EDO_YATSU": _entry(EDO_YATSU, "EDO_YATSU"),
    "NAIKI": _entry(NAIKI, "NAIKI"),
    "HIRA_NAIKI": _entry(HIRA_NAIKI, "HIRA_NAIKI"),
    "UNERI_MARU_GENJI": _entry(UNERI_MARU_GENJI, "UNERI_MARU_GENJI"),
}
# Then mojikou.sakura.ne.jp's, and the braids installed packages add
# (braidpy.catalogs.entry.extended).
CATALOG = extended("mobidai", {**CATALOG, **mojikou()})


# The classes' names as 0.3.0 shipped them, kept working.
from braidpy._renamed import renamed_globals

__getattr__ = renamed_globals(
    __name__,
    {
        "CATALOGUE": "CATALOG",
        "CataloguedMobidai": "CatalogedMobidai",
        "CataloguedBraid": "CatalogedBraid",
    },
)
