# ADK Agent Service

Headless FastAPI service that exposes Google ADK `/run` and `/run_sse` endpoints for chat interactions behind a BFF.

## Quick Start (Docker)

1. Set environment variables (example):
   ```bash
   export SOCIOSIM_DATABASE_URL="postgresql://postgres:<password>@host:5432/postgres?sslmode=require"
   export GOOGLE_API_KEY="..."
   ```
2. Start the service:
   ```bash
   make docker-up
   # or
   make docker-up-detached
   ```

## Personas

- Persona selection uses `agent_id` (not `agent_name`).
- Prompts are loaded from Postgres: `public.agents` + latest published row in `public.agent_prompts`.
- Use `GET /agents` to fetch `agent_id`, `agent_name`, and `description` for UI pickers.

## Testing

Run safe tests (no live API calls):
```bash
make test
```

Run live validation tests (calls the live server):
```bash
SKIP_LIVE_TESTS=false uv run pytest tests/test_bff_contract_validation.py -v -s
```

## How to Manually Test

1. Start the service:
   ```bash
   make docker-up
   ```

2. Create a session (store `agent_id` in state):
   ```bash
   curl -X POST \
     http://127.0.0.1:8000/apps/app/users/tester-1/sessions \
     -H "Content-Type: application/json" \
     -d '{"session_id":"session-123","state":{"agent_id":1}}'
   ```

3. Send a request via `/run`:
   ```bash
   curl -X POST http://127.0.0.1:8000/run \
     -H "Content-Type: application/json" \
     -d '{
       "app_name": "app",
       "user_id": "206c1ef0-edb3-42b6-b118-7cc162b353fa",
       "session_id": "session-123",
       "agent_id": "f4cedb5c-bf4c-47d0-8961-71622becf93c",
       "new_message": {"role": "user", "parts": [{"text": "Bonjour"}]}
     }'
   ```

4. Stream via `/run_sse`:
   ```bash
   curl -N --http1.1 http://127.0.0.1:8000/run_sse \
     -H "Content-Type: application/json" \
     -H "Accept: text/event-stream" \
     -d '{
       "app_name": "app",
       "user_id": "206c1ef0-edb3-42b6-b118-7cc162b353fa",
       "session_id": "session-123",
       "agent_id": "f4cedb5c-bf4c-47d0-8961-71622becf93c",
       "new_message": {"role": "user", "parts": [{"text": "Salut"}]}
     }'
   ```

5. (Optional) Delete the session:
   ```bash
   curl -X DELETE \
     http://127.0.0.1:8000/apps/app/users/tester-1/sessions/session-123
   ```

## Documentation

- BFF contract: `docs/bff-contract.md`
- Specs and notes: `docs/`
- Contributor guidelines: `AGENTS.md`
