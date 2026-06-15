# V2 Plan: `report_ip` + `bulk_check` (package version 0.2.0)

Prerequisite: complete `docs/architecture-improvements.md` first. This doc is
self-contained; an agent should be able to implement V2 from this file plus the
existing source.

## Scope

In:

- `report_ip` tool (write, gated by `ABUSEIPDB_ENABLE_WRITE_TOOLS=true`).
- `bulk_check` tool (read). Internally loops single `/check` calls. The real
  AbuseIPDB `/bulk-check` endpoint does NOT behave as needed today, so do not
  call it — but the user-facing contract must already look like a true bulk
  check so a later backend swap is invisible.

Out (V3+): reporting from bulk results, `get_blacklist`, table/email output
formatting, hosted HTTP transport, the real `/bulk-check`/`/bulk-report`
endpoints.

## Tool 1: `report_ip`

AbuseIPDB API: `POST /api/v2/report`, form fields `ip`, `categories`
(comma-separated category IDs), optional `comment`, optional `timestamp`
(ISO 8601). Success: 200 with `data: {ipAddress, abuseConfidenceScore}`.
Notable errors: 422 (validation, incl. reporting your own IP or an IP reported
by you within the last 15 minutes), 429.

Signature:

```text
report_ip(ip: str, categories: list[int], comment: str = "", timestamp: str | None = None) -> dict
```

Implementation:

- `tools/report.py` with `register(mcp)`; `server.py` registers it ONLY when
  `get_settings().enable_write_tools` is true. When disabled the tool must not
  appear in `tools/list` at all (cleanest client UX).
- Client: `AbuseIPDBClient.report_ip(...)` using the shared `_request("POST",
  "report", data=...)` path.
- Validation (in `models.py`, same style as `validate_ip`):
  - categories: non-empty, each int 1-23, dedupe, reject bool. Keep a
    `CATEGORIES` map (id -> name) so the tool description can list them;
    the description is how the LLM picks correct categories.
  - comment: optional; strip; cap at 1024 chars; redact nothing server-side but
    document that comments are public and must not contain secrets/PII. (The
    API itself truncates long comments; cap defensively anyway.)
  - timestamp: if provided, must parse as ISO 8601; pass through unchanged.
  - ip: reuse `validate_ip` (private IPs rejected as today).
- Response normalization: `{"ipAddress", "abuseConfidenceScore", "source":
  "abuseipdb", "message": "Reported <ip> for categories [...]"}`.
- Tool description must say: "Submits a public abuse report to AbuseIPDB. This
  is a write action and cannot be undone. Only report IPs you have evidence
  attacked or abused your systems."
- Tool annotations (required; follow the `tools/check.py` pattern):
  `ToolAnnotations(title="Report IP", readOnlyHint=False, destructiveHint=True,
  idempotentHint=False, openWorldHint=True)`. Clients use these to force
  confirmation prompts on write tools. All parameters get
  `Annotated[..., Field(description=...)]` schema descriptions.

Tests (`tests/test_report_ip.py`):

- disabled flag -> tool not registered (inspect `mcp._tool_manager` or
  `tools/list` via FastMCP test API).
- enabled + success (respx mock of POST /report).
- invalid category, empty categories, bad timestamp -> `INVALID_PARAMETER`.
- 422 and 429 mapped to existing error codes.

## Tool 2: `bulk_check`

User story: user pastes a list of IPs or points the LLM at a log file; the LLM
extracts candidate IPs (that extraction is the LLM's job, not this tool's) and
calls `bulk_check` with the list; the tool returns per-IP results plus a
summary the LLM can render as a checklist, exactly like single `check_ip` but
N times.

Signature:

```text
bulk_check(ips: list[str], max_age_in_days: int = 30) -> dict
```

(No `verbose` flag: bulk responses must stay compact for context windows;
verbose per-report detail is what single `check_ip` is for.)

Annotations: same read-only set as `check_ip` (`readOnlyHint=True`,
`idempotentHint=True`, `openWorldHint=True`); `Field` descriptions on both
parameters.

Behavior:

- Cap: max 100 IPs per call. >100 -> `INVALID_PARAMETER` telling the model to
  chunk. Rationale: free tier is 1,000 checks/day; one tool call should not be
  able to silently burn the whole quota.
- Normalize + dedupe IPs first (preserve input order). Invalid entries do NOT
  abort the batch; they appear as per-item errors.
- Sequential loop over `client.check_ip(ip, max_age_in_days=days,
  verbose=False)`. No concurrency in this version (simple, rate-limit
  friendly); revisit only if real users complain about latency.
- Rate-limit short-circuit: on the first `RATE_LIMITED` error, stop the loop,
  mark remaining IPs as `{"ok": false, "error": {code: "SKIPPED_RATE_LIMITED",
  ...}}`, and set a top-level note. Never hammer a 429.

Result shape (stable contract — V3 and the future real bulk endpoint must keep
producing exactly this):

```json
{
  "summary": {
    "checked": 12,
    "failed": 1,
    "skipped": 0,
    "high": 3, "moderate": 2, "low": 7,
    "maxAgeInDays": 30
  },
  "results": [
    {"ip": "1.2.3.4", "ok": true,  "result": { ...normalize_check_response dict... }},
    {"ip": "bad-input", "ok": false, "error": { ...errors.to_dict() shape... }}
  ],
  "source": "abuseipdb",
  "message": "Checked 12 IPs: 3 high risk, 2 moderate, 7 low. 1 input invalid."
}
```

Backend-swap seam: the tool builds this shape from a
`list[tuple[ip, result_or_error]]`. When AbuseIPDB fixes `/bulk-check`, add
`AbuseIPDBClient.bulk_check(ips, ...)` returning the same tuples and switch one
call site inside `tools/bulk.py`. Nothing else changes.

Tests (`tests/test_bulk_check.py`):

- mixed valid/invalid input -> partial results, correct summary counts.
- duplicate IPs deduped.
- >100 IPs rejected.
- 429 mid-batch -> remaining marked skipped, loop stops (assert request count).
- all-success path with 2-3 fixture responses.

## Docs & release

- README: add both tools to Available Tools; expand Safety for write gating;
  move `report_ip`/`bulk_check` out of Roadmap.
- `.env.example`: `ABUSEIPDB_ENABLE_WRITE_TOOLS=false` with warning comment.
- CHANGELOG `0.2.0`; bump `pyproject.toml` and `server.json` versions together.
- Verify in MCP Inspector + Cursor: flag off -> 2 tools (`check_ip`,
  `bulk_check`); flag on -> 3 tools.

## Acceptance

- [ ] All existing V1 tests still pass unmodified.
- [ ] `report_ip` invisible unless `ABUSEIPDB_ENABLE_WRITE_TOOLS=true`.
- [ ] `bulk_check` of a 5-IP list returns the documented shape against the real
      API with a key set.
- [ ] One invalid IP in a batch does not fail the batch.
- [ ] No new dependency added.
- [ ] ruff clean, pytest green.
