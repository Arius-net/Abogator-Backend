from __future__ import annotations

from typing import Any

from app.core.config import get_config
from app.core.errores import DemasiasiasPeticiones


async def _incrementar_contador(
    redis: Any,
    clave: str,
    ventana_seg: int,
    limite: int,
) -> int:
    """
    Contador de ventana fija real en Redis.
    Fija el TTL únicamente al iniciar la ventana (contador == 1) o si falta TTL,
    para no reiniciar la expiración en cada petición.
    """
    contador: int = await redis.incr(clave)
    if contador == 1:
        await redis.expire(clave, ventana_seg)
    else:
        ttl_actual: int = await redis.ttl(clave)
        if ttl_actual < 0:
            await redis.expire(clave, ventana_seg)

    if contador > limite:
        ttl: int = await redis.ttl(clave)
        raise DemasiasiasPeticiones(detalle={"retry_after": max(ttl, 1)})

    return contador


async def verificar_rate_login(
    redis: Any,
    ip: str,
    correo: str,
) -> None:
    """10 intentos de login cada 15 min por IP+correo (06 §3)."""
    cfg = get_config()
    clave = f"rl:login:{ip}:{correo.lower()}"
    ventana = cfg.LOGIN_VENTANA_MIN * 60
    await _incrementar_contador(redis, clave, ventana, cfg.LOGIN_MAX_INTENTOS)


async def verificar_rate_usuario(
    redis: Any,
    usuario_id: str,
) -> None:
    """Peticiones por minuto por usuario autenticado (default: 300/min)."""
    cfg = get_config()
    clave = f"rl:usr:{usuario_id}"
    await _incrementar_contador(redis, clave, 60, cfg.RATE_LIMIT_USUARIO_MIN)
