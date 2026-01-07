# 1) What you’ll run

* **ADK API Server (FastAPI, packaged by ADK)** — this is the headless service your BFF will call. It exposes `/run` (once-shot) and `/run_sse` (streaming). ([Google GitHub][1])
* You *can* use `adk web` for local debugging, but in prod you’ll use the API server only. ([Google GitHub][2])
* Python 3.11.13 environment managed via `uv` (>=0.7.20) for dependencies and virtualenvs.

# 2) Repo layout (monoservice)

```
adk-agent/
├─ pyproject.toml
├─ README.md
├─ .env.local.example     # template for GOOGLE_API_KEY
├─ .env.local            # gitignored; holds GOOGLE_API_KEY
├─ app/
│  ├─ __init__.py
│  ├─ app.py               # builds the AdkApp (agents, runner, config)
│  ├─ agents/
│  │  └─ chat_agent.py     # your main agent; uses your BASE_SYSTEM_PROMPT
│  ├─ tools/
│  │  ├─ __init__.py       # (optional) future tools live here
│  └─ config/
│     └─ models.py         # model + safety, temperature, etc.
├─ scripts/
│  └─ dev.sh               # exports env, runs `python scripts/run_api_server.py`
└─ tests/
   └─ test_smoke.py        # basic run sanity (optional)
```

**Why this shape:** ADK wants an “app” (agents + runner + config). You’ll register your **chat agent** (with your system prompt copied over from your current file) and let ADK orchestrate runs. Your React app never calls the model directly—only the **ADK API**. ([Google Cloud Documentation][3])

# 4) Define the agent (keep your prompts)

* Take your **`BASE_SYSTEM_PROMPT`** from the uploaded script and put it into `app/agents/chat_agent.py` as the agent’s system instruction.
* In `app/app.py`, build an **AdkApp** and register that agent as the default (e.g., `app_name="chat"`).
* Start with **no tools** (pure chat); you can add tools later—ADK emits structured tool-call events automatically when configured. ([Google GitHub][4])

> Conceptually: your “prompt + chat loop” becomes **Agent definition + Runner**. Your Next BFF calls the **runner** indirectly via the API server. ([Google GitHub][5])

# 5) How your UI/BFF will talk to it

* **Endpoints:**

  * `POST /run` — returns all events after completion.
  * `POST /run_sse` — **streams** events (use this for chat).
* `GET /agents` — returns the available agent `agent_id`, `agent_name`, and `description` entries from Postgres for UI pickers.
    Payload includes: `app_name`, `user_id`, `session_id`, and a `new_message` content object (role + parts). The response is a stream of **Event** objects you can re-stream to the browser. ([Google GitHub][6])
* **BFF pattern:** Browser → Next API route → ADK `/run_sse` → re-stream chunks. Keep CORS simple (proxy through your origin) to avoid browser → ADK cross-origin headaches. ([Stack Overflow][7])

# 6) Sessions & where data “lives”

* **ADK session state**: by default, local/ephemeral for dev; you can switch to a persistent session service (and when you **deploy to Vertex AI Agent Engine**, sessions are **managed automatically** with `VertexAiSessionService`). This is the authoritative context for the agent. ([Google GitHub][8])
* **Your app data (Supabase Postgres)**: keep transcripts, analytics, quotas, and the mapping `{ your_chat_id ↔ adk session_id }` for product features. The ADK runtime does not require your Postgres; it’s for your UI/business logic.

# 7) Minimal flow you’ll implement

1. **Start ADK**: `python scripts/run_api_server.py` (from repo root). ([Google GitHub][1])
2. **Create a session** in your app (UUID); store it in Postgres; send that as `session_id` to ADK.
3. **Send a message** from your BFF to `POST /run_sse` with `{app_name:"chat", user_id, session_id, new_message:{role:"user", parts:[{text:"…"}]}}`. Stream events back to the browser. ([Google GitHub][6])
4. **Persist** user/assistant turns (optional) and token/latency metrics in Postgres.

# 8) Local dev vs. prod

* **Local**: you can debug with `adk web` (dev UI) or stay headless via `python scripts/run_api_server.py`. ([Google GitHub][2])
* **Prod**: ship the ADK service as its own container, behind your gateway. Your Next BFF is the only internet-facing caller. If/when you deploy to **Agent Engine**, you automatically get managed sessions (durable multi-turn memory). ([Google GitHub][8])

# 9) Testing & smoke checks

* ADK docs recommend hitting the **API Server** for automated tests before wiring the UI—great for CI. ([Google GitHub][1])

# 10) Deployment Configuration

## CORS for BFF Integration

The ADK service supports CORS configuration for cross-origin requests from your Next.js BFF:

- **Development**: Set `BFF_ORIGINS=http://localhost:3000` in `.env.local` and run `./scripts/dev.sh`
- **Production**: Use a reverse proxy (nginx, Cloudflare) instead of application-level CORS
- **No BFF**: If BFF is on the same origin or behind a reverse proxy, CORS is not needed—use the standard `./scripts/dev.sh`

See [bff-integration-guide.md](./bff-integration-guide.md) for complete CORS setup and troubleshooting.

## Environment Variables

All configurable settings are in `.env.local.example`:

| Variable | Purpose | Example |
|----------|---------|---------|
| `GOOGLE_API_KEY` | Gemini API credentials | (get from Google Cloud) |
| `BFF_ORIGINS` | CORS allowed origins | `http://localhost:3000,https://example.com` |
| `ADK_HOST` | Server binding address | `0.0.0.0` (for Docker), `127.0.0.1` (local) |
| `ADK_PORT` | Server port | `8000` |
| `ENVIRONMENT` | Deployment stage | `development`, `staging`, `production` |

## Containerization

The ADK service is designed to run in Docker. Example `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Copy project files
COPY pyproject.toml uv.lock ./
COPY app/ ./app/
COPY scripts/ ./scripts/

# Install dependencies
RUN uv sync --frozen

# Create non-root user
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# Expose API port
EXPOSE 8000

# Run with CORS enabled
CMD ["python", "scripts/run_api_server.py"]
```

Deploy with:

```bash
docker build -t adk-agent .
docker run -p 8000:8000 \
  -e GOOGLE_API_KEY=$GOOGLE_API_KEY \
  -e BFF_ORIGINS=https://yourbff.example.com \
  -e ADK_HOST=0.0.0.0 \
  adk-agent
```

## Service Integration

When deploying with your BFF:

1. **Start ADK service first** (has no external dependencies except Gemini API)
2. **Configure BFF** to call ADK at the service's internal URL (e.g., `http://adk-service:8000` in Kubernetes)
3. **Use reverse proxy** (Kong, Cloudflare, AWS ALB) to handle CORS between browser and BFF
4. **Monitor sessions**: ADK uses in-memory sessions by default (ephemeral). For production, consider persistence options

## Scaling Considerations

- **Stateless**: The ADK service itself is stateless (sessions managed in-memory by default)
- **Rate limiting**: Implement rate limiting at the BFF layer (per user, per session)
- **Token costs**: Monitor Gemini API usage (each request costs money)
- **Timeouts**: Set client-side timeouts to 60+ seconds (model inference can be slow)
- **Caching**: Cache session metadata in Supabase; consider caching common agent responses
