# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Ashley disk braid visualizer.

Renders an annulus partitioned into sectors. Strands in each sector lie on a
common circle and are ordered counterclockwise. Each frame shows the state
before a move, optional arrows for the active move path, and the final state.
Optionally builds an animated GIF.

According to ABOK3036
"All odd strands, when they are moved, are led to the
right, counterclockwise; all even strands are led. to the left, clock-
wise. The earliest strand to occupy any space is always the next one
to be moved from that space. The earliest odd-numbered strand is
always the right-hand strand of its group; when it is moved it is led
to the right, counterclockwise, until it reaches its destination, where
it is put into the near or left-hand position of an odd-numbered
space.
At an even-numbered space the left strand of the group is moved
to the left (clockwise) until it reaches its destination, where it is put
into the right-hand position. The two ways of moving strands are
indicated with arrows in diagram fIi 304 I. All strands are moved
"over alL" If, however, an odd strand is led to an even-numhered
space, as is sometimes the case, it passes to the right as it lea ... ~s the
odd space but is carried to the right side of the even-numbered space
when it arrives. If a strand from an even-numbered space is led to an
odd-numbered space, it is moved to the left but is placed at the left
side of the odd-numbered space."

Requirements:
    matplotlib
    imageio (optional, for GIF)
"""

from __future__ import annotations

import itertools
import math
import os
from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional, cast

import numpy as np

from braidpy._renamed import moved_method, renamed_globals
from braidpy.annulus_braid import solid_word
from braidpy.geometry.take_off import disk_annular_word, disk_braid
from braidpy.utils import lazy_module

if TYPE_CHECKING:
    import imageio.v2 as imageio
    import matplotlib
    import matplotlib.pyplot as plt
    from matplotlib import patches
    from matplotlib.axes import Axes

    from braidpy.braid import Braid
    from braidpy.making.mobidai import MobidaiConfig
else:
    # Only drawing needs these: not loaded until something is drawn.
    imageio = lazy_module("imageio.v2")
    matplotlib = lazy_module("matplotlib")
    patches = lazy_module("matplotlib.patches")
    plt = lazy_module("matplotlib.pyplot")

OFFSET_DEG = 180  # To match Ahsley book of knots
# ============================ Core Structures ============================


@dataclass
class AshleySolidSinnet:
    """Ashley-style braid pattern.

    Spaces are numbered anticlockwise, seen from above, from the left of the
    disk as the book draws it.  A strand is moved over all the strands it
    passes: from an odd space its right-hand strand, anticlockwise; from an
    even space its left-hand strand, clockwise.  It goes in at the left
    (clockwise) end of an odd space and at the right (anticlockwise) end of
    an even one, so the earliest strand in a space is always the next to
    leave it.  When ``all_right``, as the book has it for "All strands move
    to the right", the strand from an even space is led anticlockwise too,
    still from its left and over all.

    Attributes:
        initial_counts_per_space (List[int]): Number of strands per sector. 1-based sectors.
        moves (List[Tuple[int, int]]): Sequence of (from_sector, to_sector) moves, each 1-based.
        shape (Optional[str]): The cross-section the sinnet takes when made, as
            the book names it: "round", "triangle", "hexagon"…
        all_right (bool): Every strand is led to the right, anticlockwise,
            not only those from odd spaces.  The same table makes another
            braid so: #3057 and #3058 differ only in this.
    """

    initial_counts_per_space: list[int]
    moves: list[tuple[int, int]]
    shape: str | None = None
    all_right: bool = False

    def goes_right(self, space: int) -> bool:
        """Whether a strand leaving ``space`` is led to the right,
        anticlockwise.  Which end it leaves from, and which it arrives at,
        is the space's parity whichever way it goes."""
        return self.all_right or space % 2 == 1

    @property
    def n_strands(self) -> int:
        """How many strands the sinnet has."""
        return sum(self.initial_counts_per_space)

    def disk(self, n_cycles: int = 1) -> SinnetDisk:
        """The sinnet worked on a disk — see :func:`sinnet_disk`."""
        return sinnet_disk(self, n_cycles)

    def annular_word(self, n_cycles: int = 1) -> list[int]:
        """The braid it makes, round the ring — see
        :func:`~braidpy.geometry.take_off.disk_annular_word`."""
        disk = self.disk(n_cycles)
        word, _ = disk_annular_word(
            disk.start, disk.steps, disk.n_slots, clockwise=False
        )
        return word

    def braid(self, n_cycles: int = 1) -> Braid:
        """The braid it makes, as a flat braid word: the ring's, with the
        middle solid — see :func:`~braidpy.annulus_braid.solid_word`."""
        from braidpy.braid import Braid

        word = solid_word(self.annular_word(n_cycles), self.n_strands)
        return Braid(word or [0], self.n_strands)

    def to_mobidai(self) -> MobidaiConfig:
        """One cycle as a kumihimo disk (mobidai) pattern — see
        :func:`sinnet_to_mobidai`."""
        return sinnet_to_mobidai(self)

    # Drawn by braidpy.visualization.disk_animation, above it among braidpy's areas.
    animate = moved_method(
        "AshleySolidSinnet.animate",
        "braidpy.visualization.disk_animation.animate_sinnet",
    )

    def braid_3d(self, yarn_diameter: float = 0.12, n_cycles: int = 4, **kwargs):
        """The braid it makes, laid and tightened — see
        :func:`~braidpy.geometry.take_off.disk_braid`."""
        disk = self.disk(n_cycles)
        return disk_braid(
            disk.start,
            disk.steps,
            disk.n_slots,
            yarn_diameter,
            clockwise=False,
            **kwargs,
        )


