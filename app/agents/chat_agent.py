"""Primary chat agent definition with multi-persona support."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Final, Optional, TYPE_CHECKING, Any

import yaml

try:
    from google.adk import Agent as AdkAgent
except ImportError:  # pragma: no cover - optional dependency during scaffolding
    AdkAgent = None  # type: ignore[assignment]

if TYPE_CHECKING:
    from app.config.models import ModelConfig

REPO_ROOT: Final[Path] = Path(__file__).resolve().parents[2]
PROMPTS_DIR: Final[Path] = REPO_ROOT / "docs" / "prompts"
PERSONA_CONFIG_PATH: Final[Path] = REPO_ROOT / "docs" / "personas.yaml"


@dataclass(frozen=True, slots=True)
class PersonaSpec:
    """Lightweight descriptor for a persona."""

    key: str
    description: str
    prompt_path: Path

    def load_prompt(self) -> str:
        """Read the persona prompt from disk."""
        return self.prompt_path.read_text(encoding="utf-8")


def load_persona_registry(
    config_path: Path = PERSONA_CONFIG_PATH,
) -> Dict[str, PersonaSpec]:
    """Load persona definitions from YAML so new personas can be added without code changes."""
    if not config_path.exists():
        raise FileNotFoundError(f"Persona config not found at {config_path}")

    data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    raw_personas = data.get("personas") if isinstance(data, dict) else None
    if not isinstance(raw_personas, dict) or not raw_personas:
        raise ValueError(
            f"Persona config at {config_path} must define a 'personas' mapping."
        )

    registry: Dict[str, PersonaSpec] = {}
    for key, cfg in raw_personas.items():
        if not isinstance(cfg, dict):
            raise ValueError(f"Persona '{key}' must map to a dict.")

        prompt_path_raw = cfg.get("prompt_path")
        description = cfg.get("description") or ""
        if not prompt_path_raw:
            raise ValueError(f"Persona '{key}' must declare prompt_path.")

        prompt_path = Path(prompt_path_raw)
        if not prompt_path.is_absolute():
            prompt_path = config_path.parent / prompt_path

        if not prompt_path.exists():
            raise FileNotFoundError(
                f"Prompt file for persona '{key}' not found at {prompt_path}"
            )

        registry[key.lower()] = PersonaSpec(
            key=key.lower(),
            description=description,
            prompt_path=prompt_path,
        )

    return registry


class ChatAgent:
    """Helper for constructing the primary chat agent."""

    DEFAULT_NAME: Final[str] = "interview_agent"
    DEFAULT_PERSONA_KEY: Final[str] = "oriane"

    def __init__(
        self,
        *,
        persona_registry: Optional[Dict[str, PersonaSpec]] = None,
        persona_config_path: Path = PERSONA_CONFIG_PATH,
        default_persona: str = DEFAULT_PERSONA_KEY,
        name: str = DEFAULT_NAME,
    ) -> None:
        self.persona_registry = persona_registry or load_persona_registry(
            persona_config_path
        )
        self.default_persona = default_persona
        self.name = name
        self._prompt_cache: Dict[str, str] = {}

    def build_adk_agent(
        self,
        *,
        model_config: "ModelConfig",
        tools: Optional[list[Any]] = None,
    ) -> "AdkAgent":
        """Instantiate a ``google.adk.Agent`` using the selected persona prompt.

        The persona is resolved per session via `session_state["agent_name"]` with a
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
    def _resolve_persona_key(self, context: Any) -> str:
        """Pick a persona key based on request/session hints or fallback to default."""
        candidate = self._extract_agent_name(context)
        if candidate and candidate in self.persona_registry:
            return candidate
        if candidate and candidate not in self.persona_registry:
            # Ignore unknown/irrelevant values (e.g., root agent name passed by ADK).
            return self.default_persona
        return self.default_persona

    def _extract_agent_name(self, context: Any) -> Optional[str]:
        """Best-effort extraction of agent_name from common ADK context shapes."""
        if not context:
            return None

        def normalize(val: Any) -> Optional[str]:
            if isinstance(val, str) and val.strip():
                candidate = val.strip().lower()
                # Ignore the root agent name (ADK may pass it here).
                if candidate == self.name.lower():
                    return None
                return candidate
            return None

        # Direct attribute
        direct = normalize(getattr(context, "agent_name", None))
        if direct:
            return direct

        # Request payloads (dict-like or objects with .dict()/.to_dict())
        for attr in ("request", "_request", "run_request"):
            req_obj = getattr(context, attr, None)
            if req_obj:
                if isinstance(req_obj, dict):
                    direct = normalize(req_obj.get("agent_name"))
                elif hasattr(req_obj, "dict"):
                    try:
                        direct = normalize(req_obj.dict().get("agent_name"))
                    except Exception:
                        direct = None
                elif hasattr(req_obj, "to_dict"):
                    try:
                        direct = normalize(req_obj.to_dict().get("agent_name"))
                    except Exception:
                        direct = None
                if direct:
                    return direct

        # Session state (common ADK pattern)
        session_state = getattr(context, "session_state", None)
        if isinstance(session_state, dict):
            direct = normalize(
                session_state.get("agent_name") or session_state.get("persona")
            )
            if direct:
                return direct

        # Session object with state attribute
        session_obj = getattr(context, "session", None)
        if session_obj is not None:
            state = getattr(session_obj, "state", None)
            if isinstance(state, dict):
                direct = normalize(state.get("agent_name") or state.get("persona"))
                if direct:
                    return direct

        # Generic state attribute
        generic_state = getattr(context, "state", None)
        if isinstance(generic_state, dict):
            direct = normalize(
                generic_state.get("agent_name") or generic_state.get("persona")
            )
            if direct:
                return direct

        return None

    def _instruction_for_context(self, context: Any) -> str:
        """Return the system prompt for the active persona.

        ADK passes the run context here; we only need `session_state` to pick the
        persona. Unknown persona keys raise a ValueError to surface a 4xx upstream.
        """
        persona_key = self._resolve_persona_key(context)
        if persona_key not in self.persona_registry:
            raise ValueError(f"Unknown persona '{persona_key}'")

        if persona_key not in self._prompt_cache:
            self._prompt_cache[persona_key] = self.persona_registry[
                persona_key
            ].load_prompt()

        return self._prompt_cache[persona_key]


__all__ = [
    "ChatAgent",
    "PersonaSpec",
    "PROMPTS_DIR",
    "PERSONA_CONFIG_PATH",
    "load_persona_registry",
]
