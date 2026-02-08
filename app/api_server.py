"""Custom API server extensions for the ADK FastAPI app."""

from __future__ import annotations

import os
import secrets

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from google.adk.cli.fast_api import get_fast_api_app

from app.config.cors import get_cors_config
from app.config.postgres import (
    fetch_agent_record_by_id,
    fetch_agent_summaries,
    get_postgres_config,
)

import json
import logging


logger = logging.getLogger("uvicorn.error")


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
    shared_secret = os.getenv("BFF_SHARED_SECRET", "").strip()

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        if shared_secret and _requires_auth(request.url.path):
            provided_secret = request.headers.get("X-BFF-Secret", "")
            if not secrets.compare_digest(provided_secret, shared_secret):
                return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

        payload_info = None
        if request.method == "POST" and request.url.path in {"/run", "/run_sse"}:
            body = await request.body()
            payload_info = _summarize_run_payload(body)
            if request.url.path == "/run_sse":
                payload_info.update(
                    _resolve_persona_metadata(payload_info.get("agent_id"))
                )
        response = await call_next(request)
        if payload_info:
            logger.info(
                "%s %s status=%s agent=%s agent_id=%s prompt_id=%s session=%s user=%s message=%s",
                request.method,
                request.url.path,
                response.status_code,
                payload_info.get("agent_name"),
                payload_info.get("agent_id"),
                payload_info.get("prompt_id"),
                payload_info.get("session_id"),
                payload_info.get("user_id"),
                payload_info.get("message"),
            )
        return response

    @app.get("/agents")
    def list_agents() -> list[dict[str, object]]:
        config = get_postgres_config()
        if not config:
            raise HTTPException(status_code=503, detail="Postgres is not configured.")
        return fetch_agent_summaries(config)

    return app


def _summarize_run_payload(body: bytes) -> dict[str, str]:
    if not body:
        return {}
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    message = ""
    new_message = data.get("new_message")
    if isinstance(new_message, dict):
        parts = new_message.get("parts")
        if isinstance(parts, list) and parts:
            part = parts[0]
            if isinstance(part, dict):
                text = part.get("text")
                if isinstance(text, str):
                    message = text.strip()
    if len(message) > 200:
        message = f"{message[:200]}…"
    return {
        "agent_name": str(data.get("agent_name") or ""),
        "agent_id": str(data.get("agent_id") or ""),
        "session_id": str(data.get("session_id") or ""),
        "user_id": str(data.get("user_id") or ""),
        "message": message,
    }


def _requires_auth(path: str) -> bool:
    if path == "/list-apps" or path == "/openapi.json":
        return False
    if path.startswith("/docs") or path.startswith("/redoc"):
        return False
    return True


def _resolve_persona_metadata(agent_id: str | None) -> dict[str, str]:
    try:
        from app import runtime
    except Exception:
        return {}

    resolved_id = str(agent_id).strip() if agent_id is not None else ""
    if not resolved_id:
        return {}

    config = get_postgres_config()
    if config:
        record = fetch_agent_record_by_id(config, resolved_id)
        if record:
            return {
                "agent_id": str(record.get("agent_id") or ""),
                "prompt_id": str(record.get("prompt_id") or ""),
            }

    persona = runtime.chat_agent._persona_by_id.get(resolved_id)
    if not persona:
        return {}

    return {
        "agent_id": str(persona.agent_id) if persona.agent_id is not None else "",
        "prompt_id": str(persona.prompt_id) if persona.prompt_id is not None else "",
    }


__all__ = ["create_api_app"]