# ============================ On a disk ============================


@dataclass
class SinnetDisk:
    """A sinnet set out on a disk with a slot for every place a strand stops.

    Each space has ``slots_per_space`` slots side by side, its strands kept
    together in the middle of them.  Slots are numbered anticlockwise, as
    the spaces are, from the clockwise end of space 1.

    Attributes:
        n_spaces: Spaces round the disk.
        slots_per_space: Slots in each.
        start: Each strand's slot.  Strands are numbered from 1, space by
            space and anticlockwise within one, as :func:`init_spaces_from_counts`.
        steps: The strand each step moves, and by how many slots: a move,
            over everything it passes, or a few strands sliding along
            together in a space, over nothing.
        labels: What each step is.
    """

    n_spaces: int
    slots_per_space: int
    start: dict[Hashable, int]
    steps: list[dict[Hashable, int]]
    labels: list[str]

    @property
    def n_slots(self) -> int:
        """The disk's slots, every space's."""
        return self.n_spaces * self.slots_per_space

    def middle_slot(self, space: int) -> int:
        """The slot in the middle of a space, where its number is written."""
        return (space - 1) * self.slots_per_space + (self.slots_per_space + 1) // 2

    @property
    def slot_offset(self) -> float:
        """How far round the numbering is turned to draw it as the book does:
        space 1 starting on the left, anticlockwise from there."""
        return self.n_slots / 4 + 0.5


