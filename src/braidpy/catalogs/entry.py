# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""What every catalogue of braids in braidpy has in common.

Each catalogue — :mod:`braidpy.catalogs.braids` (braid words),
:mod:`braidpy.catalogs.mobidai` (kumihimo disk braids),
:mod:`braidpy.catalogs.solid_sinnets` (Ashley's solid sinnets) and
:mod:`braidpy.catalogs.machines` (braiding machines) — keeps its braids as
it likes best, and lists them in a ``CATALOG``: an :class:`Entry` per
braid, by the name it is known by, in the order to offer them.

A site built from braidpy can add braids of its own to a catalogue without
braidpy knowing them (:func:`extended`): a package of the site's names,
in the entry point group :data:`GROUP`, a ``CATALOG`` to add to one of
braidpy's, by that catalogue's module name (docs: *A site of your own*).
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, TypeVar

__all__ = ["GROUP", "KINDS", "Entry", "Link", "ashley", "extended"]

T = TypeVar("T")

# What a link can be: where a braid is described, shown or made.
KINDS = ("book", "article", "video", "page", "post")

# The entry point group through which packages add to braidpy's catalogues.
GROUP = "braidpy.catalogs"
# Its name before braidpy took American spelling: still read, warning, for
# the release that renamed it and one more (braidpy._renamed).
OLD_GROUP = "braidpy.catalogues"
# Each catalogue's name before braidpy.catalogs, as its module was called:
# still read, warning, for the release that renamed it and one more.
OLD_NAMES = {
    "braids": "braid_catalog",
    "machines": "machine_catalog",
    "mobidai": "mobidai_catalog",
    "solid_sinnets": "solid_sinnets_catalog",
}


@dataclass(frozen=True)
class Link:
    """Where a braid comes from, or is shown being made.

    Args:
        title: What it is, to show: a book and its number, a video's title.
        kind: One of :data:`KINDS`.
        url: Where it is on the web; none for a book on paper, or a post
            known only by where it was.
    """

    title: str
    kind: str = "book"
    url: str = ""

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"kind must be one of {KINDS}, got {self.kind!r}")


def ashley(number: int | str) -> Link:
    """The Ashley Book of Knots, at a knot's number."""
    return Link(f"The Ashley Book of Knots, #{number}")


@dataclass(frozen=True)
class Entry(Generic[T]):
    """One braid of a catalogue.

    Args:
        title: What it is called, to show.
        make: Makes it, as its catalogue keeps it: a braid, a disk braid's
            moves, a sinnet, a machine.  Nothing is drawn.
        links: Where it comes from, and where it is shown: a book and its
            number, a video, a page.
        cycles: How many cycles, or repeats, it is shown with, if not its
            source's default: enough to be longer than it is wide.
    """

    title: str
    make: Callable[[], T]
    links: tuple[Link, ...] = ()
    cycles: int | None = None

    @property
    def reference(self) -> str:
        """Where it comes from, as one line: the first link's title."""
        return self.links[0].title if self.links else ""


def extended(name: str, own: dict[str, Entry[T]]) -> dict[str, Entry[T]]:
    """A catalogue of braidpy's, with the braids installed packages add to
    it: each entry point of :data:`GROUP` named ``name`` (the catalogue's
    module in braidpy.catalogs, as ``machines``; or ``lace_machines`` and
    ``hexagonal_machines`` for its lace and hexagonal machines) loads a dict
    of :class:`Entry` by name,
    listed after braidpy's own.  A package's catalogue imports from braidpy
    what its braids need, but not the catalogue it adds to.

    Args:
        name: The catalogue's module in braidpy.catalogs; or
            ``lace_machines``, :data:`braidpy.catalogs.machines.LACE`; or
            ``hexagonal_machines``, :data:`braidpy.catalogs.machines.HEXAGONAL`.
        own: braidpy's own entries.

    Returns:
        braidpy's entries, then every package's.

    Raises:
        ValueError: If a package names a braid the catalogue has already.
    """
    import warnings
    from importlib.metadata import entry_points

    from braidpy._renamed import _caller

    merged = dict(own)
    points = list(entry_points(group=GROUP, name=name))
    old_name = OLD_NAMES.get(name, name)
    for group in dict.fromkeys((GROUP, OLD_GROUP)):
        for point in entry_points(group=group, name=old_name):
            if (group, old_name) == (GROUP, name):
                continue
            warnings.warn(
                f"{point.value} adds to braidpy as {group} {old_name}, "
                f"now {GROUP} {name}; use it under its new name.",
                DeprecationWarning,
                stacklevel=_caller(sys._getframe()),
            )
            points.append(point)
    for point in points:
        for key, entry in point.load().items():
            if key in merged:
                raise ValueError(
                    f"{point.value} adds {key!r} to {name}, which has one already."
                )
            merged[key] = entry
    return merged
