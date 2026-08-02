"""End-to-end MCP protocol check over a real stdio subprocess.

Every other test calls the tool functions directly, which skips the part that
actually breaks in client integrations: the handshake, the advertised schema,
and the guarantee that nothing pollutes stdout. This spawns the installed
console script the same way an MCP client does and drives it over JSON-RPC.

No network: `tools/list` never contacts AbuseIPDB, so a dummy key is enough.
"""

from __future__ import annotations

import os
import sys

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_PARAMS = StdioServerParameters(
    command=sys.executable,
    args=["-m", "abuseipdb_mcp"],
    env={
        **os.environ,
        "ABUSEIPDB_API_KEY": "dummy-key-for-protocol-test",
    },
)


async def _list_tools():
    async with stdio_client(SERVER_PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            return init, tools.tools


def test_server_handshakes_and_advertises_both_tools() -> None:
    init, tools = anyio.run(_list_tools)

    assert init.serverInfo.name == "abuseipdb"
    assert "not a guarantee the IP is safe" in (init.instructions or "")
    assert {tool.name for tool in tools} == {"check_ip", "bulk_check"}


def test_tools_are_annotated_read_only() -> None:
    """Clients use these hints to skip per-call confirmation prompts."""
    _, tools = anyio.run(_list_tools)

    for tool in tools:
        assert tool.annotations is not None, f"{tool.name} has no annotations"
        assert tool.annotations.readOnlyHint is True, tool.name
        assert tool.annotations.openWorldHint is True, tool.name


def test_check_ip_schema_constrains_max_age() -> None:
    """A malformed range here makes models emit calls AbuseIPDB rejects."""
    _, tools = anyio.run(_list_tools)
    check_ip = next(tool for tool in tools if tool.name == "check_ip")

    max_age = check_ip.inputSchema["properties"]["max_age_in_days"]
    assert check_ip.inputSchema["required"] == ["ip"]
    assert (max_age["minimum"], max_age["maximum"]) == (1, 365)
