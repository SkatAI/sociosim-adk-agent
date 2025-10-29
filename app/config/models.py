"""Model configuration stubs for the ADK app."""

from __future__ import annotations


def get_default_model_config() -> dict[str, object]:
    """Return placeholder model configuration until fully defined."""
    return {
        "model": None,
        "temperature": None,
        "top_p": None,
    }
