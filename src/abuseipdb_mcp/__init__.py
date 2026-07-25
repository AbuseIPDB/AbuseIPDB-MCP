"""Official AbuseIPDB MCP server."""

from importlib.metadata import PackageNotFoundError, version

try:
    # Single source of truth is `pyproject.toml`; never edit a version here.
    __version__ = version("mcp-server-abuseipdb")
except PackageNotFoundError:  # pragma: no cover - source tree without install
    __version__ = "0.0.0+unknown"

__all__ = ["__version__"]
