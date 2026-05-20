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
git clone https://github.com/AbuseIPDB/AbuseIPDB-MCP.git
cd AbuseIPDB-MCP
uv sync
```

## Configuration

```bash
cp .env.example .env
# edit .env and set ABUSEIPDB_API_KEY=your_key_here
```

Or pass the key directly in your MCP client config (see below).

## MCP Client Setup

Add to your MCP client config. The key goes in the `env` block — never in the
args.

### Claude Desktop (`~/Library/Application Support/Claude/claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/AbuseIPDB-MCP", "abuseipdb-mcp"],
      "env": { "ABUSEIPDB_API_KEY": "your_key_here" }
    }
  }
}
```

### Cursor / VS Code (`.cursor/mcp.json` or `.vscode/mcp.json`)

```json
{
  "servers": {
    "abuseipdb": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/AbuseIPDB-MCP", "abuseipdb-mcp"],
      "env": { "ABUSEIPDB_API_KEY": "your_key_here" }
    }
  }
}
```

### Claude Code

```bash
claude mcp add abuseipdb -- uv run --directory /path/to/AbuseIPDB-MCP abuseipdb-mcp
```

## Available Tools

### `check_ip`

Check the abuse reputation of an IP address.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `ip` | string | required | IPv4 or IPv6 address |
| `max_age_in_days` | int | 30 | How far back to look for reports (1–365) |
| `verbose` | bool | true | Include individual report details |

Returns: abuse confidence score, risk tier, total reports, country, ISP, usage
type, and a plain-English summary. Private and reserved IPs are rejected.

## Safety

- **Read-only by default.** No write tools are exposed unless
  `ABUSEIPDB_ENABLE_WRITE_TOOLS=true` is set.
- The API key is never logged or returned in tool output.
- A score of 0 means no reports in the selected window, not a guarantee the IP
  is clean.

## Roadmap

- `report_ip` — submit abuse reports (requires `ABUSEIPDB_ENABLE_WRITE_TOOLS=true`)
- `get_blacklist` — retrieve the current AbuseIPDB blacklist
- `bulk_check` — check multiple IPs in one call
- Hosted Streamable HTTP transport for remote/team use
- Investigation prompts: `investigate_ip`, `bulk_triage`, `report_from_logs`

## Troubleshooting

| Problem | Fix |
|---|---|
| `ABUSEIPDB_API_KEY not set` | Add the key to your MCP client `env` config |
| `Invalid IP address` | CIDR ranges, hostnames, and private IPs are not accepted |
| `429 Too Many Requests` | Daily quota reached — resets at midnight UTC |
| No output in client | Check that logs go to stderr, not stdout |

## License

MIT — see [LICENSE](LICENSE).
