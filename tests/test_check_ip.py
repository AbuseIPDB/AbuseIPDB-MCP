"""check_ip tool, registration, and startup tests."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest
import respx

from abuseipdb_mcp import deps
from abuseipdb_mcp.errors import CODE_INVALID_IP, CODE_UNAUTHORIZED, MissingApiKeyError
from abuseipdb_mcp.server import mcp, run
from abuseipdb_mcp.settings import Settings
from abuseipdb_mcp.tools.check import check_ip

FIXTURES = Path(__file__).parent / "fixtures"
CHECK_URL = "https://api.abuseipdb.com/api/v2/check"


@pytest.fixture(autouse=True)
def reset_deps() -> None:
    deps.reset()
    yield
    deps.reset()


@pytest.fixture
def configured_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ABUSEIPDB_API_KEY", "test-api-key")
    deps._settings = Settings.from_env()


def test_check_ip_is_registered() -> None:
    tools = asyncio.run(mcp.list_tools())

    assert "check_ip" in [tool.name for tool in tools]


@respx.mock
def test_check_ip_tool_success(configured_settings: None) -> None:
    body = json.loads((FIXTURES / "check_success.json").read_text())
    respx.get(CHECK_URL).mock(return_value=httpx.Response(200, json=body))

    result = check_ip("118.25.6.39", max_age_in_days=30, verbose=True)

    assert result["abuseConfidenceScore"] == 100
    assert result["riskTier"] == "high"


@respx.mock
def test_check_ip_tool_api_error(configured_settings: None) -> None:
    respx.get(CHECK_URL).mock(
        return_value=httpx.Response(
            401,
            json={"errors": [{"detail": "Invalid API key", "status": 401}]},
        )
    )

    result = check_ip("8.8.8.8")

    assert result["error"] is True
    assert result["code"] == CODE_UNAUTHORIZED
    assert result["source"] == "abuseipdb"


def test_check_ip_rejects_private_ip(configured_settings: None) -> None:
    result = check_ip("10.0.0.1")

    assert result["error"] is True
    assert result["code"] == CODE_INVALID_IP


def test_check_ip_rejects_cidr(configured_settings: None) -> None:
    result = check_ip("192.0.2.0/24")

    assert result["error"] is True
    assert result["code"] == CODE_INVALID_IP


def test_missing_api_key_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ABUSEIPDB_API_KEY", raising=False)

    with pytest.raises(SystemExit) as exc:
        monkeypatch.setattr(mcp, "run", lambda **_kwargs: None)
        from abuseipdb_mcp.__main__ import main

        main()

    assert exc.value.code == 1


def test_require_api_key_at_run(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ABUSEIPDB_API_KEY", raising=False)

    with pytest.raises(MissingApiKeyError):
        run()
