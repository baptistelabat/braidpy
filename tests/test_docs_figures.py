# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The documentation's drawings made from braidpy's own code say what it does."""

import importlib.util
from pathlib import Path

DOCS = Path(__file__).parent.parent / "docs"


def test_the_cardboard_figure_is_what_the_layout_draws():
    spec = importlib.util.spec_from_file_location(
        "lace_cardboard_figure", DOCS / "lace_cardboard_figure.py"
    )
    assert spec is not None and spec.loader is not None
    figure = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(figure)
    assert figure.figure_svg() == figure.FIGURE.read_text(), (
        "docs/source/lace_cardboard_32f.svg is out of date: "
        "run python docs/lace_cardboard_figure.py"
    )
