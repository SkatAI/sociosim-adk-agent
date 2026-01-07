"""Postgres configuration and agent prompt loading helpers."""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Optional

import psycopg
from psycopg import conninfo
from psycopg.rows import dict_row


@dataclass(frozen=True, slots=True)
class PostgresConfig:
    """Connection settings for a Postgres-backed persona registry."""

    dsn: str


def _normalized_env(name: str) -> Optional[str]:
    value = os.getenv(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def get_postgres_config() -> Optional[PostgresConfig]:
    """Build a Postgres config from environment variables, if provided."""
    dsn = (
        _normalized_env("SOCIOSIM_DATABASE_URL")
        or _normalized_env("DATABASE_URL")
        or _normalized_env("POSTGRES_DSN")
    )
    if not dsn:
        host = _normalized_env("POSTGRES_HOST")
        user = _normalized_env("POSTGRES_USER")
        password = _normalized_env("POSTGRES_PASSWORD") or ""
        database = _normalized_env("POSTGRES_DB")
        port = _normalized_env("POSTGRES_PORT") or "5432"
        if host and user and database:
            conn_kwargs = {
                "host": host,
                "user": user,
                "dbname": database,
                "port": port,
            }
            if password:
                conn_kwargs["password"] = password
            dsn = conninfo.make_conninfo(**conn_kwargs)

    if not dsn:
        return None

    return PostgresConfig(dsn=dsn)


def fetch_agent_records(config: PostgresConfig) -> list[dict]:
    """Return agent_name, description, and system prompts from Postgres."""
    query = (
        "select distinct on (a.id) "
        "a.id as agent_id, a.agent_name, a.description, "
        "p.id as prompt_id, p.system_prompt "
        "from public.agents as a "
        "join public.agent_prompts as p on a.id = p.agent_id "
        "where p.published = true "
        "order by a.id, p.version desc"
    )

    with psycopg.connect(config.dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            return list(cursor.fetchall())


def fetch_agent_record_by_id(config: PostgresConfig, agent_id: int) -> Optional[dict]:
    """Return a single agent record with the latest published prompt by id."""
    query = (
        "select a.id as agent_id, a.agent_name, a.description, "
        "p.id as prompt_id, p.version, p.last_edited, "
        "p.edited_by, p.published, p.last_edited, p.system_prompt "
        "from public.agents as a "
        "join public.agent_prompts as p on a.id = p.agent_id "
        "where a.id = %s "
        "and p.published = true "
        "order by p.version desc "
        "limit 1"
    )

    with psycopg.connect(config.dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (agent_id,))
            return cursor.fetchone()


def fetch_agent_summaries(config: PostgresConfig) -> list[dict]:
    """Return agent_name and description from Postgres."""
    query = "select id as agent_id, agent_name, description from public.agents order by agent_name"

    with psycopg.connect(config.dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            return list(cursor.fetchall())


__all__ = [
    "PostgresConfig",
    "fetch_agent_record_by_id",
    "fetch_agent_records",
    "fetch_agent_summaries",
    "get_postgres_config",
]
