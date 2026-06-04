# Security Policy

## Reporting vulnerabilities

If you discover a security issue in this MCP server, report it responsibly:

- **AbuseIPDB product/security**: contact AbuseIPDB through official support channels.
- **This repository**: open a private security advisory on GitHub when available, or email the maintainers listed in the repository.

Please do not file public issues for unpatched vulnerabilities.

## Secrets and API keys

- Store `ABUSEIPDB_API_KEY` only in environment variables or your MCP client's `env` block.
- Never commit `.env` files, keys in README examples, or keys in screenshots.
- This server never logs, prints, or returns the API key in tool output.
- Prefer header-based authentication (`Key:` header) over query-string keys.

## False positives and report quality

AbuseIPDB scores reflect community reports. A low score or zero reports in a time window does **not** prove an IP is benign. Automated blocking decisions should combine multiple signals and human review.

## Write tools policy (future)

V1 is read-only. Future `report_ip` and similar tools will require:

- `ABUSEIPDB_ENABLE_WRITE_TOOLS=true`
- Explicit user/client confirmation before submission
- No silent auto-reporting from agent loops

## Dependency updates

Keep `uv.lock` committed and rebuild container images when security patches land in dependencies.

## Supported versions

Security fixes target the latest release on the default branch. Older tags may not receive backports unless noted otherwise.
