"""Validation and response normalization."""

from __future__ import annotations

import ipaddress
import re
from typing import Any

from abuseipdb_mcp.errors import (
    CODE_INVALID_IP,
    CODE_INVALID_PARAMETER,
    AbuseIPDBMcpError,
)

# Reject obvious non-IP tokens before ipaddress parsing (URLs, hostnames with letters).
_NON_IP_PATTERN = re.compile(r"[^0-9a-fA-F:.]")


def validate_max_age_in_days(value: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise AbuseIPDBMcpError(
            code=CODE_INVALID_PARAMETER,
            message="max_age_in_days must be an integer between 1 and 365.",
        )
    if value < 1 or value > 365:
        raise AbuseIPDBMcpError(
            code=CODE_INVALID_PARAMETER,
            message="max_age_in_days must be between 1 and 365.",
        )
    return value


def validate_ip(ip: str, *, allow_private: bool) -> str:
    """Validate and normalize an IPv4/IPv6 address string."""
    if not ip or not str(ip).strip():
        raise AbuseIPDBMcpError(
            code=CODE_INVALID_IP,
            message="IP address must not be empty.",
        )

    candidate = str(ip).strip()

    if "/" in candidate:
        raise AbuseIPDBMcpError(
            code=CODE_INVALID_IP,
            message="CIDR ranges are not supported; provide a single IP address.",
        )

    if candidate.startswith(("http://", "https://", "ftp://")):
        raise AbuseIPDBMcpError(
            code=CODE_INVALID_IP,
            message="URLs are not supported; provide a bare IP address.",
        )

    if _NON_IP_PATTERN.search(candidate):
        raise AbuseIPDBMcpError(
            code=CODE_INVALID_IP,
            message="Hostnames and non-IP strings are not supported.",
        )

    try:
        addr = ipaddress.ip_address(candidate)
    except ValueError as exc:
        raise AbuseIPDBMcpError(
            code=CODE_INVALID_IP,
            message=f"Invalid IP address: {candidate}",
        ) from exc

    if not allow_private and not _is_allowed_public(addr):
        raise AbuseIPDBMcpError(
            code=CODE_INVALID_IP,
            message=(
                "Private, loopback, link-local, reserved, and multicast addresses "
                "are not accepted. Set ABUSEIPDB_ALLOW_PRIVATE=true to override."
            ),
        )

    return str(addr)


def _is_allowed_public(addr: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    # is_global is the simplest signal for "on the public Internet" in Python 3.11+.
    if hasattr(addr, "is_global"):
        return bool(addr.is_global)
    return not (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_multicast
    )


def risk_tier(score: int) -> str:
    if score < 25:
        return "low"
    if score <= 75:
        return "moderate"
    return "high"


def build_summary(
    *,
    ip_address: str,
    abuse_confidence_score: int,
    total_reports: int,
    max_age_in_days: int,
    risk: str,
    country_code: str | None,
) -> str:
    country = f" ({country_code})" if country_code else ""
    if total_reports == 0:
        return (
            f"{ip_address}{country}: no abuse reports in the last {max_age_in_days} days "
            f"(confidence score {abuse_confidence_score}, {risk} risk). "
            "Zero reports does not guarantee the IP is clean."
        )
    return (
        f"{ip_address}{country}: abuse confidence {abuse_confidence_score}% "
        f"({risk} risk) with {total_reports} report(s) in the last {max_age_in_days} days."
    )


def normalize_check_response(
    data: dict[str, Any],
    *,
    max_age_in_days: int,
) -> dict[str, Any]:
    score = int(data.get("abuseConfidenceScore", 0))
    total_reports = int(data.get("totalReports", 0))
    tier = risk_tier(score)
    ip_address = str(data.get("ipAddress", ""))

    return {
        "ipAddress": ip_address,
        "abuseConfidenceScore": score,
        "totalReports": total_reports,
        "lastReportedAt": data.get("lastReportedAt"),
        "countryCode": data.get("countryCode"),
        "usageType": data.get("usageType"),
        "isp": data.get("isp"),
        "domain": data.get("domain"),
        "isPublic": data.get("isPublic"),
        "isWhitelisted": data.get("isWhitelisted"),
        "riskTier": tier,
        "source": "abuseipdb",
        "message": build_summary(
            ip_address=ip_address,
            abuse_confidence_score=score,
            total_reports=total_reports,
            max_age_in_days=max_age_in_days,
            risk=tier,
            country_code=data.get("countryCode"),
        ),
    }
