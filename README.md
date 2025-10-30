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

## How to Manually Test

0. **Start the server**
   ```bash
   ./scripts/dev.sh
   ```
   Keep this terminal open; the server runs on `http://127.0.0.1:8000`.

1. **Create (or reset) a session**

```bash
curl -X POST \
  http://127.0.0.1:8000/apps/app/users/tester-1/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_id": "session-123"}'
```

The response echoes the session payload. Reuse `session-123` for subsequent turns.

2. **Send a batched turn via `/run`**

```bash
curl -X POST http://127.0.0.1:8000/run \
  -H "Content-Type: application/json" \
  -d '{
    "app_name": "app",
    "user_id": "tester-1",
    "session_id": "session-123",
    "new_message": {
      "role": "user",
      "parts": [
        {"text": "Bonjour Oriane, comment utilises-tu l’IA pour tes études ?"}
      ]
    }
  }'
```

You receive a JSON array of ADK events; the final item contains the assistant reply.

3. **Stream a turn via `/run_sse`**
   ```bash
   curl -N --http1.1 http://127.0.0.1:8000/run_sse \
     -H "Content-Type: application/json" \
     -H "Accept: text/event-stream" \
     -d '{
       "app_name": "app",
       "user_id": "tester-1",
       "session_id": "session-123",
       "new_message": {
         "role": "user",
         "parts": [
           {"text": "Quel est ton film préféré ?. Reponds en une phrase. Arrete de dire Euh tout le temps ca devient enervant."}
         ]
       },
       "streaming": false
     }'
   ```
   `-N` keeps curl from buffering. You’ll see a stream of `event:` lines until `final_response`.

4. **(Optional) Delete the session**
   ```bash
   curl -X DELETE \
     http://127.0.0.1:8000/apps/app/users/tester-1/sessions/session-123
   ```

## Documentation

- Architectural context and task backlog: `docs/`
- Contributor practices: `AGENTS.md`

Refer to these documents before proposing changes or opening pull requests.
