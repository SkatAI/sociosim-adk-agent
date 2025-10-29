# ADK Agent Service

ADK Agent Service is a headless FastAPI application that exposes the Google ADK `/run` and `/run_sse` endpoints for chat interactions. The service is designed to sit behind your existing Next.js BFF while persisting session metadata in Supabase.

## Quick Start

1. Install `uv` ≥ 0.7.20.
2. Pin and create the virtual environment:
   ```bash
   uv python pin 3.11
   uv venv
   source .venv/bin/activate
   ```
3. Install project dependencies:
   ```bash
   uv pip install -e .
   ```
4. Copy the environment template and add secrets:
   ```bash
   cp .env.local.example .env.local
   # edit .env.local with your GOOGLE_API_KEY
   ```
5. Launch the local API server:
   ```bash
   ./scripts/dev.sh
   ```

## Testing

Run the smoke or regression tests (once added) with:
```bash
uv run pytest
```

## Documentation

- Architectural context and task backlog: `docs/`
- Contributor practices: `AGENTS.md`

Refer to these documents before proposing changes or opening pull requests.
