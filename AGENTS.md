# Repository Guidelines

## Project Structure & Module Organization

- `app/` holds the ADK application code (`app.py`, agents, tools, config). Treat it as the root import when exposing the FastAPI server (`adk api_server app`).
- `docs/` collects functional specs, task backlogs, and supporting design notes. Update these before changing behaviour.
- `scripts/` contains helper automation (e.g., `dev.sh`) for running the service locally. Extend this directory instead of scattering ad-hoc scripts.
- `tests/` is reserved for smoke and regression suites. Mirror the module layout from `app/` to keep imports predictable.

## Build, Test, and Development Commands

- `uv python pin 3.11 && uv venv` ensures every contributor runs Python 3.11.13 in a local virtual environment.
- `source .venv/bin/activate` (or `.\.venv\Scripts\activate` on Windows) activates the venv.
- `uv pip install -e .` installs editable dependencies; prefer `uv pip sync` when a lockfile is added.
- `cp .env.local.example .env.local` then populate `GOOGLE_API_KEY` before starting the server.
- `./scripts/dev.sh` loads `.env.local` and launches `adk api_server app`.
- `uv run pytest` executes the Python test suite once tests are in place.

## Coding Style & Naming Conventions

- Target Python 3.11 syntax; default to 4-space indentation and snake_case for modules, functions, and filenames (`chat_agent.py`).
- Keep agent class names in PascalCase (e.g., `ChatAgent`) and configuration objects in snake_case dictionaries.
- Before committing, format with `uv run python -m black app tests` and lint with `uv run ruff check .` if these tools are added to `pyproject.toml`.

## Testing Guidelines

- Organise tests under `tests/` following the `test_<module>.py` pattern (`tests/test_smoke.py`).
- Use `pytest` fixtures to stub external services; mock ADK network calls to keep runs deterministic.
- Aim for coverage on session handling, `/run` API responses, and prompt loading logic.

## Commit & Pull Request Guidelines

- Write imperative, scope-focused commit messages (e.g., `Add smoke test for run_sse handler`). Reference task IDs from `docs/tasks.md` when relevant.
- PRs should describe behaviour changes, include reproduction steps, list test commands run, and link to the matching spec section. Add screenshots or curl transcripts when modifying API responses.

## Security & Configuration Tips

- Never commit real credentials. `.env.local` stays gitignored; rotate `GOOGLE_API_KEY` through your secrets manager for shared environments.
- Review `docs/tasks.md` T7 before exposing new endpoints or integrating with Supabase. Merge security-sensitive changes only after a second review.

## Multi-persona notes

- Implemented: `app/agents/chat_agent.py` reads personas from `docs/personas.yaml` (no code change needed to add a new persona). Current entries: Oriane (`main_agent_system_prompt.md`), Théo (`theo_agent_system_prompt.md`), and Jade (`jade_agent_system_prompt.md`). Prompts are read lazily and cached.
- BFF must include `agent_name` (`oriane` default, `theo`, or `jade`) when creating sessions and when calling `/run`/`/run_sse`. The value is stored in ADK session state; unknown names raise a client error upstream.
- ADK service remains stateless beyond in-memory session state. Database persistence and session bookkeeping stay in the BFF.
- Tests/docs updated to reflect the required `agent_name` field. Run `uv run pytest` after changes. For manual verification, hit `/run` once per persona and confirm the voice matches the prompt.
