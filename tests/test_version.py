"""Guard the version and package-name single-source contracts.

`pyproject.toml` owns both the version and the distribution name. `__init__`
looks the version up by distribution name at runtime, and `server.json` repeats
both for the MCP registry, so a release can silently ship metadata pointing at
a package or version that does not exist unless something checks.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from abuseipdb_mcp import __version__

ROOT = Path(__file__).resolve().parents[1]


def _pyproject() -> dict[str, object]:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    return dict(data["project"])


def _server_json() -> dict[str, object]:
    return dict(json.loads((ROOT / "server.json").read_text()))


def _package(registry_type: str) -> dict[str, object]:
    packages = _server_json()["packages"]
    matches = [pkg for pkg in packages if pkg["registryType"] == registry_type]
    assert len(matches) == 1, f"expected exactly one {registry_type} package, got {len(matches)}"
    return matches[0]


def test_runtime_version_matches_pyproject() -> None:
    """Fails loudly if the distribution is renamed without updating __init__.

    `version()` raises PackageNotFoundError for an unknown distribution, which
    __init__ swallows into a 0.0.0 fallback — silent without this assertion.
    """
    assert __version__ == _pyproject()["version"]


def test_server_json_version_matches_pyproject() -> None:
    expected = _pyproject()["version"]

    assert _server_json()["version"] == expected
    assert _package("pypi")["version"] == expected


def test_server_json_package_name_matches_pyproject() -> None:
    """The registry resolves this identifier against PyPI; a mismatch breaks install."""
    assert _package("pypi")["identifier"] == _pyproject()["name"]


def test_readme_carries_pypi_ownership_marker() -> None:
    """The registry proves PyPI ownership by finding this string in the package README.

    The README is the PyPI long description, so the marker must survive into the
    built distribution. Without it, `mcp-publisher publish` is rejected.
    """
    marker = f"mcp-name: {_server_json()['name']}"
    assert marker in (ROOT / "README.md").read_text()


def test_dockerfile_carries_oci_ownership_label() -> None:
    """The registry proves image ownership by reading this label off the manifest."""
    expected = f'LABEL io.modelcontextprotocol.server.name="{_server_json()["name"]}"'
    assert expected in (ROOT / "Dockerfile").read_text()


def test_console_script_aliases_the_distribution_name() -> None:
    """`uvx <pkg>` resolves an executable named after the package, not the project.

    The distribution is `mcp-server-abuseipdb` but the historical command is
    `abuseipdb-mcp`. Without an alias entry point, every documented
    `uvx mcp-server-abuseipdb` invocation fails with "An executable named ...
    is not provided", including the copy-paste client configs in examples/.
    """
    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["scripts"]
    dist_name = _pyproject()["name"]

    assert dist_name in scripts, f"no console script named {dist_name}"
    assert scripts[dist_name] == scripts["abuseipdb-mcp"]


def test_build_backend_module_name_pinned() -> None:
    """uv_build derives the module name from the project name unless pinned.

    The distribution name and the import path deliberately differ, so dropping
    this pin makes `uv build` look for src/mcp_server_abuseipdb/.
    """
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert data["tool"]["uv"]["build-backend"]["module-name"] == "abuseipdb_mcp"
