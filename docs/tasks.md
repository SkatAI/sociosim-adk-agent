# Epic: Stand up an ADK-based headless chat service

we are using uv (>=0.7.20) as our python manager

```
adk-agent/
├─ pyproject.toml
├─ README.md
├─ .env.local.example     # template for local secrets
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
│  └─ dev.sh               # exports env, runs `adk api_server`
└─ tests/
   └─ test_smoke.py        # basic run sanity (optional)
```


## T0 — Project scaffolding

**Goal:** Create a clean ADK-only Python repo that exposes `/run` and `/run_sse`.

* **T0.1 Create repo structure**
    The current folder is `adk-agent/`. the `app/` folder is the root of the ADK app.
    Prepare a local (gitignored) `./.env.local` by copying from `.env.local.example` and inserting the `GOOGLE_API_KEY`.

    Prompts are stored in Postgres (see `public.agent_prompts`).

  * **Actions:**
    * Create folders: `app/agents/`, `app/tools/`, `app/config/`, `scripts/`, `tests/`.
    * Add `pyproject.toml`, `README.md`,  and minimal `__init__.py` files.
  * **Deliverables:** Repo skeleton committed.
  * **Acceptance criteria:** Repo clones cleanly; no stray files; README describes purpose at high level.

* **T0.2 Dependency & environment setup**

  * **Actions:**

    * Add ADK and runtime deps in `pyproject.toml`.
    * Document the project Python version (3.11.13) and `uv` workflow in the README, including `uv python pin 3.11`, `uv venv`, and the expected `uv` version (0.7.20 or newer).
    * Provide the commands for installing dependencies (`uv pip install -e .` or `uv pip sync`) once the venv is active.
  * **Deliverables:** Locked deps; environment instructions in README.
  * **Acceptance criteria:** A new machine following the README can create the venv and run `uv pip install -e .` successfully.

---

## T1 — Agent definition (keep your current prompts)

**Goal:** Port your chatbot’s system prompt into an ADK Agent.

* **T1.1 Import prompts**

  * **Actions:**

    * Import `BASE_SYSTEM_PROMPT` content from your current Python file into `app/agents/chat_agent.py` as the agent’s system instruction.
  * **Deliverables:** `chat_agent.py` with clear docstring citing origin of the prompt.
  * **Acceptance criteria:** Prompt text matches the original (byte-for-byte where applicable).

* **T1.2 Build ADK app object**

  * **Actions:**

    * Create `app/app.py` that instantiates:

      * The model config (Gemini; temperature/top_p defaults).
      * A single “chat” Agent that uses the system prompt above.
      * The Runner/App registration with `app_name="chat"`.
  * **Deliverables:** `app.py` exporting the ADK app.
  * **Acceptance criteria:** App loads without raising; `adk` CLI can discover it.

---

## T2 — API server bring-up (headless)

**Goal:** Run ADK as a headless service (no UI), exposing `/run` and `/run_sse`.

* **T2.1 Local run script**

  * **Actions:**

    * Add `scripts/dev.sh` (or .bat) to export env vars and start `adk api_server app`.
  * **Deliverables:** Script file + README instructions.
  * **Acceptance criteria:** Running the script starts a FastAPI server locally with `/run` and `/run_sse` visible.

* **T2.2 Health and smoke check**

  * **Actions:**

    * Add a smoke test in `tests/test_smoke.py` that hits the API (no UI) and validates a minimal agent response.
  * **Deliverables:** Test file and a CI config (optional).
  * **Acceptance criteria:** Tests pass locally; server returns HTTP 200 and a valid event stream for a trivial prompt.

---

## T3 — Session strategy

**Goal:** Decide and configure where ADK session state lives (authoritative context).

* **T3.1 Choose dev session backend**

  * **Actions:**

    * Start with ADK’s default local/in-memory session service for development.
    * Document tradeoffs (ephemeral, single-process).
  * **Deliverables:** Config note in README; explicit setting in `app.py` if needed.
  * **Acceptance criteria:** Sessions persist across turns while the process lives.

