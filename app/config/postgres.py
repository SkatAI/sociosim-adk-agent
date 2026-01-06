"""Postgres configuration and agent prompt loading helpers."""

from __future__ import annotations

from dataclasses import dataclass
import os
import re
from typing import Optional

import psycopg
from psycopg import conninfo, sql
from psycopg.rows import dict_row

DEFAULT_AGENTS_TABLE = "public.agents"
DEFAULT_PROMPTS_TABLE = "public.agent_prompts"
DEFAULT_PROMPT_COLUMN = "system_prompt"


@dataclass(frozen=True, slots=True)
class PostgresConfig:
    """Connection settings for a Postgres-backed persona registry."""

    dsn: str
    agents_table: str = DEFAULT_AGENTS_TABLE
    prompts_table: str = DEFAULT_PROMPTS_TABLE
    prompt_column: str = DEFAULT_PROMPT_COLUMN


def _normalized_env(name: str) -> Optional[str]:
    value = os.getenv(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def _validate_identifier(value: str, label: str) -> str:
    if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", value):
        raise ValueError(f"{label} must be a valid SQL identifier.")
    return value


def _split_table_name(table_name: str) -> tuple[str, str]:
    if "." in table_name:
        schema, table = table_name.split(".", 1)
    else:
        schema, table = "public", table_name
    return _validate_identifier(schema, "Schema"), _validate_identifier(table, "Table")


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

    agents_table = _normalized_env("AGENTS_TABLE") or DEFAULT_AGENTS_TABLE
    prompts_table = _normalized_env("AGENTS_PROMPT_TABLE") or DEFAULT_PROMPTS_TABLE
    prompt_column = _normalized_env("AGENTS_PROMPT_COLUMN") or DEFAULT_PROMPT_COLUMN
    _split_table_name(agents_table)
    _split_table_name(prompts_table)
    _validate_identifier(prompt_column, "Prompt column")

    return PostgresConfig(
        dsn=dsn,
        agents_table=agents_table,
        prompts_table=prompts_table,
        prompt_column=prompt_column,
    )


def fetch_agent_records(config: PostgresConfig) -> list[dict]:
    """Return agent_name, description, and system prompts from Postgres."""
    agents_schema, agents_table = _split_table_name(config.agents_table)
    prompts_schema, prompts_table = _split_table_name(config.prompts_table)
    prompt_column = sql.Identifier(config.prompt_column)
    query = sql.SQL(
        "select a.id as agent_id, a.agent_name, a.description, "
        "p.prompt_id, p.{prompt_column} as system_prompt "
        "from {agents_schema}.{agents_table} as a "
        "join (select distinct on (agent_id) agent_id, id as prompt_id, "
        "{prompt_column} "
        "from {prompts_schema}.{prompts_table} "
        "where published = true "
        "order by agent_id, version desc) as p "
        "on p.agent_id = a.id "
        "order by a.agent_name"
    ).format(
        prompt_column=prompt_column,
        agents_schema=sql.Identifier(agents_schema),
        agents_table=sql.Identifier(agents_table),
        prompts_schema=sql.Identifier(prompts_schema),
        prompts_table=sql.Identifier(prompts_table),
    )

    with psycopg.connect(config.dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            return list(cursor.fetchall())


def fetch_agent_record(config: PostgresConfig, agent_name: str) -> Optional[dict]:
    """Return a single agent record with the latest published prompt."""
    agents_schema, agents_table = _split_table_name(config.agents_table)
    prompts_schema, prompts_table = _split_table_name(config.prompts_table)
    prompt_column = sql.Identifier(config.prompt_column)
    query = sql.SQL(
        "select a.id as agent_id, a.agent_name, a.description, "
        "p.prompt_id, p.{prompt_column} as system_prompt "
        "from {agents_schema}.{agents_table} as a "
        "join (select distinct on (agent_id) agent_id, id as prompt_id, "
        "{prompt_column} "
        "from {prompts_schema}.{prompts_table} "
        "where published = true "
        "order by agent_id, version desc) as p "
        "on p.agent_id = a.id "
        "where lower(a.agent_name) = lower(%s) "
        "order by a.agent_name"
    ).format(
        prompt_column=prompt_column,
        agents_schema=sql.Identifier(agents_schema),
        agents_table=sql.Identifier(agents_table),
        prompts_schema=sql.Identifier(prompts_schema),
        prompts_table=sql.Identifier(prompts_table),
    )

    with psycopg.connect(config.dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (agent_name,))
            return cursor.fetchone()


def fetch_agent_summaries(config: PostgresConfig) -> list[dict]:
    """Return agent_name and description from Postgres."""
    schema, table = _split_table_name(config.agents_table)
    query = sql.SQL(
        "select agent_name, description from {}.{} order by agent_name"
    ).format(
        sql.Identifier(schema),
        sql.Identifier(table),
    )

    with psycopg.connect(config.dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            return list(cursor.fetchall())


__all__ = [
    "PostgresConfig",
    "fetch_agent_record",
    "fetch_agent_records",
    "fetch_agent_summaries",
    "get_postgres_config",
]
