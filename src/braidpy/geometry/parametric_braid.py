# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A braid as curves in space, its strands through a punctured disk."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Optional, cast

import numpy as np

from braidpy.geometry.parametric_strand import ParametricStrand
from braidpy.utils import (
    PositiveFloat,
    StrictlyPositiveInt,
    lazy_module,
    terminal_colors,
)

if TYPE_CHECKING:
    import matplotlib.pyplot as plt
    import plotly.graph_objects as go
    from mpl_toolkits.mplot3d import Axes3D

    from braidpy.one_track import Track
else:
    plt = lazy_module("matplotlib.pyplot")
    go = lazy_module("plotly.graph_objects")


class Plotter(str, Enum):
    """What draws a braid: Plotly or Matplotlib."""

    PLOTLY = "PLOTLY"
    MATPLOTLIB = "MATPLOTLIB"


class ParametricBraid:
    """A braid as its strands' curves in space, to sample and draw."""

    def __init__(self, strands: list[ParametricStrand]) -> None:
        self.strands = strands
        self.n_strands = len(strands)

    def get_positions_at(self, t: PositiveFloat) -> list[tuple[float, float, float]]:
        """
        Get position of different strands at a given time

        Args:
            t: time or z coordinates

        Returns:
            List[Tuple[float, float, float]]: list of 3D coordinates
        """
        return [strand.evaluate(t) for strand in self.strands]

    def _color(self, index: int, colors: Sequence[str] | None) -> str:
        palette = colors if colors else terminal_colors
        return palette[index % len(palette)]

    def _name(self, index: int, names: Sequence[str] | None) -> str:
        return names[index] if names is not None else f"Strand {index}"

    def _tube_traces(
        self,
        diameter: float,
        n_sample: int,
        n_around: int,
        opacity: float,
        colors: Optional[Sequence[str]] = None,
        names: Optional[Sequence[str]] = None,
    ) -> list[go.Surface]:
        """One tube per strand, swept at the strands' real thickness.

        See :func:`~braidpy.geometry.parametric_strand.tube_mesh` for the sweep.
        """
        from braidpy.geometry.parametric_strand import tube_mesh

        traces = []
        for index, strand in enumerate(self.strands):
            color = self._color(index, colors)
            x, y, z = tube_mesh(
                strand.sample(n_sample), diameter / 2.0, n_around=n_around
            )
            traces.append(
                go.Surface(
                    x=x,
                    y=y,
                    z=z,
                    surfacecolor=np.zeros_like(x),
                    colorscale=[[0.0, color], [1.0, color]],
                    showscale=False,
                    opacity=opacity,
                    name=self._name(index, names),
                    legendgroup=self._name(index, names),
                    showlegend=True,
                    hoverinfo="name",
                )
            )
        return traces

    def _line_traces(
        self,
        n_sample: int,
        colors: Optional[Sequence[str]] = None,
        names: Optional[Sequence[str]] = None,
        line_width: float = 10,
    ) -> list[go.Scatter3d]:
        """One line per strand, along the centrelines."""
        traces = []
        for index, strand in enumerate(self.strands):
            x, y, z = zip(*strand.sample(n_sample))
            traces.append(
                go.Scatter3d(
                    x=x,
                    y=y,
                    z=z,
                    mode="lines",
                    line=dict(width=line_width, color=self._color(index, colors)),
                    name=self._name(index, names),
                    legendgroup=self._name(index, names),
                    hoverinfo="name",
                )
            )
        return traces

    def figure(
        self,
        n_sample: StrictlyPositiveInt = 200,
        title: str = "",
        tube_diameter: Optional[float] = None,
        n_around: int = 16,
        opacity: float = 0.55,
        colors: Optional[Sequence[str]] = None,
        names: Optional[Sequence[str]] = None,
        line_width: float = 10,
        z_title: str = "Z (time)",
        flip_z: bool = True,
    ) -> go.Figure:
        """The braid as a Plotly figure, drawn but neither shown nor written.

        Given ``tube_diameter``, the strands are drawn at their real
        thickness instead of as lines.  That is worth the extra cost when the
        point is how the strands *fit*: a line drawing shows where the centres
        go and leaves whether the yarn touches or overlaps to be taken on
        trust.  The tubes are semi-transparent so the far side of a rope is
        not simply hidden behind the near one.

        Args:
            n_sample: Points sampled along each strand.
            title: Figure title.
            tube_diameter: Draw the strands this thick, rather than as lines.
            n_around: Points round each tube, when drawing them.
            opacity: How far through a tube the one behind shows.
            colors: One colour per strand, cycled; the terminal colours if None.
            names: One legend name per strand; "Strand i" if None.
            line_width: Width of the lines, when not drawing tubes.
            z_title: Title of the z axis.
            flip_z: Run z downward, as time does in a braid diagram.  A braid
                whose z is a height, such as one coming off a machine, wants
                it upright instead.

        Returns:
            The figure.
        """
        traces = (
            self._line_traces(n_sample, colors, names, line_width)
            if tube_diameter is None
            else self._tube_traces(
                tube_diameter, n_sample, n_around, opacity, colors, names
            )
        )
        heights = [
            point[2] for strand in self.strands for point in strand.sample(n_sample)
        ]

        figure = go.Figure(data=traces)
        figure.update_layout(
            scene=dict(
                xaxis_title="X",
                yaxis_title="Y",
                zaxis_title=z_title,
                zaxis=dict(range=[max(heights), min(heights)])  # Flip Z axis
                if flip_z
                else dict(),
                aspectmode="data",
            ),
            margin=dict(l=0, r=0, b=0, t=30 if title else 0),
            showlegend=True,
            title=title,
        )
        return figure

    def plot(
        self,
        n_sample: StrictlyPositiveInt = 200,
        plotter: Plotter = Plotter.PLOTLY,
        output_html: Optional[str] = None,
        title: str = "",
        tube_diameter: Optional[float] = None,
        n_around: int = 16,
        opacity: float = 0.55,
    ) -> ParametricBraid:
        """
        Plot the braid in 3D

        Args:
            n_sample: Points sampled along each strand.
            plotter: Which backend to draw with.
            output_html: If given, write the figure to this path instead of
                showing it.  Plotly only.
            title: Figure title, for a written page that has to say what it is.
            tube_diameter: Draw the strands at this thickness rather than as
                lines — see :meth:`figure`.  Plotly only.
            n_around: Points round each tube, when drawing them.
            opacity: How far through a tube the one behind shows.

        Returns:
            ParametricBraid: the braid itself
        """
        if plotter == Plotter.MATPLOTLIB:
            fig = plt.figure()
            ax = cast("Axes3D", fig.add_subplot(111, projection="3d"))
            for i, strand in enumerate(self.strands):
                path = strand.sample(n_sample)
                x, y, z = zip(*path)
                color = terminal_colors[i % len(terminal_colors)]
                ax.plot(x, y, z, linewidth=10, color=color)
            ax.set_xlabel("X")
            ax.set_ylabel("Y")
            ax.set_zlabel("Z (time)")
            ax.set_aspect("equal", "box")
            plt.tight_layout()
            plt.show()
        elif plotter == Plotter.PLOTLY:
            fig = self.figure(
                n_sample=n_sample,
                title=title,
                tube_diameter=tube_diameter,
                n_around=n_around,
                opacity=opacity,
            )
            if output_html:
                fig.write_html(output_html)
            else:
                fig.show()

        # Return to avoid plotting and saving
        return self


