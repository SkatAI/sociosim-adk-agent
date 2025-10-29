"""Model configuration helpers for the ADK app."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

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


def model_generation_kwargs(config: ModelConfig) -> Dict[str, Any]:
    """Transform the model config into arguments for google.adk Agent."""
    try:
        from google.genai import types as genai_types
    except ImportError:  # pragma: no cover - occurs if google-genai missing
        return {
            "temperature": config.temperature,
            "top_p": config.top_p,
            "top_k": config.top_k,
        }

    return {
        "generate_content_config": genai_types.GenerateContentConfig(
            temperature=config.temperature,
            top_p=config.top_p,
            top_k=config.top_k,
        )
    }


__all__ = [
    "ModelConfig",
    "DEFAULT_MODEL_NAME",
    "get_default_model_config",
    "model_generation_kwargs",
]
