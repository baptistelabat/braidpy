# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braids woven over a shape (:mod:`braidpy.weave`) — cubes stacked into
one, a solid, a ball, a torus, a mat, a basket: one strip across every edge
of its surface, plain woven, drawn on it.

Nothing is tightened: the surface carries the shape, so the result has no
tightening for the page to do, and every strand is drawn through as many
points, from its start, so that they all grow together.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from braidpy.utils import PALETTE
from braidpy.web._info import _braid_info
from braidpy.web._settings import OWN, Weave
from braidpy.web._spec import defaults
from braidpy.web._types import Entry, Info, Result, Source, Spec, Strand

# How many decimals a point is given to, as every result gives them.
_DECIMALS = 4
# A normal's: a thousandth of a radian is more than the eye sees.
_NORMAL_DECIMALS = 3


def _cell_text(cells) -> str:
    """Cubes as they are typed: ``x y z``, one after another."""
    return ", ".join(" ".join(str(c) for c in cell) for cell in cells)


def _read_cells(text: str) -> list[tuple[int, int, int]]:
    """Cubes as typed: three whole numbers each, ``x y z``, the cubes
    separated by commas or new lines."""
    cells = []
    for part in text.replace("\n", ",").split(","):
        if not part.strip():
            continue
        numbers = part.split()
        try:
            x, y, z = (int(n) for n in numbers)
        except ValueError:
            raise ValueError(
                f"A cube is three whole numbers, x y z, not {part.strip()!r}."
            ) from None
        cells.append((x, y, z))
    return cells


def _resampled(
    points: np.ndarray, n: int, alongside: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """``n`` points along a curve, evenly by length, and as many of what goes
    along with its points (``alongside``, a row each), taken at them."""
    steps = np.linalg.norm(np.diff(points, axis=0), axis=1)
    reach = np.concatenate([[0.0], np.cumsum(steps)])
    at = np.linspace(0.0, reach[-1], n)

    def taken(rows: np.ndarray) -> np.ndarray:
        return np.column_stack(
            [np.interp(at, reach, rows[:, k]) for k in range(rows.shape[1])]
        )

    return taken(points), taken(alongside)


def _from_weave(spec: Spec) -> Result:
    from braidpy.weave import Mesh, trace, woven_word
    from braidpy.weave.examples import CUBE_SHAPES, SURFACES, cubes
    from braidpy.weave.geometry import smoothed, strand_normals, strand_points
    from braidpy.weave.snug import snug_weave

    name = Weave.name.read(spec)
    if name == OWN:
        cells = _read_cells(str(spec.get("cubes", "")))
        title = f"Your own cubes, {len(set(cells))} cubes"
        shape = cubes(cells)
    elif name in CUBE_SHAPES:
        title, shape = CUBE_SHAPES[name][0], cubes(CUBE_SHAPES[name][1])
    elif name in SURFACES:
        title, shape = SURFACES[name][0], SURFACES[name][1]()
    else:
        raise ValueError(
            f"Unknown shape {name!r}: one of {sorted({*CUBE_SHAPES, *SURFACES})}."
        )
    # Its edges a unit long on average, as a cube's are: the yarn diameter is
    # in edges, whatever the shape.
    mesh = Mesh(shape.vertices / shape.mean_edge_length(), shape.faces)
    diameter = Weave.yarn_diameter.read(spec)
    # Passing a diameter apart where they cross, a strand's thickness short.
    lift = diameter / (2 * Weave.thickness)
    width = diameter * Weave.width_ratio.read(spec)
    how = Weave.drawn.read(spec)
    if how not in Weave.DRAWN:
        raise ValueError(f"Drawn {how!r}: one of {', '.join(Weave.DRAWN)}.")
    strands = trace(mesh)
    if how == "snug":
        # Laid and relaxed together: the strands clearing one another is
        # settled over the whole weave, not a strand at a time.
        laid_strands = snug_weave(mesh, diameter, width)
    else:
        laid_strands = [
            (
                smoothed(strand_points(mesh, strand, lift), strand.closed),
                smoothed(strand_normals(mesh, strand), strand.closed),
            )
            for strand in strands
        ]
    drawn: list[Strand] = []
    for k, ((laid, along), strand) in enumerate(zip(laid_strands, strands)):
        points, normals = _resampled(laid, Weave.points, along)
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        drawn.append(
            {
                "name": str(k + 1),
                "colour": PALETTE[k % len(PALETTE)],
                "points": np.round(points, _DECIMALS).tolist(),
                "normals": np.round(normals, _NORMAL_DECIMALS).tolist(),
            }
        )
    crossings = sum(not mesh.is_boundary(e) for e in mesh.edges)
    info: Info = {
        "n_strands": len(strands),
        "crossings": crossings,
        "components": len(strands),
    }
    notes = [
        (
            f"Woven over {len(mesh.faces)} faces: {len(strands)} strands, "
            f"each over one and under one in turn, {crossings} crossings."
        )
    ]
    # Where the strands run from the top rim down to the others, the weave
    # is a braid: its word, and all the card says of one.
    try:
        word, n_strands = woven_word(mesh, lift)
    except ValueError:
        pass
    else:
        info.update(_braid_info(word, n_strands))
        notes.append(
            "Its strands run from the top rim down: a braid, read up it, "
            "seen from the side."
        )
    return {
        "title": title,
        "strands": drawn,
        "times": np.round(np.linspace(0.0, 1.0, Weave.points), _DECIMALS).tolist(),
        "yarn_diameter": round(diameter, _DECIMALS),
        "yarn_width": round(width, _DECIMALS),
        "info": info,
        "notes": notes,
    }


def _weave_entry() -> Source:
    from braidpy.weave.examples import CUBE_SHAPES, SURFACES

    entries: list[Entry] = [
        {"name": name, "title": title, "pattern": {"cubes": _cell_text(cells)}}
        for name, (title, cells) in CUBE_SHAPES.items()
    ]
    entries += [{"name": name, "title": title} for name, (title, _) in SURFACES.items()]
    return {
        "title": "Woven over a shape",
        "defaults": defaults(*Weave.shown),
        "entries": entries + [{"name": OWN, "title": "Your own cubes…"}],
    }


SOURCES: dict[str, tuple[Callable[[], Source], Callable[[Spec], Result]]] = {
    "weave": (_weave_entry, _from_weave),
}
