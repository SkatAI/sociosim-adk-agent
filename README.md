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

## Personas

- Supported personas (selected via `agent_name` from the BFF): Oriane (`main_agent_system_prompt.md`), Théo (`theo_agent_system_prompt.md`), Jade (`jade_agent_system_prompt.md`). Oriane is the default if `agent_name` is omitted.
- Persona registry is Postgres-backed only. Configure `SOCIOSIM_DATABASE_URL` (or discrete `POSTGRES_*` vars) and the service loads personas from `public.agents` joined to the latest published prompt in `public.agent_prompts` (highest `version`). Override with `AGENTS_TABLE`, `AGENTS_PROMPT_TABLE`, and `AGENTS_PROMPT_COLUMN` if needed.
- Persistence remains on the BFF side (Supabase); the ADK service only uses in-memory session state to remember which persona a session selected.

## BFF Integration

To use this ADK service with your Next.js BFF, see [docs/bff-integration-guide.md](docs/bff-integration-guide.md) for:
- API endpoint documentation
- TypeScript client examples
- Next.js API route examples
- Session management patterns
- Error handling best practices

### CORS Configuration for BFF

If your BFF runs on a different origin (e.g., `localhost:3000`), you need to enable CORS:

1. **Set the BFF origin in `.env.local`:**
   ```bash
   BFF_ORIGINS=http://localhost:3000
   # For multiple origins, comma-separate them:
   # BFF_ORIGINS=http://localhost:3000,https://example.com
   ```

2. **Run the ADK service with CORS support:**
   ```bash
   # Option A: Use the CORS-enabled runner (recommended for development)
   python scripts/run_with_cors.py

   # Option B: Use standard runner (if BFF on same origin or behind reverse proxy)
   ./scripts/dev.sh
   ```

3. **For production**, use a reverse proxy (nginx, Cloudflare) instead of configuring CORS in the application.

**Note:** Without CORS configuration, requests from a different origin will fail with a browser CORS error. See the integration guide for troubleshooting.

## Testing

### ⚠️ API Cost Warning

**Most tests are FREE** and safe to run anytime. However, **live validation tests will incur Gemini API costs** when run against a live server. See breakdown below.

### Run Tests Safely (No API Costs)

```bash
make test
```

This runs **unit tests only** (fast, free, ~0.1 seconds) and skips live tests.

### Test Categories & Cost Analysis

| Test File | Cost | Runs When | Details |
|-----------|------|-----------|---------|
| `test_models.py` | 🟢 **FREE** | Always | Tests model config. No API calls. |
| `test_api.py` | 🟢 **FREE** | Always | Schema validation. No network calls. |
| `test_smoke.py` | 🟢 **FREE** | Always | Mocked runner with stubbed responses. No API calls. |
| `test_bff_contract_validation.py` | 🔴 **COSTS** | Only if server running | Makes HTTP requests to live `/run` endpoint → **Calls Gemini API** → **Incurs costs** |

### Unit Tests (Always Safe)

```bash
# These are free to run anytime
make test

# Or individually:
uv run pytest tests/test_models.py tests/test_api.py tests/test_smoke.py -v
```

✅ **Zero API calls** - All mocked and stubbed
✅ **Fast** - Complete in <1 second
✅ **No server required** - Run offline

### Live Validation Tests (⚠️ Incurs Costs)

**Only run these if you want to validate against a LIVE server and are prepared for API costs.**

```bash
# Terminal 1: Start the server (⚠️ This will call Gemini for test requests)
./scripts/dev.sh

# Terminal 2: Run live validation tests
pytest tests/test_bff_contract_validation.py -v -s
```

**What happens:**
1. Tests make HTTP requests to `/run` and `/run_sse` endpoints
2. Server calls the actual Gemini API to process requests
3. **You pay for each request** (typically $0.01-0.10 per request depending on model)
4. Each test in this file will cost money!

**To skip live tests (recommended for CI/safety):**

```bash
# Set environment variable to skip live tests
SKIP_LIVE_TESTS=true pytest tests/

# Or use the Makefile (already has this as default)
make test
```

### Manual Integration Tests (⚠️ Incurs Costs)

For manual testing with interactive requests:

```bash
# Start server
./scripts/dev.sh

# In another terminal, run manual tests
make test_manual_run
```

