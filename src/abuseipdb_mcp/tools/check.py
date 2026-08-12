"""Read-only IP reputation lookup tools."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from abuseipdb_mcp import deps
from abuseipdb_mcp.errors import AbuseIPDBMcpError
from abuseipdb_mcp.models import validate_ip, validate_max_age_in_days

CHECK_IP_DESCRIPTION = (
    "Check abuse reputation for a public IPv4 or IPv6 address via AbuseIPDB. "
    "Returns confidence score, report counts, ISP/country context, and a risk tier."
)


def register(mcp: MCPServer) -> None:
    mcp.tool(
        description=CHECK_IP_DESCRIPTION,
        annotations=ToolAnnotations(
            title="Check IP Reputation",
            read_only_hint=True,
            idempotent_hint=True,
            open_world_hint=True,
        ),
    )(check_ip)


def check_ip(
    ip: Annotated[
        str,
        Field(
            description=(
                "Public IPv4 or IPv6 address, e.g. '118.25.6.39'. "
                "CIDR ranges, URLs, and hostnames are not accepted."
            ),
        ),
    ],
    max_age_in_days: Annotated[
        int,
        Field(description="How far back to look for reports, in days.", ge=1, le=365),
    ] = 30,
    verbose: Annotated[
        bool,
        Field(description="Include per-report details from AbuseIPDB."),
    ] = True,
) -> dict[str, Any]:
    try:
        normalized_ip = validate_ip(ip, allow_private=deps.get_settings().allow_private)
        days = validate_max_age_in_days(max_age_in_days)
        client = deps.get_client()
        result = client.check_ip(
            normalized_ip,
            max_age_in_days=days,
            verbose=verbose,
            tool="check_ip",
        )
        notice = client.rate_limit_notice()
        if notice:
            result["notice"] = notice
        return result
    except AbuseIPDBMcpError as exc:
        return exc.to_dict()
