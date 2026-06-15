"""bulk_check tool tests."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest
import respx

from abuseipdb_mcp import deps
from abuseipdb_mcp.errors import CODE_INVALID_IP, CODE_INVALID_PARAMETER, CODE_RATE_LIMITED
from abuseipdb_mcp.server import mcp
from abuseipdb_mcp.settings import Settings
from abuseipdb_mcp.tools.bulk import MAX_BULK_IPS, bulk_check

FIXTURES = Path(__file__).parent / "fixtures"
CHECK_URL = "https://api.abuseipdb.com/api/v2/check"
SUCCESS_BODY = json.loads((FIXTURES / "check_success.json").read_text())


@pytest.fixture(autouse=True)
def reset_deps() -> None:
    deps.reset()
    yield
    deps.reset()


@pytest.fixture
def configured_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ABUSEIPDB_API_KEY", "test-api-key")
    deps._settings = Settings.from_env()


def test_bulk_check_is_registered() -> None:
    tools = asyncio.run(mcp.list_tools())

    assert [tool.name for tool in tools] == ["check_ip", "bulk_check"]


@respx.mock
def test_bulk_check_mixed_valid_and_invalid(configured_settings: None) -> None:
    respx.get(CHECK_URL).mock(return_value=httpx.Response(200, json=SUCCESS_BODY))

    result = bulk_check(["8.8.8.8", "not-an-ip"])

    assert result["summary"]["checked"] == 1
    assert result["summary"]["failed"] == 1
    assert result["summary"]["high"] == 1
    assert len(result["results"]) == 2
    assert result["results"][0]["ok"] is True
    assert result["results"][1]["ok"] is False
    assert result["results"][1]["error"]["code"] == CODE_INVALID_IP
    assert "1 failed" in result["message"]


@respx.mock
def test_bulk_check_dedupes_ips(configured_settings: None) -> None:
    route = respx.get(CHECK_URL).mock(return_value=httpx.Response(200, json=SUCCESS_BODY))

    result = bulk_check(["8.8.8.8", "8.8.8.8"])

    assert route.call_count == 1
    assert len(result["results"]) == 1
    assert result["summary"]["checked"] == 1


def test_bulk_check_rejects_over_limit(configured_settings: None) -> None:
    ips = [f"1.0.0.{i}" for i in range(MAX_BULK_IPS + 1)]

    result = bulk_check(ips)

    assert result["error"] is True
    assert result["code"] == CODE_INVALID_PARAMETER
    assert str(MAX_BULK_IPS) in result["message"]


@respx.mock
def test_bulk_check_rate_limit_short_circuits(configured_settings: None) -> None:
    call_count = 0

    def respond(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return httpx.Response(200, json=SUCCESS_BODY)
        return httpx.Response(
            429,
            json={"errors": [{"detail": "Daily rate limit exceeded.", "status": 429}]},
        )

    respx.get(CHECK_URL).mock(side_effect=respond)

    result = bulk_check(["8.8.8.8", "1.1.1.1", "9.9.9.9"])

    assert call_count == 2
    assert result["summary"]["checked"] == 1
    assert result["summary"]["failed"] == 1
    assert result["summary"]["skipped"] == 1
    assert result["results"][1]["error"]["code"] == CODE_RATE_LIMITED
    assert result["results"][2]["error"]["code"] == "SKIPPED_RATE_LIMITED"
    assert "skipped due to rate limit" in result["message"]


@respx.mock
def test_bulk_check_all_success(configured_settings: None) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        ip = str(request.url.params.get("ipAddress"))
        body = json.loads(json.dumps(SUCCESS_BODY))
        if ip == "8.8.8.8":
            body["data"]["abuseConfidenceScore"] = 10
            body["data"]["ipAddress"] = ip
        elif ip == "1.1.1.1":
            body["data"]["abuseConfidenceScore"] = 50
            body["data"]["ipAddress"] = ip
        else:
            body["data"]["abuseConfidenceScore"] = 90
            body["data"]["ipAddress"] = ip
        return httpx.Response(200, json=body)

    respx.get(CHECK_URL).mock(side_effect=respond)

    result = bulk_check(["8.8.8.8", "1.1.1.1", "9.9.9.9"])

    assert result["summary"]["checked"] == 3
    assert result["summary"]["failed"] == 0
    assert result["summary"]["low"] == 1
    assert result["summary"]["moderate"] == 1
    assert result["summary"]["high"] == 1
    assert all(item["ok"] for item in result["results"])
    assert result["source"] == "abuseipdb"
