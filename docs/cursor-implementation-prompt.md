# Cursor Composer 2.5 Prompt For Building The AbuseIPDB MCP Server

Copy/paste the prompt below into Cursor Agent with Composer 2.5, autopilot enabled.

```text
Build the official local AbuseIPDB MCP server in this repository.

Context:
- This is intended to become the official AbuseIPDB MCP server.
- It must be Python, open-source friendly, and easy for security researchers,
  SOC analysts, and developers to install.
- Start with baby steps. V1 must be solid, read-only, and safe.
- Use the official MCP Python SDK / FastMCP, not a hand-rolled JSON-RPC server.
- The local server must use STDIO transport.
- The server talks to AbuseIPDB API v2 at https://api.abuseipdb.com/api/v2/.
- The API key comes from ABUSEIPDB_API_KEY.
- Do not print anything except MCP protocol messages to stdout. Logs go to
  stderr.
- Work on the branch codex/v1-check-ip. Create it from main if it does not
  already exist.

Primary V1 task:
Implement a working Python MCP server with one production-quality tool:

  check_ip(ip: str, max_age_in_days: int = 30, verbose: bool = True) -> dict

Tool behavior:
- Validate ip using Python's ipaddress module.
- Accept IPv4 and IPv6 addresses.
- Reject CIDR ranges, hostnames, URLs, empty strings, and private/non-public IPs
  unless there is an explicit allow_private/debug setting.
- Validate max_age_in_days as an integer between 1 and 365.
- Call AbuseIPDB GET /check with query params:
  - ipAddress
  - maxAgeInDays
  - verbose
- Send headers:
  - Key: <ABUSEIPDB_API_KEY>
  - Accept: application/json
- Return a compact structured dict useful to agents, including:
  - ipAddress
  - abuseConfidenceScore
  - totalReports
  - lastReportedAt
  - countryCode
  - usageType
  - isp
  - domain
  - isPublic
  - isWhitelisted
  - riskTier: "low" for <25, "moderate" for 25-75, "high" for >75
  - source: "abuseipdb"
  - message: clear human-readable summary
- Treat totalReports=0 as "no reports in the selected window", not "guaranteed
  clean".
- Do not return the API key.
- Handle AbuseIPDB 401/403, 404, 422, 429, 5xx, timeouts, and network errors with
  clear structured errors.

Project structure:
- Use a src layout:
  src/abuseipdb_mcp/
    __init__.py
    __main__.py
    server.py
    settings.py
    abuseipdb_client.py
    models.py
    errors.py
- Add tests under tests/.
- Add pyproject.toml with runtime dependencies and dev/test dependencies.
- Add a console entry point, preferably abuseipdb-mcp.
- Add .env.example.
- Add Dockerfile.
- Add CHANGELOG.md, SECURITY.md, and LICENSE if missing.
- Add or update README.md with install and MCP client setup instructions.
- Add a draft server.json for official MCP Registry metadata. Use placeholder
  package/image values if final publishing names are unknown, but make the file
  structurally intentional and easy to complete.

Package manager and tooling:
- Use uv for all package management, project setup, and script execution.
  FastMCP projects use uv as the standard toolchain.
- Initialize the project with `uv init` if pyproject.toml does not exist yet.
- Add dependencies with `uv add <package>` (e.g. `uv add mcp httpx pydantic`).
- Add dev/test dependencies with `uv add --dev <package>`
  (e.g. `uv add --dev pytest pytest-asyncio respx`).
- Run the server with `uv run python -m abuseipdb_mcp`.
- Run tests with `uv run pytest`.
- The pyproject.toml should use uv-compatible format (PEP 517/518 with
  [build-system] and [project] tables). Do not use setup.py or setup.cfg.
- Include a uv.lock file by committing the output of `uv lock`.

License:
- The project is MIT licensed.
- Add a LICENSE file containing the standard MIT license text, with copyright
  holder "AbuseIPDB" and the current year.

Implementation preferences:
- Use httpx for HTTP.
- Use pydantic or dataclasses for clean models/settings if useful.
- Keep dependencies minimal.
- Keep functions small and testable.
- Put AbuseIPDB HTTP logic in abuseipdb_client.py, not directly inside the MCP
  tool function.
- Make the tool layer thin: validate input, call client, normalize response.
- Include type hints throughout.
- Do not add unused placeholder tool functions. Document future tools instead.
- Avoid broad refactors unrelated to the V1 server.
- Get it working cleanly first. Improve the architecture once you see what V2
  needs.
- Write inline comments that explain *why* non-obvious decisions were made, not
  what the code obviously does. The code should be readable enough that a
  new contributor understands every file without needing a guided tour.

Tests:
- Tests must not call the real AbuseIPDB API.
- Only mock at the HTTP boundary: use respx to intercept outbound httpx requests
  and return realistic AbuseIPDB response fixtures. Nothing else should be mocked.
- All business logic must run as real code in tests: IP validation, riskTier
  calculation, response normalization, error mapping. A test that only verifies
  mock behaviour without exercising real logic is not useful.
- Test cases: successful check_ip, invalid API key (401), rate limit (429),
  validation error (422), network timeout, private IP rejection, CIDR rejection,
  missing ABUSEIPDB_API_KEY at startup.
- Run formatting/linting/tests if project tooling is available.

Documentation:
- README should include:
  - What this MCP server does.
  - V1 scope and future roadmap.
  - How to get an AbuseIPDB API key.
  - Environment variable setup.
  - Running locally with python -m abuseipdb_mcp.
  - Example Claude Desktop/Cursor/Claude Code MCP configuration.
  - Safety notes: read-only by default, write tools planned but gated.
  - Troubleshooting for missing key, invalid IP, 429 rate limits, and STDIO
    logging.
- SECURITY.md should mention secret handling, responsible disclosure, false
  report risks, and write-tool policy.

Roadmap to document, not implement yet:
- report_ip behind ABUSEIPDB_ENABLE_WRITE_TOOLS=true.
- get_blacklist.
- bulk_check.
- reports/history API coverage.
- bulk_report with confirmation-oriented docs.
- takedown request helper only if there is an approved API/internal endpoint.
- tracked ranges only if there is an approved API/internal endpoint.
- optional Streamable HTTP hosted server later.
- prompts/skills such as investigate_ip, bulk_triage, report_from_logs, and
  blacklist_snapshot.

Registry/distribution readiness:
- Prepare the repo for publishing to GitHub, PyPI, Docker, the official MCP
  Registry, and Docker MCP Catalog.
- Do not claim publication has happened unless the actual command/process was
  completed.
- Include metadata and docs that make future submission straightforward.

Important safety constraints:
- Never log or expose ABUSEIPDB_API_KEY.
- Never make write/reporting tools available by default.
- Never let report tools auto-submit without explicit user/client approval once
  they are implemented.
- Never use browser automation for official AbuseIPDB workflows unless Product
  and Security explicitly approve it. If an API endpoint is missing, document it
  as a product/API gap.

Definition of done:
- `python -m abuseipdb_mcp` starts the MCP server over STDIO.
- The `abuseipdb-mcp` console command starts the same server.
- `check_ip` is discoverable as an MCP tool.
- Unit tests pass without network access or real credentials.
- README setup instructions are copy/paste usable.
- The implementation is small, maintainable, and ready for the next endpoint to
  be added.
```

## Suggested Follow-Up Prompt After V1 Works

```text
Now extend the official AbuseIPDB MCP server with report_ip as the first write
tool. Keep it disabled unless ABUSEIPDB_ENABLE_WRITE_TOOLS=true. Validate IPs,
category IDs, and comments. Add clear docs warning that reporting is a write
action. Add tests for disabled mode, enabled mode, validation failures, API
success, 401/403, 422, and 429. Do not implement bulk_report yet.
```