def closest_approach(
    strands: Sequence,
    n_samples: int = 600,
    span: float = 1.0,
    against: Optional[Sequence[int]] = None,
) -> float:
    """The nearest the centres of two different strands come to each other.

    Strands of diameter ``d`` may not come closer than ``d``.  Nothing in a
    drawing enforces that, so it has to be measured — and a shape that fails
    here is not a braid however pretty.  Works on anything that answers
    ``position(z)`` over a known ``length``, whoever produced it.

    Every pair of *heights* is compared, not only equal ones.  Comparing
    strands at the same height is much cheaper and is wrong: two strands that
    wind round each other pass closest at *different* heights, and on a
    three-strand rope laid one turn per period the equal-height figure
    overstates the clearance by a third.  A strand is followed over
    ``span`` periods either side of the other's, which is ample — the
    distance between two points is at least their difference in height, so a
    neighbour further away than that in ``z`` cannot be the nearest.

    Args:
        strands: The strands to compare.
        n_samples: Points sampled along a period.  The measurement is a
            minimum over samples, so it converges from above.
        span: Periods to follow one strand either side of the other's.  The
            distance between two points is at least their difference in
            height, so a fraction of a period is enough whenever the strands
            are thin against the period — and much cheaper.
        against: Compare only these strands against all the others, rather
            than every pair.  For a braid with a symmetry that carries one
            strand onto another, most pairs are repeats of a few, and naming
            the few is the difference between a search that finishes and one
            that does not.  Comparing everything if left out.

    Returns:
        The smallest distance found; infinity if there are fewer than two
        strands.
    """
    if len(strands) < 2:
        return math.inf

    nearest = math.inf
    for first in range(len(strands)) if against is None else against:
        one = strands[first]
        here = np.array(
            [one.position(one.length * step / n_samples) for step in range(n_samples)]
        )
        for second in range(len(strands)):
            if second == first or (against is None and second < first):
                continue
            other = strands[second]
            reach = round((1 + 2 * span) * n_samples)
            there = np.array(
                [
                    other.position(
                        other.length * ((1 + 2 * span) * step / reach - span)
                    )
                    for step in range(reach)
                ]
            )
            gaps = np.linalg.norm(here[:, None, :] - there[None, :, :], axis=2)
            nearest = min(nearest, float(gaps.min()))
    return nearest


