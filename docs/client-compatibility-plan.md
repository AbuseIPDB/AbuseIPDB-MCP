# AbuseIPDB MCP Client Compatibility Plan

The AbuseIPDB MCP server should work with any compliant MCP client. V1 should
focus on local STDIO compatibility. Hosted Streamable HTTP compatibility can
come later.

## V1 Target Clients

Primary:

- Claude Desktop
- Claude Code
- Cursor

Secondary:

- VS Code MCP extensions
- Windsurf
- Goose
- Cline
- Custom MCP clients built with official SDKs

## Compatibility Strategy

V1 uses STDIO transport because it is the broadest local MCP path. The client
launches the server as a subprocess and communicates over stdin/stdout.

Rules:

- stdout must contain only MCP protocol messages.
- logs must go to stderr.
- server startup must not require interactive prompts.
- configuration must work through environment variables.
- tool schemas must be simple JSON-schema-compatible shapes.
- errors must be readable in client UIs.
- responses must stay compact enough for agent context windows.

## Required Client Config Examples

Documented in [mcp-client-setup.md](mcp-client-setup.md) with templates in
[examples/mcp/](../examples/mcp/):

- Claude Desktop
- Claude Code
- Cursor
- OpenAI Codex
- GitHub Copilot (VS Code)

Add Windsurf/Goose/Cline examples after verified.

## Compatibility Test Matrix

| Client | V1 Requirement | Status |
|---|---|---|
| Claude Desktop | Server starts, `check_ip` appears, tool call works | Documented |
| Claude Code | Server starts, `check_ip` appears, tool call works | Documented |
| Cursor | Server starts, `check_ip` appears, tool call works | Verified |
| VS Code / Copilot | Config documented | Documented |
| OpenAI Codex | Config documented | Documented |
| Windsurf | Config documented after verified | Planned |
| Goose | Config documented after verified | Planned |
| Cline | Config documented after verified | Planned |
| Custom SDK client | Basic protocol smoke path documented | Planned |

## V1 Compatibility Gate

Before V1 release:

- [ ] Test Claude Desktop config.
- [ ] Test Claude Code config.
- [ ] Test Cursor config.
- [ ] Verify `tools/list` shows `check_ip`.
- [ ] Verify `check_ip` call succeeds with valid public IP and API key.
- [ ] Verify missing API key error is readable.
- [ ] Verify invalid IP error is readable.
- [ ] Verify no logs corrupt stdout.

## Future Remote Compatibility

When hosted MCP is planned:

- [ ] Add Streamable HTTP transport.
- [ ] Validate Origin headers.
- [ ] Add auth model.
- [ ] Test remote-capable clients.
- [ ] Document local STDIO versus hosted HTTP setup separately.
