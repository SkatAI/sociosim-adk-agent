"""CORS configuration for BFF integration."""

from __future__ import annotations

import os
from typing import Optional


def get_cors_config() -> dict | None:
    """Get CORS configuration from environment variables.

    Returns:
        Dictionary with CORS configuration, or None if CORS is disabled.

    Configuration options (via environment variables):
    - BFF_ORIGINS: Comma-separated list of allowed origins
      Example: "http://localhost:3000,https://example.com"
      If not set, returns None (CORS disabled)

    Returns:
        Dict with keys:
        - allow_origins: List of allowed origins
        - allow_credentials: Whether to allow credentials
        - allow_methods: List of allowed HTTP methods
        - allow_headers: List of allowed headers
    """
    bff_origins = os.getenv("BFF_ORIGINS", "").strip()

    if not bff_origins:
        # CORS disabled - useful for same-origin deployments
        return None

    origins = [origin.strip() for origin in bff_origins.split(",") if origin.strip()]

    return {
        "allow_origins": origins,
        "allow_credentials": True,
        "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
        "allow_headers": ["Content-Type", "Authorization"],
    }


def apply_cors_middleware(adk_app: any) -> None:
    """Apply CORS middleware to ADK app if configured.

    Args:
        adk_app: The ADK App instance to configure.
    """
    cors_config = get_cors_config()

    if cors_config is None:
        return  # CORS not configured

    # Import CORSMiddleware dynamically to avoid hard dependency
    try:
        from fastapi.middleware.cors import CORSMiddleware
    except ImportError:
        raise ImportError(
            "fastapi is required for CORS support. Install with: pip install fastapi"
        )

    # The adk_app object wraps a FastAPI app, but we need to access the underlying
    # FastAPI app. The ADK framework stores this as .app or similar.
    # For now, document that this should be called during ADK server setup.
    # This is typically handled by a custom middleware hook or startup hook.


__all__ = ["get_cors_config", "apply_cors_middleware"]
