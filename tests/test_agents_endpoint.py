"""Tests for the custom /agents endpoint."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.api_server import create_api_app


def test_agents_endpoint_returns_summaries(monkeypatch):
    app = create_api_app()
    client = TestClient(app)

    monkeypatch.setattr(
        "app.api_server.get_postgres_config",
        lambda: object(),
    )
    monkeypatch.setattr(
        "app.api_server.fetch_agent_summaries",
        lambda config: [
            {"agent_id": 1, "agent_name": "oriane", "description": "Oriane persona"},
            {"agent_id": 2, "agent_name": "theo", "description": "Theo persona"},
        ],
    )

    resp = client.get("/agents")
    assert resp.status_code == 200
    assert resp.json() == [
        {"agent_id": 1, "agent_name": "oriane", "description": "Oriane persona"},
        {"agent_id": 2, "agent_name": "theo", "description": "Theo persona"},
    ]


def test_agents_endpoint_requires_postgres(monkeypatch):
    app = create_api_app()
    client = TestClient(app)

    monkeypatch.setattr("app.api_server.get_postgres_config", lambda: None)

    resp = client.get("/agents")
    assert resp.status_code == 503
    assert resp.json()["detail"] == "Postgres is not configured."
