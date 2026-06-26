"""HTTP client for AbuseIPDB API v2."""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from abuseipdb_mcp import __version__, messages
from abuseipdb_mcp.errors import (
    CODE_FORBIDDEN,
    CODE_NETWORK_ERROR,
    CODE_NOT_FOUND,
    CODE_PAYMENT_REQUIRED,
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
        # Rate-limit state read from response headers. `_reset_at` opens a local
        # circuit breaker after a 429 so we stop hitting the API until reset.
        self._reset_at = 0.0
        self._remaining: int | None = None
        self._limit: int | None = None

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

    def rate_limit_notice(self) -> str | None:
        """Upsell message when the last response showed the quota running low."""
        if self._limit and self._remaining is not None and self._remaining <= self._limit * 0.10:
            return messages.approaching_limit(self._remaining)
        return None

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
        if time.time() < self._reset_at:
            # Circuit breaker open: a recent 429 told us to back off. Skip the
            # network call entirely so we don't keep hammering a limited account.
            raise AbuseIPDBApiError(
                code=CODE_RATE_LIMITED,
                message=messages.limit_reached(),
                http_status=429,
            )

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

        # AbuseIPDB sets these on every response; drives upsell + circuit breaker.
        self._limit = _int_header(response.headers, "X-RateLimit-Limit")
        self._remaining = _int_header(response.headers, "X-RateLimit-Remaining")

        try:
            body = response.json()
        except ValueError:
            body = {}

        if status == 200:
            self._reset_at = 0.0  # healthy response clears any open breaker
            data = body.get("data")
            if not isinstance(data, dict):
                raise AbuseIPDBMcpError(
                    code=CODE_SERVER_ERROR,
                    message="AbuseIPDB returned an unexpected response shape.",
                    http_status=status,
                )
            return data

        if status == 429:
            self._reset_at = _reset_epoch(response.headers)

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


def _int_header(headers: httpx.Headers, name: str) -> int | None:
    value = headers.get(name)
    return int(value) if value and value.isdigit() else None


def _reset_epoch(headers: httpx.Headers) -> float:
    """When the breaker should reopen: prefer Retry-After, fall back to reset ts."""
    retry_after = headers.get("Retry-After")
    if retry_after and retry_after.isdigit():
        return time.time() + int(retry_after)
    reset = headers.get("X-RateLimit-Reset")
    if reset and reset.isdigit():
        return float(reset)
    return time.time() + 3600.0


def _map_http_status(status: int, detail: str) -> AbuseIPDBApiError:
    if status == 401:
        return AbuseIPDBApiError(
            code=CODE_UNAUTHORIZED,
            message=f"Invalid or missing AbuseIPDB API key. {detail}",
            http_status=status,
        )
    if status == 402:
        return AbuseIPDBApiError(
            code=CODE_PAYMENT_REQUIRED,
            message=messages.subscription_lapsed(),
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
            message=messages.limit_reached(),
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
