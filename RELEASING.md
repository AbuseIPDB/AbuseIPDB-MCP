# Releasing

Artifacts, in publish order. Each is a prerequisite for the next:

1. **PyPI** — `mcp-server-abuseipdb`
2. **Docker Hub** — `abuseipdb/abuseipdb-mcp` (not shipped in 0.1.0; see
   "Adding Docker")
3. **MCP Registry** — `io.github.abuseipdb/abuseipdb-mcp`

The MCP Registry hosts metadata only — a JSON pointer to the PyPI package. It
runs no code and serves no artifacts; clients read the pointer, then install
from PyPI and run the server as a local subprocess. The registry resolves and
verifies every entry in `server.json` at publish time, so it must go last.

## Names

The PyPI distribution is **`mcp-server-abuseipdb`**, not `abuseipdb-mcp` —
that name is owned on PyPI by an unaffiliated project. The installed command,
the import path, the repo, and the registry name all remain `abuseipdb-mcp` /
`abuseipdb_mcp` / `io.github.abuseipdb/abuseipdb-mcp`. PyPI has one flat global
namespace, so creating a PyPI organization cannot reclaim the name; only a
PEP 541 dispute can, and that is a separate track from releases.

## Ownership markers — do not remove

The registry proves you own each artifact by finding a specific string in it:

| Artifact | Marker | Location |
|---|---|---|
| PyPI | `mcp-name: io.github.abuseipdb/abuseipdb-mcp` | `README.md` (becomes the PyPI long description) |
| Docker | `LABEL io.modelcontextprotocol.server.name="..."` | `Dockerfile` |

`tests/test_version.py` asserts both exist and match `server.json`. If either
goes missing, `mcp-publisher publish` fails with "Registry validation failed
for package" — after the PyPI version is already burned.

## Version bookkeeping

`pyproject.toml` owns the version. `server.json` repeats it in two places and
`__init__.py` reads it from installed distribution metadata.
`tests/test_version.py` fails on drift, so bump `pyproject.toml`, run
`uv run pytest`, and fix what it flags. Update `CHANGELOG.md` in the same commit.

Bump both files together:

```bash
OLD=0.1.0; NEW=0.2.0
sed -i "s/^version = \"$OLD\"/version = \"$NEW\"/" pyproject.toml
sed -i "s/\"$OLD\"/\"$NEW\"/g" server.json
uv sync && uv run pytest
```

## Credentials

Never pass tokens as `-p` on the command line — they land in shell history and
scrollback. Use environment variables; twine reads them automatically:

```bash
export TWINE_USERNAME=__token__
read -rs TWINE_PASSWORD && export TWINE_PASSWORD   # paste, Enter, no echo
```

If a token is ever pasted in the clear, revoke it immediately.

## Install mcp-publisher

Fedora / no Homebrew — `~/.local/bin` is already on PATH, no sudo needed:

```bash
curl -L "https://github.com/modelcontextprotocol/registry/releases/latest/download/mcp-publisher_linux_amd64.tar.gz" \
  | tar xz -C ~/.local/bin mcp-publisher
chmod +x ~/.local/bin/mcp-publisher
hash -r          # zsh caches PATH lookups
mcp-publisher --help
```

macOS: `brew install mcp-publisher`.

---

## Step 1: TestPyPI dry run

TestPyPI is a separate instance: separate account, token, and namespace. Same
upload mechanics. Worth doing because a PyPI version can never be reused or
reclaimed once uploaded, even if deleted.

Token: <https://test.pypi.org/manage/account/token/>

```bash
sed -i 's/^version = "0.1.0"/version = "0.1.0.dev1"/' pyproject.toml
sed -i 's/"0.1.0"/"0.1.0.dev1"/g' server.json
uv run pytest -q

rm -rf dist && uv build
uv tool run --from twine twine check dist/*

export TWINE_USERNAME=__token__
read -rs TWINE_PASSWORD && export TWINE_PASSWORD
uv tool run --from twine twine upload --repository-url https://test.pypi.org/legacy/ dist/*
```

Verify the published metadata — this is the real check, not the rendered page:

```bash
curl -s https://test.pypi.org/pypi/mcp-server-abuseipdb/json | python3 -c "
import json,sys
d=json.load(sys.stdin)['info']
print('version:', d['version'])
print('MARKER PRESENT:', 'mcp-name: io.github.abuseipdb/abuseipdb-mcp' in (d.get('description') or ''))
print('requires_dist:', d.get('requires_dist'))
"
```

`MARKER PRESENT` must be `True`, and `requires_dist` must show `mcp>=2,<3`.

