"""HTTP client for AbuseIPDB API v2."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from abuseipdb_mcp import __version__
from abuseipdb_mcp.errors import (
    CODE_FORBIDDEN,
    CODE_NETWORK_ERROR,
    CODE_NOT_FOUND,
    CODE_RATE_LIMITED,
    CODE_SERVER_ERROR,
    CODE_TIMEOUT,
    CODE_UNAUTHORIZED,
    CODE_VALIDATION_ERROR,
    AbuseIPDBApiError,
    AbuseIPDBMcpError,
)
from abuseipdb_mcp.models import normalize_check_response
from abuseipdb_mcp.settings import Settings

logger = logging.getLogger(__name__)

# Sent on every request so Graylog/nginx can attribute traffic to this MCP.
# Per-request calls append a tool label, e.g. "abuseipdb-mcp/0.1.0 (bulk_check)".
_BASE_UA = f"abuseipdb-mcp/{__version__}"


class AbuseIPDBClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = httpx.Client(
            base_url=settings.api_base_url,
            timeout=httpx.Timeout(settings.request_timeout_seconds),
            headers={"Accept": "application/json", "User-Agent": _BASE_UA},
        )

    def close(self) -> None:
        self._client.close()

    def check_ip(
        self,
        ip: str,
        *,
        max_age_in_days: int,
        verbose: bool,
        tool: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, str | int] = {
            "ipAddress": ip,
            "maxAgeInDays": max_age_in_days,
        }
        if verbose:
            # AbuseIPDB treats `verbose` as a presence flag on the query string.
            params["verbose"] = ""

        data = self._request("GET", "check", params=params, tool=tool)
        return normalize_check_response(data, max_age_in_days=max_age_in_days)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
        data: dict[str, str | int] | None = None,
        tool: str | None = None,
    ) -> dict[str, Any]:
        """Send an authenticated request and return the response `data` payload.

        Owns the concerns shared by every AbuseIPDB endpoint: auth header,
        timeout/network mapping, JSON decoding, the `{"data": {...}}` envelope,
        and HTTP error-status mapping. Endpoint methods stay one screen long.
        """
        headers = {"Key": self._settings.api_key}
        if tool:
            headers["User-Agent"] = f"{_BASE_UA} ({tool})"

        try:
            response = self._client.request(
                method,
                path,
                params=params,
                data=data,
                headers=headers,
            )
        except httpx.TimeoutException as exc:
            raise AbuseIPDBMcpError(
                code=CODE_TIMEOUT,
                message="AbuseIPDB API request timed out.",
            ) from exc
        except httpx.RequestError as exc:
            logger.debug("AbuseIPDB network error", exc_info=True)
            raise AbuseIPDBMcpError(
                code=CODE_NETWORK_ERROR,
                message=f"Network error contacting AbuseIPDB: {exc.__class__.__name__}",
            ) from exc

        return self._parse_response(response)

    def _parse_response(self, response: httpx.Response) -> dict[str, Any]:
        status = response.status_code

        try:
            body = response.json()
        except ValueError:
            body = {}

        if status == 200:
            data = body.get("data")
            if not isinstance(data, dict):
                raise AbuseIPDBMcpError(
                    code=CODE_SERVER_ERROR,
                    message="AbuseIPDB returned an unexpected response shape.",
                    http_status=status,
                )
            return data

        detail = _first_error_detail(body) or response.reason_phrase or "AbuseIPDB API error"
        raise _map_http_status(status, detail)


def _first_error_detail(body: dict[str, Any]) -> str | None:
    errors = body.get("errors")
    if not isinstance(errors, list) or not errors:
        return None
    first = errors[0]
    if isinstance(first, dict):
        detail = first.get("detail")
        if isinstance(detail, str):
            return detail
    return None


def _map_http_status(status: int, detail: str) -> AbuseIPDBApiError:
    if status == 401:
        return AbuseIPDBApiError(
            code=CODE_UNAUTHORIZED,
            message=f"Invalid or missing AbuseIPDB API key. {detail}",
            http_status=status,
        )
    if status == 403:
        return AbuseIPDBApiError(
            code=CODE_FORBIDDEN,
            message=f"AbuseIPDB denied the request. {detail}",
            http_status=status,
        )
    if status == 404:
        return AbuseIPDBApiError(
            code=CODE_NOT_FOUND,
            message=f"IP not found or not checkable. {detail}",
            http_status=status,
        )
    if status == 422:
        return AbuseIPDBApiError(
            code=CODE_VALIDATION_ERROR,
            message=detail,
            http_status=status,
        )
    if status == 429:
        return AbuseIPDBApiError(
            code=CODE_RATE_LIMITED,
            message=(
                f"AbuseIPDB rate limit exceeded. {detail} Daily quotas reset at midnight UTC."
            ),
            http_status=status,
        )
    if status >= 500:
        return AbuseIPDBApiError(
            code=CODE_SERVER_ERROR,
            message=f"AbuseIPDB server error. {detail}",
            http_status=status,
        )
    return AbuseIPDBApiError(
        code=CODE_SERVER_ERROR,
        message=f"Unexpected AbuseIPDB response ({status}). {detail}",
        http_status=status,
    )
