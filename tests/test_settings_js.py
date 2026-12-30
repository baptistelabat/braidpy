# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/settings.js: the visitor's defaults, kept in the browser."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).parent.parent / "web"
CASES = Path(__file__).parent / "js" / "settings_cases.mjs"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")


def test_settings_are_kept_forgotten_and_announced():
    done = subprocess.run(
        ["node", str(CASES), str(WEB / "settings.js")],
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(done.stdout)
    assert out["start"] is None and out["set"] == 32
    assert out["saved"] == {"lace_gears": "32"}
    assert out["keys"] == ["braidpy-setting:lace_gears"]  # nothing but ours, no cookie
    assert out["forgotten"] is None and out["odd"] is None
    assert [e.get("value") for e in out["events"]] == ["32", None, "odd"]
    assert out["choices"] == [8, 72]
    assert out["nostorage"] is None