def sinnet_disk(sinnet: AshleySolidSinnet, n_cycles: int = 1) -> SinnetDisk:
    """Work a sinnet on a disk, following every strand.

    Each move takes the earliest strand of its space — the right-hand one of
    an odd space, the left-hand one of an even space — round the disk over
    every strand it passes, the way :meth:`AshleySolidSinnet.goes_right`
    says, into its place at the end of the space it goes
    to.  The strands left behind, and those it joins, then slide along
    together to the middle of their spaces, so each space always has room
    either side of its strands.

    Args:
        sinnet: The sinnet.
        n_cycles: How many times its moves are made.

    Returns:
        The disk, and the steps that work it.

    Raises:
        ValueError: If a move is from or to a space that is not there, or
            from a space to itself.
    """
    counts = list(sinnet.initial_counts_per_space)
    n_spaces = len(counts)
    for source, target in sinnet.moves:
        if not (1 <= source <= n_spaces and 1 <= target <= n_spaces):
            raise ValueError(f"Move {source} → {target}: no such space.")
        if source == target:
            raise ValueError(f"Move {source} → {target}: to its own space.")

    # Room for the fullest a space ever gets, and a slot either side.
    fullest = max(counts)
    for _ in range(n_cycles):
        for source, target in sinnet.moves:
            if counts[source - 1]:
                counts[source - 1] -= 1
                counts[target - 1] += 1
                fullest = max(fullest, counts[target - 1])
    width = fullest + 2
    n_slots = n_spaces * width

    groups = init_spaces_from_counts(list(sinnet.initial_counts_per_space))

    def placed(space: int, count: int) -> list[int]:
        first = (space - 1) * width + 1 + (width - count) // 2
        return list(range(first, first + count))

    where: dict[Hashable, int] = {}
    for space, strands in groups.items():
        where.update(zip(strands, placed(space, len(strands))))
    start: dict[Hashable, int] = dict(where)
    steps: list[dict[Hashable, int]] = []
    labels: list[str] = []

    def settle(space: int) -> None:
        """Slide a space's strands to its middle, together."""
        strands = groups[space]
        goal: dict[Hashable, int] = dict(zip(strands, placed(space, len(strands))))
        shift: dict[Hashable, int] = {
            k: goal[k] - where[k] for k in strands if goal[k] != where[k]
        }
        if not shift:
            return
        if len(set(shift.values())) != 1:  # never: a space only gains or loses one
            raise AssertionError(f"Space {space} would not slide together.")
        steps.append(shift)
        labels.append(f"settle {space}")
        where.update(goal)

    for _ in range(n_cycles):
        for source, target in sinnet.moves:
            leaving = groups[source]
            if not leaving:
                continue
            odd = source % 2 == 1
            mover = leaving.pop(-1 if odd else 0)
            joining = groups[target]
            if target % 2 == 1:
                there = where[joining[0]] - 1 if joining else placed(target, 1)[0]
                joining.insert(0, mover)
            else:
                there = where[joining[-1]] + 1 if joining else placed(target, 1)[0]
                joining.append(mover)
            gap = (there - where[mover]) % n_slots
            steps.append({mover: gap if sinnet.goes_right(source) else gap - n_slots})
            labels.append(f"{source} → {target}")
            where[mover] = there
            settle(source)
            settle(target)
    return SinnetDisk(n_spaces, width, start, steps, labels)


def sinnet_to_mobidai(sinnet: AshleySolidSinnet) -> MobidaiConfig:
    """One cycle of a sinnet as a kumihimo disk (mobidai) pattern.

    The disk of :func:`sinnet_disk`, numbered as a mobidai is, every move
    made from slot to slot the way the sinnet goes round — anticlockwise
    from an odd space, clockwise from an even one, unless all go to the
    right — and every slide made one
    strand at a time, the front one first.  A sinnet whose cycle brings each
    space back to its count brings every slot back too, so the pattern is
    simply repeated.

    Args:
        sinnet: The sinnet.

    Returns:
        The pattern.
    """
    from braidpy.making.mobidai import MobidaiConfig, Move, Strand

    disk = sinnet_disk(sinnet, 1)
    colors = strand_colors(sinnet.n_strands)
    where = {cast(int, k): slot for k, slot in disk.start.items()}
    strands = [Strand(colors[k - 1], slot) for k, slot in sorted(where.items())]
    moves: list[Move] = []
    for step in disk.steps:
        delta = next(iter(step.values()))
        sense = 1 if delta > 0 else -1
        for k in sorted((cast(int, k) for k in step), key=lambda k: -sense * where[k]):
            target = (where[k] - 1 + delta) % disk.n_slots + 1
            moves.append(Move(where[k], target, sense))
            where[k] = target
    return MobidaiConfig(
        strands=strands,
        moves=moves,
        n_shift_after_cycle=0,
        n_slots=disk.n_slots,
        is_clockwise=False,
    )


