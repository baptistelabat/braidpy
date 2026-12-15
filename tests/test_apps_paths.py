# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""What braidpy is used through is one package, braidpy.apps: the old
paths still answer, warning, for this release and the next, and the MCP
server's command points at the new one."""

import importlib
from pathlib import Path

import pytest
import tomllib

MOVED = {
    "braidpy.web": "build",
    "braidpy.web.disks": "shape_drawing",
    "braidpy.tools": "describe_braid",
    "braidpy.mcp_server": "main",
    "braidpy.b3d": "Design",
    "braidpy.topology_catalog": "Method",
}


@pytest.mark.parametrize(("old", "name"), sorted(MOVED.items()))
def test_an_app_module_s_old_path_still_answers_with_a_warning(old, name):
    if old == "braidpy.mcp_server":
        pytest.importorskip("mcp")
    new = old.replace("braidpy.", "braidpy.apps.", 1)
    old_module = importlib.import_module(old)
    with pytest.warns(DeprecationWarning, match=new):
        moved = getattr(old_module, name)
    assert moved is getattr(importlib.import_module(new), name)


def test_the_mcp_command_runs_the_moved_server():
    project = tomllib.loads(
        (Path(__file__).parent.parent / "pyproject.toml").read_text()
    )
    assert (
        project["project"]["scripts"]["braidpy-mcp"] == "braidpy.apps.mcp_server:main"
    )
