"""Primary chat agent definition.

The system instructions originate from :file:`docs/prompts/main_agent_system_prompt.md`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

BASE_SYSTEM_PROMPT_PATH: Final[Path] = (
    Path(__file__).resolve().parents[2] / "docs" / "prompts" / "main_agent_system_prompt.md"
)

# Read the prompt lazily at import time to keep it byte-identical with the source document.
BASE_SYSTEM_PROMPT: Final[str] = BASE_SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")


class ChatAgent:
    """Placeholder agent wrapper; wiring to ADK will follow in T1.2."""

    def __init__(self, system_prompt: str = BASE_SYSTEM_PROMPT) -> None:
        self.system_prompt = system_prompt


__all__ = ["ChatAgent", "BASE_SYSTEM_PROMPT", "BASE_SYSTEM_PROMPT_PATH"]
