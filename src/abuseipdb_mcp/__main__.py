"""Console entry: python -m abuseipdb_mcp"""

from __future__ import annotations

import sys

from abuseipdb_mcp.errors import MissingApiKeyError
from abuseipdb_mcp.server import run


def main() -> None:
    try:
        run()
    except MissingApiKeyError as exc:
        print(exc.message, file=sys.stderr)
        raise SystemExit(1) from exc
    except KeyboardInterrupt:
        raise SystemExit(0) from None


if __name__ == "__main__":
    main()
