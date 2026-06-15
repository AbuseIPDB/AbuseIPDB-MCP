# MCP client setup (Cursor, Claude, Codex, Copilot)

This server uses **STDIO** transport. Clients spawn `uv run … abuseipdb-mcp` and talk over stdin/stdout.
Logs must go to **stderr** only (already handled in this repo).

**Requirements:** Python 3.11+, [uv](https://docs.astral.sh/uv/), AbuseIPDB API key.

```bash
git clone https://github.com/AbuseIPDB/abuseipdb-mcp.git
cd abuseipdb-mcp
uv sync
cp .env.example .env   # optional: for local runs; see API key section below
```

Replace `/path/to/abuseipdb-mcp` with your clone path. Example templates live in
[`examples/mcp/`](../examples/mcp/).

## API key (all clients)

Get a key from [abuseipdb.com/account/api](https://www.abuseipdb.com/account/api).

| Approach | Notes |
|----------|--------|
| `env.ABUSEIPDB_API_KEY` in client config | Most common; do not commit real keys |
| `envFile` (Cursor / VS Code) | Point at a gitignored `.env` |
| `${ABUSEIPDB_API_KEY}` (Claude Code `.mcp.json`) | Export in shell before starting Claude |
| VS Code `inputs` + `${input:…}` | Prompts at server start (good for Copilot) |

Never commit `.env` or configs containing real keys.

---

## Cursor

**Config file (global):** `~/.cursor/mcp.json`

Some installs also use `~/.cursor/mcp/config.json` — keep them in sync if both exist:

```bash
cp ~/.cursor/mcp.json ~/.cursor/mcp/config.json
```

Copy from [`examples/mcp/mcpServers.json`](../examples/mcp/mcpServers.json), set your path and key.

**Project-scoped (optional):** `.cursor/mcp.json` in the repo root (same JSON shape).

**UI:** Cursor Settings → **Tools & MCP** → enable **abuseipdb** → reload window if needed.

**Test (new Agent chat):**

```text
Use the abuseipdb MCP tool check_ip on 8.8.8.8.
```

Confirm a **tool call** appears (server `abuseipdb` / `user-abuseipdb`) and JSON includes `"source": "abuseipdb"`.

---

## Claude Desktop

**Config file:**

| OS | Path |
|----|------|
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Linux | `~/.config/Claude/claude_desktop_config.json` |
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |

Merge the `mcpServers` block from [`examples/mcp/mcpServers.json`](../examples/mcp/mcpServers.json) into that file (create parent dirs if needed).

**Restart:** Fully quit Claude Desktop and reopen (not just close the window).

**Test:** Ask Claude to check `8.8.8.8` with AbuseIPDB / `check_ip`; confirm tool use in the UI.

---

## Claude Code

### CLI (recommended)

Options must come **before** the server name; use `--` before the server command:

```bash
claude mcp add --transport stdio \
  --env ABUSEIPDB_API_KEY=your_key_here \
  abuseipdb -- \
  uv run --directory /path/to/abuseipdb-mcp abuseipdb-mcp
```

Project scope only:

```bash
claude mcp add --transport stdio --scope project \
  --env ABUSEIPDB_API_KEY=your_key_here \
  abuseipdb -- \
  uv run --directory /path/to/abuseipdb-mcp abuseipdb-mcp
```

List / status:

```bash
claude mcp list
# inside a session: /mcp
```

### Project file

Copy [`examples/mcp/claude-code-project.mcp.json`](../examples/mcp/claude-code-project.mcp.json) to **`.mcp.json`** in the repo root (or merge into `~/.claude.json`).

Export the key before starting Claude Code:

```bash
export ABUSEIPDB_API_KEY=your_key_here
```

**Test:** In Claude Code, ask to run `check_ip` on a public IP and verify tool output.

Docs: [Connect Claude Code to tools via MCP](https://docs.anthropic.com/en/docs/claude-code/mcp).

---

## OpenAI Codex (CLI / IDE extension)

Codex uses **`config.toml`**, not `mcp.json`, by default.

**User config:** `~/.codex/config.toml`  
**Project config (trusted projects):** `.codex/config.toml`

### CLI

```bash
codex mcp add abuseipdb \
  --env ABUSEIPDB_API_KEY=your_key_here -- \
  uv run --directory /path/to/abuseipdb-mcp abuseipdb-mcp
```

### config.toml

Append the block from [`examples/mcp/codex-config.toml`](../examples/mcp/codex-config.toml).

**TUI:** `/mcp` lists active servers.

**Test:** Ask Codex to call `check_ip` on `8.8.8.8`.

Docs: [Model Context Protocol – Codex](https://developers.openai.com/codex/mcp).

---

## GitHub Copilot (VS Code)

Copilot Agent mode uses VS Code’s MCP config.

**Workspace:** `.vscode/mcp.json` (copy from [`examples/mcp/vscode-copilot-mcp.json`](../examples/mcp/vscode-copilot-mcp.json))

**User-wide:** VS Code `settings.json` MCP section (see [GitHub Docs](https://docs.github.com/en/copilot/customizing-copilot/using-model-context-protocol/extending-copilot-chat-with-mcp)).

**Prerequisites:**

- VS Code **1.99+**
- Copilot access; orgs may need **“MCP servers in Copilot”** policy enabled

**Steps:**

1. Open the repo in VS Code.
2. Add `.vscode/mcp.json` from the example (uses `${workspaceFolder}` when the workspace root is this repo).
3. Open `.vscode/mcp.json` → click **Start** on the server if shown.
4. **Copilot Chat** → mode **Agent** → tools icon → confirm **abuseipdb** / `check_ip`.
5. Command Palette → **MCP: List Servers**.

**Discovery:** You can enable `chat.mcp.discovery.enabled` in settings to reuse Claude Desktop MCP config.

**Test:**

```text
Use check_ip on 8.8.8.8 via the abuseipdb MCP server.
```

Docs: [Extending Copilot Chat with MCP](https://docs.github.com/en/copilot/customizing-copilot/using-model-context-protocol/extending-copilot-chat-with-mcp).

---

## PyPI install (optional)

When published:

```bash
uv tool install abuseipdb-mcp
```

Then use `abuseipdb-mcp` as the command instead of `uv run --directory … abuseipdb-mcp` in any client config above.

---

## Verify you used MCP (not a model guess)

| Signal | Meaning |
|--------|---------|
| Tool-call UI naming `check_ip` / server `abuseipdb` | MCP ran |
| Response includes `"source": "abuseipdb"` and `riskTier` | Your server normalized the API result |
| MCP disabled → tool missing or auth error | Confirms dependency on the server |

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `ABUSEIPDB_API_KEY is not set` | Set `env` / `envFile` / export before client start |
| Server missing in Cursor UI | Use `~/.cursor/mcp.json` (not only `mcp/config.json`) |
| Copilot does not list tools | Agent mode, start server, check org MCP policy |
| Claude Code env not passed | Put `--env` before server name; see [stdio env issues](https://github.com/anthropics/claude-code/issues/44316) |
| No output / broken MCP | Ensure nothing writes to **stdout** except MCP protocol |

See also [archive/testing-validation-plan.md](archive/testing-validation-plan.md).
