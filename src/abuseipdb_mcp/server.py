"""FastMCP server exposing AbuseIPDB read-only tools."""

from __future__ import annotations

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

from abuseipdb_mcp.abuseipdb_client import AbuseIPDBClient
from abuseipdb_mcp.errors import AbuseIPDBMcpError
from abuseipdb_mcp.models import validate_ip, validate_max_age_in_days
from abuseipdb_mcp.settings import Settings

# STDERR only — stdout is reserved for MCP JSON-RPC messages.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

mcp = FastMCP(
    "abuseipdb",
    instructions=(
        "AbuseIPDB MCP server (read-only). Use check_ip to look up IP reputation. "
        "A confidence score of 0 with zero reports means no reports in the window, "
        "not a guarantee the IP is safe."
    ),
)

_client: AbuseIPDBClient | None = None
_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings.from_env()
    return _settings


def get_client() -> AbuseIPDBClient:
    global _client
    if _client is None:
        settings = get_settings()
        settings.require_api_key()
        _client = AbuseIPDBClient(settings)
    return _client


def _handle_tool_error(exc: AbuseIPDBMcpError) -> dict[str, Any]:
    return exc.to_dict()


@mcp.tool(
    description=(
        "Check abuse reputation for a public IPv4 or IPv6 address via AbuseIPDB. "
        "Returns confidence score, report counts, ISP/country context, and a risk tier."
    ),
)
def check_ip(
    ip: str,
    max_age_in_days: int = 30,
    verbose: bool = True,
) -> dict[str, Any]:
    settings = get_settings()
    try:
        normalized_ip = validate_ip(ip, allow_private=settings.allow_private)
        days = validate_max_age_in_days(max_age_in_days)
        return get_client().check_ip(
            normalized_ip,
            max_age_in_days=days,
            verbose=verbose,
        )
    except AbuseIPDBMcpError as exc:
        return _handle_tool_error(exc)


def run() -> None:
    """Start the MCP server on STDIO transport."""
    get_settings().require_api_key()
    mcp.run(transport="stdio")
