# Observability

This service logs request metadata to help trace `/run` and `/run_sse` calls
without exposing sensitive content.

## Request logging

- Requests to `/run` and `/run_sse` emit a single INFO log line after the
  response is produced.
- The log includes request metadata (method, path, status, user/session IDs) and
  a truncated preview of the first user message (max 200 chars).
- For `/run_sse`, the log includes the persona identifiers resolved from
  Postgres:
  - `agent_id` from `public.agents`
  - `prompt_id` from the latest published row in `public.agent_prompts`

## Redaction guidance

- Do not log full conversation transcripts or raw prompts.
- Keep any message preview short and remove PII upstream in the BFF if needed.
