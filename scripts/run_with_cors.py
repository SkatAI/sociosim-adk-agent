#!/usr/bin/env python3
"""Run ADK API server with CORS middleware configured.

This script initializes the ADK app and applies CORS middleware
before starting the API server. Use this instead of `adk api_server .`
when you need CORS support (e.g., for BFF integration).

Usage:
    python scripts/run_with_cors.py

Environment variables:
    BFF_ORIGINS: Comma-separated list of allowed origins
    ADK_HOST: Host to bind to (default: 127.0.0.1)
    ADK_PORT: Port to bind to (default: 8000)
"""

from __future__ import annotations

import os
import sys
import uvicorn
from pathlib import Path

# Add repo root to path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

from app.app import create_app
from app.config.cors import get_cors_config


def main() -> None:
    """Initialize app with CORS and start the server."""
    # Create the ADK runtime
    runtime = create_app()
    adk_app = runtime.adk_app

    # Access the underlying FastAPI app
    # Note: adk_app is an AdkApp which wraps a FastAPI instance
    # We need to get the actual FastAPI app to add middleware
    if hasattr(adk_app, "_app"):
        fastapi_app = adk_app._app
    elif hasattr(adk_app, "app"):
        fastapi_app = adk_app.app
    else:
        # Fallback: try to access through routes
        fastapi_app = adk_app
        if not hasattr(fastapi_app, "add_middleware"):
            print(
                "Warning: Could not access FastAPI app for CORS configuration. "
                "CORS may not be properly configured. "
                "Consider using a reverse proxy instead."
            )
            fastapi_app = adk_app

    # Apply CORS middleware if configured
    cors_config = get_cors_config()
    if cors_config:
        try:
            from fastapi.middleware.cors import CORSMiddleware

            fastapi_app.add_middleware(
                CORSMiddleware,
                **cors_config,
            )
            print(f"✓ CORS enabled for origins: {', '.join(cors_config['allow_origins'])}")
        except Exception as e:
            print(f"Warning: Failed to configure CORS: {e}")

    # Get server configuration from environment
    host = os.getenv("ADK_HOST", "127.0.0.1")
    port = int(os.getenv("ADK_PORT", "8000"))

    print(f"Starting ADK API server on {host}:{port}...")

    # Start the server
    uvicorn.run(
        fastapi_app,
        host=host,
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
