from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_config

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        cfg = get_config()
        connect_args: dict[str, object] = {
            "timeout": cfg.DB_CONNECT_TIMEOUT,
            "statement_cache_size": cfg.DB_STATEMENT_CACHE_SIZE,
            "prepared_statement_cache_size": cfg.DB_STATEMENT_CACHE_SIZE,
        }
        if cfg.DB_STATEMENT_CACHE_SIZE == 0:
            connect_args["prepared_statement_name_func"] = (
                lambda: f"__asyncpg_{uuid.uuid4().hex}__"
            )

        _engine = create_async_engine(
            cfg.DATABASE_URL,
            echo=False,
            pool_pre_ping=True,
            pool_size=cfg.DB_POOL_SIZE,
            max_overflow=cfg.DB_MAX_OVERFLOW,
            connect_args=connect_args,
        )
    return _engine


def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=_get_engine(),
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
    return _session_factory


async def get_sesion() -> AsyncGenerator[AsyncSession, None]:
    """Dependencia FastAPI que provee una sesión por petición."""
    async with _get_session_factory()() as sesion:
        yield sesion


async def cerrar_engine() -> None:
    """Cierra el engine al apagar la aplicación."""
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
