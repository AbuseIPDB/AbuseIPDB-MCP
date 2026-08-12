"""Bulk read-only IP reputation tools."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from abuseipdb_mcp import deps
from abuseipdb_mcp.errors import (
    CODE_INVALID_PARAMETER,
    CODE_RATE_LIMITED,
    CODE_SKIPPED_RATE_LIMITED,
    AbuseIPDBMcpError,
)
from abuseipdb_mcp.models import validate_ip, validate_max_age_in_days
from abuseipdb_mcp.settings import Settings

# Read once at import: the Field constraint and tool description below are
# evaluated at definition time. Env is set before process start (MCP env block).
MAX_BULK_IPS = Settings.from_env().max_bulk_ips

BULK_CHECK_DESCRIPTION = (
    "Check abuse reputation for multiple public IPv4 or IPv6 addresses via "
    "AbuseIPDB. Returns per-IP results and a summary with risk-tier counts. "
    "Invalid inputs are reported per item without aborting the batch."
)


def register(mcp: MCPServer) -> None:
    mcp.tool(
        description=BULK_CHECK_DESCRIPTION,
        annotations=ToolAnnotations(
            title="Bulk Check IP Reputation",
            read_only_hint=True,
            idempotent_hint=True,
            open_world_hint=True,
        ),
    )(bulk_check)


def bulk_check(
    ips: Annotated[
        list[str],
        Field(
            description=(
                "List of public IPv4 or IPv6 addresses to check. "
                f"Maximum {MAX_BULK_IPS} per call; duplicates are deduplicated."
            ),
            min_length=1,
            max_length=MAX_BULK_IPS,
        ),
    ],
    max_age_in_days: Annotated[
        int,
        Field(description="How far back to look for reports, in days.", ge=1, le=365),
    ] = 30,
) -> dict[str, Any]:
    settings = deps.get_settings()

    try:
        days = validate_max_age_in_days(max_age_in_days)
    except AbuseIPDBMcpError as exc:
        return exc.to_dict()

    if len(ips) > MAX_BULK_IPS:
        return AbuseIPDBMcpError(
            code=CODE_INVALID_PARAMETER,
            message=(
                f"bulk_check accepts at most {MAX_BULK_IPS} IPs per call. "
                "Split the list into smaller chunks."
            ),
        ).to_dict()

    unique_ips = _dedupe_preserve_order(ips)
    results: list[dict[str, Any]] = []
    summary = {
        "checked": 0,
        "failed": 0,
        "skipped": 0,
        "high": 0,
        "moderate": 0,
        "low": 0,
        "maxAgeInDays": days,
    }

    client = deps.get_client()
    rate_limited = False

    for ip in unique_ips:
        if rate_limited:
            results.append(_skipped_result(ip))
            summary["skipped"] += 1
            continue

        try:
            normalized = validate_ip(ip, allow_private=settings.allow_private)
        except AbuseIPDBMcpError as exc:
            results.append({"ip": ip, "ok": False, "error": exc.to_dict()})
            summary["failed"] += 1
            continue

        try:
            check_result = client.check_ip(
                normalized,
                max_age_in_days=days,
                verbose=False,
                tool="bulk_check",
            )
        except AbuseIPDBMcpError as exc:
            results.append({"ip": normalized, "ok": False, "error": exc.to_dict()})
            summary["failed"] += 1
            if exc.code == CODE_RATE_LIMITED:
                rate_limited = True
            continue

        results.append({"ip": normalized, "ok": True, "result": check_result})
        summary["checked"] += 1
        tier = check_result.get("riskTier")
        if tier in summary:
            summary[tier] += 1

    out: dict[str, Any] = {
        "summary": summary,
        "results": results,
        "source": "abuseipdb",
        "message": _build_bulk_message(summary),
    }
    notice = client.rate_limit_notice()
    if notice:
        out["notice"] = notice
    return out


def _dedupe_preserve_order(ips: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for ip in ips:
        key = ip.strip()
        if key in seen:
            continue
        seen.add(key)
        unique.append(ip)
    return unique


def _skipped_result(ip: str) -> dict[str, Any]:
    error = AbuseIPDBMcpError(
        code=CODE_SKIPPED_RATE_LIMITED,
        message="Skipped because a prior check hit the AbuseIPDB rate limit.",
    ).to_dict()
    return {"ip": ip, "ok": False, "error": error}


def _build_bulk_message(summary: dict[str, int]) -> str:
    checked = summary["checked"]
    failed = summary["failed"]
    skipped = summary["skipped"]
    high = summary["high"]
    moderate = summary["moderate"]
    low = summary["low"]

    if checked == 0 and failed == 0 and skipped == 0:
        return "No IPs to check."

    risk_parts: list[str] = []
    if high:
        risk_parts.append(f"{high} high risk")
    if moderate:
        risk_parts.append(f"{moderate} moderate")
    if low:
        risk_parts.append(f"{low} low")

    risk_text = ", ".join(risk_parts) if risk_parts else "no elevated risk"
    message = f"Checked {checked} IPs: {risk_text}."
    if failed:
        message += f" {failed} failed."
    if skipped:
        message += f" {skipped} skipped due to rate limit."
    return message
