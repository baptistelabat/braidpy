# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""`braidpy.catalogue` was renamed `braidpy.catalog`, now
`braidpy.catalogs.entry`: one spelling for the catalogues, and a folder of
their own.

Kept so the older imports go on working.  Anything this module answers,
`braidpy.catalogs.entry` answers, under its own name.
"""

import warnings

from braidpy.catalogs import entry as catalog

_warned = False


def __getattr__(name: str):
    global _warned
    if not _warned:
        _warned = True
        warnings.warn(
            "braidpy.catalogue is now braidpy.catalogs.entry; import it under its new name.",
            DeprecationWarning,
            stacklevel=2,
        )
    return getattr(catalog, name)
