"""MCPServer composition for the AbuseIPDB MCP server."""

from __future__ import annotations

import logging

from mcp.server import MCPServer

from abuseipdb_mcp import deps
from abuseipdb_mcp.tools import bulk, check

# STDERR only — stdout is reserved for MCP JSON-RPC messages.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

INSTRUCTIONS = (
    "AbuseIPDB MCP server (read-only). Use check_ip for a single IP or "
    "bulk_check for multiple IPs. A confidence score of 0 with zero reports "
    "means no reports in the window, not a guarantee the IP is safe."
)


def create_server() -> MCPServer:
    """Build the MCPServer app and register every available tool."""
    mcp = MCPServer("abuseipdb", instructions=INSTRUCTIONS)
    check.register(mcp)
    bulk.register(mcp)
    return mcp


# Module-level instance so `uv run mcp dev` and MCP tooling can find it.
mcp = create_server()


def run() -> None:
    """Start the MCP server on STDIO transport."""
    deps.get_settings().require_api_key()
    try:
        mcp.run(transport="stdio")
    finally:
        deps.close_client()
