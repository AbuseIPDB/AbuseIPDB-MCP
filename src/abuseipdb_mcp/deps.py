"""Process-wide dependencies (settings, API client) with lazy construction.

This module is the single owner of runtime singletons. Tools import from here
instead of from `server`, which keeps tool modules free of import cycles and
makes the dependencies easy to reset in tests.
"""

from __future__ import annotations

from abuseipdb_mcp.abuseipdb_client import AbuseIPDBClient
from abuseipdb_mcp.settings import Settings

_settings: Settings | None = None
_client: AbuseIPDBClient | None = None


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


def close_client() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


def reset() -> None:
    """Drop cached singletons. Test helper."""
    global _settings
    close_client()
    _settings = None