Install it back out. `--extra-index-url` is mandatory — TestPyPI has no copy of
`mcp`, so resolution fails without it:

```bash
rm -rf /tmp/tp && /usr/bin/python3 -m venv /tmp/tp
/tmp/tp/bin/pip install -q \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  mcp-server-abuseipdb==0.1.0.dev1

/tmp/tp/bin/pip list | grep -i '^mcp '     # must be 2.x
/tmp/tp/bin/python -c "from abuseipdb_mcp.server import create_server; create_server(); print('import OK')"
```

Use an explicit `/usr/bin/python3` if pyenv shims are on PATH.

### Why the `mcp>=2,<3` check matters

The server imports `mcp.server.MCPServer`, which exists only in `mcp` 2.x —
`mcp 2.0` removed the old `mcp.server.fastmcp` module. `uv.lock` pins a working
version for developers but does **not** constrain end users, so a range that
drifts below 2.0 (or above 3.0, when the next major lands) ships a wheel that
raises `ModuleNotFoundError` on first import while every test and CI job stays
green. The clean-venv install above is the only check that catches it. CI job
`package` automates the same thing.

## Step 2: Client smoke test

Clients cannot easily reach TestPyPI, so point them at the venv binary directly.

Against production:

```bash
claude mcp add abuseipdb-test \
  --env ABUSEIPDB_API_KEY=your_real_key \
  -- /tmp/tp/bin/abuseipdb-mcp
```

Against a local `abuseipdb-v2` backend — note `/api/v2/`, and
`ALLOW_PRIVATE` is required or lab IPs are rejected before any request is made:

```bash
claude mcp add abuseipdb-local \
  --env ABUSEIPDB_API_KEY=your_80_char_local_key \
  --env ABUSEIPDB_API_BASE_URL=http://api.abuseipdb.localhost/api/v2/ \
  --env ABUSEIPDB_ALLOW_PRIVATE=true \
  -- /tmp/tp/bin/abuseipdb-mcp
```

If `api.abuseipdb.localhost` does not resolve, add
`127.0.0.1 api.abuseipdb.localhost` to `/etc/hosts`. A `NOT_FOUND` with
`http_status: 404` means the base URL path is wrong, not that the server is
broken — probe routes with:

```bash
curl -s -o /dev/null -w "%{http_code}\n" \
  "http://api.abuseipdb.localhost/api/v2/check?ipAddress=8.8.8.8"
# 401 = correct route, key rejected.  404 = wrong path.
```

In a new session: `/mcp` to confirm connection, then ask the model to check
`118.25.6.39` (production) or `192.168.1.50` (local). Clean up with
`claude mcp remove abuseipdb-test` / `abuseipdb-local`.

Codex — append to `~/.codex/config.toml`, using a name that does not collide
with an existing block:

```toml
[mcp_servers.abuseipdb_test]
command = "/tmp/tp/bin/abuseipdb-mcp"

[mcp_servers.abuseipdb_test.env]
ABUSEIPDB_API_KEY = "your_real_key"
```

Restart Codex, confirm `check_ip` and `bulk_check` appear, run the same query,
then delete the block.

To drive the protocol without a client at all:

```bash
/tmp/tp/bin/python - <<'PY'
import os, anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

p = StdioServerParameters(
    command="/tmp/tp/bin/abuseipdb-mcp", args=[],
    env={**os.environ, "ABUSEIPDB_API_KEY": "your_key"},
)

async def main():
    async with stdio_client(p) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            print("handshake OK")
            res = await s.call_tool("check_ip", {"ip": "118.25.6.39"})
            print(res.content[0].text[:400])

anyio.run(main)
PY
```

## Step 3: PyPI

Revert the dry-run version first, and confirm it:

```bash
sed -i 's/^version = "0.1.0.dev1"/version = "0.1.0"/' pyproject.toml
sed -i 's/"0.1.0.dev1"/"0.1.0"/g' server.json
grep '^version' pyproject.toml && grep '"version"' server.json
```

Token: <https://pypi.org/manage/account/token/>

```bash
uv sync && uv run ruff check . && uv run pytest
rm -rf dist && uv build
uv tool run --from twine twine check dist/*

export TWINE_USERNAME=__token__
read -rs TWINE_PASSWORD && export TWINE_PASSWORD
uv tool run --from twine twine upload dist/*
```

Verify, then smoke test the path real users take:

```bash
curl -s https://pypi.org/pypi/mcp-server-abuseipdb/json | python3 -c "
import json,sys
d=json.load(sys.stdin)['info']
print('version:', d['version'])
print('MARKER PRESENT:', 'mcp-name: io.github.abuseipdb/abuseipdb-mcp' in (d.get('description') or ''))
print('requires_dist:', d.get('requires_dist'))
"

ABUSEIPDB_API_KEY=your_real_key uvx mcp-server-abuseipdb
```

