# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A picture of Braid Studio, by its name in docs/screenshots.toml::

    ```{screenshot} plait
    The plait, made from its braid word.
    ```

It is a figure of ``screenshots/<name>.webp`` (web/docs_screenshots.py takes
them), with the alt text the picture is described with, and the text given
as its caption.  Clicking it opens the same braid in Braid Studio, live: the
studio published beside these pages, which ``BRAIDPY_STUDIO`` names, from
the page's folder (``../studio/``, the release's, by default; docs.yml gives
develop's to develop's and the pull requests' documentation).  The caption
ends with a link saying so, *Open in Braid Studio*.

The same link can be written anywhere in a page, by a picture's name or by
the studio's own address for a braid::

    Kongo gumi, {studio}`made on a disk <kongo_disk>`, or
    {studio}`the plait <source=word&word=1 -2&n_strands=3&repeat=6>`.

``{studio}`kongo_disk``` alone reads *Open in Braid Studio*.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from docutils import nodes
from docutils.parsers.rst.directives.images import Figure
from sphinx.util.nodes import split_explicit_title

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

# The pictures, as web/docs_screenshots.py takes them.
SHOTS = Path(__file__).resolve().parents[2] / "screenshots.toml"
# The studio a picture opens, from a page's folder.
STUDIO = os.environ.get("BRAIDPY_STUDIO", "../studio/")
# What a link to the studio says, when not told otherwise.
OPEN = "Open in Braid Studio"


def _shots() -> tuple[dict[str, dict[str, Any]], int]:
    """The pictures by name, and the pixels taken for each of the page's."""
    described = tomllib.loads(SHOTS.read_text())
    return {shot["name"]: shot for shot in described["shot"]}, described["scale"]


def _address(shot: dict[str, Any]) -> str:
    """Where a picture's braid is, in the studio."""
    if shot.get("page", "make") == "front":
        return STUDIO
    return f"{STUDIO}make.html#{urlencode(shot['spec'])}"


def _link(text: str, address: str) -> nodes.reference:
    return nodes.reference(text, text, refuri=address, classes=["studio-link"])


class Screenshot(Figure):
    """A figure of a picture of Braid Studio; see the module."""

    required_arguments = 1

    def run(self):
        name = self.arguments[0]
        shots, scale = _shots()
        if name not in shots:
            raise self.error(f"No picture {name!r} in {SHOTS.name}.")
        shot = shots[name]
        self.arguments = [f"/screenshots/{name}.webp"]
        self.options.setdefault("alt", shot["alt"])
        picture = Path(__file__).resolve().parents[1] / "screenshots" / f"{name}.webp"
        if picture.exists():
            from PIL import Image

            with Image.open(picture) as image:
                self.options.setdefault("width", f"{image.width // scale}px")
        address = _address(shot)
        self.options.setdefault("target", address)
        made = super().run()
        figure = made[0] if made and isinstance(made[0], nodes.figure) else None
        if figure is not None:
            caption = next(iter(figure.findall(nodes.caption)), None)
            if caption is None:
                caption = nodes.caption()
                figure += caption
            else:
                caption += nodes.Text(" ")
            caption += _link(f"{OPEN} ↗", address)
        return made


def studio_role(name, rawtext, text, lineno, inliner, options=None, content=None):
    """A link to Braid Studio: ``{studio}`text <picture or address>```, the
    braid by a picture's name, or by the studio's address (``source=…``)."""
    explicit, title, target = split_explicit_title(text)
    shots, _ = _shots()
    if target in shots:
        address = _address(shots[target])
    elif target.startswith("source="):
        address = f"{STUDIO}make.html#{target.replace(' ', '+')}"
    else:
        message = inliner.reporter.error(
            f"{{studio}}: {target!r} is neither a picture of {SHOTS.name} nor a studio address.",
            line=lineno,
        )
        return [inliner.problematic(rawtext, rawtext, message)], [message]
    return [_link(title if explicit else OPEN, address)], []


def setup(app) -> dict[str, Any]:
    app.add_directive("screenshot", Screenshot)
    app.add_role("studio", studio_role)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
