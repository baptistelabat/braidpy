# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import importlib

import matplotlib
import pytest

matplotlib.use("Agg")

from braidpy import Braid
from braidpy.visualization.diagram import draw_diagram

# Run tests with: uv run pytest /tests


class TestVisualization:
    def test_plot_braid(self, simple_braid, tmp_path):
        """The diagram draws, for a braid with gaps and for a long one.

        Written to tmp_path rather than the working directory: this test used
        to leave a test.svg in whatever directory it ran from.
        """
        import matplotlib.pyplot as plt

        complex_braid = Braid([1, 5, 10, -1, 0, 0, 7, -6])
        draw_diagram(complex_braid, save=str(tmp_path / "complex.png"))
        draw_diagram(Braid([1, -2]) ** 20, save=str(tmp_path / "long.png"))
        assert (tmp_path / "complex.png").is_file()
        assert (tmp_path / "long.png").is_file()
        plt.close("all")


@pytest.mark.parametrize(
    ("old", "new", "name"),
    [
        ("braidpy.braid_diagram", "braidpy.visualization.diagram", "draw_diagram"),
        (
            "braidpy.disk_animation",
            "braidpy.visualization.disk_animation",
            "animate_sinnet",
        ),
    ],
)
def test_a_drawing_module_s_old_path_still_answers_with_a_warning(old, new, name):
    old_module = importlib.import_module(old)
    with pytest.warns(DeprecationWarning, match=new):
        moved = getattr(old_module, name)
    assert moved is getattr(importlib.import_module(new), name)
