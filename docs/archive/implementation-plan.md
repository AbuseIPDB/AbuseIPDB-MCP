# AbuseIPDB MCP Implementation Plan

## Product Goal

Build the official AbuseIPDB MCP server in Python. Start with a dependable local
STDIO server that exposes AbuseIPDB IP reputation safely, then expand toward the
full public AbuseIPDB API and official registry presence.

The goal is not to ship the biggest MCP server on day one. The goal is to make
the most trustworthy AbuseIPDB MCP server, with a clean architecture that can
grow one endpoint at a time.

## Repository Choice

Use GitHub for the public/open-source MCP repository.

Reasons:

- MCP discovery, examples, issues, stars, and community contributions are mostly
  GitHub-centered.
- The official MCP Registry supports package metadata that commonly points to
  GitHub, PyPI, Docker images, and similar public distribution channels.
- Docker MCP Catalog contribution flow is GitHub-based.
- Security researchers and MCP users are more likely to inspect, fork, and
  contribute through GitHub.

Bitbucket can still mirror the repository or host internal planning, but the
public official MCP server should live on GitHub unless AbuseIPDB has a hard
company policy against it.

## Language And Runtime

Use Python.

Reasons:

- Python is familiar to security engineers, SOC users, researchers, and API
  integrators.
- The official MCP Python SDK includes FastMCP and supports STDIO.
- Python packaging through PyPI plus Docker gives users several install paths.
- A future hosted server can still be Python unless production infrastructure
  later favors TypeScript.

## Package Manager

Use uv.

Reasons:

- uv is the standard toolchain for FastMCP projects and the broader MCP Python
  ecosystem.
- uv handles venv creation, dependency resolution, locking, and script
  execution in a single tool.
- `uv run mcp dev server.py` is the canonical way to test MCP servers locally.
- PyPI publishing and Docker builds are straightforward from a uv-managed
  project.

## License

MIT.

Reasons:

- MIT is the dominant license in the MCP ecosystem and matches most official
  MCP SDK and example server licenses.
- MIT is permissive, minimizes friction for security researchers and
  contributors, and is compatible with downstream packaging.

## V1 Scope

V1 should include:

- Local STDIO MCP server.
- `check_ip` tool.
- AbuseIPDB API client with typed request/response handling.
- API key loaded from `ABUSEIPDB_API_KEY`.
- Input validation using Python's `ipaddress` module.
- Structured errors for missing API key, invalid IP, AbuseIPDB API errors,
  quota/rate limit responses, and network failures.
- Tests that mock AbuseIPDB HTTP responses.
- `README.md` setup instructions for Claude Desktop, Claude Code, Cursor, and
  generic MCP clients.
- `pyproject.toml`, package entry point, `.env.example`, `Dockerfile`,
  `server.json` draft metadata, and changelog/license files.

V1 should not include:

- Hosted Streamable HTTP server.
- Shared Redis cache.
- OAuth or account login.
- Takedown automation.
- Bulk report submission.
- Any browser/web automation to replace missing API endpoints.

## V1.1 / V1.2 Scope

Add these only after V1 works and is published internally:

- `report_ip`, guarded by a `ABUSEIPDB_ENABLE_WRITE_TOOLS=true` setting.
- `get_blacklist`.
- `bulk_check`.
- Basic in-memory TTL cache for `check_ip` responses.
- Risk tier normalization: `low`, `moderate`, `high`.
- Prompts for investigation workflows, if the Python SDK/client support is
  practical enough.

## V2 Scope

V2 can include fuller official API coverage:

- Reports API tools.
- Bulk report with strict confirmation-oriented docs and write-tool gating.
- Takedown request helper if AbuseIPDB has an approved API or internal endpoint.
- Tracked ranges if there are public or approved internal endpoints.
- Rich prompt templates such as `investigate_ip`, `bulk_triage`,
  `blacklist_snapshot`, and `report_from_logs`.
- Optional Streamable HTTP transport.

Avoid web automation for official workflows unless Product/Security explicitly
approves it. If an API endpoint does not exist, prefer creating or exposing a
real API endpoint over driving the website with a browser MCP.

## Proposed Project Structure

```text
abuseipdb-mcp/
  README.md
  CHANGELOG.md
  LICENSE
  SECURITY.md
  pyproject.toml
  Dockerfile
  server.json
  .env.example
  src/
    abuseipdb_mcp/
      __init__.py
      __main__.py
      server.py
      settings.py
      abuseipdb_client.py
      models.py
      errors.py
      tools/
        __init__.py
        check.py
        report.py
        blacklist.py
        bulk.py
  tests/
    test_check_ip.py
    test_client.py
    test_validation.py
```

For V1, only create modules that are actually used. Placeholder docs are fine;
placeholder tools are not.

## Tool Contract

Start with this stable V1 tool:

```text
check_ip(ip: str, max_age_in_days: int = 30, verbose: bool = False) -> dict
```

Validation:

- Accept only syntactically valid IPv4 or IPv6 addresses.
- `max_age_in_days` should be between 1 and 365.
- Do not accept CIDR ranges for `check_ip`.

Response:

- Return AbuseIPDB's useful fields, but normalize enough for agents:
  `ipAddress`, `abuseConfidenceScore`, `totalReports`, `lastReportedAt`,
  `countryCode`, `usageType`, `isp`, `domain`, `isPublic`, `isWhitelisted`,
  `riskTier`, and `source`.
- Preserve a `raw` object only if it is small and does not create context bloat.
- Treat `totalReports: 0` as "no reports in this window", not "clean forever".

## Safety Rules

- Never log or return the API key.
- Never write non-MCP messages to stdout; logs go to stderr.
- Keep V1 read-only.
- Add write tools only behind an environment flag.
- Validate category IDs before report submission.
- Sanitize report comments and other user-generated text before returning it to
  an LLM.
- Handle 429 responses with a clear, non-retrying quota error.
- Keep responses compact enough for LLM context windows.

## Publishing And Registry Checklist

Prepare for these distribution paths:

- GitHub public repository under an official AbuseIPDB organization/account.
- PyPI package, likely `abuseipdb-mcp`.
- Docker image, likely `abuseipdb/mcp` or an AbuseIPDB-owned GHCR image.
- Official MCP Registry metadata in `server.json`.
- Docker MCP Catalog contribution after Dockerfile/image behavior is stable.
- GitHub topics: `mcp`, `model-context-protocol`, `abuseipdb`, `security`,
  `threat-intelligence`, `python`.

As of May 2026, the official MCP Registry is a metadata registry using
standardized `server.json` and public package/install references. Docker MCP
Catalog is a separate Docker-maintained catalog with a GitHub contribution flow.
Treat both as publish targets, not as substitutes for a good package.

## Acceptance Criteria For V1

- `python -m abuseipdb_mcp` starts an MCP STDIO server.
- `check_ip` works against the real AbuseIPDB API when `ABUSEIPDB_API_KEY` is
  set.
- Tests pass without a real API key.
- Invalid input returns clear MCP/tool errors.
- Missing API key produces a setup-oriented error.
- README includes a copy/paste MCP client configuration.
- No secret appears in logs, tool responses, or test snapshots.
- Package metadata is ready for PyPI and registry review.
