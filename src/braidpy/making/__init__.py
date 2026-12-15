# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""How to make a braid, by hand or on a machine: each through a
:class:`~braidpy.making.ring_program.RingProgram`, and each checked by reading the
braid back off what it made.  See ``docs/source/making.md``.

- :mod:`braidpy.making.lace`: the Jacquard lace machine's punchcard;
- :mod:`braidpy.making.hexagonal`: the hexagonal machines' grid and programmes;
- :mod:`braidpy.making.disk`: moves on a kumihimo disk;
- :mod:`braidpy.making.ashley`: a sinnet on Ashley's stand, by searching.
"""

# Braid Studio's own, moved to braidpy.apps.web.making: answered there, warning.
from braidpy._renamed import moved_globals

__getattr__ = moved_globals(
    __name__,
    "braidpy.apps.web.making",
    ["for_page", "sinnet_for_page", "TUBE_CORE"],
)
