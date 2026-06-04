FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
COPY src ./src

RUN uv sync --frozen --no-dev

ENV PYTHONUNBUFFERED=1

# API key must be supplied at runtime; never bake secrets into the image.
ENTRYPOINT ["uv", "run", "abuseipdb-mcp"]