def strand_tracks(
    sinnet: AshleySolidSinnet, n_cycles: Optional[int] = None
) -> dict[int, tuple[int, int]]:
    """The track each strand goes round: the curve of its sinnet's moves
    (:func:`braidpy.making.ashley.shape_tracks`) that moves it, every strand
    being moved along one track alone, and its place along it: the strands in
    the order they are taken from the track's first space, simulated, as they
    follow each other round.

    Args:
        sinnet: The sinnet.
        n_cycles: How many cycles of its moves are followed to find which
            moves take each strand, and when: enough for each strand to come
            to the first space, by default.

    Returns:
        Strand number, from 1 as the disk numbers them -> (the track's
        number, from 0; its place along it, from 0).  A strand no move ever
        takes is left out.
    """
    from braidpy.making.ashley import shape_tracks

    tracks = shape_tracks(sinnet.moves)
    track_of = {k: number for number, track in enumerate(tracks) for k in track}
    first = {number: track[0] for number, track in enumerate(tracks)}
    spaces = init_spaces_from_counts(list(sinnet.initial_counts_per_space))
    moved: dict[int, int] = {}
    # When each strand is first taken from its track's first space, by move.
    taken: dict[int, int] = {}
    step = 0
    for _ in range(n_cycles or sinnet.n_strands + 2):
        for k, (source, target) in enumerate(sinnet.moves):
            step += 1
            if not spaces[source]:
                continue
            mover = spaces[source].pop(-1 if source % 2 == 1 else 0)
            moved.setdefault(mover, k)
            if k == first[track_of[k]]:
                taken.setdefault(mover, step)
            if target % 2 == 1:
                spaces[target].insert(0, mover)
            else:
                spaces[target].append(mover)
    found: dict[int, tuple[int, int]] = {}
    for number in range(len(tracks)):
        on = sorted(
            (taken.get(strand, step + 1), strand)
            for strand, k in moved.items()
            if track_of[k] == number
        )
        for place, (_, strand) in enumerate(on):
            found[strand] = (number, place)
    return found


def strand_colors(n: int) -> list[str]:
    """A colour per strand, evenly round the hue circle."""
    import colorsys

    out = []
    for i in range(n):
        r, g, b = colorsys.hsv_to_rgb(i / max(n, 1), 1.0, 1.0)
        out.append(f"#{round(255 * r):02x}{round(255 * g):02x}{round(255 * b):02x}")
    return out


def init_spaces_from_counts(counts: list[int]) -> dict[int, list[int]]:
    """Build the mapping sector -> strand IDs from counts.

    Strand IDs are assigned contiguously starting at 1, scanning sectors in ascending order.

    Args:
        counts (List[int]): Number of strands in each sector, length = n_sectors.

    Returns:
        Dict[int, List[int]]: Mapping from sector index (1-based) to list of strand IDs.
    """
    spaces: dict[int, list[int]] = {}
    strand_id = 1
    for i, c in enumerate(counts, start=1):
        spaces[i] = list(range(strand_id, strand_id + c))
        strand_id += c
    return spaces


def flatten_spaces(spaces: dict[int, list[int]]) -> list[int]:
    """Flatten the strands from all spaces into a single list in order of space index.

    Args:
        spaces (Dict[int, List[int]]): Space-to-strand mapping.

    Returns:
        List[int]: Flattened list of strand IDs.
    """
    flat = []
    for s in sorted(spaces.keys()):
        flat.extend(spaces[s])
    return flat


def ashley_single_move_to_artin(
    counts: list[int], from_space: int, to_space: int
) -> tuple[list[int], list[int]]:
    """Apply one Ashley move and return updated counts and the Artin braid word segment.

    The direction is determined by the parity of `from_space`: odd moves
    right (anticlockwise, increasing sector index), even moves left
    (clockwise). Wrap-around crosses all other strands in the appropriate Artin order.

    Note:
        This function updates only the per-sector counts. It reconstructs strand IDs
        from counts at each step, so IDs are not persistent across moves. The output
        braid word is computed according to the provided logic but the visualizer
        uses counts only.

    Args:
        counts (List[int]): Current number of strands per sector.
        from_space (int): 1-based starting sector index.
        to_space (int): 1-based destination sector index.

    Returns:
        Tuple[List[int], List[int]]:
            Updated counts after the move, and the list of signed Artin σ generators
            produced during this move.
    """
    n_spaces = len(counts)
    n_strands = sum(counts)
    spaces = init_spaces_from_counts(counts)
    braid_word: list[int] = []

    if spaces[from_space]:
        from_parity = from_space % 2
        moving_right = from_parity == 1  # odd → right

        current_space = from_space
        while current_space != to_space:
            next_space = current_space + (1 if moving_right else -1)

            # Wrap handling
            is_wrapped = False
            if next_space == 0:
                is_wrapped = True
                next_space = n_spaces
                for s in range(n_strands - 1):
                    braid_word.append(-(s + 1))
            elif next_space == n_spaces + 1:
                is_wrapped = True
                next_space = 1
                for s in reversed(range(n_strands - 1)):
                    braid_word.append(s + 1)

            if is_wrapped:
                counts[current_space - 1] -= 1
                counts[next_space - 1] += 1
                spaces = init_spaces_from_counts(counts)

            next_strands = spaces[next_space]
            next_parity = next_space % 2
            insert_shortest = from_parity == next_parity
            if next_space != to_space or not insert_shortest:
                cross_order = (
                    next_strands if moving_right else list(reversed(next_strands))
                )
                for s in cross_order[int(is_wrapped) :]:
                    braid_word.append(-(s - 1) if moving_right else s)

            if not is_wrapped:
                counts[current_space - 1] -= 1
                counts[next_space - 1] += 1
                spaces = init_spaces_from_counts(counts)

            current_space = next_space

    return counts, braid_word


