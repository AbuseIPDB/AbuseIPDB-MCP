"""End-to-end MCP protocol check over a real stdio subprocess.

Every other test calls the tool functions directly, which skips the part that
actually breaks in client integrations: the handshake, the advertised schema,
and the guarantee that nothing pollutes stdout. This spawns the installed
console script the same way an MCP client does and drives it over JSON-RPC.

The client negotiates via `server/discover` (the MCP 2.x modern path), so this
exercises the current 2026-07-28 protocol revision rather than the legacy
`initialize` handshake, which caps out at an older version.

No network: `tools/list` never contacts AbuseIPDB, so a dummy key is enough.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from typing import Any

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


@dataclass
class Handshake:
    """What a real MCP 2.x client learns from a discover + tools/list round."""

    protocol_version: str | None
    server_name: str
    instructions: str
    tools: list[Any]


async def _discover() -> Handshake:
    async with stdio_client(SERVER_PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            # Modern negotiation: server/discover, not the legacy initialize().
            discovery = await session.discover()
            tools = await session.list_tools()
            return Handshake(
                protocol_version=session.protocol_version,
                server_name=session.server_info.name,
                instructions=discovery.instructions or "",
                tools=list(tools.tools),
            )


def test_server_handshakes_and_advertises_both_tools() -> None:
    hs = anyio.run(_discover)

    assert hs.server_name == "abuseipdb"
    assert "not a guarantee the IP is safe" in hs.instructions
    assert {tool.name for tool in hs.tools} == {"check_ip", "bulk_check"}


def test_handshake_negotiates_modern_protocol() -> None:
    """The MCP 2.x client and server settle on the current protocol revision
    over real stdio, not a legacy fallback."""
    from mcp.types import LATEST_PROTOCOL_VERSION

    hs = anyio.run(_discover)

    assert LATEST_PROTOCOL_VERSION == "2026-07-28"
    assert hs.protocol_version == LATEST_PROTOCOL_VERSION


def test_tools_are_annotated_read_only() -> None:
    """Clients use these hints to skip per-call confirmation prompts."""
    hs = anyio.run(_discover)

    for tool in hs.tools:
        assert tool.annotations is not None, f"{tool.name} has no annotations"
        assert tool.annotations.read_only_hint is True, tool.name
        assert tool.annotations.open_world_hint is True, tool.name


def test_check_ip_schema_constrains_max_age() -> None:
    """A malformed range here makes models emit calls AbuseIPDB rejects."""
    hs = anyio.run(_discover)
    check_ip = next(tool for tool in hs.tools if tool.name == "check_ip")

    max_age = check_ip.input_schema["properties"]["max_age_in_days"]
    assert check_ip.input_schema["required"] == ["ip"]
    assert (max_age["minimum"], max_age["maximum"]) == (1, 365)