# ------------------------------------------------- a one-track braid, laid

#: How far apart neighbouring slots are laid, in diameters, when
#: :func:`laid_period` lays a braid: one diameter would have
#: neighbours that hold their slots touching all along.
LAID_SPACING = 1.5

#: How far off the axis a crossing strand rides, in diameters: the two of a
#: crossing pass at twice this, so it is half a diameter and some.
LAID_AMPLITUDE = 0.75

#: Points sampled along each crossing of a laid braid to measure its
#: clearance: the measurement converges from above as it grows.
LAID_SAMPLES = 24

#: How far a segment of a laid braid is stretched, in diameters, before
#: giving up: past a few, a crossing that still touches does so at one
#: height, which stretching cannot help.
LAID_MOST_RISE = 64

#: How close to the touching period :func:`laid_period` comes, as a
#: fraction of it.
LAID_TOLERANCE = 1e-3


def laid_period(track: Track, diameter: float) -> float:
    """The shortest period at which a track's braid
    (:class:`~braidpy.one_track.Track`), laid crossing by crossing
    (:func:`~braidpy.geometry.parametric_strand.strand_paths`, its slots
    :data:`LAID_SPACING` diameters apart, a crossing strand riding
    :data:`LAID_AMPLITUDE` off the axis), keeps its strands a diameter
    apart (:func:`~braidpy.geometry.parametric_braid.closest_approach`).

    A measured number where :meth:`~braidpy.one_track.Track.minimum_period` is a bound: the true
    shortest period lies between the two, the laying here being one way
    and not the best.

    Args:
        track: The track, its braid laid.
        diameter: How thick the strands are, in whatever unit: the
            period is in it too.

    Returns:
        The period, found to :data:`LAID_TOLERANCE` of itself.

    Raises:
        ValueError: If no stretch clears, the strands of a crossing
            touching at one height.
    """
    from braidpy.geometry.parametric_strand import strand_paths
    from braidpy.one_track import _cancelled

    braid = _cancelled(track.braid())
    paths = strand_paths(
        braid,
        spacing=LAID_SPACING * diameter,
        amplitude=LAID_AMPLITUDE * diameter,
        layered=True,
    )
    segments = paths[0].length
    samples = LAID_SAMPLES * segments

    def clear(rise: float) -> bool:
        risen = [_Risen(path, rise) for path in paths]
        return closest_approach(risen, n_samples=samples, span=0.5) >= diameter

    # Rising a diameter a segment, strands that cross are a diameter
    # apart at least where they pass; doubling from there finds a period
    # that clears, and halving the difference the one that just does.
    low, high = 0.0, diameter
    while not clear(high):
        if high > LAID_MOST_RISE * diameter:
            raise ValueError(
                "Two strands crossing come nearer than a diameter at one "
                "height, however far the braid is stretched: the slots "
                "are too close or the crossing too flat."
            )
        low, high = high, 2 * high
    while high - low > LAID_TOLERANCE * high:
        middle = (low + high) / 2
        low, high = (low, middle) if clear(middle) else (middle, high)
    return high * segments


@dataclass(frozen=True)
class _Risen:
    """A laid strand stretched along its axis: ``rise`` a segment."""

    path: object
    rise: float

    @property
    def length(self) -> float:
        return self.path.length * self.rise  # type: ignore[attr-defined]

    def position(self, z: float) -> tuple[float, float, float]:
        x, y, _ = self.path.position(z / self.rise)  # type: ignore[attr-defined]
        return x, y, z