def ashley_to_artin_exact(
    counts: list[int], moves: dict[int, int] | Sequence[tuple[int, int]]
) -> tuple[list[int], list[int]]:
    """Convert an Ashley-style braid (sinnet) into an exact Artin braid word.

    Ashley braids are described in the Ashley book of knots

    The word is read anticlockwise, and counts a strand moved over, seen
    from above, as a positive crossing: the mirror image, read from the
    other side, of :meth:`AshleySolidSinnet.braid`, which reads the braid
    as braidpy draws one.  The two are the same braid.

    This function simulates each strand's movement:
    - Handles wrap-around moves by crossing all other strands in reverse order.
    - Records crossings in correct Artin σ notation.
    - Handles parity-based insertion into the destination space.

    Args:
        counts (List[int]): List of strand counts for each space.
        moves: ``(source, destination)`` spaces, in order.  A mapping from
            source to destination is also read, but cannot hold two moves
            from one space.

    Returns:
        Tuple[List[int], List[int]]:
            - List of Artin σ generators as signed int.
            - Final mapping of spaces to strands.
    """
    braid_word: list[int] = []

    pairs = moves.items() if isinstance(moves, dict) else moves
    for from_space, to_space in pairs:
        counts, braid_seq = ashley_single_move_to_artin(counts, from_space, to_space)
        braid_word.extend(braid_seq)

    return counts, braid_word


# ============================ Visualization ============================


def _sector_bounds(n_spaces: int, idx0: int) -> tuple[float, float]:
    """Compute angular bounds for a sector.

    Args:
        n_spaces (int): Total number of sectors.
        idx0 (int): 0-based sector index.

    Returns:
        Tuple[float, float]: (theta_start, theta_end) in radians.
    """
    theta1 = 2 * math.pi * idx0 / n_spaces
    theta2 = 2 * math.pi * (idx0 + 1) / n_spaces
    return theta1, theta2


def _path_for_move(n_spaces: int, from_space: int, to_space: int) -> list[int]:
    """Enumerate sector indices visited by a moving strand.

    Movement direction is set by the parity of `from_space`:
      odd -> right, even -> left. Includes wrap-around.

    Args:
        n_spaces (int): Number of sectors.
        from_space (int): 1-based start sector.
        to_space (int): 1-based destination sector.

    Returns:
        List[int]: Sequence of sector indices visited, including start and end.
    """
    if from_space == to_space:
        return [from_space]
    moving_right = (from_space % 2) == 1
    path = [from_space]
    current_space = from_space
    while current_space != to_space:
        next_space = current_space + (1 if moving_right else -1)
        if next_space == 0:
            next_space = n_spaces
        elif next_space == n_spaces + 1:
            next_space = 1
        path.append(next_space)
        current_space = next_space
    return path


