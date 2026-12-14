# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""`braidpy.solid_sinnets_catalog` is now `braidpy.catalogs.solid_sinnets`: the catalogues are one of
braidpy's areas, a folder of their own.

Kept so the older imports go on working, warning, for this release and the
next: anything this module answers, `braidpy.catalogs.solid_sinnets` answers, under
its own name.
"""

from braidpy._renamed import moved_module

__getattr__ = moved_module(__name__, "braidpy.catalogs.solid_sinnets")
