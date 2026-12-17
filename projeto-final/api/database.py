"""Configuração e escopo das conexões relacionais."""

import os
from collections.abc import Iterator
from pathlib import Path

from dotenv import dotenv_values
from fastapi import Request
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


def database_url() -> URL:
    """O Compose injeta POSTGRES_HOST. A execução local usa SQLite por padrão."""
    settings = {
        **dotenv_values(Path(__file__).resolve().parent.parent / ".env"),
        **os.environ,
    }
    if settings.get("DATABASE_URL"):
        return make_url(settings["DATABASE_URL"])
    if not settings.get("POSTGRES_HOST"):
        return make_url("sqlite:///./catalogo.sqlite3")
    required = ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB")
    missing = [key for key in required if not settings.get(key)]
    if missing:
        raise RuntimeError("Preencha as variáveis " + ", ".join(missing))
    return URL.create(
        "postgresql+psycopg",
        username=settings["POSTGRES_USER"],
        password=settings["POSTGRES_PASSWORD"],
        host=settings["POSTGRES_HOST"],
        port=int(settings.get("POSTGRES_PORT", "5432")),
        database=settings["POSTGRES_DB"],
    )


def build_engine(url: URL | str) -> Engine:
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite":
        options = {}
        if parsed.database in (None, "", ":memory:"):
            options["poolclass"] = StaticPool
        return create_engine(
            parsed, connect_args={"check_same_thread": False}, **options
        )
    return create_engine(parsed, pool_pre_ping=True)


def session_for_request(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        yield session
