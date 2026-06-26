# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `bulk_check` tool: check up to 100 IPs per call with per-item errors, dedupe,
  risk-tier summary, and rate-limit short-circuit
- Rate-limit handling: an in-process circuit breaker stops calling AbuseIPDB
  after a 429 until the quota resets (saving API spend), upsell `notice`
  messaging when the remaining quota runs low or is exhausted, and an
  `HTTP 402` mapping to a subscription/upgrade message. Notice text lives in a
  modular `messages.py` for future per-tier wording.

### Changed

- Internal architecture refactor for V2 readiness (no behavior change):
  - Generic `_request` layer in the API client; endpoint methods no longer
    duplicate timeout/network/error-mapping logic
  - Tools moved to a `tools/` package with explicit `register(mcp)` functions
  - Runtime singletons (settings, client) moved to `deps.py`; HTTP client now
    closed on server shutdown
  - `Settings.enable_write_tools` added (`ABUSEIPDB_ENABLE_WRITE_TOOLS`),
    matching the contract already documented in the README
  - Deduplicated error `to_dict` via a `source` class attribute
- Added GitHub Actions CI (ruff + pytest on Python 3.11-3.13)
- `check_ip` now publishes MCP tool annotations (`readOnlyHint`,
  `idempotentHint`, `openWorldHint`) and per-parameter schema descriptions
  with range constraints (`pydantic.Field`), so clients can skip confirmation
  prompts and models make fewer malformed calls

### Added

- Initial Python MCP server (STDIO) using FastMCP
- `check_ip` tool for AbuseIPDB API v2 `/check`
- Structured errors for validation, auth, rate limits, and network failures
- Unit tests with `respx` HTTP mocks
- Docker image, `.env.example`, draft `server.json` for MCP Registry
- Documentation for Claude Desktop, Cursor, VS Code, and Claude Code

## [0.1.0] - 2026-05-20

### Added

- First public V1 read-only release (check IP only)
