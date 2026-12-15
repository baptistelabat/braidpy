# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""braidpy as an MCP server: :mod:`braidpy.apps.tools`, each function a tool an
AI assistant can call — Claude, or any client of the Model Context
Protocol (https://modelcontextprotocol.io).

Installed with the ``mcp`` extra, it runs over stdio::

    pip install "braidpy[mcp]"
    braidpy-mcp

and is added to a client as a command, for example to Claude Code::

    claude mcp add braidpy -- braidpy-mcp

A client that reaches the server across the network, as a hosted one does,
is served over streamable HTTP instead::

    braidpy-mcp --http 0.0.0.0:8000    # 127.0.0.1 if no host is given

The tools are :mod:`braidpy.apps.tools`'s functions as they are, their
docstrings what the assistant reads of them: nothing here but the wiring,
so what a person reads in the library and what an assistant is told are
the same words.
"""

from __future__ import annotations

import threading
from argparse import ArgumentParser
from collections.abc import Callable, Sequence
from typing import Any

from braidpy.apps import tools

__all__ = ["TOOLS", "main", "server"]

#: What the server offers, in the order it lists them.
TOOLS: list[Callable[..., Any]] = [
    tools.list_braids,
    tools.describe_braid,
    tools.compare_braids,
    tools.similar_braids,
    tools.ways_to_make,
    tools.make_braid,
    tools.studio_link,
]

INSTRUCTIONS = """\
braidpy answers questions about braids — braid words, kumihimo disks,
Ashley's sinnets, braiding and lace machines.  A braid is given as a braid
word: signed generators, "1 -2" for σ₁σ₂⁻¹.  Two braids are the same braid
when their topology is, however written.  Every answer that names a braid
gives a Braid Studio link: give it to the person, to see the braid in 3D.
"""


def server() -> Any:
    """The MCP server, its tools registered.  The catalogue of braids by
    topology, a minute or so to make, is made at once in the background, so
    that the first question needing it is not kept waiting long.

    Returns:
        An :class:`mcp.server.mcpserver.MCPServer`.

    Raises:
        ImportError: Without the ``mcp`` extra.
    """
    from mcp.server.mcpserver import MCPServer

    made = MCPServer(name="braidpy", instructions=INSTRUCTIONS)
    for function in TOOLS:
        made.add_tool(function)

    def warm() -> None:
        from braidpy.apps.topology_catalog import catalog

        catalog()

    threading.Thread(target=warm, daemon=True).start()
    return made


def main(argv: Sequence[str] | None = None) -> None:
    """Run the server: over stdio, as ``braidpy-mcp``, or, with ``--http``,
    over streamable HTTP, for the client that reaches a server across the
    network."""
    parser = ArgumentParser(
        prog="braidpy-mcp", description="braidpy's tools, as an MCP server"
    )
    parser.add_argument(
        "--http",
        metavar="[HOST:]PORT",
        help="serve streamable HTTP there (127.0.0.1 if no host is given), rather than stdio",
    )
    given = parser.parse_args(argv)
    try:
        made = server()
    except ModuleNotFoundError as missing:
        if (missing.name or "").split(".")[0] != "mcp":
            raise
        raise SystemExit(
            "braidpy-mcp needs the mcp extra: pip install 'braidpy[mcp]'"
        ) from None
    if given.http is None:
        made.run()
        return
    host, _, port = given.http.rpartition(":")
    made.run("streamable-http", host=host or "127.0.0.1", port=int(port))


if __name__ == "__main__":
    main()
