# Architecture Improvements (pre-V2 refactor)

Audience: any agent or human picking this repo up cold. Read `src/abuseipdb_mcp/`
first (5 small modules). This doc lists the refactors needed so `report_ip`,
`bulk_check`, and later `bulk_report` can be added without touching unrelated
code. Do these BEFORE starting `docs/v2-plan.md`.

Ground rules (same as the AbuseIPDB main repo conventions):

- No speculative generality (YAGNI). Only build what V2/V3 actually call.
- No duplicated request/error-mapping logic. One code path per concern.
- Strong typing everywhere; ruff must stay clean (`uv run ruff check .`).
- Tests must pass without a real API key (`uv run pytest`).
- stdout is MCP-only; logs to stderr. Never log or return the API key.

## Current state (V1, accurate as of this commit)

- `server.py`: FastMCP app + `check_ip` tool + module-global `_client`/`_settings`.
- `abuseipdb_client.py`: httpx client, but `check_ip` and `_parse_check_response`
  are endpoint-specific; error mapping (`_map_http_status`) is already generic.
- `models.py`: validation helpers + `normalize_check_response` (plain dicts).
- `errors.py`: structured error codes + `to_dict()` payloads. Good as-is.
- `settings.py`: env-backed frozen dataclass. Good base.

## Improvement list (ordered, each independently committable)

### 1. Generic HTTP request layer in the client (highest value)

Problem: timeout/network handling and response parsing live inside `check_ip`.
Adding `/report` would mean copy-pasting the try/except and status mapping.

Change in `abuseipdb_client.py`:

- Extract a private `_request(method, path, *, params=None, data=None) -> dict`
  that owns: auth header, timeout/network exception mapping, JSON decode,
  non-200 -> `_map_http_status` (already exists, reuse it), and the
  `body["data"]` shape check.
- `check_ip()` becomes: build params -> `self._request("GET", "check", ...)` ->
  `normalize_check_response(...)`.
- New endpoints then add one ~10-line public method each.

Note: AbuseIPDB `/report` returns 200 with `data` containing `ipAddress` and
`abuseConfidenceScore`; same envelope as `/check`, so `_request` covers both.

### 2. Tools package + explicit registration

Problem: all tools defined in `server.py` will not scale and makes write-tool
gating awkward.

Change:

- Create `src/abuseipdb_mcp/tools/` with one module per tool family:
  `check.py` (move `check_ip` body), later `report.py`, `bulk.py`.
- Each module exposes `register(mcp: FastMCP) -> None`.
- `server.py` keeps the FastMCP instance, settings/client accessors, and calls
  `check.register(mcp)` etc. Write-tool modules are registered only when
  `settings.enable_write_tools` is true (flag added in item 3).
- Do NOT create empty placeholder modules. Add `report.py`/`bulk.py` only when
  implementing V2.

### 3. Settings: add `enable_write_tools`, fix README mismatch

Problem: README's Safety section already claims
`ABUSEIPDB_ENABLE_WRITE_TOOLS=true` gates write tools, but the flag does not
exist in `settings.py`. Docs and code must not disagree.

Change:

- Add `enable_write_tools: bool` to `Settings`, read via the existing
  `_env_bool("ABUSEIPDB_ENABLE_WRITE_TOOLS")`.
- Add to `.env.example` with a comment that default is false.
- Until `report_ip` ships the flag simply has no registered consumers; that is
  acceptable because the README already documents the contract.

### 4. Dependency hygiene: pydantic

Problem: `pydantic` was in `pyproject.toml` dependencies but never imported.

Resolution (revised during implementation): `pydantic` stays a direct
dependency because `tools/check.py` now imports `pydantic.Field` for
parameter schema descriptions/constraints — the FastMCP-recommended pattern
(`Annotated[str, Field(description=...)]`). Rule going forward: every direct
import must be a declared dependency; no declared dependency without an
import. Plain-dict result normalizers stay (no pydantic result models until
structured output schemas become a real requirement).

### 5. Client lifecycle

Problem: module-global `_client` never closes the httpx client; tests poke
globals directly.

Change (small, do not over-engineer):

- Keep the lazy singleton (STDIO server = one process, one client; fine), but
  close it via FastMCP lifespan or `atexit` so connections do not leak.
- Keep the test reset fixture; it already works.

### 6. Bulk-readiness seams (design only, no code until V2)

So that `bulk_check` (V2) and a future switch to the real `/bulk-check` /
`/bulk-report` endpoints stay cheap:

- The tool layer (`tools/bulk.py`) must depend only on client METHOD SIGNATURES
  (`client.check_ip(ip, ...)`, later `client.report_ip(...)`), never on HTTP
  details. Swapping loop-over-`/check` for a real `/bulk-check` call later means
  changing only the client method body, not the tool, not the result shape.
- Bulk results need a stable per-item shape from day one:
  `{"ip": ..., "ok": bool, "result": <check dict> | None, "error": <error dict> | None}`
  plus a top-level summary. Per-item failures must not abort the batch
  (except rate-limit exhaustion; see v2 plan).

### 7. Test layout mirrors source

- Keep `tests/test_models.py`, `tests/test_client.py`.
- Split server tests per tool as tools split: `tests/test_check_ip.py`,
  later `tests/test_report_ip.py`, `tests/test_bulk_check.py`.
- Fixtures: one JSON file per endpoint response in `tests/fixtures/`.

### 8. CI (needed before publishing, cheap now)

- Add `.github/workflows/ci.yml`: `uv sync` -> `uv run ruff check .` ->
  `uv run pytest` on 3.11/3.12/3.13. (A `copilot/setup-ci-cd-actions` remote
  branch exists; check it before writing from scratch.)
- Release workflow (PyPI trusted publishing + mcp-publisher) is specced in
  `docs/distribution-indexing-plan.md`, not here.

## Acceptance for this refactor

- [x] `uv run pytest` green (19 passed), `uv run ruff check .` clean.
- [x] `check_ip` behavior byte-identical (assertions unchanged and passing).
- [x] `abuseipdb_client.py` has a single `_request` path; no per-endpoint
      exception handling duplication.
- [x] `tools/check.py` exists; `server.py` contains no tool bodies.
- [x] `Settings.enable_write_tools` exists and defaults to false.
- [x] `pydantic` is a real direct dependency (used for `Field` param schemas).
- [x] `check_ip` publishes tool annotations (`readOnlyHint` etc.) and
      per-parameter descriptions — verified in `tools/list` output.
- [x] Raw STDIO JSON-RPC smoke test: initialize + tools/list return correct
      server info and `check_ip` schema.
- [ ] Re-verify in a real client (Cursor) before merging.

Status: implemented June 10, 2026. Items 1-5, 7, 8 done. Item 6 is design-only
(applies when V2 builds `tools/bulk.py`).