* **T3.2 Plan for persistent sessions (later)**

  we use a Supabase database to store the sessions. Supabase and postgres are already installed and running outside this repo.

  for the local dev environment you can connect on local postgres with

  ```bash
  psql -h localhost -p 54322 -U postgres postgres
  ```

  * **Actions:**

    * Add a README section on switching to a persistent session service (e.g., SQLite/managed Agent Engine Sessions) and required env flags.
  * **Deliverables:** Documentation only.
  * **Acceptance criteria:** Clear instructions to swap backends without code refactor.

---

## T3.3 — Persona registry in Postgres

**Goal:** Load persona prompts from the shared Postgres database to keep one source of truth.

* **Actions:**
    * Add Postgres connection settings via `SOCIOSIM_DATABASE_URL` (or `POSTGRES_*` vars).
    * Read `agent_name`, `description`, and `system_prompt` from `public.agents`.
    * Load personas exclusively from Postgres (`public.agents` + latest published prompt in `public.agent_prompts`).
* **Deliverables:** Minimal Postgres loader in `app/config/postgres.py` and updated README/env template.
* **Acceptance criteria:** When DB credentials are provided, personas resolve from Postgres.

---

## T4 — Contract with the Next.js BFF (no code, but precise spec)

The BFF is a Next.js app that is running in a separate repo.

**Goal:** Specify the interface the BFF will use to talk to ADK.

* **T4.1 Define request/response contract**

  * **Actions:**

    * Document request fields the BFF must send to ADK: `app_name`, `user_id`, `session_id`, `new_message` (role+parts).
    * Document that BFF must use `/run_sse` for streaming and `/run` for batch.
    * Enumerate expected event types from ADK (model delta, final message, tool call/result, error).
  * **Deliverables:** `docs/bff-contract.md`.
  * **Acceptance criteria:** A developer unfamiliar with ADK can implement the BFF proxy from this doc alone.

* **T4.2 CORS & networking policy**

  * **Actions:**

    * Decide: ADK server is private; only BFF can reach it.
    * Document host/port, auth approach (service-to-service), and timeouts.
  * **Deliverables:** Network diagram in README or `/docs/architecture.png` (can be ASCII).
  * **Acceptance criteria:** No browser → ADK direct calls; only BFF allowed.

---

## T5 — Supabase integration plan (data you own)

**Goal:** Specify what is stored in Postgres vs. what remains in ADK sessions.

* **T5.1 Data model spec (no migrations yet)**

  * **Actions:**

    * Document tables you will maintain in Supabase:

      * `agent_sessions(id, user_id, adk_session_id, title, created_at, last_activity_at, ...)`
      * `messages(id, agent_session_id, role, content, tokens_in, tokens_out, latency_ms, tool_calls_json, created_at)`
    * Clarify that ADK session state remains in ADK’s backend and is the authoritative context.
  * **Deliverables:** `docs/data-model.md`.
  * **Acceptance criteria:** Entities and relationships are unambiguous; indexing and retention are noted.

* **T5.2 Mapping policy**

  * **Actions:**

    * Define where `{your_chat_id ↔ adk_session_id}` is created and looked up (BFF).
    * Define retry/idempotency spec (client_message_id to dedupe).
  * **Deliverables:** Section in `docs/bff-contract.md`.
  * **Acceptance criteria:** Duplicate submissions are safely deduped as per doc.

---

## T6 — Observability & quotas

**Goal:** Ensure traceability and guardrails from day one.

* **T6.1 Event logging plan**

  * **Actions:**

    * Decide which ADK events are logged (start/finish, tool calls, errors).
    * Define where logs live (stdout + optional file sink).
    * Define PII redaction rules.
  * **Deliverables:** `docs/observability.md`.
  * **Acceptance criteria:** Reproducible trace for any run; no sensitive leakage in logs.

