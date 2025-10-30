"""Primary chat agent definition.

The system instructions originate from :file:`docs/prompts/main_agent_system_prompt.md`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final, Optional, TYPE_CHECKING, Any

try:
    from google.adk import Agent as AdkAgent
except ImportError:  # pragma: no cover - optional dependency during scaffolding
    AdkAgent = None  # type: ignore[assignment]

if TYPE_CHECKING:
    from app.config.models import ModelConfig

BASE_SYSTEM_PROMPT_PATH: Final[Path] = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "prompts"
    / "main_agent_system_prompt.md"
)

# Read the prompt lazily at import time to keep it byte-identical with the source document.
BASE_SYSTEM_PROMPT: Final[str] = BASE_SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")


class ChatAgent:
    """Helper for constructing the primary chat agent."""

    DEFAULT_NAME: Final[str] = "oriane_interview_agent"
    DEFAULT_DESCRIPTION: Final[str] = (
        "Simulated sociological interviewee (Oriane) for higher-ed AI usage research."
    )

    def __init__(
        self,
        *,
        system_prompt: str = BASE_SYSTEM_PROMPT,
        name: str = DEFAULT_NAME,
        description: str = DEFAULT_DESCRIPTION,
    ) -> None:
        self.system_prompt = system_prompt
        self.name = name
        self.description = description

    def build_adk_agent(
        self,
        *,
        model_config: "ModelConfig",
        tools: Optional[list[Any]] = None,
    ) -> "AdkAgent":
        """Instantiate a ``google.adk.Agent`` using the stored system prompt."""
        if AdkAgent is None:  # pragma: no cover - executed only if dependency missing
            raise ModuleNotFoundError(
                "google-adk is not installed. Install the package to build the agent."
            )

        from app.config.models import model_generation_kwargs

        return AdkAgent(
            name=self.name,
            model=model_config.model_name,
            instruction=self.system_prompt,
            description=self.description,
            tools=tools or [],
            **model_generation_kwargs(model_config),
        )


__all__ = ["ChatAgent", "BASE_SYSTEM_PROMPT", "BASE_SYSTEM_PROMPT_PATH"]
