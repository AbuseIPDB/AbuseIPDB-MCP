# Releasing

Three artifacts ship per release, in this order. Each one is a prerequisite for
the next:

1. **PyPI** — `mcp-server-abuseipdb`
2. **Docker Hub** — `abuseipdb/abuseipdb-mcp`
3. **MCP Registry** — `io.github.abuseipdb/abuseipdb-mcp`

The MCP Registry stores metadata only. It resolves the PyPI package and the
Docker image at publish time and rejects the submission if either is missing or
fails ownership verification, so it must go last.

## Version bookkeeping

`pyproject.toml` is the single source of truth for the version. `server.json`
repeats it in two places and `__init__.py` reads it from installed distribution
metadata. `tests/test_version.py` fails if any of them drift, so bump
`pyproject.toml` and run `uv run pytest` to find the rest.

Update `CHANGELOG.md` in the same commit.

## Pre-flight

```bash
uv sync
uv run ruff check .
uv run pytest
uv build
```

`uv build` must be run after any dependency change so `uv.lock` matches.

## Step 1 (optional but recommended): TestPyPI

TestPyPI is a completely separate instance of PyPI: separate accounts, separate
API tokens, separate package namespace. The upload mechanics are identical; the
differences that actually bite are listed under "Gotchas" below.

Register at <https://test.pypi.org/account/register/>, then create an API token
at <https://test.pypi.org/manage/account/token/>.

Use a `.devN` version so you do not burn the real `0.1.0`:

```bash
# temporarily set version = "0.1.0.dev1" in pyproject.toml
uv build
uv tool run --from twine twine upload \
  --repository-url https://test.pypi.org/legacy/ \
  -u __token__ -p pypi-YOUR_TESTPYPI_TOKEN \
  dist/*
```

Verify the upload installs and runs. TestPyPI does not mirror PyPI, so
dependencies must come from the real index:

```bash
python -m venv /tmp/tp && /tmp/tp/bin/pip install \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  mcp-server-abuseipdb==0.1.0.dev1

/tmp/tp/bin/python -c "from abuseipdb_mcp.server import create_server; create_server()"
ABUSEIPDB_API_KEY=your_key /tmp/tp/bin/abuseipdb-mcp
```

Then check the rendered project page at
<https://test.pypi.org/project/mcp-server-abuseipdb/> and confirm the README
renders and contains the `mcp-name:` marker in the page source.

Revert the version to `0.1.0` before continuing.

### Gotchas

- **Versions are permanent.** You cannot re-upload a version that already
  exists, or reuse it after deleting it — on TestPyPI *or* PyPI. Iterate with
  `.dev1`, `.dev2`, … and keep `0.1.0` clean for the real release.
- **TestPyPI has no copy of your dependencies.** Installing without
  `--extra-index-url https://pypi.org/simple/` fails to resolve `mcp`.
- **The MCP Registry never reads TestPyPI.** Registry ownership verification
  runs against pypi.org only, so the `mcp-name:` marker cannot be validated
  end-to-end until step 2.
- **Names are not reserved across instances.** Claiming a name on TestPyPI does
  not claim it on PyPI, and vice versa.

## Step 2: PyPI

Create the project's API token at <https://pypi.org/manage/account/token/>, or
configure Trusted Publishing (OIDC) so no token is stored at all.

```bash
rm -rf dist && uv build
uv tool run --from twine twine check dist/*
uv tool run --from twine twine upload -u __token__ -p pypi-YOUR_TOKEN dist/*
```

Confirm the published page shows the license, the classifiers, and the README —
and that the README contains `mcp-name: io.github.abuseipdb/abuseipdb-mcp`.
The MCP Registry reads that string out of the PyPI long description; if it is
missing, step 4 fails.

Smoke test what users will actually run:

```bash
ABUSEIPDB_API_KEY=your_key uvx mcp-server-abuseipdb
```

## Step 3: Docker Hub

Requires the `abuseipdb` Docker Hub organization and an `abuseipdb-mcp`
repository within it.

```bash
docker login
docker buildx build --platform linux/amd64,linux/arm64 \
  -t abuseipdb/abuseipdb-mcp:0.1.0 \
  -t abuseipdb/abuseipdb-mcp:latest \
  --push .
```

Build multi-arch — a large share of client machines are arm64 (Apple Silicon),
and an amd64-only image runs under emulation or not at all.

Verify the ownership label survived the push:

```bash
docker pull abuseipdb/abuseipdb-mcp:0.1.0
docker inspect -f \
  '{{ index .Config.Labels "io.modelcontextprotocol.server.name" }}' \
  abuseipdb/abuseipdb-mcp:0.1.0
# must print: io.github.abuseipdb/abuseipdb-mcp
```

## Step 4: MCP Registry

```bash
brew install mcp-publisher    # or download from the registry releases page
mcp-publisher login github    # device-code flow; account needs AbuseIPDB org access
mcp-publisher publish
```

The `io.github.abuseipdb/*` namespace is authorized by GitHub identity. Publish
fails with "You do not have permission to publish this server" if the
authenticated account cannot act for the `AbuseIPDB` organization.

Confirm:

```bash
curl "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.abuseipdb/abuseipdb-mcp"
```

## Step 5: Tag and release notes

```bash
git tag v0.1.0
git push origin v0.1.0
```

Create the GitHub release with the `CHANGELOG.md` section as the body.

## Post-release client check

Install from the published artifacts (not the checkout) and confirm the tools
list in each client: Claude Code, Claude Desktop, Cursor, VS Code Copilot,
Codex CLI, Codex desktop. Configs are in `examples/mcp/`.

## Known issues

- `serverInfo.version` in the initialize response reports the MCP SDK version,
  not this package's version. `FastMCP` in the 1.x SDK exposes no `version`
  parameter, so there is no clean fix without dropping to the low-level server
  API. Cosmetic; some client UIs display it.
