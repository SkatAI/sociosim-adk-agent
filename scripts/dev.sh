#!/usr/bin/env bash

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

if [[ -f ".env.local" ]]; then
  # shellcheck disable=SC1090
  set -a
  source ".env.local"
  set +a
else
  echo "⚠️  .env.local not found. Create it from .env.local.example before running the server."
  exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "⚠️  uv not found in PATH. Install uv >= 0.7.20 before running."
  exit 1
fi

echo "Starting ADK API server with app=app (Ctrl+C to stop)..."
exec uv run adk api_server app
