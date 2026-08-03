# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.1] - 2026-08-02

### Fixed

- `uvx mcp-server-abuseipdb` failed with "An executable named
  `mcp-server-abuseipdb` is not provided by package `mcp-server-abuseipdb`".
  `uvx` resolves an executable named after the distribution, but the only
  console script was `abuseipdb-mcp`. Added a `mcp-server-abuseipdb` alias
  entry point so both names work. This affected every documented install
  command and all copy-paste client configs in `examples/`.

## [0.1.0] - 2026-08-01

First public release: read-only IP reputation lookups over MCP stdio.

### Added

- Python MCP server (stdio) built on FastMCP
- `check_ip` tool for AbuseIPDB API v2 `/check`, publishing MCP tool
  annotations (`readOnlyHint`, `idempotentHint`, `openWorldHint`) and
  per-parameter schema descriptions with range constraints (`pydantic.Field`),
  so clients can skip confirmation prompts and models make fewer malformed
  calls
- `bulk_check` tool: check up to 100 IPs per call with per-item errors, dedupe,
  risk-tier summary, and rate-limit short-circuit. Cap configurable via
  `ABUSEIPDB_MAX_BULK_IPS`
- Rate-limit handling: `HTTP 429` maps to a structured `RATE_LIMITED` error and
  short-circuits the remaining items within the same `bulk_check` call, upsell
  `notice` messaging when the remaining quota runs low or is exhausted, and an
  `HTTP 402` mapping to a subscription/upgrade message. AbuseIPDB stays the
  authority on quota: no limit state is cached across requests, so callers can
  retry naturally. Notice text lives in a modular `messages.py` for future
  per-tier wording
- Structured errors for validation, auth, rate limits, and network failures
- `ABUSEIPDB_ENABLE_WRITE_TOOLS` settings gate, plumbed but inert in V1
- Unit tests with `respx` HTTP mocks; GitHub Actions CI running ruff, pytest on
  Python 3.11-3.13, and the MCP conformance suite
- Distribution: PyPI package `mcp-server-abuseipdb`, Docker image
  `abuseipdb/abuseipdb-mcp`, and MCP Registry entry
  `io.github.abuseipdb/abuseipdb-mcp` from `server.json`
- Client configuration examples for Claude Desktop, Claude Code, Cursor, VS
  Code Copilot, Codex, and Docker

### Notes

- The PyPI distribution is named `mcp-server-abuseipdb` because `abuseipdb-mcp`
  was already taken on PyPI by an unaffiliated project. The installed command,
  the import path, and the repository name are all still `abuseipdb-mcp` /
  `abuseipdb_mcp`.

[Unreleased]: https://github.com/AbuseIPDB/abuseipdb-mcp/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/AbuseIPDB/abuseipdb-mcp/releases/tag/v0.1.0
