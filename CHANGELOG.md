# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
