"""Expose the ADK app and runtime for CLI discovery."""

from __future__ import annotations

from typing import Any

__all__ = ["app", "root_agent", "runtime"]


def _load_runtime() -> tuple[Any, Any, Any]:
    from .app import app, root_agent, runtime

    return app, root_agent, runtime


def __getattr__(name: str) -> Any:
    if name in {"app", "root_agent", "runtime"}:
        app, root_agent, runtime = _load_runtime()
        return {"app": app, "root_agent": root_agent, "runtime": runtime}[name]
    raise AttributeError(f"module 'app' has no attribute {name!r}")
