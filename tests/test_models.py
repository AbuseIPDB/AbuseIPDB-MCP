"""Unit tests for validation and normalization."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from abuseipdb_mcp.errors import CODE_INVALID_IP, AbuseIPDBMcpError
from abuseipdb_mcp.models import normalize_check_response, risk_tier, validate_ip

FIXTURES = Path(__file__).parent / "fixtures"


def test_risk_tier_boundaries() -> None:
    assert risk_tier(0) == "low"
    assert risk_tier(24) == "low"
    assert risk_tier(25) == "moderate"
    assert risk_tier(75) == "moderate"
    assert risk_tier(76) == "high"


def test_validate_ip_rejects_private() -> None:
    with pytest.raises(AbuseIPDBMcpError) as exc:
        validate_ip("192.168.1.1", allow_private=False)
    assert exc.value.code == CODE_INVALID_IP


def test_validate_ip_rejects_cidr() -> None:
    with pytest.raises(AbuseIPDBMcpError) as exc:
        validate_ip("10.0.0.0/8", allow_private=False)
    assert exc.value.code == CODE_INVALID_IP


def test_validate_ip_accepts_ipv6() -> None:
    assert validate_ip("2001:4860:4860::8888", allow_private=False) == "2001:4860:4860::8888"


def test_normalize_check_response_zero_reports_message() -> None:
    payload = {
        "data": {
            "ipAddress": "1.2.3.4",
            "abuseConfidenceScore": 0,
            "totalReports": 0,
            "countryCode": "US",
        }
    }
    data = payload["data"]
    result = normalize_check_response(data, max_age_in_days=30)
    assert result["totalReports"] == 0
    assert "no abuse reports" in result["message"]
    assert "does not guarantee" in result["message"]


def test_normalize_from_fixture() -> None:
    raw = json.loads((FIXTURES / "check_success.json").read_text())
    result = normalize_check_response(raw["data"], max_age_in_days=90)
    assert result["ipAddress"] == "118.25.6.39"
    assert result["abuseConfidenceScore"] == 100
    assert result["riskTier"] == "high"
    assert result["source"] == "abuseipdb"
