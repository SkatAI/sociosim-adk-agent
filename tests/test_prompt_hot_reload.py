"""Tests for hot-reloading persona prompts on successive runs."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

try:
    from google.adk.cli.adk_web_server import AdkWebServer
except ImportError:  # pragma: no cover
    AdkWebServer = None  # type: ignore[assignment]

try:
    from google.adk.cli.fast_api import get_fast_api_app
except ImportError:  # pragma: no cover
    get_fast_api_app = None  # type: ignore[assignment]

try:
    from google.adk.events import Event
    from google.genai import types
except ImportError:  # pragma: no cover
    Event = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]


class InstructionEchoRunner:
    """Runner that echoes the resolved system prompt in the response."""

    def __init__(self, *, app, session_service):
        self.app = app
        self.agent = app.root_agent
        self.app_name = app.name
        self.session_service = session_service

    async def run_async(
        self,
        *,
        user_id,
        session_id,
        new_message,
        state_delta=None,
        run_config=None,
        **_kwargs,
    ):
        session = await self.session_service.get_session(
            app_name=self.app_name,
            user_id=user_id,
            session_id=session_id,
        )
        if session is None:
            session = await self.session_service.create_session(
                app_name=self.app_name,
                user_id=user_id,
                session_id=session_id,
            )

        class DummyContext:
            session_state: dict

        session_state = getattr(session, "state", None)
        if not isinstance(session_state, dict):
            session_state = {}
        if isinstance(state_delta, dict) and state_delta.get("agent_id"):
            session_state = dict(session_state)
            session_state["agent_id"] = state_delta["agent_id"]

        ctx = DummyContext()
        ctx.session_state = session_state
        instruction = self.agent.instruction(ctx)

        response_event = Event(
            author="assistant",
            content=types.Content(
                role="assistant",
                parts=[types.Part(text=instruction)],
            ),
        )
        await self.session_service.append_event(session=session, event=response_event)
        yield response_event

    async def close(self):
        return None


def _patch_hot_reload(monkeypatch: pytest.MonkeyPatch, prompt_texts: list[str]) -> None:
    prompt_iter = iter(prompt_texts)

    def fetch_agent_record(config, agent_name):
        try:
            prompt_text = next(prompt_iter)
        except StopIteration:
            prompt_text = prompt_texts[-1]
        return {
            "agent_id": "11111111-1111-1111-1111-111111111111",
            "agent_name": agent_name,
            "description": "Test persona",
            "prompt_id": 100,
            "system_prompt": prompt_text,
        }

    monkeypatch.setattr("app.config.postgres.get_postgres_config", lambda: object())
    monkeypatch.setattr(
        "app.config.postgres.fetch_agent_record_by_id",
        lambda config, agent_id: fetch_agent_record(config, "oriane"),
    )


def _patch_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    def create_runner(self, agentic_app):
        return InstructionEchoRunner(app=agentic_app, session_service=self.session_service)

    monkeypatch.setattr(AdkWebServer, "_create_runner", create_runner)


def _skip_if_missing_dependencies():
    if AdkWebServer is None or Event is None or get_fast_api_app is None or types is None:
        pytest.skip("google-adk not available")


def test_run_prompt_hot_reload(monkeypatch: pytest.MonkeyPatch, app_config):
    _skip_if_missing_dependencies()
    _patch_runner(monkeypatch)
    _patch_hot_reload(monkeypatch, ["Prompt v1", "Prompt v2"])

    api = get_fast_api_app(agents_dir=".", web=False)
    client = TestClient(api)

    session_id = "hot-reload-run"
    session_resp = client.post(
        "/apps/app/users/tester-1/sessions",
        json={
            "session_id": session_id,
            "state": {"agent_id": "11111111-1111-1111-1111-111111111111"},
        },
    )
    assert session_resp.status_code in [200, 409]

    payload = {
        "app_name": "app",
        "user_id": "tester-1",
        "session_id": session_id,
        "agent_id": "11111111-1111-1111-1111-111111111111",
        "new_message": {"role": "user", "parts": [{"text": "ping"}]},
    }

    resp1 = client.post("/run", json=payload)
    resp2 = client.post("/run", json=payload)

    assert resp1.status_code == 200
    assert resp2.status_code == 200

    text1 = resp1.json()[-1]["content"]["parts"][0]["text"]
    text2 = resp2.json()[-1]["content"]["parts"][0]["text"]

    assert text1 == "Prompt v1"
    assert text2 == "Prompt v2"
    assert text1 != text2


def test_run_sse_prompt_hot_reload(monkeypatch: pytest.MonkeyPatch, app_config):
    _skip_if_missing_dependencies()
    _patch_runner(monkeypatch)
    _patch_hot_reload(monkeypatch, ["Prompt v1", "Prompt v2"])

    api = get_fast_api_app(agents_dir=".", web=False)
    client = TestClient(api)

    session_id = "hot-reload-sse"
    session_resp = client.post(
        "/apps/app/users/tester-1/sessions",
        json={
            "session_id": session_id,
            "state": {"agent_id": "11111111-1111-1111-1111-111111111111"},
        },
    )
    assert session_resp.status_code in [200, 409]

    payload = {
        "app_name": "app",
        "user_id": "tester-1",
        "session_id": session_id,
        "agent_id": "11111111-1111-1111-1111-111111111111",
        "new_message": {"role": "user", "parts": [{"text": "ping"}]},
    }

    resp1 = client.post("/run_sse", json=payload)
    resp2 = client.post("/run_sse", json=payload)

    assert resp1.status_code == 200
    assert resp2.status_code == 200

    assert "Prompt v1" in resp1.text
    assert "Prompt v2" in resp2.text
