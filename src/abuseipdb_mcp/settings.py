"""Environment-backed configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    api_key: str
    allow_private: bool
    enable_write_tools: bool
    request_timeout_seconds: float
    api_base_url: str
    max_bulk_ips: int

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            api_key=os.environ.get("ABUSEIPDB_API_KEY", "").strip(),
            allow_private=_env_bool("ABUSEIPDB_ALLOW_PRIVATE"),
            enable_write_tools=_env_bool("ABUSEIPDB_ENABLE_WRITE_TOOLS"),
            request_timeout_seconds=float(os.environ.get("ABUSEIPDB_REQUEST_TIMEOUT", "30")),
            api_base_url=os.environ.get(
                "ABUSEIPDB_API_BASE_URL",
                "https://api.abuseipdb.com/api/v2/",
            ).rstrip("/")
            + "/",
            max_bulk_ips=int(os.environ.get("ABUSEIPDB_MAX_BULK_IPS", "100")),
        )

    def require_api_key(self) -> None:
        from abuseipdb_mcp.errors import MissingApiKeyError

        if not self.api_key:
            raise MissingApiKeyError()
