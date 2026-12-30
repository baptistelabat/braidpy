# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""
mobidai.py

A simulator for the traditional Japanese braiding stand (Marudai / Mobidai).
Sometimes known as friendship disk and used for kumihimo braiding.

This module provides classes to model, simulate, and visualize the braiding
process, based on configurations of slots, strands, and moves. It also
includes topological tracking to extract the Artin Braid Group word
associated with the braiding moves.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from braidpy.geometry.take_off.sources import cycle_drift
from braidpy.utils import lazy_module

if TYPE_CHECKING:
    import matplotlib.pyplot as plt
else:
    plt = lazy_module("matplotlib.pyplot")


# ---------------------------------------------------------------------------
# Data Classes
# ---------------------------------------------------------------------------


class SlotAlreadyInUseError(Exception):
    """Exception raised when attempting to move a strand to an occupied slot."""


@dataclass
class Strand:
    """Represents a strand placed on a mobidai slot.

    Attributes:
        color (str): The color of the strand (format as supported by matplotlib).
        position (int): The slot number (1-indexed) where the strand currently sits.
        id (int): A unique identifier for the strand to track it topologically.
                  Defaults to -1 (assigned during initialization).
    """

    color: str
    position: int
    id: int = -1


@dataclass
class Move:
    """Represents one strand move from one slot to another.

    Attributes:
        from_slot (int): The slot number where the strand starts.
        to_slot (int): The slot number where the strand will be placed.
        force_direction (int): The way round it goes: 1 clockwise, -1
            anticlockwise, 0 (the default) the shorter way.
        together (bool): Whether it is made at the same time as the move
            before it, as a braider's hands make two at once.  The two
            are made in the order they are listed, so each must find its
            slot free then.
    """

    from_slot: int
    to_slot: int
    force_direction: int = 0
    together: bool = False


@dataclass
class MobidaiConfig:
    """Configuration of a mobidai setup.

    Attributes:
        strands (List[Strand]): Initial list of strands on slots.
        moves (List[Move]): Sequence of moves performed in one braiding cycle.
        n_shift_after_cycle (int): Number of slots to rotate between cycles to
            come back to strands positions similar to initial positions.
        n_slots (int): Total number of slots on the mobidai disk. Defaults to 32.
        is_clockwise (bool): Direction of rotation for numbering (True = clockwise).
            Defaults to True.
    """

    strands: list[Strand]
    moves: list[Move]
    n_shift_after_cycle: int
    n_slots: int = 32
    is_clockwise: bool = True


def drifted(move: Move, offset: int, n_slots: int) -> Move:
    """The same move, made ``offset`` slots round."""
    return Move(
        (move.from_slot - 1 + offset) % n_slots + 1,
        (move.to_slot - 1 + offset) % n_slots + 1,
        move.force_direction,
    )


# ---------------------------------------------------------------------------
# Braid Topology Logic
# ---------------------------------------------------------------------------


