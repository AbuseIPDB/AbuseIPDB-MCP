# AbuseIPDB MCP TODO

This file is the durable project checklist. If work pauses, resumes in another
tool, or moves between Codex/Copilot/human contributors, start here.

## Plan Documents (read in this order when picking up work)

1. `docs/architecture-improvements.md` — pre-V2 refactor; do this first.
2. `docs/v2-plan.md` — `report_ip` + `bulk_check` (0.2.0).
3. `docs/v3-plan.md` — `bulk_report` triage workflow (0.3.0).
4. `docs/distribution-indexing-plan.md` — publishing, registries, one-click
   installs (run alongside releases).

## Branch Strategy

- `main`: stable default branch. Only merge reviewed work here.
- `codex/project-plan`: planning docs, roadmap, and repo setup decisions.
- `codex/v1-check-ip`: first implementation branch for the Python MCP server and
  `check_ip` tool.
- `codex/report-ip`: later branch for guarded write/report tooling.
- `codex/bulk-and-blacklist`: later branch for `bulk_check` and `get_blacklist`.

Use pull requests to merge feature branches into `main`. Do not commit directly
to `main` once the project starts accumulating real implementation work.

## Phase 0: Project Planning

- [x] Rename GitHub repo display name to `AbuseIPDB-MCP`.
- [x] Keep Python/module/package names lowercase: `abuseipdb-mcp` and
  `abuseipdb_mcp`.
- [x] Create implementation plan (now `docs/archive/implementation-plan.md`;
  superseded by `docs/architecture-improvements.md` + `docs/v2-plan.md`).
- [x] Create Codex/Copilot implementation prompt (now
  `docs/archive/cursor-implementation-prompt.md`; spent).
- [x] Create distribution/indexing plan in
  `docs/distribution-indexing-plan.md`.
- [x] Create testing/validation plan (now
  `docs/archive/testing-validation-plan.md`; superseded by CI + per-plan
  acceptance criteria).
- [x] Create client compatibility plan in
  `docs/client-compatibility-plan.md`.
- [ ] Decide final public repo home: official GitHub repo as primary, Bitbucket
  mirror/internal project if needed.
- [x] Decide license: MIT.
- [ ] Decide issue/project tracker: GitHub Projects, Bitbucket board, Jira, or a
  linked hybrid.
- [ ] Add branch protection rules for `main`.

## Phase 1: V1 Local Read-Only MCP

Done — implemented on `improve/v1-check-ip` (check_ip, validation, structured
errors, tests, Dockerfile, `.env.example`, `server.json` draft, client docs).
Remaining V1 odds and ends:

- [ ] Check official MCP conformance support and run it if compatible with STDIO.
- [ ] Verify remaining clients in `docs/client-compatibility-plan.md` matrix
  (Claude Desktop/Code verified-in-practice, Windsurf, Goose, Cline).

## Phase 1.5: Architecture Refactor (before any new tool)

See `docs/architecture-improvements.md` for full detail and acceptance.

- [x] Generic `_request` layer in `abuseipdb_client.py`.
- [x] `tools/` package with per-module `register(mcp)`.
- [x] `Settings.enable_write_tools` (README already documents the flag).
- [x] Remove unused direct `pydantic` dependency.
- [x] Close httpx client on shutdown.
- [x] CI workflow (ruff + pytest).
- [ ] Re-verify in Cursor before merge.

## Phase 2: V2 = `report_ip` + `bulk_check` (0.2.0)

See `docs/v2-plan.md`.

- [ ] `report_ip` behind `ABUSEIPDB_ENABLE_WRITE_TOOLS`, hidden when disabled.
- [ ] Category 1-23 validation with id->name map in tool description.
- [ ] `bulk_check` looping single `/check` (real bulk endpoint unusable today);
  stable per-item result contract; 100-IP cap; 429 short-circuit.
- [ ] Tests for both; V1 tests unchanged.

## Phase 3: V3 = bulk triage -> `bulk_report` (0.3.0)

See `docs/v3-plan.md`.

- [ ] `bulk_report` over single `/report` endpoint, write-gated, 50-item cap.
- [ ] Per-item errors never abort batch; 429 short-circuit.
- [ ] Client-method seam kept so real `/bulk-check`/`/bulk-report` endpoints
  can be swapped in later without touching tool layer.
- [ ] `get_blacklist`, cache/rate-limit UX, takedown/tracked-ranges: only with
  approved endpoints (unchanged from before).

## Phase 4: Official Distribution

See `docs/distribution-indexing-plan.md` (now includes verified
registry/one-click mechanics as of June 2026).

- [ ] Add `mcp-name:` ownership string to README; OCI label to Dockerfile.
- [ ] Publish package to PyPI (trusted publishing from Actions).
- [ ] Publish Docker image.
- [ ] Publish to official MCP Registry via `mcp-publisher` (auto in release CI).
- [ ] Add "Add to Cursor" / "Install in VS Code" badges to README.
- [ ] `.mcpb` bundle for Claude Desktop one-click local install.
- [ ] Submit to Docker MCP Catalog if desired.
- [ ] Submit or verify community directories (Smithery, PulseMCP, Glama, etc.).
- [ ] Add GitHub topics and repository description.
- [ ] Add release workflow and changelog discipline.
- [ ] Hosted Streamable HTTP server (separate repo `abuseipdb-mcp-hosted`) —
  gates Claude Connectors, ChatGPT connectors, and Perplexity listings.

## Phase 5: Agent Workflows

- [ ] Add MCP prompts/resources where useful.
- [ ] Add `investigate_ip` prompt/workflow.
- [ ] Add `bulk_triage` prompt/workflow.
- [ ] Add `blacklist_snapshot` prompt/workflow.
- [ ] Add `report_from_logs` workflow only after reporting guardrails are proven.

## Resume Notes

Current branch: `improve/v1-check-ip` (V1 implemented and Cursor-verified).

Next recommended action: merge V1 to `main`, then start Phase 1.5
(`docs/architecture-improvements.md`) on a new branch before implementing
anything from `docs/v2-plan.md`.
