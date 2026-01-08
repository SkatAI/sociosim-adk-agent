"""Shared pytest fixtures for API and integration tests."""

from __future__ import annotations

import pytest

try:
    from google.adk.cli.adk_web_server import AdkWebServer
    from google.adk.events import Event
    from google.adk.runners import InMemoryRunner
    from google.genai import types
    from google.adk.cli.adk_web_server import get_fast_api_app
except ImportError as e:  # pragma: no cover
    AdkWebServer = None  # type: ignore[assignment]
    Event = None  # type: ignore[assignment]
    InMemoryRunner = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]
    get_fast_api_app = None  # type: ignore[assignment]
    _import_error = str(e)


class MockRunner:
    """Mock ADK runner that returns stubbed responses without calling Gemini API."""

    def __init__(self, *, app, session_service):
        self.app = app
        self.agent = app.root_agent
        self.app_name = app.name
        self.session_service = session_service
        self._mock_responses = {}

    def set_mock_response(self, key: str, response_text: str):
        """Set a mock response for a specific request."""
        self._mock_responses[key] = response_text

    async def run_async(self, *, user_id, session_id, new_message, state_delta=None):
        """Mock implementation that yields a single assistant response."""
        # Ensure session exists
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

        # Extract user's text to use as key for mock response
        user_text = new_message.parts[0].text if new_message.parts else "default"

        # Get mock response or use a sensible default
        response_text = self._mock_responses.get(
            user_text,
            f"Mock response to: {user_text}",
        )

        # Yield a single assistant response event
        response_event = Event(
            author="assistant",
            content=types.Content(
                role="assistant",
                parts=[types.Part(text=response_text)],
            ),
        )
        await self.session_service.append_event(session=session, event=response_event)
        yield response_event

    async def close(self):
        return None


@pytest.fixture
def mock_runner(monkeypatch: pytest.MonkeyPatch):
    """Fixture that patches the ADK runner with a mock that doesn't call Gemini."""
    if AdkWebServer is None:  # pragma: no cover
        pytest.skip("google-adk not available")

    # Patch AdkWebServer to use MockRunner instead of real runner
    def create_mock_runner(self, agentic_app):
        return MockRunner(app=agentic_app, session_service=self.session_service)

    monkeypatch.setattr(AdkWebServer, "_create_runner", create_mock_runner)
    return create_mock_runner


@pytest.fixture
def runtime(monkeypatch: pytest.MonkeyPatch):
    """Create an AgentRuntime with a stubbed persona registry."""
    from app.agents.chat_agent import PersonaSpec

    registry = {
        "oriane": PersonaSpec(
            key="oriane",
            description="Oriane persona",
            prompt_path=None,
            prompt_text="Prompt: Oriane",
            agent_id="11111111-1111-1111-1111-111111111111",
        ),
        "theo": PersonaSpec(
            key="theo",
            description="Theo persona",
            prompt_path=None,
            prompt_text="Prompt: Theo",
            agent_id="22222222-2222-2222-2222-222222222222",
        ),
        "jade": PersonaSpec(
            key="jade",
            description="Jade persona",
            prompt_path=None,
            prompt_text="Prompt: Jade",
            agent_id="33333333-3333-3333-3333-333333333333",
        ),
    }

    monkeypatch.setattr(
        "app.agents.chat_agent.load_persona_registry_from_database",
        lambda: registry,
    )

    from app.app import create_app

    return create_app()


@pytest.fixture
def app_config(monkeypatch: pytest.MonkeyPatch, runtime):
    """Fixture that ensures proper app configuration for testing."""
    # Patch the agent loader to use our test app
    monkeypatch.setattr(
        "google.adk.cli.utils.agent_loader.AgentLoader.load_agent",
        lambda self, name: runtime.adk_app,
    )
    return runtime.adk_app
