"""Model configuration helpers for the ADK app."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_MODEL_NAME = "gemini-2.5-flash-lite"


@dataclass(frozen=True, slots=True)
class ModelConfig:
    """Lightweight container for model tuning parameters."""

    model_name: str = DEFAULT_MODEL_NAME
    temperature: float = 0.2
    top_p: float = 0.9
    top_k: int | None = None


def get_default_model_config() -> ModelConfig:
    """Return the baseline model configuration for the chat agent."""
    return ModelConfig()


__all__ = ["ModelConfig", "DEFAULT_MODEL_NAME", "get_default_model_config"]