class BraidTracker:
    """Tracks the topological state of the strands to generate Artin words.

    This class maintains the 'linear order' of strands. When a strand moves physically
    on the disk, this tracker determines which strands it crosses over and generates
    the corresponding Artin generators (σ_i or σ_i^-1).

    Attributes:
        linear_order (List[int]): A list of Strand IDs representing their current
            order from 'left' to 'right' (or counter-clockwise to clockwise).
        strand_map (Dict[int, Strand]): Reference to the actual strand objects.
    """

    def __init__(self, strands: list[Strand], n_slots: int, is_disk_clockwise: bool):
        """Initializes the BraidTracker.

        Args:
            strands (List[Strand]): The list of strands involved in the braid.
            n_slots (int): Total slots on the disk (used for sorting).
        """
        self.strand_map = {s.id: s for s in strands}
        self.n_slots = n_slots
        self.is_disk_clockwise = is_disk_clockwise

        # Initialize linear order based on current positions
        # We sort by position to get the 1..N topological order
        self.linear_order = sorted(
            [s.id for s in strands], key=lambda sid: self.strand_map[sid].position
        )

    def get_generators_for_move(self, move: Move) -> str:
        """The braid word's generators for a move: the strand moved crossing
        every strand it passes, the way it goes round; empty if no strand is
        in the slot it is moved from."""
        moving_strand = None
        for s in self.strand_map.values():
            if s.position == move.from_slot:
                moving_strand = s
                break

        if not moving_strand:
            return ""

        # 1. Determine Direction (CW or CCW)
        diff = (move.to_slot - move.from_slot) % self.n_slots

        # Determine if path is Clockwise (CW)
        if move.force_direction == 1:
            is_move_cw = True
        elif move.force_direction == -1:
            is_move_cw = False
        else:
            # Default: Shortest path
            is_move_cw = diff <= (self.n_slots // 2)

        # 2. Identify Strands in the Path
        # We iterate slot-by-slot from 'from' to 'to'
        steps = diff if is_move_cw else (self.n_slots - diff)
        direction_step = 1 if is_move_cw else -1

        crossed_strand_ids = []
        current_slot = move.from_slot

        for _ in range(steps):
            # Update slot check (Simulate walking along the rim)
            # Math: (current - 1 + direction) % n + 1 gives 1-based index wrap
            current_slot = ((current_slot + direction_step - 1) % self.n_slots) + 1

            # Ignore the target slot (it's where we place the strand, not cross it)
            # But strict checking: if strands are packed, we might cross a strand
            # just before placing it? Usually target is empty.
            if current_slot == move.to_slot:
                continue

            # Check for strands at this position
            for s in self.strand_map.values():
                if s.position == current_slot and s.id != moving_strand.id:
                    crossed_strand_ids.append(s.id)

        if not crossed_strand_ids:
            return ""

        # 3. Generate Artin Words
        generators = []

        for crossed_id in crossed_strand_ids:
            # Find current topological ranks (0-indexed index in linear_order list)
            idx_moving = self.linear_order.index(moving_strand.id)
            idx_stationary = self.linear_order.index(crossed_id)

            # Artin Index k is the minimum rank (Leftmost strand in the pair)
            k = min(idx_moving, idx_stationary) + 1

            # SIGN LOGIC:
            # If Disk is CW (1..N go Right):
            #    CW Move (Right) = Positive (s)
            #    CCW Move (Left) = Negative (s^-1)
            # If Disk is CCW (1..N go Left):
            #    CW Move (Right) = Moves AGAINST index = Negative (s^-1)
            #    CCW Move (Left) = Moves WITH index = Positive (s)

            if self.is_disk_clockwise:
                sign = "" if is_move_cw else "^-1"
            else:
                sign = "^-1" if is_move_cw else ""

            generators.append(f"s{k}{sign}")

            # Update Topology (Swap ranks)
            self.linear_order[idx_moving], self.linear_order[idx_stationary] = (
                self.linear_order[idx_stationary],
                self.linear_order[idx_moving],
            )

        return " ".join(generators)


def strand_orbits(
    config: MobidaiConfig, n_cycles: int = 16
) -> dict[int, tuple[int, int]]:
    """The track each strand goes round: strands that go through the same slots
    in the cycles of the braid share a track, the closed path they follow
    round the disk, and their place along it: the strands in the order they
    first come to the track's lowest slot, simulated, as they follow each other
    round (those starting there first, by slot).

    Args:
        config: The disk, its strands and moves.
        n_cycles: How many cycles are worked to find the slots each strand
            goes through.

    Returns:
        Strand number, its place in ``config.strands`` -> (the track's
        number, from 0, in the order its first strand starts; its place along
        it, from 0).
    """
    from copy import deepcopy

    work = Mobidai(deepcopy(config))
    visited = {i: {s.position} for i, s in enumerate(work.config.strands)}
    # The slots each strand is in after each cycle, from the start.
    history = [{i: s.position for i, s in enumerate(work.config.strands)}]
    for _ in range(n_cycles):
        work.all_steps()
        history.append({i: s.position for i, s in enumerate(work.config.strands)})
        for i, strand in enumerate(work.config.strands):
            visited[i].add(strand.position)
    # Strands sharing a slot at any time are on one track.
    parent = {i: i for i in visited}

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: dict[int, int] = {}
    for i, slots in visited.items():
        for slot in slots:
            if slot in owner:
                parent[root(i)] = root(owner[slot])
            else:
                owner[slot] = i
    tracks: dict[int, list[int]] = {}
    for i in visited:
        tracks.setdefault(root(i), []).append(i)
    start = history[0]
    found: dict[int, tuple[int, int]] = {}
    for number, members in enumerate(sorted(tracks.values(), key=min)):
        # The track's lowest slot, and when each strand first comes to it.
        reference = min(slot for i in members for slot in visited[i])
        when = {
            i: next(
                (t for t, slots in enumerate(history) if slots[i] == reference),
                n_cycles + 1,
            )
            for i in members
        }
        for place, i in enumerate(sorted(members, key=lambda i: (when[i], start[i]))):
            found[i] = (number, place)
    return found


# ---------------------------------------------------------------------------
# Mobidai Class Updates
# ---------------------------------------------------------------------------


class Mobidai:
    """A kumihimo disk at work: its slots, the strands in them, and the braid
    word its moves make."""

    def __init__(self, config: MobidaiConfig):
        self.n_total_shift = 0
        self.config = config
        self.slots: dict[int, Strand | None] = {
            i: None for i in range(1, config.n_slots + 1)
        }

        new_strands = []
        for i, s in enumerate(config.strands):
            new_s = Strand(s.color, s.position, id=i)
            new_strands.append(new_s)
            if new_s.position in self.slots:
                self.slots[new_s.position] = new_s
            else:
                raise ValueError(f"Invalid slot {new_s.position}")

        self.config.strands = new_strands

        # Pass 'is_clockwise' from config to Tracker to fix sign logic
        self.braid_tracker = BraidTracker(
            self.config.strands, self.config.n_slots, self.config.is_clockwise
        )
        self.braid_word: list[str] = []
        # Each cycle is made from wherever the last one left the strands.
        self.drift = cycle_drift(
            [s.position for s in self.config.strands],
            self.config.moves,
            self.config.n_slots,
            self.config.n_shift_after_cycle,
        )
        self.n_cycles = 0

    @property
    def generators(self) -> list[int]:
        """The braid word as signed generator indices.

        :attr:`braid_word` keeps one readable string per move, such as
        ``"s2^-1 s1^-1"``.  The rest of braidpy speaks signed integers — that
        is what :class:`~braidpy.braid.Braid` takes, and what
        :func:`~braidpy.geometry.symmetric_braid.braid_word` returns — so this gives
        the same word in that form, flattened across moves.

        Returns:
            One signed index per crossing: ``+i`` for ``si``, ``-i`` for
            ``si^-1``.

        Raises:
            ValueError: If a generator cannot be read, which would mean the
                tracker had written something this cannot parse.
        """
        from braidpy.braidword import parse_word

        return parse_word(" ".join(self.braid_word))

    def single_step(
        self, move: Move, slots: dict[int, Strand | None]
    ) -> dict[int, Strand | None]:
        """Make one move: the strand in its slot moved to the slot it goes
        to, the generators it makes added to the braid word.

        Raises:
            SlotAlreadyInUseError: If that slot already holds a strand.
        """
        strand = slots.get(move.from_slot)
        if strand:
            if slots.get(move.to_slot) is not None:
                raise SlotAlreadyInUseError(f"Slot {move.to_slot} occupied.")

            # Extract Generators
            gens = self.braid_tracker.get_generators_for_move(move)
            if gens:
                self.braid_word.append(gens)

            # Physical Move
            slots[move.from_slot] = None
            strand.position = move.to_slot
            slots[move.to_slot] = strand

        return slots

    def rotate(self, steps: int):
        """Turn the disk so many slots round, every strand with it."""
        n = self.config.n_slots
        new_slots: dict[int, Strand | None] = {i: None for i in range(1, n + 1)}
        for slot, strand in self.slots.items():
            if strand:
                new_pos = ((slot - 1 + steps) % n) + 1
                strand.position = new_pos
                new_slots[new_pos] = strand
        self.slots = new_slots
        self.n_total_shift += steps

    def all_steps(self):
        """Make one cycle of moves, then turn the disk.

        Each cycle is made :attr:`drift` slots round from the one before, so
        a braid that creeps round the disk is worked as it is by hand.
        """
        offset = self.n_cycles * self.drift
        for move in self.config.moves:
            move = drifted(move, offset, self.config.n_slots)
            self.slots = self.single_step(move, self.slots)
        self.rotate(self.config.n_shift_after_cycle)
        self.n_cycles += 1

    # ---------------------------------------------------------------------

    def visualize(self, ax=None, shift_back_to_initial_position: bool = False):
        """Visualizes the current state of the mobidai.

        Args:
            ax (matplotlib.axes.Axes, optional): Axis to draw on. Creates one if None.
            shift_back_to_initial_position (bool, optional): If True, rotates the
                visualization counter to the total shift, making the strands appear
                stationary relative to the viewer. Defaults to False.
        """
        n = self.config.n_slots
        if ax is None:
            _fig, ax = plt.subplots(figsize=(6, 6))
        ax.set_aspect("equal")
        ax.axis("off")
        r_outer = 1.0
        theta = np.linspace(0, 2 * np.pi, n + 1)
        ax.plot(r_outer * np.cos(theta), r_outer * np.sin(theta), "k-", lw=1)

        for slot in range(1, n + 1):
            # Calculate angle
            shift = self.n_total_shift * int(not (shift_back_to_initial_position))
            direction = 1 if self.config.is_clockwise else -1
            # Angle starts at 0 (top usually) and rotates based on slot index
            angle = (2 * np.pi * (slot - 1 - shift) / n) * direction

            x = r_outer * np.sin(angle)
            y = r_outer * np.cos(angle)
            strand = self.slots.get(slot)
            color = strand.color if strand else "white"
            ax.plot(x, y, "o", color=color, markersize=12, markeredgecolor="black")
            ax.text(x * 1.15, y * 1.15, str(slot), ha="center", va="center", fontsize=8)
        plt.show()


# ---------------------------------------------------------------------------
# Example to Verify CCW/Backward Crossing
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Using the simpler example to easily verify braid words
    print("--- Simulating Braiding and Extracting Artin Words ---")

    config = MobidaiConfig(
        n_slots=32,
        is_clockwise=True,
        strands=[
            Strand("red", 32),
            Strand("red", 1),
            Strand("red", 17),
            Strand("red", 16),
            Strand("green", 25),
            Strand("green", 24),
            Strand("green", 8),
            Strand("green", 9),
        ],
        moves=[Move(a, b) for a, b in [(1, 15), (17, 31), (25, 7), (9, 23)]],
        n_shift_after_cycle=1,
    )

    mobidai = Mobidai(config)

    print("Initial State:")
    mobidai.visualize(shift_back_to_initial_position=False)

    # Run cycles
    for i in range(3):
        mobidai.all_steps()
        print(f"\nCycle {i + 1} complete.")
        mobidai.visualize(shift_back_to_initial_position=False)

    print("\n" + "=" * 50)
    print("EXTRACTED ARTIN BRAID WORD:")
    print("=" * 50)
    # Join the list of strings into one long formula
    full_word = " ".join(mobidai.braid_word)
    print(full_word)
    print("=" * 50)
