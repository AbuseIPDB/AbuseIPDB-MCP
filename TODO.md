# AbuseIPDB MCP TODO

This file is the durable project checklist. If work pauses, resumes in another
tool, or moves between Codex/Copilot/human contributors, start here.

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
- [x] Create implementation plan in `docs/implementation-plan.md`.
- [x] Create Codex/Copilot implementation prompt in
  `docs/cursor-implementation-prompt.md`.
- [x] Create distribution/indexing plan in
  `docs/distribution-indexing-plan.md`.
- [x] Create testing/validation plan in `docs/testing-validation-plan.md`.
- [x] Create client compatibility plan in
  `docs/client-compatibility-plan.md`.
- [ ] Decide final public repo home: official GitHub repo as primary, Bitbucket
  mirror/internal project if needed.
- [x] Decide license: MIT.
- [ ] Decide issue/project tracker: GitHub Projects, Bitbucket board, Jira, or a
  linked hybrid.
- [ ] Add branch protection rules for `main`.

## Phase 1: V1 Local Read-Only MCP

- [ ] Create Python `src/` package layout.
- [ ] Add `pyproject.toml` with package metadata and console entry point.
- [ ] Add settings loader for `ABUSEIPDB_API_KEY`.
- [ ] Add AbuseIPDB API client using `httpx`.
- [ ] Add IP and parameter validation.
- [ ] Implement MCP server with official Python SDK / FastMCP.
- [ ] Implement `check_ip`.
- [ ] Normalize response fields and risk tier.
- [ ] Add structured error handling for 401/403, 422, 429, 5xx, timeouts, and
  network errors.
- [ ] Add tests with mocked HTTP responses.
- [ ] Verify MCP protocol behavior with official MCP Inspector.
- [ ] Check official MCP conformance support and run it if compatible with STDIO.
- [ ] Add README-tested client config smoke path.
- [ ] Add `.env.example`.
- [ ] Add Dockerfile.
- [ ] Expand README with copy/paste client configs.
- [ ] Verify V1 client compatibility matrix in
  `docs/client-compatibility-plan.md`.
- [ ] Add `server.json` draft for official MCP Registry submission.

## Phase 2: First Write Tool

- [ ] Add `ABUSEIPDB_ENABLE_WRITE_TOOLS` setting, default false.
- [ ] Implement `report_ip` only when write tools are enabled.
- [ ] Validate category IDs 1-23.
- [ ] Validate/sanitize comments.
- [ ] Document write-action risk clearly.
- [ ] Add tests for disabled mode, enabled mode, API success, and API errors.

## Phase 3: Broader API Coverage

- [ ] Add `get_blacklist`.
- [ ] Add `bulk_check`.
- [ ] Add cache/rate-limit UX.
- [ ] Add reports/history API tools if supported by public or approved internal
  endpoints.
- [ ] Add `bulk_report` with strong safety guardrails.
- [ ] Add takedown helpers only if Product/Security approves an API-backed flow.
- [ ] Add tracked ranges only if there is an approved endpoint.

## Phase 4: Official Distribution

- [ ] Publish package to PyPI.
- [ ] Publish Docker image.
- [ ] Submit official MCP Registry metadata.
- [ ] Submit to Docker MCP Catalog if desired.
- [ ] Submit or verify listing on community MCP directories listed in
  `docs/distribution-indexing-plan.md`.
- [ ] Add GitHub topics and repository description.
- [ ] Add release workflow and changelog discipline.

## Phase 5: Agent Workflows

- [ ] Add MCP prompts/resources where useful.
- [ ] Add `investigate_ip` prompt/workflow.
- [ ] Add `bulk_triage` prompt/workflow.
- [ ] Add `blacklist_snapshot` prompt/workflow.
- [ ] Add `report_from_logs` workflow only after reporting guardrails are proven.

## Resume Notes

Current branch for planning work: `codex/project-plan`.

Next recommended action: commit and push the planning docs, then open a PR into
`main`. After that, create `codex/v1-check-ip` from updated `main` for the first
implementation pass.
