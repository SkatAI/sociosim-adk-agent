# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- Postgres-backed persona registry loader for shared agent prompts.
- `GET /agents` endpoint for listing persona names and descriptions from Postgres.
- Custom API server wrapper (`scripts/run_api_server.py`) to attach additional routes.
- Hot-reload tests for prompt updates on `/run` and `/run_sse`.

### Changed
- Personas now load exclusively from Postgres (no local YAML/prompt fallback).
- Docker and dev scripts run the custom API server wrapper by default.
- Test suite updated to cover `/agents` and Postgres configuration helpers.
- Persona selection now uses `agent_id` (UUID) instead of `agent_name`.
- Prompts hot-load per request from the latest published row in `public.agent_prompts`.
- Postgres queries now assume fixed schema (`public.agents`, `public.agent_prompts`).
- `/agents` response includes `agent_id` for client selection.
