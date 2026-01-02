"""Tests for Postgres configuration helpers."""

from __future__ import annotations

from psycopg import conninfo

from app.config.postgres import get_postgres_config


def test_get_postgres_config_from_dsn(monkeypatch):
    monkeypatch.setenv("SOCIOSIM_DATABASE_URL", "postgresql://user:pass@db:5432/app")

    config = get_postgres_config()

    assert config is not None
    assert config.dsn == "postgresql://user:pass@db:5432/app"


def test_get_postgres_config_from_parts(monkeypatch):
    monkeypatch.delenv("SOCIOSIM_DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PORT", "5432")
    monkeypatch.setenv("POSTGRES_DB", "app")
    monkeypatch.setenv("POSTGRES_USER", "user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret")

    config = get_postgres_config()

    assert config is not None
    parsed = conninfo.conninfo_to_dict(config.dsn)
    assert parsed["host"] == "db"
    assert parsed["port"] == "5432"
    assert parsed["dbname"] == "app"
    assert parsed["user"] == "user"


def test_get_postgres_config_returns_none_when_missing(monkeypatch):
    monkeypatch.delenv("SOCIOSIM_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("POSTGRES_DSN", raising=False)
    monkeypatch.delenv("POSTGRES_HOST", raising=False)
    monkeypatch.delenv("POSTGRES_USER", raising=False)
    monkeypatch.delenv("POSTGRES_DB", raising=False)

    assert get_postgres_config() is None
