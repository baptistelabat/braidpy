# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Braids woven over a mesh: strands laid over the faces of any shape,
crossing at its edges, over and under in turn (``docs/source/mesh_braids.md``).

One stage a module: the surface (:mod:`.mesh`), the strands it weaves
(:mod:`.strands`), those strands in space, loose (:mod:`.geometry`) or snug
on the surface (:mod:`.snug`), and, where they make a braid, its word
(:mod:`.reading`); meshes to weave over in :mod:`.examples`.
"""

from .geometry import weave
from .mesh import Edge, Mesh
from .reading import woven_word
from .snug import snug_weave
from .strands import Strand, trace

__all__ = ["Edge", "Mesh", "Strand", "snug_weave", "trace", "weave", "woven_word"]