A silent hang is correct — stdio servers wait on stdin. Ctrl-C out.

**Do not continue unless `MARKER PRESENT: True`.** The registry reads that
string from pypi.org and rejects the publish without it.

## Step 4: MCP Registry

```bash
mcp-publisher validate      # schema check, no auth required
mcp-publisher login github  # device code; account must act for the AbuseIPDB org
mcp-publisher publish       # run from the repo root; reads ./server.json
```

Confirm:

```bash
curl "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.abuseipdb/abuseipdb-mcp"
```

## Step 5: Tag

```bash
git add -A && git commit -m "release: 0.1.0"
git push
git tag v0.1.0 && git push origin v0.1.0
```

Create the GitHub release using the `CHANGELOG.md` section as the body.

---

## Adding Docker (0.1.1+)

0.1.0 ships PyPI-only. The `Dockerfile` label, the CI `docker` job,
`examples/mcp/docker.json`, and
`test_version.py::test_dockerfile_carries_oci_ownership_label` are already in
place and correct — only the published image and the `server.json` entry are
missing.

To ship it:

1. Create the `abuseipdb` Docker Hub org and the `abuseipdb-mcp` repository.
2. Bump to 0.1.1. Do not re-publish an existing registry version.
3. Add back to `server.json` `packages[]`:

```json
{
  "registryType": "oci",
  "identifier": "docker.io/abuseipdb/abuseipdb-mcp:0.1.1",
  "transport": { "type": "stdio" },
  "environmentVariables": [
    {
      "name": "ABUSEIPDB_API_KEY",
      "description": "AbuseIPDB API key from https://www.abuseipdb.com/account/api",
      "isRequired": true,
      "isSecret": true
    }
  ]
}
```

OCI entries carry the version in the identifier tag — there is no `version`
field. There is also no top-level `containers` key in the schema; containers
are just another `packages[]` entry.

4. Restore the matching guard test:

```python
def test_oci_image_tag_matches_pyproject_version() -> None:
    """OCI packages carry the version in the identifier tag, not a `version` field."""
    identifier = _package("oci")["identifier"]
    assert identifier.endswith(f":{_pyproject()['version']}"), identifier
```

5. Build multi-arch — an amd64-only image is broken or emulated on Apple
   Silicon, which is a large share of client machines:

```bash
docker login
docker buildx build --platform linux/amd64,linux/arm64 \
  -t abuseipdb/abuseipdb-mcp:0.1.1 \
  -t abuseipdb/abuseipdb-mcp:latest \
  --push .

docker pull abuseipdb/abuseipdb-mcp:0.1.1
docker inspect -f '{{ index .Config.Labels "io.modelcontextprotocol.server.name" }}' \
  abuseipdb/abuseipdb-mcp:0.1.1
# must print: io.github.abuseipdb/abuseipdb-mcp
```

6. Publish PyPI 0.1.1, then `mcp-publisher publish`.

`Dockerfile` copies `LICENSE` because `license-files` in `pyproject.toml`
requires it; removing that COPY breaks the image build.

---

## Troubleshooting

| Symptom | Cause |
|---|---|
| `Registry validation failed for package` | `mcp-name` missing from the PyPI long description, or the OCI label missing/mismatched |
| `You do not have permission to publish this server` | authenticated GitHub account cannot act for the `AbuseIPDB` org |
| `Invalid or expired Registry JWT token` | re-run `mcp-publisher login github` |
| `ModuleNotFoundError: mcp.server` / `cannot import name 'MCPServer'` after install | `mcp` resolved below 2.0 — the `>=2` floor is missing from the uploaded artifact |
| `twine upload: error: the following arguments are required: dist` | stray whitespace after a `\` line continuation split the command |
| `NOT_FOUND` / 404 from a local backend | wrong `ABUSEIPDB_API_BASE_URL` path; the local backend serves `/api/v2/` |
| Version already exists on upload | PyPI versions are permanent and unreusable; bump and re-cut |

## Known issues

- `serverInfo.version` in the handshake reports an empty/SDK-derived version,
  not this package's version. `MCPServer` accepts a `version` argument, so this
  is now wirable without dropping to the low-level API — left unset here to keep
  the SDK migration narrow. Cosmetic; some client UIs display it.
- `@modelcontextprotocol/conformance` cannot test this server — its `server`
  subcommand only accepts `--url` (HTTP). Protocol coverage for stdio comes from
  `tests/test_stdio_protocol.py` instead.
