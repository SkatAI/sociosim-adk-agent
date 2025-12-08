FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH="/opt/venv/bin:${PATH}"

WORKDIR /app

# System deps for building wheels and healthcheck curl
RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential curl && \
    rm -rf /var/lib/apt/lists/*

# Create virtualenv early to avoid reinstalling stdlib
RUN python -m venv /opt/venv

# Install application dependencies
COPY pyproject.toml uv.lock README.md ./
COPY app ./app
COPY docs ./docs
COPY scripts ./scripts

RUN pip install --upgrade pip && \
    pip install .

EXPOSE 8000

# Healthcheck: use built-in list-apps endpoint
HEALTHCHECK --interval=120s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://127.0.0.1:8000/list-apps || exit 1

# Default runtime configuration; can be overridden via env
ENV ADK_HOST=0.0.0.0 \
    ADK_PORT=8000

CMD ["adk", "api_server", ".", "--host", "0.0.0.0", "--port", "8000"]
