"""Structured errors for agents and MCP clients."""

from __future__ import annotations

from typing import Any

# Machine-readable codes returned in tool output.
CODE_INVALID_IP = "INVALID_IP"
CODE_INVALID_PARAMETER = "INVALID_PARAMETER"
CODE_MISSING_API_KEY = "MISSING_API_KEY"
CODE_UNAUTHORIZED = "UNAUTHORIZED"
CODE_FORBIDDEN = "FORBIDDEN"
CODE_NOT_FOUND = "NOT_FOUND"
CODE_VALIDATION_ERROR = "VALIDATION_ERROR"
CODE_RATE_LIMITED = "RATE_LIMITED"
CODE_SERVER_ERROR = "SERVER_ERROR"
CODE_NETWORK_ERROR = "NETWORK_ERROR"
CODE_TIMEOUT = "TIMEOUT"


class AbuseIPDBMcpError(Exception):
    """Base exception for server-side failures mapped to tool output."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        http_status: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.http_status = http_status
        self.details = details or {}
        super().__init__(message)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "error": True,
            "code": self.code,
            "message": self.message,
            "source": "abuseipdb_mcp",
        }
        if self.http_status is not None:
            payload["http_status"] = self.http_status
        if self.details:
            payload["details"] = self.details
        return payload


class AbuseIPDBApiError(AbuseIPDBMcpError):
    """Errors from AbuseIPDB HTTP API responses (4xx/5xx)."""

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "error": True,
            "code": self.code,
            "message": self.message,
            "source": "abuseipdb",
        }
        if self.http_status is not None:
            payload["http_status"] = self.http_status
        if self.details:
            payload["details"] = self.details
        return payload


class MissingApiKeyError(AbuseIPDBMcpError):
    def __init__(self) -> None:
        super().__init__(
            code=CODE_MISSING_API_KEY,
            message=(
                "ABUSEIPDB_API_KEY is not set. Add it to your MCP client env block or .env file."
            ),
        )
