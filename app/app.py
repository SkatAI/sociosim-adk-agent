"""Application entrypoint for the ADK agent service."""

from __future__ import annotations

from dataclasses import dataclass

from app.agents import ChatAgent
from app.config.models import ModelConfig, get_default_model_config

DEFAULT_APP_NAME = "socio-agent"


@dataclass(slots=True)
class AgentRuntime:
    """Container describing the configured chat agent."""

    app_name: str
    agent: ChatAgent
    model_config: ModelConfig


def create_app(app_name: str = DEFAULT_APP_NAME) -> AgentRuntime:
    """Provision the chat agent runtime with model defaults."""
    model_config = get_default_model_config()
    agent = ChatAgent()
    return AgentRuntime(app_name=app_name, agent=agent, model_config=model_config)


# Instance imported by the ADK CLI when running ``adk api_server app``.
app = create_app()

__all__ = ["AgentRuntime", "DEFAULT_APP_NAME", "app", "create_app"]
