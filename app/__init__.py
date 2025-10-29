"""Expose the ADK app and runtime for CLI discovery."""

from .app import app, root_agent, runtime

__all__ = ["app", "root_agent", "runtime"]
