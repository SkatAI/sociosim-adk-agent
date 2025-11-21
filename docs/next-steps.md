# Next Steps

## 1. Server-Side Session Handling (Required)

- Install and wire `google.adk.sessions.InMemorySessionService` directly in `app/app.py` so the exported runtime exposes a session service instance.
- Update `create_app()` to construct an `InMemoryRunner` with that session service, and add helper functions for session creation (`create_session(user_id, session_id=None, state=None)`).
- Extend the API layer:
  - Implement a helper that creates sessions automatically when `/run` or `/run_sse` is called with a new `session_id`.
  - Ensure the FastAPI endpoints return `201` when a new session is minted and `200` when reused.
  - Keep Supabase out of this service: the BFF will persist transcripts outside.

## 2. Contract Hardening

- Add tests (FastAPI TestClient + MockRunner) asserting:
  - `/run` creates a session implicitly on first call.
  - Missing `app_name`, `session_id`, or `new_message` yields `422`.
  - `/run_sse` emits streaming events and closes with `final_response`.
  - `/apps/app/users/{user}/sessions/{session}` DELETE returns `204` and removes state.
- Update `docs/bff-contract.md` to note that the server now auto-creates sessions and specify the response codes.

## 3. Optional Enhancements

- Add observability hooks (structured logging for each `/run` call and session length).
- Provide an environment toggle to switch between `InMemorySessionService` and future stores without code changes.
- Document API examples in README after the implicit-session change.
