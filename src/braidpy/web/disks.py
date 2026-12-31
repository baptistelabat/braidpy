# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""`braidpy.web.disks` is now `braidpy.apps.web.disks`: kept so the older imports go on working, warning,
for this release and the next."""

from typing import Any

from braidpy._renamed import moved_module

_disks = moved_module(__name__, "braidpy.apps.web.disks")
_shapes = moved_module(__name__, "braidpy.apps.web.shapes")


def __getattr__(name: str) -> Any:
    """The name as ``braidpy.apps.web.disks`` has it, or, for the shapes and
    sinnets that moved out of it, ``braidpy.apps.web.shapes``."""
    try:
        return _disks(name)
    except AttributeError:
        return _shapes(name)
