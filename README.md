# AbuseIPDB MCP

Local Python MCP server for AbuseIPDB.

This repository is intended to become the official AbuseIPDB Model Context
Protocol server, starting with a small local STDIO server and growing toward the
full AbuseIPDB API surface over time.

## Planning Docs

- [Implementation plan](docs/implementation-plan.md)
- [Cursor Composer 2.5 implementation prompt](docs/cursor-implementation-prompt.md)
- [Distribution and indexing plan](docs/distribution-indexing-plan.md)
- [Testing and validation plan](docs/testing-validation-plan.md)
- [Client compatibility plan](docs/client-compatibility-plan.md)

## Initial Direction

V1 should stay intentionally small:

- Python package using the official MCP Python SDK / FastMCP
- STDIO transport for local clients such as Claude Desktop, Claude Code, Cursor,
  VS Code MCP clients, and similar tools
- `check_ip` as the first required tool
- `report_ip` only after write-action guardrails are in place
- Clean project packaging so the server can later be published to PyPI, Docker,
  the official MCP Registry, and Docker MCP Catalog

Future releases can add `bulk_check`, `get_blacklist`, reports/history tools,
bulk reporting, takedown workflow helpers, tracked ranges, hosted Streamable
HTTP transport, and packaged investigation prompts.
