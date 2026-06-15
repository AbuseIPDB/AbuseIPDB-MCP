# AbuseIPDB MCP Testing And Validation Plan

This project needs normal Python tests, MCP protocol conformance checks, and
client smoke tests. PyPI install working is not enough; clients must be able to
discover and call tools through the MCP protocol.

## Test Layers

### 1. Python Unit Tests

Purpose: test our code without real network calls or real API keys.

Tools:

- `pytest`
- `httpx` mock transport or `respx`
- Python `ipaddress`

Coverage:

- IP validation.
- `max_age_in_days` validation.
- Risk tier calculation.
- Missing `ABUSEIPDB_API_KEY`.
- AbuseIPDB API success response.
- 401/403 auth errors.
- 422 validation errors from AbuseIPDB.
- 429 rate limit errors.
- 5xx errors.
- Timeout/network errors.
- API key never appears in errors/logs.

### 2. MCP Conformance Tests

Purpose: check protocol behavior against the MCP specification. This is the
closest release gate for "compliant with MCP."

Tool:

- Official MCP conformance framework: `@modelcontextprotocol/conformance`

Notes:

- This is different from MCP Inspector.
- Conformance is for automated protocol checks.
- Inspector is for interactive debugging.
- Server conformance examples currently focus on HTTP URL targets. For local
  STDIO-only V1, we may need either a temporary test HTTP transport or a small
  adapter once we confirm current conformance CLI support.

Checks:

- Initialization behavior.
- Capability declaration.
- Tool listing behavior.
- Tool call behavior.
- Error response shape.
- Prompt/resource behavior later, if we add those primitives.

Example command shape for HTTP server mode:

```bash
npx @modelcontextprotocol/conformance server --url http://localhost:3000/mcp
```

V1 decision:

- [ ] Check latest conformance CLI support for STDIO servers before V1 release.
- [ ] If STDIO server testing is supported, run conformance before release and
  add it to CI.
- [ ] If only HTTP server testing is practical, document the limitation and
  either defer automated conformance until Streamable HTTP exists or add a
  minimal test-only adapter.
- [ ] Still run Inspector manually for local STDIO V1.

### 3. MCP Inspector Smoke Tests

Purpose: prove the server works as an MCP server, not only as Python functions.
This is required before every V1 release candidate.

Tool:

- Official MCP Inspector: `npx @modelcontextprotocol/inspector`
- Repo-local script after dev tools are installed: `npm run mcp:inspector`

Checks:

- Server starts over STDIO.
- `tools/list` returns `check_ip`.
- `check_ip` input schema is correct.
- Invalid input returns clear error.
- Mock or test key flow works without leaking secrets.

Do this manually during development, then automate a minimal CLI smoke test if
the inspector CLI remains stable enough.

Example command shape:

```bash
npx @modelcontextprotocol/inspector python -m abuseipdb_mcp
```

Repo-local command shape after `npm install`:

```bash
npm run mcp:inspector -- python -m abuseipdb_mcp
```

Exact command may change depending on package/install method.

### 4. Client Compatibility Tests

Purpose: verify real users can install and run it.

Clients to spot-check:

- Claude Desktop
- Claude Code
- Cursor
- VS Code MCP client/extension

Checks:

- Copy/paste config works.
- Env var setup works.
- Tool appears with expected name and description.
- Tool call returns compact structured result.
- Errors are readable in client UI.

### 5. Package Install Tests

Purpose: prove distribution paths work.

Checks:

- `python -m abuseipdb_mcp`
- `abuseipdb-mcp`
- `uvx abuseipdb-mcp`
- `pipx install abuseipdb-mcp`
- Docker run with `ABUSEIPDB_API_KEY`.

Do local package tests before PyPI release. Do real install tests after publish.

### 6. Registry Metadata Validation

Purpose: prevent broken listings.

Checks:

- `server.json` validates against current official MCP Registry schema.
- README install command matches actual package.
- Docker command works if listed.
- Required environment variables are declared.
- Tool list in registry matches release.

### 7. Security Validation

Purpose: official server must not create avoidable risk.

Checks:

- No API key in stdout, stderr, exceptions, or test snapshots.
- V1 has no write tools.
- Later write tools disabled by default.
- Prompt-injected AbuseIPDB report/comment text is not treated as instructions.
- Private/reserved IP behavior is explicit.
- Rate-limit errors do not retry aggressively.
- STDIO stdout contains only MCP protocol messages.

## Minimum V1 Test Gate

Before V1 release:

- [ ] Unit tests pass.
- [ ] MCP Inspector manually verifies the STDIO server starts.
- [ ] MCP Inspector can list tools.
- [ ] MCP Inspector can call `check_ip` with mocked or real safe test setup.
- [ ] Official MCP conformance support for STDIO is checked.
- [ ] Official MCP conformance tests are run if STDIO is supported.
- [ ] If conformance cannot test STDIO, the release notes document the reason
  and the follow-up path.
- [ ] Missing API key error is clear.
- [ ] Invalid IP error is clear.
- [ ] No secret leakage in logs/errors.
- [ ] README client config tested at least once.

## Future Automation

After V1:

- [ ] Add CI for unit tests.
- [ ] Add package build check.
- [ ] Add `server.json` schema validation if official validator exists.
- [ ] Add MCP conformance CI job when practical for our transport.
- [ ] Add automated MCP Inspector CLI smoke test if stable.
- [ ] Add Docker smoke test.
- [ ] Add release checklist job.

## Tooling Downloads

No test tooling must be downloaded during planning.

During implementation, these commands may download packages if they are not
already cached:

```bash
npx @modelcontextprotocol/inspector ...
npx @modelcontextprotocol/conformance ...
```

This repo also pins the tools as dev dependencies in `package.json`:

```bash
npm install
npm run mcp:inspector -- ...
npm run mcp:conformance -- ...
```

Because network access may be restricted in some agent environments, local
development docs should include both:

- direct `npx` commands for humans.
- CI setup that installs pinned versions before running tests.
