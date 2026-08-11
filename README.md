# AbuseIPDB MCP

<!-- mcp-name: io.github.abuseipdb/abuseipdb-mcp -->

AbuseIPDB MCP is a small Model Context Protocol server for checking IP
reputation from MCP clients such as Claude, Cursor, VS Code, Codex, and others.
It talks to the AbuseIPDB API v2 over HTTPS and exposes the results as MCP
tools over stdio.

## Quickstart

Two steps. Nothing to install — `uvx` fetches the server on demand.

**1.** Get a free API key at
[abuseipdb.com/account/api](https://www.abuseipdb.com/account/api).

**2.** Run the line for your tool, with your key pasted in:

```bash
# Claude Code
claude mcp add abuseipdb -e ABUSEIPDB_API_KEY=your_key_here -- uvx mcp-server-abuseipdb

# Codex
codex mcp add abuseipdb --env ABUSEIPDB_API_KEY=your_key_here -- uvx mcp-server-abuseipdb

# VS Code (GitHub Copilot)
code --add-mcp '{"name":"abuseipdb","command":"uvx","args":["mcp-server-abuseipdb"],"env":{"ABUSEIPDB_API_KEY":"your_key_here"}}'
```

Claude Desktop or Cursor? Paste this into your config file
(`Settings → Developer → Edit Config` in Claude Desktop, `.cursor/mcp.json` in
Cursor), then restart:

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "uvx",
      "args": ["mcp-server-abuseipdb"],
      "env": { "ABUSEIPDB_API_KEY": "your_key_here" }
    }
  }
}
```

That's it. Ask your assistant *"check the reputation of 118.25.6.39"* to confirm
it works.

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/)
(`curl -LsSf https://astral.sh/uv/install.sh | sh`). No uv? See
[other install methods](#other-install-methods).

---

Current server status: beta, stdio, read-only. Published on PyPI as
[`mcp-server-abuseipdb`](https://pypi.org/project/mcp-server-abuseipdb/) and in
the [MCP Registry](https://registry.modelcontextprotocol.io) as
`io.github.abuseipdb/abuseipdb-mcp`. A published Docker image is planned; see
[Coming next](#coming-next).

## What it does

- Checks one public IPv4 or IPv6 address with `check_ip`.
- Checks a batch of public IPs with `bulk_check` (cap configurable, default 100).
- Returns AbuseIPDB confidence score, report count, country, ISP, usage type,
  domain, last report time, risk tier, and a short plain-English summary.
- Rejects hostnames, URLs, CIDR ranges, and private/reserved addresses by
  default.
- Returns structured errors for bad input, auth failures, timeouts, rate limits,
  and AbuseIPDB API errors.
- Publishes MCP tool annotations for read-only, idempotent, open-world calls.

It does not submit reports or fetch blacklists yet.

## Other install methods

The [Quickstart](#quickstart) uses `uvx`, which needs no install step. These are
the alternatives. The PyPI distribution is
[`mcp-server-abuseipdb`](https://pypi.org/project/mcp-server-abuseipdb/) and it
provides two interchangeable commands, `mcp-server-abuseipdb` and
`abuseipdb-mcp`.

<details>
<summary><b>uv tool install</b> — persistent command on <code>PATH</code></summary>

```bash
uv tool install mcp-server-abuseipdb
```

Then use `"command": "mcp-server-abuseipdb"` with no `args` in your client
config.
</details>

<details>
<summary><b>pipx</b> — no uv required</summary>

```bash
pipx install mcp-server-abuseipdb
pipx list          # shows the install path
```

Then in your client config use the absolute path and no `args`:

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "/home/you/.local/bin/mcp-server-abuseipdb",
      "env": { "ABUSEIPDB_API_KEY": "your_key_here" }
    }
  }
}
```
</details>

<details>
<summary><b>pip</b> — inside a virtual environment</summary>

```bash
python3 -m venv ~/.venvs/abuseipdb-mcp
~/.venvs/abuseipdb-mcp/bin/pip install mcp-server-abuseipdb
```

Then use the absolute path and no `args`:

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "/home/you/.venvs/abuseipdb-mcp/bin/mcp-server-abuseipdb",
      "env": { "ABUSEIPDB_API_KEY": "your_key_here" }
    }
  }
}
```
</details>

Use an absolute path rather than a bare command name for pip and pipx installs —
GUI clients such as Claude Desktop often do not inherit your shell `PATH`.

### Running it by hand

```bash
ABUSEIPDB_API_KEY=your_key_here uvx mcp-server-abuseipdb
```

It prints nothing and appears to hang. **That is correct** — the server speaks
MCP over stdio and is waiting for JSON-RPC on stdin. Ctrl-C to exit. Stdout is
reserved for protocol messages, so logs go to stderr.

Without a key it exits 1 with one line on stderr:

```
ABUSEIPDB_API_KEY is not set. Add it to your MCP client env block or .env file.
```

## MCP client setup

The MCP client starts this server and passes its environment variables. Put
`ABUSEIPDB_API_KEY` in the client configuration shown below, then restart or
reload the server from that client. Do not put the key in `args` or commit a
real key to source control.

For Claude Code, Codex, and VS Code the fastest route is the one-line command in
the [Quickstart](#quickstart). Verify with `claude mcp list`, `codex mcp list`,
or **MCP: List Servers** in the VS Code Command Palette; remove with
`claude mcp remove abuseipdb` or `codex mcp remove abuseipdb`.

The sections below cover per-client file locations, project-scoped setup, and
secret handling in more detail.

### Generic `mcpServers` clients

Use this shape for clients that accept a top-level `mcpServers` object:

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "uvx",
      "args": ["mcp-server-abuseipdb"],
      "env": {
        "ABUSEIPDB_API_KEY": "your_key_here"
      }
    }
  }
}
```

Copy: [`examples/mcp/mcpServers.json`](examples/mcp/mcpServers.json)

### Claude Desktop

Open **Settings → Developer → Edit Config**, or edit the platform file:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "uvx",
      "args": ["mcp-server-abuseipdb"],
      "env": {
        "ABUSEIPDB_API_KEY": "your_key_here"
      }
    }
  }
}
```

Copy: [`examples/mcp/claude-desktop.json`](examples/mcp/claude-desktop.json).
Restart Claude Desktop after saving.

### Claude Code

For a shared project setup, copy this to `.mcp.json` in the project root:

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "uvx",
      "args": ["mcp-server-abuseipdb"],
      "env": {
        "ABUSEIPDB_API_KEY": "${ABUSEIPDB_API_KEY}"
      }
    }
  }
}
```

Copy: [`examples/mcp/claude-code-project.mcp.json`](examples/mcp/claude-code-project.mcp.json).
Export `ABUSEIPDB_API_KEY` before starting Claude Code. For private user-level
setup instead, use `claude mcp add-json --scope user`; run `claude mcp list` to
verify installation.

### Cursor

Save this as `.cursor/mcp.json` for one project or `~/.cursor/mcp.json` for all
projects:

```json
{
  "mcpServers": {
    "abuseipdb": {
      "command": "uvx",
      "args": ["mcp-server-abuseipdb"],
      "env": {
        "ABUSEIPDB_API_KEY": "your_key_here"
      }
    }
  }
}
```

Copy: [`examples/mcp/cursor-mcp.json`](examples/mcp/cursor-mcp.json). Reload
Cursor after saving.

### VS Code with GitHub Copilot

Save this as `.vscode/mcp.json` for one workspace. For user-level setup, run
**MCP: Open User Configuration** from the Command Palette. VS Code prompts for
the key instead of placing it directly in the file:

```json
{
  "inputs": [
    {
      "id": "abuseipdb-api-key",
      "type": "promptString",
      "description": "AbuseIPDB API key",
      "password": true
    }
  ],
  "servers": {
    "abuseipdb": {
      "type": "stdio",
      "command": "uvx",
      "args": ["mcp-server-abuseipdb"],
      "env": {
        "ABUSEIPDB_API_KEY": "${input:abuseipdb-api-key}"
      }
    }
  }
}
```

Copy: [`examples/mcp/vscode-copilot-mcp.json`](examples/mcp/vscode-copilot-mcp.json).
Run **MCP: List Servers** to start, restart, or inspect the server.

### Codex

Add this to `~/.codex/config.toml` for all projects or `.codex/config.toml`
inside a trusted project:

```toml
[mcp_servers.abuseipdb]
command = "uvx"
args = ["mcp-server-abuseipdb"]

