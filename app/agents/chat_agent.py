"""Primary chat agent definition with multi-persona support."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Final, Optional, TYPE_CHECKING, Any

try:
    from google.adk import Agent as AdkAgent
except ImportError:  # pragma: no cover - optional dependency during scaffolding
    AdkAgent = None  # type: ignore[assignment]

if TYPE_CHECKING:
    from app.config.models import ModelConfig



@dataclass(frozen=True, slots=True)
class PersonaSpec:
    """Lightweight descriptor for a persona."""

    key: str
    description: str
    prompt_path: Optional[Path]
    prompt_text: Optional[str] = None
    agent_id: Optional[int] = None
    prompt_id: Optional[int] = None

    def load_prompt(self) -> str:
        """Read the persona prompt from disk."""
        if self.prompt_text is not None:
            return self.prompt_text
        if self.prompt_path is None:
            raise ValueError(f"Persona '{self.key}' has no prompt source configured.")
        return self.prompt_path.read_text(encoding="utf-8")


def load_persona_registry_from_database() -> Dict[str, PersonaSpec]:
    """Load persona definitions from Postgres for a shared source of truth."""
    from app.config.postgres import fetch_agent_records, get_postgres_config

    config = get_postgres_config()
    if not config:
        raise ValueError("Postgres is not configured for persona loading.")

    records = fetch_agent_records(config)
    if not records:
        raise ValueError("No agents found in the Postgres registry.")

    registry: Dict[str, PersonaSpec] = {}
    for record in records:
        agent_name = (record.get("agent_name") or "").strip()
        if not agent_name:
            continue
        prompt_text = record.get("system_prompt")
        if not isinstance(prompt_text, str) or not prompt_text.strip():
            raise ValueError(
                f"Agent '{agent_name}' is missing a system prompt in Postgres."
            )

        registry[agent_name.lower()] = PersonaSpec(
            key=agent_name.lower(),
            description=record.get("description") or "",
            prompt_path=None,
            prompt_text=prompt_text,
            agent_id=record.get("agent_id"),
            prompt_id=record.get("prompt_id"),
        )

    if not registry:
        raise ValueError("No valid agents were found in the Postgres registry.")

    return registry


def load_persona_registry() -> Dict[str, PersonaSpec]:
    """Resolve the persona registry from Postgres."""
    return load_persona_registry_from_database()


class ChatAgent:
    """Helper for constructing the primary chat agent."""

    DEFAULT_NAME: Final[str] = "interview_agent"
    DEFAULT_PERSONA_KEY: Final[str] = "oriane"

    def __init__(
        self,
        *,
        persona_registry: Optional[Dict[str, PersonaSpec]] = None,
        default_persona: str = DEFAULT_PERSONA_KEY,
        name: str = DEFAULT_NAME,
    ) -> None:
        self.persona_registry = persona_registry or load_persona_registry()
        self.default_persona = default_persona
        self.name = name
        self._persona_by_id: Dict[int, PersonaSpec] = {
            persona.agent_id: persona
            for persona in self.persona_registry.values()
            if persona.agent_id is not None
        }

    def build_adk_agent(
        self,
        *,
        model_config: "ModelConfig",
        tools: Optional[list[Any]] = None,
    ) -> "AdkAgent":
        """Instantiate a ``google.adk.Agent`` using the selected persona prompt.

        The persona is resolved per session via `session_state["agent_id"]` with a
        fallback to the default persona. This keeps the ADK app stateless; the BFF is
        responsible for persisting the chosen persona.
        """
        if AdkAgent is None:  # pragma: no cover - executed only if dependency missing
            raise ModuleNotFoundError(
                "google-adk is not installed. Install the package to build the agent."
            )

        from app.config.models import model_generation_kwargs

        return AdkAgent(
            name=self.name,
            model=model_config.model_name,
            instruction=self._instruction_for_context,
            description="Sociological interview agent with selectable personas.",
            tools=tools or [],
            **model_generation_kwargs(model_config),
        )

    # --------------------------------------------------------------------- #
    # Persona resolution helpers
    # --------------------------------------------------------------------- #
    def _extract_agent_id(self, context: Any) -> Optional[int]:
        """Best-effort extraction of agent_id from common ADK context shapes."""
        if not context:
            return None

        def normalize(val: Any) -> Optional[int]:
            if isinstance(val, bool):
                return None
            if isinstance(val, int):
                return val
            if isinstance(val, str) and val.strip():
                try:
                    return int(val.strip())
                except ValueError:
                    return None
            return None

        direct = normalize(getattr(context, "agent_id", None))
        if direct is not None:
            return direct

        for attr in ("request", "_request", "run_request"):
            req_obj = getattr(context, attr, None)
            if req_obj:
                if isinstance(req_obj, dict):
                    direct = normalize(req_obj.get("agent_id"))
                elif hasattr(req_obj, "dict"):
                    try:
                        direct = normalize(req_obj.dict().get("agent_id"))
                    except Exception:
                        direct = None
                elif hasattr(req_obj, "to_dict"):
                    try:
                        direct = normalize(req_obj.to_dict().get("agent_id"))
                    except Exception:
                        direct = None
                if direct is not None:
                    return direct

        session_state = getattr(context, "session_state", None)
        if isinstance(session_state, dict):
            direct = normalize(session_state.get("agent_id"))
            if direct is not None:
                return direct

        session_obj = getattr(context, "session", None)
        if session_obj is not None:
            state = getattr(session_obj, "state", None)
            if isinstance(state, dict):
                direct = normalize(state.get("agent_id"))
                if direct is not None:
                    return direct

        generic_state = getattr(context, "state", None)
        if isinstance(generic_state, dict):
            direct = normalize(generic_state.get("agent_id"))
            if direct is not None:
                return direct

        return None

    def _instruction_for_context(self, context: Any) -> str:
        """Return the system prompt for the active persona.

        ADK passes the run context here; we only need `session_state` to pick the
        persona. Unknown persona keys raise a ValueError to surface a 4xx upstream.
        """
        agent_id = self._extract_agent_id(context)
        if agent_id is None:
            persona = self.persona_registry.get(self.default_persona)
            if persona is None:
                raise ValueError(f"Unknown persona '{self.default_persona}'")
            return persona.load_prompt()

        persona = self._load_persona_from_database_by_id(agent_id)
        if persona is None:
            persona = self._persona_by_id.get(agent_id)
        if persona is None:
            raise ValueError(f"Unknown agent_id '{agent_id}'")

        return persona.load_prompt()

    def _load_persona_from_database_by_id(self, agent_id: int) -> Optional[PersonaSpec]:
        """Reload a persona by id from Postgres to pick up the latest prompt."""
        from app.config.postgres import fetch_agent_record_by_id, get_postgres_config

        config = get_postgres_config()
        if not config:
            return None

        record = fetch_agent_record_by_id(config, agent_id)
        if not record:
            return None

        agent_name = (record.get("agent_name") or "").strip()
        if not agent_name:
            return None

        prompt_text = record.get("system_prompt")
        if not isinstance(prompt_text, str) or not prompt_text.strip():
            raise ValueError(
                f"Agent '{agent_name}' is missing a system prompt in Postgres."
            )

        persona = PersonaSpec(
            key=agent_name.lower(),
            description=record.get("description") or "",
            prompt_path=None,
            prompt_text=prompt_text,
            agent_id=record.get("agent_id"),
            prompt_id=record.get("prompt_id"),
        )
        self.persona_registry[persona.key] = persona
        if persona.agent_id is not None:
            self._persona_by_id[persona.agent_id] = persona
        return persona


__all__ = [
    "ChatAgent",
    "PersonaSpec",
    "load_persona_registry",
    "load_persona_registry_from_database",
]
