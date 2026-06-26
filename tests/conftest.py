"""Shared pytest fixtures."""

from __future__ import annotations

import pytest

from abuseipdb_mcp.abuseipdb_client import AbuseIPDBClient
from abuseipdb_mcp.settings import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(
        api_key="test-api-key",
        allow_private=False,
        enable_write_tools=False,
        request_timeout_seconds=5.0,
        api_base_url="https://api.abuseipdb.com/api/v2/",
        max_bulk_ips=100,
    )


@pytest.fixture
def client(settings: Settings) -> AbuseIPDBClient:
    instance = AbuseIPDBClient(settings)
    yield instance
    instance.close()
