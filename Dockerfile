FROM python:3.12-slim

# Consumed by the MCP Registry to verify that this image belongs to the server
# published under this name. Must match `name` in server.json.
LABEL io.modelcontextprotocol.server.name="io.github.abuseipdb/abuseipdb-mcp"

WORKDIR /app

RUN pip install --no-cache-dir uv

# LICENSE is required by `license-files` in pyproject.toml; the build fails
# without it. README.md is the long description.
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src

RUN uv sync --frozen --no-dev

ENV PYTHONUNBUFFERED=1

# API key must be supplied at runtime; never bake secrets into the image.
ENTRYPOINT ["uv", "run", "abuseipdb-mcp"]
