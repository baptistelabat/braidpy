# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The geometry area is one package, braidpy.geometry: its modules' old
paths still answer, warning, for this release and the next."""

import importlib

import pytest

MOVED = {
    "braidpy.tubes": "lay_radius",
    "braidpy.parametric_strand": "strand_paths",
    "braidpy.parametric_braid": "laid_period",
    "braidpy.symmetric_braid": "braid_word",
    "braidpy.crossing_strands": "TwoStrandCrossingModel",
    "braidpy.rope": "touching",
    "braidpy.form": "friction_force",
    "braidpy.take_off": "tighten_yarns",
    "braidpy.take_off.sources": "cycle_drift",
    "braidpy.weave": "weave",
    "braidpy.weave.mesh": "Mesh",
}


@pytest.mark.parametrize(("old", "name"), sorted(MOVED.items()))
def test_a_geometry_module_s_old_path_still_answers_with_a_warning(old, name):
    new = old.replace("braidpy.", "braidpy.geometry.", 1)
    old_module = importlib.import_module(old)
    with pytest.warns(DeprecationWarning, match=new):
        moved = getattr(old_module, name)
    assert moved is getattr(importlib.import_module(new), name)
