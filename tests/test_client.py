"""HTTP client tests with respx mocks."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from abuseipdb_mcp.abuseipdb_client import AbuseIPDBClient
from abuseipdb_mcp.errors import (
    CODE_NETWORK_ERROR,
    CODE_PAYMENT_REQUIRED,
    CODE_RATE_LIMITED,
    CODE_TIMEOUT,
    CODE_UNAUTHORIZED,
    CODE_VALIDATION_ERROR,
    AbuseIPDBApiError,
    AbuseIPDBMcpError,
)

FIXTURES = Path(__file__).parent / "fixtures"
CHECK_URL = "https://api.abuseipdb.com/api/v2/check"


@respx.mock
def test_check_ip_success(client: AbuseIPDBClient) -> None:
    body = json.loads((FIXTURES / "check_success.json").read_text())
    route = respx.get(CHECK_URL).mock(return_value=httpx.Response(200, json=body))

    result = client.check_ip("118.25.6.39", max_age_in_days=30, verbose=True)

    assert route.called
    assert result["ipAddress"] == "118.25.6.39"
    assert result["riskTier"] == "high"
    assert result["source"] == "abuseipdb"
    assert "error" not in result
    request = route.calls[0].request
    assert request.headers["Key"] == "test-api-key"
    assert "ipAddress=118.25.6.39" in str(request.url)
    assert "maxAgeInDays=30" in str(request.url)


@respx.mock
def test_check_ip_invalid_api_key(client: AbuseIPDBClient) -> None:
    respx.get(CHECK_URL).mock(
        return_value=httpx.Response(
            401,
            json={"errors": [{"detail": "Invalid API key", "status": 401}]},
        )
    )

    with pytest.raises(AbuseIPDBApiError) as exc:
        client.check_ip("8.8.8.8", max_age_in_days=30, verbose=False)

    payload = exc.value.to_dict()
    assert payload["error"] is True
    assert payload["code"] == CODE_UNAUTHORIZED
    assert payload["http_status"] == 401
    assert payload["source"] == "abuseipdb"


@respx.mock
def test_check_ip_rate_limit(client: AbuseIPDBClient) -> None:
    respx.get(CHECK_URL).mock(
        return_value=httpx.Response(
            429,
            json={
                "errors": [
                    {
                        "detail": "Daily rate limit exceeded.",
                        "status": 429,
                    }
                ]
            },
        )
    )

    with pytest.raises(AbuseIPDBApiError) as exc:
        client.check_ip("8.8.8.8", max_age_in_days=30, verbose=False)

    assert exc.value.code == CODE_RATE_LIMITED
    assert exc.value.to_dict()["source"] == "abuseipdb"


@respx.mock
def test_check_ip_validation_error(client: AbuseIPDBClient) -> None:
    respx.get(CHECK_URL).mock(
        return_value=httpx.Response(
            422,
            json={
                "errors": [
                    {
                        "detail": "The max age in days must be between 1 and 365.",
                        "status": 422,
                    }
                ]
            },
        )
    )

    with pytest.raises(AbuseIPDBApiError) as exc:
        client.check_ip("8.8.8.8", max_age_in_days=30, verbose=False)

    assert exc.value.code == CODE_VALIDATION_ERROR


@respx.mock
def test_check_ip_timeout(client: AbuseIPDBClient) -> None:
    respx.get(CHECK_URL).mock(side_effect=httpx.TimeoutException("timed out"))

    with pytest.raises(AbuseIPDBMcpError) as exc:
        client.check_ip("8.8.8.8", max_age_in_days=30, verbose=False)

    assert exc.value.code == CODE_TIMEOUT


@respx.mock
def test_check_ip_network_error(client: AbuseIPDBClient) -> None:
    respx.get(CHECK_URL).mock(side_effect=httpx.ConnectError("connection refused"))

    with pytest.raises(AbuseIPDBMcpError) as exc:
        client.check_ip("8.8.8.8", max_age_in_days=30, verbose=False)

    assert exc.value.code == CODE_NETWORK_ERROR


@respx.mock
def test_user_agent_general_without_tool(client: AbuseIPDBClient) -> None:
    body = json.loads((FIXTURES / "check_success.json").read_text())
    route = respx.get(CHECK_URL).mock(return_value=httpx.Response(200, json=body))

    client.check_ip("118.25.6.39", max_age_in_days=30, verbose=False)

    ua = route.calls[0].request.headers["User-Agent"]
    assert ua.startswith("abuseipdb-mcp/")
    assert "(" not in ua  # no tool label


@respx.mock
def test_user_agent_includes_tool_label(client: AbuseIPDBClient) -> None:
    body = json.loads((FIXTURES / "check_success.json").read_text())
    route = respx.get(CHECK_URL).mock(return_value=httpx.Response(200, json=body))

    client.check_ip("118.25.6.39", max_age_in_days=30, verbose=False, tool="bulk_check")

    ua = route.calls[0].request.headers["User-Agent"]
    assert ua.startswith("abuseipdb-mcp/")
    assert ua.endswith("(bulk_check)")


@respx.mock
def test_rate_limit_does_not_block_later_requests(client: AbuseIPDBClient) -> None:
    """A 429 is per-request: AbuseIPDB owns quota policy, so callers may retry.

    No cross-request breaker means the next MCP invocation reaches the API
    again instead of being short-circuited by stale local state.
    """
    body = json.loads((FIXTURES / "check_success.json").read_text())
    route = respx.get(CHECK_URL).mock(
        side_effect=[
            httpx.Response(
                429,
                headers={"Retry-After": "3600"},
                json={"errors": [{"detail": "Daily rate limit exceeded.", "status": 429}]},
            ),
            httpx.Response(200, json=body),
        ]
    )

    with pytest.raises(AbuseIPDBApiError) as first:
        client.check_ip("8.8.8.8", max_age_in_days=30, verbose=False)

    result = client.check_ip("1.1.1.1", max_age_in_days=30, verbose=False)

    assert first.value.code == CODE_RATE_LIMITED
    assert result["ipAddress"] == "118.25.6.39"
    assert route.call_count == 2


@respx.mock
def test_low_remaining_emits_upsell_notice(client: AbuseIPDBClient) -> None:
    body = json.loads((FIXTURES / "check_success.json").read_text())
    respx.get(CHECK_URL).mock(
        return_value=httpx.Response(
            200,
            headers={"X-RateLimit-Limit": "1000", "X-RateLimit-Remaining": "50"},
            json=body,
        )
    )

    client.check_ip("118.25.6.39", max_age_in_days=30, verbose=False)

    notice = client.rate_limit_notice()
    assert notice is not None
    assert "50" in notice


@respx.mock
def test_ample_remaining_emits_no_notice(client: AbuseIPDBClient) -> None:
    body = json.loads((FIXTURES / "check_success.json").read_text())
    respx.get(CHECK_URL).mock(
        return_value=httpx.Response(
            200,
            headers={"X-RateLimit-Limit": "1000", "X-RateLimit-Remaining": "900"},
            json=body,
        )
    )

    client.check_ip("118.25.6.39", max_age_in_days=30, verbose=False)

    assert client.rate_limit_notice() is None


@respx.mock
def test_payment_required_maps_to_subscription_message(client: AbuseIPDBClient) -> None:
    respx.get(CHECK_URL).mock(
        return_value=httpx.Response(
            402,
            json={"errors": [{"detail": "Payment required.", "status": 402}]},
        )
    )

    with pytest.raises(AbuseIPDBApiError) as exc:
        client.check_ip("8.8.8.8", max_age_in_days=30, verbose=False)

    assert exc.value.code == CODE_PAYMENT_REQUIRED
    assert "upgrade" in exc.value.message.lower()
