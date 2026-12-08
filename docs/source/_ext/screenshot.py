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
develop's to develop's and the pull requests' documentation).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from docutils.parsers.rst.directives.images import Figure

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

# The pictures, as web/docs_screenshots.py takes them.
SHOTS = Path(__file__).resolve().parents[2] / "screenshots.toml"
# The studio a picture opens, from a page's folder.
STUDIO = os.environ.get("BRAIDPY_STUDIO", "../studio/")


def _shots() -> tuple[dict[str, dict[str, Any]], int]:
    """The pictures by name, and the pixels taken for each of the page's."""
    described = tomllib.loads(SHOTS.read_text())
    return {shot["name"]: shot for shot in described["shot"]}, described["scale"]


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
        if shot.get("page", "make") == "front":
            self.options.setdefault("target", STUDIO)
        else:
            self.options.setdefault(
                "target", f"{STUDIO}make.html#{urlencode(shot['spec'])}"
            )
        return super().run()


def setup(app) -> dict[str, Any]:
    app.add_directive("screenshot", Screenshot)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