def _draw_disk_state(
    axis: Axes,
    counts_per_space: list[int],
    title: str,
    show_ids: bool = True,
    highlight_path: Optional[list[int]] = None,
    r_outer: float = 1.0,
    r_inner: float = 0.5,
    r_strand_circle: float = 0.75,
    arc_pad_frac: float = 0.12,
    strand_colors: Optional[dict[int, tuple[float, float, float, float]]] = None,
) -> None:
    """Draw one frame of the disk with colored strands and optional path arrows.

    Args:
        axis (matplotlib.axes.Axes): Axis to draw on.
        counts_per_space (List[int]): Strand counts per sector for this frame.
        title (str): Title for the frame.
        show_ids (bool): If True, render strand IDs inside dots.
        highlight_path (Optional[List[int]]): Sector indices forming an arrow path.
        r_outer (float): Outer radius of the annulus.
        r_inner (float): Inner radius of the annulus.
        r_strand_circle (float): Radius at which strand markers are placed.
        arc_pad_frac (float): Fraction to trim from both ends of each sector arc.
        strand_colors (Optional[Dict[int, Tuple[float, float, float, float]]]):
            Mapping from strand ID to RGBA color. If None, uses black.

    Returns:
        None
    """
    n_spaces = len(counts_per_space)

    # Sectors
    for i in range(n_spaces):
        theta1_deg = 360.0 * i / n_spaces + OFFSET_DEG
        theta2_deg = 360.0 * (i + 1) / n_spaces + OFFSET_DEG
        w = patches.Wedge(
            (0, 0),
            r_outer,
            theta1_deg,
            theta2_deg,
            width=r_outer - r_inner,
            ec="k",
            fc="white",
        )
        axis.add_patch(w)

        theta_mid = math.radians((theta1_deg + theta2_deg) / 2)
        lx = 1.12 * math.cos(theta_mid)
        ly = 1.12 * math.sin(theta_mid)
        axis.text(lx, ly, str(i + 1), ha="center", va="center", fontsize=10)

    # Strands
    spaces = init_spaces_from_counts(counts_per_space)
    for s_idx, strand_ids in spaces.items():
        m = len(strand_ids)
        if not m:
            continue

        theta1, theta2 = _sector_bounds(n_spaces, s_idx - 1)
        arc_length = theta2 - theta1
        pad = arc_length * arc_pad_frac
        a1, a2 = theta1 + pad, theta2 - pad
        thetas = (
            [0.5 * (a1 + a2)]
            if m == 1
            else [a1 + t * (a2 - a1) / (m - 1) for t in range(m)]
        )

        for strand_index, th in zip(strand_ids, thetas):
            x, y = (
                r_strand_circle * math.cos(th + np.deg2rad(OFFSET_DEG)),
                r_strand_circle * math.sin(th + np.deg2rad(OFFSET_DEG)),
            )
            color = (
                strand_colors.get(strand_index, (0, 0, 0, 1))
                if strand_colors
                else (0, 0, 0, 1)
            )
            axis.add_patch(patches.Circle((x, y), 0.02, color=color))
            if show_ids:
                axis.text(
                    x,
                    y,
                    str(strand_index),
                    ha="center",
                    va="center",
                    fontsize=20,
                    color="black",
                )

    # Move path arrows
    if highlight_path and len(highlight_path) >= 2:
        r_arrow = 1.28
        centers = {
            k: (
                r_arrow
                * math.cos(2 * math.pi * (k - 0.5) / n_spaces + np.deg2rad(OFFSET_DEG)),
                r_arrow
                * math.sin(2 * math.pi * (k - 0.5) / n_spaces + np.deg2rad(OFFSET_DEG)),
            )
            for k in range(1, n_spaces + 1)
        }
        for a, b in itertools.pairwise(highlight_path):
            xa, ya = centers[a]
            xb, yb = centers[b]
            axis.add_patch(
                patches.FancyArrowPatch(
                    (xa, ya),
                    (xb, yb),
                    arrowstyle="->",
                    mutation_scale=10,
                    lw=2,
                    color="gray",
                )
            )

    axis.set_aspect("equal")
    axis.set_xlim(-1.45, 1.45)
    axis.set_ylim(-1.45, 1.45)
    axis.axis("off")
    axis.set_title(title, fontsize=12)


