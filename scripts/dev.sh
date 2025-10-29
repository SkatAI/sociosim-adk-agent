#!/usr/bin/env bash

set -euo pipefail

if [[ -f ".env.local" ]]; then
  # shellcheck disable=SC2046
  export $(grep -v '^#' .env.local | xargs)
fi

echo "Dev script placeholder. Replace with 'adk api_server app' when app is configured."
