# AbuseIPDB MCP Distribution And Indexing Plan

The official AbuseIPDB MCP server should be discoverable everywhere users
currently find community AbuseIPDB MCP servers. This file tracks the packaging,
metadata, and registry work needed to get there.

## Goals

- Make the official server easier to find than community alternatives.
- Make installation paths obvious for both local MCP users and container users.
- Keep package names consistent across registries.
- Avoid claiming listings before they are actually submitted and accepted.
- Make each registry listing point back to the official GitHub repo.

## Naming

Use consistent names by channel:

- GitHub repository: `AbuseIPDB-MCP`
- PyPI package: `abuseipdb-mcp`
- Python module: `abuseipdb_mcp`
- Console command: `abuseipdb-mcp`
- Docker image: `abuseipdb/mcp` or `ghcr.io/abuseipdb/abuseipdb-mcp`
- MCP server display name: `AbuseIPDB`
- MCP server id/package id: `abuseipdb-mcp` or an official reverse-DNS style id
  if required by the registry

## MCP Discovery / Indexing Channels

These are the places that help users find MCP servers as MCP servers. They are
more important for discovery than PyPI.

### Official MCP Registry

Status: planned.

Purpose: canonical MCP discovery.

Special file/format:

- `server.json` at the repository root.
- Must follow the current official MCP Registry schema at submission time.
- Should point to the package/install sources such as PyPI, Docker, GitHub, or a
  remote server URL.

Tasks:

- [ ] Add valid `server.json` metadata.
- [ ] Include source repository URL, package install method, version, and
  supported transport.
- [ ] Confirm latest official schema before submission.
- [ ] Submit once V1 is installable and tested.
- [ ] Verify listing points to official AbuseIPDB-owned repo/package.

### Smithery

Status: planned.

Purpose: popular MCP marketplace/installer.

Special file/format:

- Check current Smithery requirements before submission.
- Many MCP servers use a `smithery.yaml` or Smithery-specific config, but the
  required format can change. Do not add a placeholder until requirements are
  confirmed.
- A working package install path and clear environment variables are required.

Tasks:

- [ ] Check Smithery submission/config requirements.
- [ ] Add required Smithery config only after V1 can run.
- [ ] Verify API key setup is represented as a required secret/env var.
- [ ] Verify install command launches STDIO server correctly.

### PulseMCP

Status: planned.

Purpose: broad community MCP directory/API.

Special file/format:

- Check whether PulseMCP indexes automatically from GitHub or requires manual
  submission.
- Usually depends on repo metadata, README quality, package links, and MCP
  registry/catalog metadata rather than a dedicated repo file.

Tasks:

- [ ] Check PulseMCP indexing/submission flow.
- [ ] Submit/request indexing if needed.
- [ ] Verify official repo, package, and tool list are correct.

### Glama

Why it matters: visible competitor listings appear here.

Special file/format:

- Check current Glama indexing/submission rules.
- Glama may infer tools by inspecting the MCP server and repository metadata.
- Clear README, package install, and server metadata improve listing quality.

Tasks:

- [ ] Check whether Glama auto-indexes from GitHub topics/metadata.
- [ ] Submit/request indexing if needed.
- [ ] Verify tool list and install instructions render correctly.

### Docker MCP Catalog

Status: planned.

Purpose: visibility for Docker Desktop/MCP Toolkit users.

Special file/format:

- Docker image must exist and run the MCP server correctly.
- Docker catalog metadata/submission requirements should be checked before
  adding catalog-specific files.
- `Dockerfile` and OCI labels are useful prerequisites.

Tasks:

- [ ] Confirm Docker image is published and works with STDIO.
- [ ] Prepare catalog metadata required by Docker.
- [ ] Submit through Docker's catalog contribution flow.
- [ ] Verify listing after merge/publication.

### MCP Servers / Awesome MCP Servers

Why it matters: common discovery path for MCP users.

Special file/format:

- Usually a pull request to an index/list repository.
- No repo-specific file expected, but README quality matters.

Tasks:

- [ ] Submit PR/listing after V1 release.
- [ ] Use official AbuseIPDB repo link.
- [ ] Keep description short and factual.

### Playbooks

Why it matters: competitor listings appear here.

Special file/format:

- Check submission/indexing flow.
- Likely depends on GitHub/registry metadata and README quality.

Tasks:

- [ ] Check submission/indexing flow.
- [ ] Verify official repo and package links.
- [ ] Verify feature list after each release.

### LobeHub MCP

Why it matters: competitor listings appear here.

Special file/format:

- Check current submission/indexing rules.
- May be automatic or PR-based depending on their current process.

Tasks:

- [ ] Check if listing is automatic from GitHub.
- [ ] Submit/request listing if needed.
- [ ] Verify install instructions.

### MCP Gallery

Why it matters: competitor listings appear here.

Special file/format:

- Check indexing/submission rules.
- Usually relies on GitHub repository metadata.

Tasks:

