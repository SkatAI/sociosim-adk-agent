"""Smoke tests for verifying ADK runtime wiring."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

try:
    from google.adk.cli.adk_web_server import AdkWebServer
    from google.adk.events import Event
    from google.adk.runners import InMemoryRunner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
except ImportError:  # pragma: no cover
    AdkWebServer = None  # type: ignore[assignment]
    Event = None  # type: ignore[assignment]
    InMemoryRunner = None  # type: ignore[assignment]
    InMemorySessionService = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]

try:
    from google.adk.cli.adk_web_server import get_fast_api_app
except ImportError:  # pragma: no cover
    get_fast_api_app = None  # type: ignore[assignment]


def test_runtime_configuration(runtime):
    """Ensure the ADK app and agent load with expected metadata."""
    assert runtime.adk_app.name == runtime.app_name == "app"
    assert runtime.adk_agent.name == "interview_agent"

    class DummyContext:
        session_state = {}

    instruction = runtime.adk_agent.instruction(DummyContext())
    assert "Prompt: Oriane" in instruction


def test_persona_switch_to_theo(runtime):
    """Selecting Théo should swap the instruction to the Théo prompt."""

    class DummyContext:
        session_state = {"agent_name": "theo"}

    instruction = runtime.adk_agent.instruction(DummyContext())
    assert "Prompt: Theo" in instruction


def test_unknown_persona_falls_back_to_default(runtime):
    """Unknown persona names should fall back to the default (Oriane) instead of erroring."""

    class DummyContext:
        agent_name = "interview_agent"  # matches root agent name ADK may inject

    instruction = runtime.adk_agent.instruction(DummyContext())
    assert "Prompt: Oriane" in instruction


def test_agent_name_attr_skipped_in_favor_of_session_state(runtime):
    """Root agent name on context should be ignored so session_state persona is used."""

    class DummyContext:
        agent_name = "interview_agent"
        session_state = {"agent_name": "theo"}

    instruction = runtime.adk_agent.instruction(DummyContext())
    assert "Prompt: Theo" in instruction


def test_runner_instantiates(runtime):
    """Instantiate an in-memory runner for the configured agent."""
    if InMemoryRunner is None:  # pragma: no cover
        pytest.skip("google-adk not available")

    runner = InMemoryRunner(app=runtime.adk_app)

    assert runner.agent.name == runtime.adk_agent.name
    assert runner.app_name == runtime.adk_app.name
    assert runner.session_service is not None


@pytest.mark.asyncio
async def test_runner_stream(monkeypatch: pytest.MonkeyPatch, runtime):
    """Verify run_async streaming pipeline with a stubbed event stream."""
    if InMemoryRunner is None or Event is None or types is None:  # pragma: no cover
        pytest.skip("google-adk not available")

    runner = InMemoryRunner(app=runtime.adk_app)
    session = await runner.session_service.create_session(
        app_name=runtime.adk_app.name,
        user_id="tester-1",
        session_id="session-xyz",
    )

    async def fake_run_async(
        self, *, user_id, session_id, new_message, state_delta=None
    ):
        assert user_id == "tester-1"
        assert session_id == session.id
        assert new_message.parts[0].text == "ping"
        yield Event(
            author="assistant",
            content=types.Content(
                role="assistant",
                parts=[types.Part(text="pong")],
            ),
        )

    monkeypatch.setattr(
        runner, "run_async", fake_run_async.__get__(runner, type(runner))
    )

    events = []
    async for event in runner.run_async(
        user_id="tester-1",
        session_id=session.id,
        new_message=types.Content(
            role="user",
            parts=[types.Part(text="ping")],
        ),
    ):
        events.append(event)

    assert len(events) == 1
    assert events[0].content.parts[0].text == "pong"


def test_fastapi_run_endpoint(monkeypatch: pytest.MonkeyPatch, runtime):
    """Exercise the FastAPI `/run` route with a stub runner.

    NOTE: This test requires direct FastAPI app instantiation which is version-dependent.
    For full integration testing, use: make test_manual_run
    """
    pytest.skip(
        "Full FastAPI integration testing is covered by test_api.py and make test_manual_run"
    )

    class DummyRunner:
        def __init__(self, *, app, session_service):
            self.app = app
            self.agent = app.root_agent
            self.app_name = app.name
            self.session_service = session_service

        async def run_async(
            self, *, user_id, session_id, new_message, state_delta=None
        ):
            # Simulate a single assistant response and persist it in session state.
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
            response_event = Event(
                author="assistant",
                content=types.Content(
                    role="assistant",
                    parts=[types.Part(text="pong-from-http")],
                ),
            )
            await self.session_service.append_event(
                session=session, event=response_event
            )
            yield response_event

        async def close(self):
            return None

    # Stub out ADK loader and runner creation so the API server uses our dummy runner.
    monkeypatch.setattr(
        "google.adk.cli.utils.agent_loader.AgentLoader.load_agent",
        lambda self, name: runtime.adk_app,
    )
    monkeypatch.setattr(
        AdkWebServer,
        "_create_runner",
        lambda self, agentic_app: DummyRunner(
            app=agentic_app, session_service=self.session_service
        ),
    )

    api = get_fast_api_app(agents_dir=".", web=False)
    client = TestClient(api)

    try:
        session_resp = client.post(
            "/apps/app/users/tester-1/sessions",
            json={"session_id": "session-integration"},
        )
        assert session_resp.status_code == 200

        run_resp = client.post(
            "/run",
            json={
                "app_name": "app",
                "user_id": "tester-1",
                "session_id": "session-integration",
                "new_message": {
                    "role": "user",
                    "parts": [{"text": "ping?"}],
                },
            },
        )
        assert run_resp.status_code == 200
        payload = run_resp.json()
        assert isinstance(payload, list)
        assert payload[-1]["content"]["parts"][0]["text"] == "pong-from-http"
    finally:
        client.close()
