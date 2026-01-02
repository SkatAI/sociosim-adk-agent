"""Custom API server extensions for the ADK FastAPI app."""

from __future__ import annotations

import os

from fastapi import HTTPException
from google.adk.cli.fast_api import get_fast_api_app

from app.config.cors import get_cors_config
from app.config.postgres import fetch_agent_summaries, get_postgres_config


def create_api_app():
    """Create the ADK FastAPI app and attach custom routes."""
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

    return app


__all__ = ["create_api_app"]
