"""Settings env-loading tests."""

from __future__ import annotations

from abuseipdb_mcp.settings import Settings


def test_max_bulk_ips_defaults_to_100(monkeypatch):
    monkeypatch.delenv("ABUSEIPDB_MAX_BULK_IPS", raising=False)
    assert Settings.from_env().max_bulk_ips == 100


def test_max_bulk_ips_reads_env(monkeypatch):
    monkeypatch.setenv("ABUSEIPDB_MAX_BULK_IPS", "5")
    assert Settings.from_env().max_bulk_ips == 5
