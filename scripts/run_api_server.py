#!/usr/bin/env python3
"""Run the ADK API server with custom routes."""

from __future__ import annotations

import os
from pathlib import Path
import sys

import uvicorn

repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

from app.api_server import create_api_app


def main() -> None:
    host = os.getenv("ADK_HOST", "0.0.0.0")
    port = int(os.getenv("ADK_PORT", "8000"))

    app = create_api_app()
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