[mcp_servers.abuseipdb.env]
ABUSEIPDB_API_KEY = "your_key_here"
```

Copy: [`examples/mcp/codex-config.toml`](examples/mcp/codex-config.toml).
Restart Codex after saving.

If `uvx` is not on the client application's `PATH`, replace `"uvx"` with its
absolute path. On macOS or Linux, find it with `which uvx`; on Windows, use
`where uvx`.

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
| `ips` | required | IPv4/IPv6 addresses; cap set by `ABUSEIPDB_MAX_BULK_IPS` (default 100) |
| `max_age_in_days` | `30` | AbuseIPDB report window, 1-365 |

Duplicate inputs are deduplicated. Invalid IPs are returned as per-item errors.
If AbuseIPDB rate-limits an item, the remaining items in that same call are
marked skipped rather than burned against an exhausted quota.

## Rate limits

AbuseIPDB is the sole authority on your quota. This server does not cache or
predict limit state across requests:

- An `HTTP 429` is returned to the caller as a structured `RATE_LIMITED` error.
- The short-circuit is scoped to a single `bulk_check` call. A later tool
  invocation contacts AbuseIPDB again, so a retry works as soon as your quota
  allows.
- When a response shows the remaining quota at or below 10% of your plan
  limit, the result carries a `notice` field.

## Environment

| Variable | Default | Purpose |
|---|---|---|
| `ABUSEIPDB_API_KEY` | required | AbuseIPDB API key |
| `ABUSEIPDB_ALLOW_PRIVATE` | `false` | Allow private/reserved IPs for lab use |
| `ABUSEIPDB_REQUEST_TIMEOUT` | `30` | API timeout in seconds |
| `ABUSEIPDB_MAX_BULK_IPS` | `100` | Max IPs accepted per `bulk_check` call |
| `ABUSEIPDB_ENABLE_WRITE_TOOLS` | `false` | Reserved gate for future write tools |

## Docker

No image is published yet. Only available if using git repo right now. Build and run it locally:

```bash
docker build -t abuseipdb-mcp:local .
docker run --rm -i -e ABUSEIPDB_API_KEY=your_key_here abuseipdb-mcp:local
```

`-i` is required — the server communicates over stdio. When an official image
ships, [`examples/mcp/docker.json`](examples/mcp/docker.json) has the client
entry to use.

## Development

```bash
git clone https://github.com/AbuseIPDB/abuseipdb-mcp.git
cd abuseipdb-mcp
uv sync
cp .env.example .env   # then set ABUSEIPDB_API_KEY
```

Run the server from the checkout (`--env-file` loads `.env`; `uv run` alone
does not):

```bash
uv run --env-file .env abuseipdb-mcp
```

Tests and lint:

```bash
uv run pytest -q
uv run ruff check .
```

`tests/test_stdio_protocol.py` drives a real subprocess over JSON-RPC, so the
handshake and advertised tool schema are covered by `pytest`. For interactive
inspection, MCP Inspector is available through the development npm package:

```bash
npm install
npm run mcp:inspector
```

## Coming next

- `check_block` for CIDR lookups through AbuseIPDB `/check-block`.
- `report_ip`, hidden unless `ABUSEIPDB_ENABLE_WRITE_TOOLS=true`.
- Bounded concurrency and compact flagged-only output for `bulk_check`.
- Published Docker image at `abuseipdb/abuseipdb-mcp`.
- Optional hosted Streamable HTTP transport for team or remote use.

Release process for maintainers: see [`RELEASING.md`](RELEASING.md).

## Safety notes

- This server is read-only today.
- An abuse score of `0` means no reports in the selected window, not proof that
  an IP is safe.
- AbuseIPDB quotas depend on your account. `bulk_check` consumes one lookup per
  checked IP.
- Secrets are read from the environment and are not returned in tool output.

## License

MIT. See `LICENSE`.
