# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""`braidpy.ashley_solid_sinnet` is now `braidpy.making.ashley_solid_sinnet`: kept so the older imports go on working, warning,
for this release and the next."""

from braidpy._renamed import moved_module

__getattr__ = moved_module(__name__, "braidpy.making.ashley_solid_sinnet")
