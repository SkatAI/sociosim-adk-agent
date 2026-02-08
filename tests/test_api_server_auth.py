"""Auth middleware tests for API server."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import api_server


def _build_stub_api() -> FastAPI:
    app = FastAPI()

    @app.get("/list-apps")
    def list_apps() -> dict[str, list[str]]:
        return {"apps": ["app"]}

    @app.post("/run")
    def run() -> dict[str, str]:
        return {"status": "ok"}

    return app


def test_bff_secret_protects_private_routes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BFF_SHARED_SECRET", "test-secret")
    monkeypatch.setattr(api_server, "get_fast_api_app", lambda **_: _build_stub_api())

    client = TestClient(api_server.create_api_app())

    assert client.get("/list-apps").status_code == 200
    assert client.post("/run", json={}).status_code == 401
    assert client.post("/run", json={}, headers={"X-BFF-Secret": "test-secret"}).status_code == 200


def test_private_routes_are_open_when_secret_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("BFF_SHARED_SECRET", raising=False)
    monkeypatch.setattr(api_server, "get_fast_api_app", lambda **_: _build_stub_api())

    client = TestClient(api_server.create_api_app())

    assert client.post("/run", json={}).status_code == 200
