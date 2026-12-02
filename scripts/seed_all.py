from __future__ import annotations

import asyncio
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_config
from scripts.seed_modulo1 import seed_modulo_1_en_sesion
from scripts.seed_modulo2 import seed_modulo_2_en_sesion
from scripts.seed_modulo3 import seed_modulo_3_en_sesion
from scripts.seed_modulo4 import seed_modulo_4_en_sesion


async def seed_all_en_sesion(sesion: AsyncSession) -> None:
    """Siembra de forma idempotente los 4 módulos reales (200 tarjetas + 4 exámenes)."""
    await seed_modulo_1_en_sesion(sesion)
    await seed_modulo_2_en_sesion(sesion)
    await seed_modulo_3_en_sesion(sesion)
    await seed_modulo_4_en_sesion(sesion)


async def seed_all() -> None:
    cfg = get_config()
    connect_args: dict[str, object] = {
        "timeout": cfg.DB_CONNECT_TIMEOUT,
        "statement_cache_size": cfg.DB_STATEMENT_CACHE_SIZE,
        "prepared_statement_cache_size": cfg.DB_STATEMENT_CACHE_SIZE,
    }
    if cfg.DB_STATEMENT_CACHE_SIZE == 0:
        connect_args["prepared_statement_name_func"] = lambda: f"__asyncpg_{uuid.uuid4().hex}__"

    engine = create_async_engine(cfg.DATABASE_URL, echo=False, connect_args=connect_args)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as sesion:
        await seed_all_en_sesion(sesion)

    await engine.dispose()
    print("Seed completo finalizado: 4 módulos, 200 tarjetas reales y 4 Exámenes Finales.")


if __name__ == "__main__":
    asyncio.run(seed_all())
