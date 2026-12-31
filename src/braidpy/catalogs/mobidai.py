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
from dataclasses import dataclass
from importlib.resources import files

from braidpy.catalogs.entry import Entry, Link, extended
from braidpy.utils import BLUE, GREEN, ORANGE, PALETTE, PINK, RED, TEAL, WHITE

__all__ = ["CATALOG", "CatalogedBraid", "CatalogedMobidai"]


# The book most of these braids come from.
DELAGE_CALVET = "Delage-Calvet, Bracelets Kumihimo"


# Colors beyond those named in :mod:`braidpy.utils`, all defined here, before
# any braid: the video's red-orange and lime of Hayatomo genji, a dark gray, and
# the spectrum of the rainbow braids, around the color wheel from red.
RED_ORANGE = "#ff4d00"
LIME = "#33ff00"
DARK_GRAY = "#555555"
PURE_RED = "#ff0000"
VERMILION = "#ff6000"
AMBER = "#ffbf00"
LEMON = "#dfff00"
CHARTREUSE = "#80ff00"
BRIGHT_GREEN = "#20ff00"
SPRING_GREEN = "#00ff40"
AQUA_GREEN = "#00ff9f"
CYAN = "#00ffff"
SKY_BLUE = "#009fff"
ROYAL_BLUE = "#0040ff"
INDIGO = "#2000ff"
VIOLET = "#8000ff"
PURPLE = "#df00ff"
ROSE = "#ff00bf"
CRIMSON = "#ff0060"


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
        together: The indexes in ``moves`` of the moves made at the same time
            as the one before them, as a braider's hands make two at once.
        source: Where in the book it comes from.
        by_track: Whether the colors are only a default, nobody having chosen
            them: Braid Studio then starts the strands in shades of one color
            a track, as it does a machine's.  False where an author did.
    """

    name: str
    n_slots: int
    initial_slots: tuple[tuple[int, str], ...]
    moves: tuple[tuple[int, int], ...]
    n_shift_after_cycle: int = 0
    source: str = DELAGE_CALVET
    together: tuple[int, ...] = ()
    by_track: bool = False

    @property
    def n_strands(self) -> int:
        """How many strands are threaded."""
        return len(self.initial_slots)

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
            "moves": [
                Move(source, target, together=k in self.together)
                for k, (source, target) in enumerate(self.moves)
            ],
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
        (32, PURE_RED),
        (1, AMBER),
        (17, CHARTREUSE),
        (16, SPRING_GREEN),
        (25, CYAN),
        (24, ROYAL_BLUE),
        (8, VIOLET),
        (9, ROSE),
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
    by_track=True,
)

NAIKI = CatalogedMobidai(
    name="naiki",
    n_slots=32,
    initial_slots=(
        (32, PURE_RED),
        (1, VERMILION),
        (4, AMBER),
        (5, LEMON),
        (12, CHARTREUSE),
        (13, BRIGHT_GREEN),
        (17, SPRING_GREEN),
        (16, AQUA_GREEN),
        (20, CYAN),
        (21, SKY_BLUE),
        (25, ROYAL_BLUE),
        (24, INDIGO),
        (28, VIOLET),
        (29, PURPLE),
        (8, ROSE),
        (9, CRIMSON),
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
    by_track=True,
)

HIRA_NAIKI = CatalogedMobidai(
    name="hira-naiki",
    n_slots=32,
    initial_slots=(
        (31, RED),
        (2, RED),
        (4, WHITE),
        (5, WHITE),
        (8, WHITE),
        (9, WHITE),
        (12, WHITE),
        (13, WHITE),
        (16, RED),
        (17, RED),
        (20, WHITE),
        (21, WHITE),
        (24, WHITE),
        (25, WHITE),
        (28, WHITE),
        (29, WHITE),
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
        (31, TEAL),
        (2, TEAL),
        (3, GREEN),
        (5, WHITE),
        (6, WHITE),
        (8, WHITE),
        (9, WHITE),
        (11, WHITE),
        (12, WHITE),
        (14, BLUE),
        (15, DARK_GRAY),
        (18, DARK_GRAY),
        (19, BLUE),
        (21, WHITE),
        (22, WHITE),
        (24, WHITE),
        (25, WHITE),
        (27, WHITE),
        (28, WHITE),
        (30, GREEN),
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

# The photo of it on Facebook that braidpy's issue 120 points to.
KAKU_YATSU_PHOTO = Link(
    "Kaku yatsu (Facebook photo)",
    "post",
    "https://www.facebook.com/photo?fbid=1451152840442880&set=pcb.1451152877109543",
)

# Eight strands, blue in slots 32, 1, 16 and 17 and orange in 8, 9, 24 and 25:
# the slots and moves of the braid shared as a Braid Studio link on issue 120,
# its moves in pairs 16 slots apart (the last four, which cross nobody, in
# the order that makes them pairs).
KAKU_YATSU = CatalogedMobidai(
    name="kaku yatsu",
    n_slots=32,
    initial_slots=(
        (32, ROYAL_BLUE),
        (1, ROYAL_BLUE),
        (8, ORANGE),
        (9, ORANGE),
        (16, ROYAL_BLUE),
        (17, ROYAL_BLUE),
        (24, ORANGE),
        (25, ORANGE),
    ),
    moves=(
        (1, 7),
        (17, 23),
        (24, 1),
        (8, 17),
        (32, 26),
        (16, 10),
        (9, 32),
        (25, 16),
        (7, 8),
        (23, 24),
        (10, 9),
        (26, 25),
    ),
    # Each move with the one across the disk from it, made at the same time.
    together=(1, 3, 5, 7, 9, 11),
    source=KAKU_YATSU_PHOTO.title,
)

# From mojikou.sakura.ne.jp's video of it: the disk patterns of the same site
# are read from its file (:func:`mojikou`), which does not hold this one.
HAYATOMO_VIDEO = Link(
    "mojikou.sakura.ne.jp, Hayatomo genji (video)",
    "video",
    "https://mojikou.sakura.ne.jp/mojikou.jp/KumiVideo/Hayatomo.mp4",
)

HAYATOMO_GENJI = CatalogedMobidai(
    name="hayatomo genji, 20 strands",
    n_slots=32,
    initial_slots=(
        (2, RED_ORANGE),
        (3, LIME),
        (5, PINK),
        (6, PINK),
        (8, PINK),
        (9, PINK),
        (11, PINK),
        (12, PINK),
        (14, LIME),
        (15, RED_ORANGE),
        (18, RED_ORANGE),
        (19, LIME),
        (21, PINK),
        (22, PINK),
        (24, PINK),
        (25, PINK),
        (27, PINK),
        (28, PINK),
        (30, LIME),
        (31, RED_ORANGE),
    ),
    moves=(
        (14, 1),
        (19, 32),
        (3, 16),
        (30, 17),
        (27, 4),
        (11, 20),
        (5, 7),
        (21, 23),
        (24, 27),
        (8, 11),
        (28, 26),
        (12, 10),
        (23, 24),
        (7, 8),
        (25, 23),
        (9, 7),
        (6, 28),
        (22, 12),
        (2, 3),
        (1, 2),
        (31, 30),
        (32, 31),
        (4, 5),
        (7, 6),
        (10, 9),
        (15, 14),
        (16, 15),
        (18, 19),
        (17, 18),
        (20, 21),
        (23, 22),
        (26, 25),
    ),
    source=HAYATOMO_VIDEO.title,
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
        braid = CatalogedMobidai(
            row["name"], n_slots, initial, moves, source=source, by_track=not colors
        )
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
    "HAYATOMO_GENJI": _entry(HAYATOMO_GENJI, "HAYATOMO_GENJI", HAYATOMO_VIDEO),
    "KAKU_YATSU": _entry(KAKU_YATSU, "KAKU_YATSU", KAKU_YATSU_PHOTO),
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
