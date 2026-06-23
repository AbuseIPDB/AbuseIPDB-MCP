# AbuseIPDB MCP

AbuseIPDB MCP is a small Model Context Protocol server for checking IP
reputation from MCP clients such as Claude, Cursor, VS Code, Codex, and others.
It talks to the AbuseIPDB API v2 over HTTPS and exposes the results as MCP
tools over stdio.

Current server status: local, stdio, read-only.

## What it does

- Checks one public IPv4 or IPv6 address with `check_ip`.
- Checks up to 100 public IPs with `bulk_check`.
- Returns AbuseIPDB confidence score, report count, country, ISP, usage type,
  domain, last report time, risk tier, and a short plain-English summary.
- Rejects hostnames, URLs, CIDR ranges, and private/reserved addresses by
  default.
- Returns structured errors for bad input, auth failures, timeouts, rate limits,
  and AbuseIPDB API errors.
- Publishes MCP tool annotations for read-only, idempotent, open-world calls.

It does not submit reports or fetch blacklists yet.

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- An AbuseIPDB API key

## Install

```bash
git clone https://github.com/AbuseIPDB/abuseipdb-mcp.git
cd abuseipdb-mcp
uv sync
cp .env.example .env
```

Edit `.env` and set:

```bash
ABUSEIPDB_API_KEY=your_key_here
```

Run it by hand:

```bash
uv run abuseipdb-mcp
```

The server uses MCP stdio. Stdout is reserved for JSON-RPC messages; logs go to
stderr.

PyPI install, once published:

```bash
uv tool install abuseipdb-mcp
```

## MCP client setup

Most MCP clients use this shape:

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/abuseipdb-mcp", "abuseipdb-mcp"],
      "env": {
        "ABUSEIPDB_API_KEY": "your_key_here"
      }
    }
  }
}
```

Checked-in examples:

- `examples/mcp/mcpServers.json` for Claude Desktop, Claude Code, Cursor, and
  other `mcpServers` clients
- `examples/mcp/codex-config.toml` for Codex
- `examples/mcp/vscode-copilot-mcp.json` for VS Code Copilot
- `examples/mcp/claude-code-project.mcp.json` for a Claude Code project config

Keep the key in `env`, an `envFile`, or your client secret store. Do not put it
in `args` and do not commit real keys.

## Tools

### `check_ip`

Checks one public IP address.

| Parameter | Default | Notes |
|---|---:|---|
| `ip` | required | Public IPv4 or IPv6 address |
| `max_age_in_days` | `30` | AbuseIPDB report window, 1-365 |
| `verbose` | `true` | Include AbuseIPDB report details when available |

Returns a normalized dict with `abuseConfidenceScore`, `riskTier`, report
metadata, source fields, and `message`.

### `bulk_check`

Checks a list of public IP addresses.

| Parameter | Default | Notes |
|---|---:|---|
| `ips` | required | 1-100 IPv4/IPv6 addresses |
| `max_age_in_days` | `30` | AbuseIPDB report window, 1-365 |

Duplicate inputs are deduplicated. Invalid IPs are returned as per-item errors.
If AbuseIPDB rate-limits the call, remaining items are marked skipped.

## Environment

| Variable | Default | Purpose |
|---|---|---|
| `ABUSEIPDB_API_KEY` | required | AbuseIPDB API key |
| `ABUSEIPDB_ALLOW_PRIVATE` | `false` | Allow private/reserved IPs for lab use |
| `ABUSEIPDB_REQUEST_TIMEOUT` | `30` | API timeout in seconds |
| `ABUSEIPDB_API_BASE_URL` | AbuseIPDB v2 URL | Override for tests or proxies |
| `ABUSEIPDB_ENABLE_WRITE_TOOLS` | `false` | Reserved gate for future write tools |

## Docker

```bash
docker build -t abuseipdb-mcp:local .
docker run --rm -i -e ABUSEIPDB_API_KEY=your_key_here abuseipdb-mcp:local
```

## Development

```bash
uv sync
uv run pytest -q
uv run ruff check .
```

MCP Inspector is available through the development npm package:

```bash
npm run mcp:inspector
```

## Coming next

- `check_block` for CIDR lookups through AbuseIPDB `/check-block`.
- `report_ip`, hidden unless `ABUSEIPDB_ENABLE_WRITE_TOOLS=true`.
- Smarter bulk checking: configurable cap, bounded concurrency, compact
  flagged-only output.
- Published PyPI package, Docker image, and MCP Registry metadata from
  `server.json`.
- Optional hosted Streamable HTTP transport for team or remote use.

## Safety notes

- This server is read-only today.
- An abuse score of `0` means no reports in the selected window, not proof that
  an IP is safe.
- AbuseIPDB quotas depend on your account. `bulk_check` consumes one lookup per
  checked IP.
- Secrets are read from the environment and are not returned in tool output.

## License

MIT. See `LICENSE`.
