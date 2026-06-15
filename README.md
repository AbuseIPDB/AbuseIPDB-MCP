# AbuseIPDB MCP

The official [AbuseIPDB](https://www.abuseipdb.com/) MCP server. Check IP
reputation and abuse reports directly from Claude, Cursor, VS Code, and any
other MCP-compatible AI client.

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/getting-started/installation/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- An [AbuseIPDB API key](https://www.abuseipdb.com/api) (free tier: 1,000 checks/day)

## Install

```bash
git clone https://github.com/AbuseIPDB/abuseipdb-mcp.git
cd abuseipdb-mcp
uv sync
```

Or install from PyPI when published:

```bash
uv tool install abuseipdb-mcp
```

## Configuration

```bash
cp .env.example .env
# edit .env and set ABUSEIPDB_API_KEY=your_key_here
```

Or pass the key directly in your MCP client config (see below).

## Run locally

```bash
export ABUSEIPDB_API_KEY=your_key_here
uv run python -m abuseipdb_mcp
# or
uv run abuseipdb-mcp
```

The server uses STDIO transport. Do not pipe logs to stdout; diagnostic output goes to stderr.

### Docker

```bash
docker build -t abuseipdb-mcp:local .
docker run --rm -i -e ABUSEIPDB_API_KEY=your_key_here abuseipdb-mcp:local
```

## V1 scope

- **Included:** STDIO MCP server, `check_ip` and `bulk_check` tools, AbuseIPDB API v2 `/check`, input validation, structured errors, unit tests.
- **Not included (planned):** `report_ip`, `get_blacklist`, hosted HTTP transport, investigation prompts/skills.

## MCP Client Setup

Copy-paste configs and per-client steps:

- **[docs/mcp-client-setup.md](docs/mcp-client-setup.md)** — Cursor, Claude Desktop, Claude Code, OpenAI Codex, GitHub Copilot (VS Code)
- **[examples/mcp/](examples/mcp/)** — JSON/TOML templates (replace `/path/to/abuseipdb-mcp` and API key)

Quick reference (`mcpServers` shape — Cursor, Claude Desktop, Claude Code):

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/abuseipdb-mcp", "abuseipdb-mcp"],
      "env": { "ABUSEIPDB_API_KEY": "your_key_here" }
    }
  }
}
```

| Client | Config location |
|--------|-----------------|
| **Cursor** | `~/.cursor/mcp.json` or `.cursor/mcp.json` |
| **Claude Desktop** | `~/.config/Claude/claude_desktop_config.json` (Linux), see doc for macOS/Windows |
| **Claude Code** | `claude mcp add …` or project `.mcp.json` |
| **Codex** | `~/.codex/config.toml` — see [examples/mcp/codex-config.toml](examples/mcp/codex-config.toml) |
| **Copilot (VS Code)** | `.vscode/mcp.json` — see [examples/mcp/vscode-copilot-mcp.json](examples/mcp/vscode-copilot-mcp.json) |

Put the API key in the client `env` block, `envFile`, or a prompt input — not in `args`. Do not commit real keys.

## Available Tools

### `check_ip`

Check the abuse reputation of an IP address.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `ip` | string | required | IPv4 or IPv6 address |
| `max_age_in_days` | int | 30 | How far back to look for reports (1-365) |
| `verbose` | bool | true | Include individual report details |

Returns: abuse confidence score, risk tier, total reports, country, ISP, usage
type, and a plain-English summary. Private and reserved IPs are rejected.

### `bulk_check`

Check multiple IP addresses in one call.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `ips` | list[string] | required | IPv4 or IPv6 addresses (max 100 per call) |
| `max_age_in_days` | int | 30 | How far back to look for reports (1-365) |

Returns per-IP results plus a summary with risk-tier counts. Invalid inputs are
reported per item without aborting the batch. Duplicate IPs are deduplicated.

## Safety

- **Read-only by default.** No write tools are exposed unless
  `ABUSEIPDB_ENABLE_WRITE_TOOLS=true` is set.
- The API key is never logged or returned in tool output.
- A score of 0 means no reports in the selected window, not a guarantee the IP
  is clean.

## Roadmap

- `report_ip` - submit abuse reports (requires `ABUSEIPDB_ENABLE_WRITE_TOOLS=true`)
- `get_blacklist` - retrieve the current AbuseIPDB blacklist
- Hosted Streamable HTTP transport for remote/team use
- Investigation prompts: `investigate_ip`, `bulk_triage`, `report_from_logs`

## Troubleshooting

| Problem | Fix |
|---|---|
| `ABUSEIPDB_API_KEY not set` | Add the key to your MCP client `env` config |
| `Invalid IP address` | CIDR ranges, hostnames, and private IPs are not accepted |
| `429 Too Many Requests` | Daily quota reached, resets at midnight UTC |
| No output in client | Check that logs go to stderr, not stdout |

## License

MIT — see [LICENSE](LICENSE).