def visualize_sinnet(
    initial_counts: list[int],
    moves: list[tuple[int, int]],
    out_dir: str = "ashley_viz",
    prefix: str = "step",
    make_gif: bool = True,
    gif_name: str = "animation.gif",
    show_ids: bool = True,
    r_strand_circle: float = 0.75,
    arc_pad_frac: float = 0.12,
) -> dict[str, list[str] | str]:
    """Render an Ashley sinnet into step images and an optional GIF.

    See :meth:`AshleySolidSinnet.animate` for an animation that follows
    every strand, and the braid growing beside it.

    This function draws an initial frame, then a frame per move showing the path
    between sectors, then a final frame after all moves. Each strand ID gets a
    consistent color derived from `matplotlib.cm.tab20`.

    Note:
        Colors are assigned by global strand ID computed from `initial_counts`.
        Since IDs are reconstructed from counts at each step, IDs are not
        persistent across moves. If persistent identity is required, use a
        stateful mapping and explicit crossing simulation.

    Args:
        initial_counts (List[int]): Initial counts per sector.
        moves (List[Tuple[int, int]]): List of (from_sector, to_sector) moves, 1-based.
        out_dir (str): Output directory for saved frames and GIF.
        prefix (str): Filename prefix for step images.
        make_gif (bool): If True and imageio is available, save an animated GIF.
        gif_name (str): Filename for the GIF inside `out_dir`.
        show_ids (bool): If True, draw numeric IDs over dots.
        r_strand_circle (float): Radius of the strand circle inside the annulus.
        arc_pad_frac (float): Trim near sector borders to avoid overlaps.

    Returns:
        Dict[str, List[str] | str]: Dictionary containing:
            - "frames": List[str]. Paths to saved PNG frames.
            - "final": str. Path to the final frame.
            - "gif": str. Path to the saved GIF, or a message if skipped.
    """
    os.makedirs(out_dir, exist_ok=True)
    frames: list[str] = []

    # Color map assignment (stable by ID)
    total_strands = sum(initial_counts)
    cmap = matplotlib.colormaps["tab20"].resampled(max(total_strands, 1))
    strand_colors = {
        sid: cmap((sid - 1) % cmap.N) for sid in range(1, total_strands + 1)
    }

    counts = list(initial_counts)

    # Initial
    fig, ax = plt.subplots(figsize=(5, 5))
    _draw_disk_state(
        ax,
        counts,
        "Initial",
        show_ids,
        None,
        r_strand_circle=r_strand_circle,
        arc_pad_frac=arc_pad_frac,
        strand_colors=strand_colors,
    )
    fig.tight_layout()
    p0 = os.path.join(out_dir, f"{prefix}_00.png")
    fig.savefig(p0, dpi=150)
    plt.close(fig)
    frames.append(p0)

    # Steps
    n_spaces = len(counts)
    for i, (frm, to) in enumerate(moves, start=1):
        path = _path_for_move(n_spaces, frm, to)
        fig, ax = plt.subplots(figsize=(5, 5))
        _draw_disk_state(
            ax,
            counts,
            f"Step {i}: {frm} → {to}",
            show_ids,
            highlight_path=path,
            r_strand_circle=r_strand_circle,
            arc_pad_frac=arc_pad_frac,
            strand_colors=strand_colors,
        )
        fig.tight_layout()
        pi = os.path.join(out_dir, f"{prefix}_{i:02d}.png")
        fig.savefig(pi, dpi=150)
        plt.close(fig)
        frames.append(pi)

        counts, _ = ashley_single_move_to_artin(counts, frm, to)

    # Final
    fig, ax = plt.subplots(figsize=(5, 5))
    _draw_disk_state(
        ax,
        counts,
        "Final",
        show_ids,
        None,
        r_strand_circle=r_strand_circle,
        arc_pad_frac=arc_pad_frac,
        strand_colors=strand_colors,
    )
    fig.tight_layout()
    pf = os.path.join(out_dir, "final.png")
    fig.savefig(pf, dpi=150)
    plt.close(fig)
    frames.append(pf)

    result: dict[str, list[str] | str] = {"frames": frames, "final": pf}

    if make_gif:
        gif_path = os.path.join(out_dir, gif_name)
        imgs: list = [imageio.imread(f) for f in frames]
        imageio.mimsave(gif_path, imgs, loop=0, fps=1)
        result["gif"] = gif_path

    return result


# ============================ Example ============================

if __name__ == "__main__":
    counts0 = [2, 1, 3, 2, 1, 2]
    moves = [(1, 3), (4, 2), (5, 6), (2, 1)]
    output = visualize_sinnet(
        counts0,
        moves,
        out_dir="ashley_demo_arc",
        r_strand_circle=0.75,
        arc_pad_frac=0.10,
    )
    print(output)

# The names these went by before braidpy's code took American spelling.
__getattr__ = renamed_globals(
    __name__,
    {"strand_colours": "strand_colors"},
)