* **T6.2 Metrics & limits**

  * **Actions:**

    * Specify counters: requests, tokens in/out, latency, error rates.
    * Specify per-user quotas enforced by BFF (document thresholds).
  * **Deliverables:** Section in `docs/observability.md`.
  * **Acceptance criteria:** Metrics list is concrete and implementable.

---

## T7 — Security baseline

**Goal:** Lock down secrets and access.

* **T7.1 Secrets handling**

  * **Actions:**

    * Use env vars for `GOOGLE_API_KEY`; check in a `.env.local.example` template and instruct devs to copy it to `.env.local`.
    * Keep `.env.local` out of version control (gitignored); document local vs. prod secret management.
  * **Deliverables:** `.env.local.example`, README section.
  * **Acceptance criteria:** No secrets in repo; devs can run locally after copying `.env.local.example` to `.env.local`.

* **T7.2 Service exposure**

  * **Actions:**

    * Document that ADK API server runs on a private network (or behind gateway); BFF is the only caller.
    * Add note on IP allowlists or service account auth between BFF and ADK.
  * **Deliverables:** Security section in README.
  * **Acceptance criteria:** Clear deployment posture; no public endpoints for ADK.

---

## T8 — Local developer experience

**Goal:** Make it easy to run and iterate locally.

* **T8.1 One-command dev**

  * **Actions:**

    * `scripts/dev.sh` to source `.env.local` and start `adk api_server app`.
    * Document ports and sample curl commands for `/run` and `/run_sse`.
  * **Deliverables:** Script + README examples.
  * **Acceptance criteria:** New dev can get a streaming response locally with one command.

* **T8.2 Minimal CI smoke**

  * **Actions:**

    * Add a CI job that installs deps and runs the smoke test.
  * **Deliverables:** CI config file.
  * **Acceptance criteria:** CI turns red if the server fails to start or respond.

---

## T9 — Deployment baseline

**Goal:** Containerize and define a deploy target (can be placeholder).

* **T9.1 Container spec**

  * **Actions:**

    * Add Dockerfile with non-root user, healthcheck, and minimal image.
    * Document required env vars and ports.
  * **Deliverables:** Dockerfile + README deploy section.
  * **Acceptance criteria:** Image builds locally; container runs and serves `/run`.

* **T9.2 Runtime topology**

  * **Actions:**

    * Document that ADK runs as a separate service next to the Next.js app; only BFF can call it.
    * Add scaling note (stateless app; session backend choice dictates horizontal scale readiness).
  * **Deliverables:** Architecture section in README.
  * **Acceptance criteria:** Clear, reproducible deployment steps (no ambiguity).

---

## T10 — Future-facing (optional but planned)

**Goal:** Prepare for iterative enhancements without re-architecture.

* **T10.1 Tools directory & policy**

  * **Actions:**

    * Create `app/tools/` with placeholder doc on how to add a tool (inputs/outputs, auth).
  * **Deliverables:** Skeleton file + docs.
  * **Acceptance criteria:** Adding a tool later won’t require reshaping the repo.

* **T10.2 Memory strategy**

  * **Actions:**

    * Document optional long-term memory (e.g., Memory Bank) and how to store pointers/summaries in Supabase.
  * **Deliverables:** `docs/memory.md`.
  * **Acceptance criteria:** Clear toggle path to enable durable memory later.

---

# Definition of Done (DoD)

* You can start the ADK service locally with one command and receive a streamed response that follows your original system prompt.
* There is a documented, unambiguous contract for the Next.js BFF to call `/run_sse`.
* Session ownership is explicit (ADK backend), with a mapping plan for your Supabase records.
* Secrets, logging, and basic observability are documented and actionable.
* The repo is containerized and ready for a private deployment where only the BFF can call it.

Want me to generate the actual README skeletons and checklist files (still no code), so your coding agent can copy-paste tasks directly into issues?