**Cost:** Each request hits Gemini. Use sparingly during development.

## Validating the BFF Contract

The `docs/bff-contract.md` documents the API contract between your BFF and this ADK service. To ensure it's accurate and complete:

### 1. **Inspect ADK Source Code**

View the actual endpoints provided by google.adk.cli.adk_web_server:

```bash
uv run python3 << 'EOF'
from google.adk.cli.adk_web_server import AdkWebServer
import inspect

source_file = inspect.getfile(AdkWebServer)
print(f"ADK source: {source_file}")

# Grep for route definitions
with open(source_file) as f:
    for i, line in enumerate(f, 1):
        if '@app.' in line and ('post' in line or 'get' in line or 'delete' in line):
            print(f"{i}: {line.strip()}")
EOF
```

**Current endpoints** (from ADK v1.17.0):
- ✅ `POST /run` - Batch interaction
- ✅ `POST /run_sse` - Streaming interaction
- ✅ `POST /apps/{app}/users/{user}/sessions` - Create session
- ✅ `DELETE /apps/{app}/users/{user}/sessions/{id}` - Delete session
- ⚠️ `GET /apps/{app}/users/{user}/sessions` - List sessions (not in spec)
- ⚠️ `GET /apps/{app}/users/{user}/sessions/{id}` - Get session (not in spec)
- ⚠️ `PATCH /apps/{app}/users/{user}/sessions/{id}` - Update session (not in spec)
- ⚠️ `WebSocket /run_live` - Live streaming (not in spec; use `/run_sse` instead)

### 2. **Run Live Validation Tests**

Test that your documented contract matches the actual server:

```bash
# Start server in one terminal
./scripts/dev.sh

# Run live validation tests in another
pytest tests/test_bff_contract_validation.py -v -s
```

This will:
- ✅ Verify `/run` endpoint works as documented
- ✅ Verify `/run_sse` endpoint works as documented
- ✅ Validate session CRUD operations
- ✅ Test request validation (missing required fields)
- ✅ Document any additional undocumented endpoints

### 3. **Update bff-contract.md**

If you add new endpoints or features:

1. **Add the endpoint** to `docs/bff-contract.md` with:
   - HTTP method and path
   - Request schema with example
   - Response schema with example
   - Error codes and semantics

2. **Add unit tests** to `tests/test_api.py`:
   - Validate request schema matches spec
   - Test required vs optional fields

3. **Add live tests** to `tests/test_bff_contract_validation.py`:
   - Test endpoint against running server
   - Validate response structure

4. **Run full validation**:
   ```bash
   make test                              # Unit tests
   pytest tests/test_bff_contract_validation.py -v -s  # Live tests
   ```

### 4. **Reference: ADK Documentation**

For detailed behavior, see the ADK source:
```
.venv/lib/python3.11/site-packages/google/adk/cli/adk_web_server.py
```

Key classes:
- `AdkWebServer`: Creates FastAPI app with all routes
- `RunAgentRequest`: Request model for `/run` and `/run_sse`
- `Event`: Response event model from ADK runner
- `Session`: Session state model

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
        {"text": "Quel est ton film préféré ?. Reponds en une phrase. Arrete de dire Euh."}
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


# Curl on deployed app

to create a session on local I use :

```sh
curl -X POST "http://localhost:8000/apps/app/users/user-123/sessions" \
    -H "Content-Type: application/json" \
    -d '{
          "session_id": "session-abc4",
          "state": { "agent_name": "jade" }
        }'
```

the app is now live at
https://sociosim-adk-e4hi9.ondigitalocean.app/


```sh
curl -X POST "https://sociosim-adk-e4hi9.ondigitalocean.app/apps/app/users/user-123/sessions" \
    -H "Content-Type: application/json" \
    -d '{
          "session_id": "session-abc4",
          "state": { "agent_name": "jade" }
        }'
```

```sh
curl -X POST "https://sociosim-adk-e4hi9.ondigitalocean.app/run_sse" \
    -H "Content-Type: application/json" \
    -d '{
          "app_name": "app",
          "user_id": "user-123",
          "session_id": "session-abc4",
          "agent_name": "jade",
          "new_message": {
            "role": "user",
            "parts": [{ "text": "Salut, ca va ?" }]
          }
        }'
```