- [ ] Check indexing/submission rules.
- [ ] Verify stars/forks/metadata are attached to official repo.

### DXT / Desktop Extension Directories

Why it matters: some users install MCP servers through desktop extension-style
packages.

Special file/format:

- A DXT package requires its own manifest/package format.
- Do not add this in V1 unless desktop-extension packaging becomes a release
  goal.

Tasks:

- [ ] Decide whether to package as DXT after V1.
- [ ] Add DXT manifest only when install behavior is stable.
- [ ] Verify API key setup is clear and secure.

## Package Distribution Channels

These are where the runnable code or container is published. They support MCP
registries, but they are not MCP-specific directories by themselves.

### GitHub

Status: repo renamed to `AbuseIPDB/AbuseIPDB-MCP`.

Tasks:

- [ ] Add repository description: `Official AbuseIPDB MCP server for IP
  reputation, reporting, blacklist, and threat intelligence workflows.`
- [ ] Add topics: `mcp`, `model-context-protocol`, `abuseipdb`,
  `threat-intelligence`, `security`, `python`, `ip-reputation`, `osint`.
- [ ] Add README badges after CI/package publishing exists.
- [ ] Add `LICENSE`, `SECURITY.md`, `CHANGELOG.md`, and contribution guidance.
- [ ] Enable GitHub Issues or link clearly to the chosen tracker.
- [ ] Create GitHub Project board if GitHub is the public execution tracker.

### PyPI

Status: planned.

Purpose: Python package distribution and `uvx abuseipdb-mcp` support. PyPI does
not index MCP servers as a first-class category.

Special file/format:

- `pyproject.toml`
- Package README metadata
- Python package classifiers/keywords
- Console entry point

Tasks:

- [ ] Reserve/publish `abuseipdb-mcp`.
- [ ] Configure `pyproject.toml` metadata.
- [ ] Add console script entry point: `abuseipdb-mcp`.
- [ ] Add trusted publishing from GitHub Actions if allowed.
- [ ] Document install with `pipx`, `uvx`, and normal `pip`.

### Docker / OCI

Status: planned.

Purpose: container-based installs and Docker MCP Catalog eligibility.

Special file/format:

- `Dockerfile`
- OCI image labels
- Optional compose/example config for local testing

Tasks:

- [ ] Decide image registry: Docker Hub `abuseipdb/mcp` or GHCR
  `ghcr.io/abuseipdb/abuseipdb-mcp`.
- [ ] Add minimal Dockerfile.
- [ ] Add image labels using OCI annotations.
- [ ] Publish multi-arch image if practical.
- [ ] Document passing `ABUSEIPDB_API_KEY` as an environment variable.

### GitHub Releases

Status: planned.

Purpose: release notes, signed artifacts if needed, and stable source archives.

Special file/format:

- Git tags
- GitHub release notes
- Optional packaged artifacts/checksums

Tasks:

- [ ] Tag releases using semantic versioning.
- [ ] Attach artifacts only if useful.
- [ ] Keep release notes aligned with `CHANGELOG.md`.

## Other MCP Aggregators

Why it matters: broad search visibility.

Tasks:

- [ ] Check each aggregator after V1 release.
- [ ] Prefer automatic indexing where possible.
- [ ] Submit official listing only if the directory accepts maintained projects.

## Listing Quality Checklist

Every listing should say:

- Official AbuseIPDB MCP server.
- Local STDIO server.
- Python package.
- API key required via `ABUSEIPDB_API_KEY`.
- Read-only by default.
- Current tools by version.
- Link to GitHub repo.
- Link to AbuseIPDB API docs.
- Link to security policy.

Avoid saying:

- That write/report tools are available before they ship.
- That takedown/tracked ranges are supported before approved endpoints exist.
- That the server is endorsed by a registry unless accepted/listed there.
- That a hosted remote server exists before it is deployed.

## Release-Based Indexing Checklist

For every release:

- [ ] Update README feature list.
- [ ] Update CHANGELOG.
- [ ] Tag GitHub release.
- [ ] Publish PyPI package.
- [ ] Publish Docker image.
- [ ] Update official MCP Registry metadata if needed.
- [ ] Check Docker MCP Catalog metadata if needed.
- [ ] Spot-check Smithery, PulseMCP, Glama, Playbooks, MCP Servers, LobeHub, MCP
  Gallery, and DXT listings.
- [ ] Search for stale unofficial listings that outrank the official one and
  improve official metadata/docs if needed.

## Initial Competitor Coverage Target

Community servers currently appear across GitHub, Glama, Playbooks, LobeHub, MCP
Gallery, DXT-style directories, Docker, PyPI/uvx, and MCP server index sites.

The official AbuseIPDB server should eventually be present across all of those,
but the order should be:

1. GitHub
2. PyPI
3. Docker/OCI image
4. Official MCP Registry
5. Docker MCP Catalog
6. Community directories and aggregators
7. Optional desktop-extension packaging
