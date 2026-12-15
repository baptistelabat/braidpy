# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from braidpy import Braid
from braidpy.geometry.parametric_braid import (
    ParametricBraid,
)
from braidpy.geometry.parametric_strand import parametric_strands
from braidpy.visualization.diagram import draw_diagram

# Create a braid using list of Artin's generator
b = Braid([1, 2, -1])

# Display the corresponding braid word. You should get the notation as used by Artin 'σ₁σ₂σ₁⁻¹'.
b.format()

# Display using other common notation. You should get 'abA'.
b.format_to_notation(target="alpha")

# Draw the braid in console. Alternatively use draw_diagram(result) for a 2D plot.
b.draw()

# Perform operations. See documentation for much more features !
result = b * b.inverse()

# Draw the resulting braid in console.
result.draw()

# Plot the resulting braid.
draw_diagram(result)

# Convert to parametric braid before plotting in 3D.
strands = parametric_strands(result)


p = ParametricBraid(strands)  # .plot()
p.plot()
