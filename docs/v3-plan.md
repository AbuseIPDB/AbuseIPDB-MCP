# V3 Plan: bulk triage -> report workflow (package version 0.3.0)

Prerequisite: V2 shipped (`docs/v2-plan.md`). Self-contained; implementable
from this file plus the source.

## Goal

Close the loop: user gives logs/IP list -> `bulk_check` finds the bad ones ->
the bad ones get reported to AbuseIPDB. "Bulk report" as a USER EXPERIENCE,
built on the single `/report` endpoint under the hood, because the real
`/bulk-report` endpoint (CSV upload) does not behave as needed today.

## Design decision: no new mega-tool

Do NOT build a single `bulk_check_and_report` tool that checks and reports in
one call. Reasons:

- Reporting is irreversible and public; the human must see the candidate list
  before anything is submitted. The natural MCP checkpoint is "tool call
  boundary": the LLM shows `bulk_check` results, the user says "report these",
  the LLM calls the report tool with an explicit list.
- Categories are per-incident evidence, not derivable from a reputation score.
  The LLM (with the log context) picks categories; a score-threshold auto-report
  would file junk reports and damage AbuseIPDB data quality.

So V3 adds exactly one tool:

```text
bulk_report(reports: list[dict], comment_default: str = "") -> dict
```

where each item is `{"ip": str, "categories": list[int], "comment": str?,
"timestamp": str?}`.

## `bulk_report` behavior

- Gated by the same `ABUSEIPDB_ENABLE_WRITE_TOOLS` flag as `report_ip`
  (registered in `tools/report.py` or `tools/bulk.py` — keep report-family
  tools together in one module; choose whichever produces less duplication).
- Cap: max 50 items per call.
- Per-item validation identical to `report_ip` (reuse the exact same
  validators — zero duplicated validation logic).
- Sequential loop over `client.report_ip(...)`. Same per-item result contract
  as `bulk_check`:

```json
{
  "summary": {"reported": 8, "failed": 1, "skipped": 0},
  "results": [
    {"ip": "1.2.3.4", "ok": true,  "result": {"ipAddress": "...", "abuseConfidenceScore": 55}},
    {"ip": "5.6.7.8", "ok": false, "error": {"code": "VALIDATION_ERROR", "message": "..."}}
  ],
  "source": "abuseipdb",
  "message": "Reported 8 IPs, 1 failed."
}
```

- Per-item failures (e.g. 422 "already reported in last 15 minutes") do not
  abort the batch. `RATE_LIMITED` short-circuits exactly like `bulk_check`.
- Tool description must instruct the model: "Only call this after showing the
  user which IPs will be reported and getting confirmation. Reports are public
  and cannot be undone."
- Annotations: `ToolAnnotations(title="Bulk Report IPs", readOnlyHint=False,
  destructiveHint=True, idempotentHint=False, openWorldHint=True)`; `Field`
  descriptions on all parameters (same pattern as `tools/check.py`).

## Backend-swap seam (future real bulk endpoints)

Same pattern as `bulk_check`: `tools/` builds the response from per-item
`(input, result_or_error)` pairs. If AbuseIPDB later fixes `/bulk-report`
(CSV) or `/bulk-check`, implement `AbuseIPDBClient.bulk_report(...)` /
`bulk_check(...)` returning those pairs and swap one call inside the tool.
Tool schemas, result shapes, and tests above the client stay untouched. This
seam is the whole reason V2 fixed the result contracts early.

## Optional (only if time permits, otherwise V4): output formatting

Future need: "display nicely as table / easy copy key-value for emails."
Default stance: the structured JSON already lets the client LLM render
markdown tables on request, so DO NOT add formatting parameters yet. If product
explicitly asks, the design is one optional `format: "json" | "markdown"`
parameter on the bulk tools that adds a pre-rendered `markdown` string field —
never replaces the JSON. Do not build until asked (YAGNI).

## Tests

- `bulk_report` hidden when write flag off.
- Mixed success/422 batch -> correct summary, batch continues.
- 429 mid-batch -> short-circuit, remaining skipped.
- Validation reuse: invalid category in item 3 -> item 3 fails, others proceed.
- Cap >50 rejected.

## Docs & release

- README: document the triage workflow end-to-end (logs -> bulk_check ->
  human confirms -> bulk_report) with an example transcript.
- CHANGELOG `0.3.0`; bump `pyproject.toml` + `server.json`.
- Update registry/directory listings per
  `docs/distribution-indexing-plan.md` release checklist.

## Acceptance

- [ ] Full workflow demoed in one real client: paste auth log excerpt, get
      checklist, confirm, reports filed, results summarized.
- [ ] No validation logic duplicated between `report_ip` and `bulk_report`.
- [ ] Write tools still completely hidden when flag is off.
- [ ] ruff clean, pytest green, V1/V2 tests unmodified.
