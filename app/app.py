"""Application entrypoint for the ADK agent service."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from app.agents import ChatAgent
from app.config.models import ModelConfig, get_default_model_config

DEFAULT_APP_NAME = "app"

try:
    from google.adk.apps.app import App as AdkApp
except ImportError:  # pragma: no cover - optional dependency during scaffolding
    AdkApp = None  # type: ignore[assignment]


@dataclass(slots=True)
class AgentRuntime:
    """Container describing the configured chat agent and runtime wiring."""

    app_name: str
    chat_agent: ChatAgent
    adk_agent: Any
    adk_app: Any
    model_config: ModelConfig
    runner: Optional[Any] = None
    session_service: Optional[Any] = None

    @property
    def agent(self) -> Any:
        """Convenience alias for compatibility with ADK discovery."""
        return self.adk_agent


def create_app(app_name: str = DEFAULT_APP_NAME) -> AgentRuntime:
    """Provision the chat agent runtime with model defaults."""
    model_config = get_default_model_config()
    chat_agent = ChatAgent()
    adk_agent = chat_agent.build_adk_agent(model_config=model_config)
    adk_app: Any = None

    if AdkApp is None:  # pragma: no cover - executed only if dependency missing
        raise ModuleNotFoundError(
            "google-adk is not installed. Install the package to build the app."
        )

    # Annotate origin metadata for better ADK diagnostics.
    agent_origin = Path(__file__).resolve().parent
    setattr(adk_agent, "_adk_origin_app_name", app_name)
    setattr(adk_agent, "_adk_origin_path", agent_origin)

    adk_app = AdkApp(name=app_name, root_agent=adk_agent)

    session_service: Optional[Any] = None
    runner: Optional[Any] = None

    return AgentRuntime(
        app_name=app_name,
        chat_agent=chat_agent,
        adk_agent=adk_agent,
        adk_app=adk_app,
        model_config=model_config,
        runner=runner,
        session_service=session_service,
    )


# Instances imported by the ADK CLI when running ``adk api_server app``.
runtime = create_app()
app = runtime.adk_app
root_agent = runtime.adk_agent

__all__ = [
    "AgentRuntime",
    "DEFAULT_APP_NAME",
    "app",
    "create_app",
    "root_agent",
    "runtime",
]
