"""Smoke tests for verifying ADK runtime wiring."""

from __future__ import annotations

import pytest

from app import app as adk_app, root_agent, runtime

try:
    from google.adk.events import Event
    from google.adk.runners import InMemoryRunner
    from google.genai import types
except ImportError:  # pragma: no cover
    Event = None  # type: ignore[assignment]
    InMemoryRunner = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]


def test_runtime_configuration():
    """Ensure the ADK app and agent load with expected metadata."""
    assert adk_app.name == runtime.app_name == "app"
    assert root_agent.name == "oriane_interview_agent"
    assert "Simulation d'entretien sociologique" in root_agent.instruction


def test_runner_instantiates():
    """Instantiate an in-memory runner for the configured agent."""
    if InMemoryRunner is None:  # pragma: no cover
        raise AssertionError("google-adk not installed; cannot instantiate runner.")

    runner = InMemoryRunner(app=adk_app)

    assert runner.agent.name == root_agent.name
    assert runner.app_name == adk_app.name
    assert runner.session_service is not None


@pytest.mark.asyncio
async def test_runner_stream(monkeypatch: pytest.MonkeyPatch):
    """Verify run_async streaming pipeline with a stubbed event stream."""
    if InMemoryRunner is None or Event is None or types is None:  # pragma: no cover
        pytest.skip("google-adk not available")

    runner = InMemoryRunner(app=adk_app)
    session = await runner.session_service.create_session(
        app_name=adk_app.name,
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
