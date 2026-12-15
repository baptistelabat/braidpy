# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from braidpy import Braid
from braidpy.geometry.parametric_braid import (
    ParametricBraid,
)
from braidpy.geometry.parametric_strand import parametric_strands
from braidpy.handles_reduction import dehornoy_reduce_core
from braidpy.visualization.diagram import draw_diagram

b = Braid((1, 2, 3, 1, 2, 4, -4, -2, -1, -3, -2, -1), n_strands=5)
b.draw()
reduced = dehornoy_reduce_core(b.generators)
print()
Braid(reduced.generators).draw()
(b**10).draw()
draw_diagram(b)
strands = parametric_strands(b**12)
p = ParametricBraid(strands)  # .plot()
# p.plot()
