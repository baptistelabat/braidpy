# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Making braids is one package, braidpy.making: the old paths of what
moved into it still answer, warning, for this release and the next."""

import importlib

import pytest

MOVED = {
    "braidpy.kumihimo": "Kumihimo",
    "braidpy.mobidai": "SlotAlreadyInUseError",
    "braidpy.ashley_solid_sinnet": "AshleySolidSinnet",
    "braidpy.ring_program": "Swap",
    "braidpy.marudai": "Machine",
    "braidpy.carried": "CarriedBraid",
    "braidpy.horn_gear": "HexagonalMachine",
    "braidpy.horn_gear.model": "HornGear",
    "braidpy.horn_gear.described": "machine_from_graph",
}


@pytest.mark.parametrize(("old", "name"), sorted(MOVED.items()))
def test_a_making_module_s_old_path_still_answers_with_a_warning(old, name):
    new = old.replace("braidpy.", "braidpy.making.", 1)
    old_module = importlib.import_module(old)
    with pytest.warns(DeprecationWarning, match=new):
        moved = getattr(old_module, name)
    assert moved is getattr(importlib.import_module(new), name)
