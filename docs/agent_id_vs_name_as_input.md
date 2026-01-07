# Agent Selection: agent_id vs agent_name

This document outlines the code and contract changes needed to use `agent_id`
as the input for persona selection instead of `agent_name`.

## Current behavior

- Persona selection is based on `agent_name` from session state or request
  payloads (`/run`, `/run_sse`, session creation).
- `agent_id` is only used for logging and metadata (e.g., observability).

## Proposed behavior

- Persona selection should use `agent_id` as the source of truth.
- `agent_name` is no longer accepted for selection (avoid ambiguity).

## Required changes

### 1) BFF contract and request payloads

- **Change** request payloads for session creation, `/run`, and `/run_sse` to
  include `agent_id` instead of `agent_name`.
- **Update docs** in `docs/bff-contract.md`:
  - Replace references to `agent_name` with `agent_id`.
  - Document how `agent_id` is chosen (e.g., from `/agents` response).

### 2) API server logging

- Update request summarization and logging to accept `agent_id`.
- Keep `agent_name` in logs only if it is derivable from the database.

Files to update:
- `app/api_server.py`: `_summarize_run_payload` and `_resolve_persona_metadata`
  should accept/resolve `agent_id`.

### 3) Persona resolution in the agent

- Modify persona selection to use `agent_id` exclusively.
- Add a lookup helper to fetch a persona by ID with the latest published prompt.

Files to update:
- `app/agents/chat_agent.py`:
  - Add `_extract_agent_id` from context and session state.
  - Add `_resolve_persona_key` to map `agent_id` to a persona.
  - Update `_instruction_for_context` to use `agent_id` when present.
- `app/config/postgres.py`:
  - Add `fetch_agent_record_by_id(config, agent_id)` that returns the latest
    published prompt for that agent ID.

### 4) `/agents` endpoint and client flows

- Ensure `/agents` includes `id` so the BFF can store and send `agent_id`.
- Update any client-side persona selection to use `agent_id`.

Files to update:
- `app/api_server.py`: `list_agents` should include `id` (agent_id).
- `docs/bff-contract.md`: describe how to consume `/agents`.

### 5) Tests

- Update tests to pass `agent_id` in request payloads and session state.
- Add/adjust hot-reload tests to use `agent_id` paths.

Files to update:
- `tests/test_api.py`
- `tests/test_smoke.py`
- `tests/test_prompt_hot_reload.py`
- `tests/test_bff_contract_validation.py`

## Backward compatibility (optional)

If you need a migration window:

- Accept both `agent_id` and `agent_name`.
- Prioritize `agent_id` when present.
- Remove the fallback once all callers send `agent_id`.

## Notes

- `agent_id` is stable across renames, while `agent_name` is human-readable.
- The DB schema already provides `public.agents.id`, which should be used as
  the canonical identifier.  
