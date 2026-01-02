#!/usr/bin/env python3
"""Run the ADK API server with custom routes."""

from __future__ import annotations

import os
from pathlib import Path
import sys

import uvicorn

repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

from app.config.cors import get_cors_config
from app.config.postgres import fetch_agent_summaries, get_postgres_config
from fastapi import HTTPException
from google.adk.cli.fast_api import get_fast_api_app


def main() -> None:
    cors_config = get_cors_config()
    allow_origins = cors_config["allow_origins"] if cors_config else None

    host = os.getenv("ADK_HOST", "0.0.0.0")
    port = int(os.getenv("ADK_PORT", "8000"))

    app = get_fast_api_app(
        agents_dir=".",
        allow_origins=allow_origins,
        web=False,
        host=host,
        port=port,
    )

    @app.get("/agents")
    def list_agents() -> list[dict[str, str]]:
        config = get_postgres_config()
        if not config:
            raise HTTPException(status_code=503, detail="Postgres is not configured.")
        return fetch_agent_summaries(config)

    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
