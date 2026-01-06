# BFF ↔︎ ADK Contract

This document defines how the Next.js BFF interacts with the ADK API server exposed by this repository.

## Endpoints

- `POST /apps/{app_name}/users/{user_id}/sessions`
  - Creates a new session. Provide `session_id` in the body to reuse a client ID; omit it to let ADK generate one.
  - Optional body:
    ```json
    {
      "session_id": "client-session-123",
      "state": {
        "context": "optional initial state",
        "agent_name": "oriane"
      },
      "events": []
    }
    ```
  - Response: full session payload (`id`, `app_name`, `user_id`, `state`, timestamps).
- `POST /run`
  - One-shot interaction; blocks until the agent finishes.
  - Request body:
    ```json
    {
      "app_name": "app",
      "user_id": "tester-1",
      "session_id": "session-123",
      "agent_name": "theo",
      "new_message": {
        "role": "user",
        "parts": [{"text": "Bonjour Oriane..."}]
      }
    }
    ```
  - Response: JSON array of ADK `Event` objects in chronological order. The last event contains the assistant response. Preserve the entire array for replay/debugging.
- `POST /run_sse`
  - Streaming counterpart returning Server-Sent Events. Same request payload as `/run`.
  - Response stream: each event emitted as `event: <type>\ndata: {...}`. Relay chunks to the browser; stop on `final_response`.
- `DELETE /apps/{app_name}/users/{user_id}/sessions/{session_id}`
  - Deletes a session when the client conversation ends.

## Request Construction Notes

- Always pass `app_name="app"` (matching `app/app.py`).
- Supply `agent_name` for every session/run; supported values: `oriane` (default if omitted), `theo`, `jade`. The chosen persona is stored in ADK session state and must stay constant for the session.
- Persona prompts are hot-loaded from Postgres on each `/run` or `/run_sse`; the latest published prompt becomes active immediately without restarting the service.
- Map your chat ID to `session_id`; store it in Supabase for continuity.
- Include a UUID or platform user ID in `user_id` for analytics/quotas.
- `new_message.parts` accepts multimodal payloads; initially supply text-only parts.

## Response Handling

- Event fields: `author`, `content.parts`, optional `tool_calls`, `errors`.
- For `/run`, process the array sequentially and persist both user and assistant turns.
- For `/run_sse`, stream events to the browser using the same SSE framing; the BFF should convert each chunk into its own SSE message.

## Error Semantics

- `404 Session not found`: create the session first. Idempotent session creation is safe.
- `409 Session already exists`: ignore; another request already created the session.
- `4xx/5xx` with `detail`: log and surface a generic error to the client; include `event_id` (if present) for ADK trace lookup.

## Idempotency & Retries

- Maintain `session_id` per conversation to dedupe; include a `client_message_id` field inside `state_delta` (if enabling advanced retry logic).
- When retrying `/run` after network issues, resubmit the same payload; ADK session state keeps prior turns.

## Security

- BFF is the sole caller. Keep the ADK server on a private network; egress requests should carry your service credentials if an auth layer is added later.
- Store `GOOGLE_API_KEY` in your secret manager; `.env.local` is for local-only use.

## Observability Hooks

- Use `event.id` to fetch traces via `/debug/trace/{event_id}` when debugging.
- Capture latency per request (server response time for `/run`, stream duration for `/run_sse`).
