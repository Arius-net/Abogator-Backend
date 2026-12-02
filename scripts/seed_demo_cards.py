from __future__ import annotations

import asyncio
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_config
from app.esquemas.contenido import ContenidoInteractivo, EscenarioJefe
from app.modelos.contenido import Sprint, Tarjeta
from app.modelos.enums import TipoTarjeta


def _crear_datos_tarjeta(sprint_id: int, tipo: TipoTarjeta, numero: int) -> dict:
    ci = {
        "veredictos": {
            "legal": {
                "resultado": "incorrecto",
                "d_presupuesto": 0,
                "d_reputacion": -5,
                "d_velocidad": 10,
                "d_riesgo": 25,
            },
            "ilegal": {
                "resultado": "correcto",
                "d_presupuesto": -5,
                "d_reputacion": 5,
                "d_velocidad": -10,
                "d_riesgo": -20,
            },
            "condicional": {
                "resultado": "parcial",
                "d_presupuesto": 0,
                "d_reputacion": 0,
                "d_velocidad": 0,
                "d_riesgo": 5,
            },
            "escalar": {
                "resultado": "incorrecto",
                "d_presupuesto": -10,
                "d_reputacion": 0,
                "d_velocidad": -5,
                "d_riesgo": 0,
            },
        },
        "evidencia": None,
        "micro_pregunta": {
            "tipo": "por_que",
            "enunciado": "Por que esta accion es contraria a la ley de privacidad?",
            "opciones": [
                {
                    "id": 1,
                    "texto": "Vulnera el consentimiento informado y el principio de proporcionalidad.",
                    "es_correcta": True,
                },
                {
                    "id": 2,
                    "texto": "Porque la empresa debe reducir costos de servidores.",
                    "es_correcta": False,
                },
            ],
        },
    }

    if tipo == TipoTarjeta.evidencia:
        ci["evidencia"] = {
            "requerida": True,
            "formato": "codigo",
            "nombre_archivo": "tracker.js",
            "contenido_texto": "const tracker = new Analytics();\ntracker.recordKeystrokes();\ntracker.sendData();",
            "lineas_infractoras": [2],
        }
        ci["micro_pregunta"] = {
            "tipo": "por_que",
            "enunciado": "¿Por qué la línea de código señalada constituye una infracción?",
            "opciones": [
                {
                    "id": 1,
                    "texto": "tracker.recordKeystrokes() en linea 2 captura sin consentimiento",
                    "es_correcta": True,
                },
                {
                    "id": 2,
                    "texto": "const tracker = new Analytics() en linea 1 consume mucha RAM",
                    "es_correcta": False,
                },
            ],
        }
    elif tipo == TipoTarjeta.justificacion:
        ci["micro_pregunta"] = {
            "tipo": "justificacion",
            "enunciado": "Selecciona el fundamento legal aplicable a este tratamiento de datos.",
            "opciones": [
                {"id": 1, "texto": "Articulo 16 Constitucional y LFPDPPP", "es_correcta": True},
                {"id": 2, "texto": "Codigo de Comercio Art. 89", "es_correcta": False},
            ],
        }

    return {
        "id": uuid.uuid4(),
        "version": 1,
        "sprint_id": sprint_id,
        "tipo": tipo,
        "categoria": "privacidad",
        "personaje_nombre": f"Personaje {numero}",
        "personaje_rol": "Ingeniero de Software",
        "iniciales": f"P{numero}",
        "texto": f"Situacion {numero}: Un directivo solicita registrar pulsaciones de teclado en laptops laborales sin notificar a los empleados.",
        "explicacion": "El monitoreo secreto de comunicaciones laborales viola el derecho a la intimidad y proteccion de datos personales.",
        "nota_abogado": "El consentimiento expreso es indispensable para datos sensibles.",
        "array_palabras_trampa": ["secreto", "sin notificar"],
        "contenido_interactivo": ci,
        "activa": True,
        "actualizado_en": datetime.now(timezone.utc),
    }


async def seed() -> None:
    cfg = get_config()
    connect_args: dict[str, object] = {
        "timeout": cfg.DB_CONNECT_TIMEOUT,
        "statement_cache_size": cfg.DB_STATEMENT_CACHE_SIZE,
        "prepared_statement_cache_size": cfg.DB_STATEMENT_CACHE_SIZE,
    }
    if cfg.DB_STATEMENT_CACHE_SIZE == 0:
        connect_args["prepared_statement_name_func"] = lambda: f"__asyncpg_{uuid.uuid4().hex}__"

    engine = create_async_engine(
        cfg.DATABASE_URL,
        echo=False,
        connect_args=connect_args,
    )
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as sesion:
        sesion: AsyncSession

        # Sembrar primero el contenido real del Módulo 1 (desactiva demos viejas de sprints 1..5)
        from scripts.seed_modulo1 import seed_modulo_1_en_sesion

        await seed_modulo_1_en_sesion(sesion)

        sprints_normales = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 19, 20, 21, 22, 23]

        for sprint_id in sprints_normales:
            res = await sesion.execute(
                select(Tarjeta).where(Tarjeta.sprint_id == sprint_id, Tarjeta.activa == True)
            )
            existentes = res.scalars().all()
            normales_ok = sum(1 for t in existentes if t.tipo == TipoTarjeta.normal) >= 6
            evidencias_ok = sum(1 for t in existentes if t.tipo == TipoTarjeta.evidencia) >= 3
            just_ok = sum(1 for t in existentes if t.tipo == TipoTarjeta.justificacion) >= 1
            if normales_ok and evidencias_ok and just_ok:
                print(f"Sprint {sprint_id} ya tiene suficientes tarjetas.")
                continue

            tarjetas_a_crear = []
            normales_existentes = sum(1 for t in existentes if t.tipo == TipoTarjeta.normal)
            evidencias_existentes = sum(1 for t in existentes if t.tipo == TipoTarjeta.evidencia)
            just_existentes = sum(1 for t in existentes if t.tipo == TipoTarjeta.justificacion)

            for i in range(normales_existentes + 1, 7 + 1):
                tarjetas_a_crear.append(
                    Tarjeta(**_crear_datos_tarjeta(sprint_id, TipoTarjeta.normal, i))
                )
            for i in range(evidencias_existentes + 1, 3 + 1):
                tarjetas_a_crear.append(
                    Tarjeta(**_crear_datos_tarjeta(sprint_id, TipoTarjeta.evidencia, i + 6))
                )
            for i in range(just_existentes + 1, 1 + 1):
                tarjetas_a_crear.append(
                    Tarjeta(**_crear_datos_tarjeta(sprint_id, TipoTarjeta.justificacion, 10))
                )

            if tarjetas_a_crear:
                sesion.add_all(tarjetas_a_crear)
                await sesion.commit()
                print(f"Sprint {sprint_id}: creadas {len(tarjetas_a_crear)} tarjetas.")

        examenes = [6, 12, 18, 24]
        horas_crisis = [0, 0, 0, 6, 6, 6, 24, 24, 72, 72]
        for examen_id in examenes:
            examen = await sesion.get(Sprint, examen_id)
            if examen is None:
                continue

            escenario_valido = False
            if isinstance(examen.escenario_jefe, dict):
                try:
                    EscenarioJefe.model_validate(examen.escenario_jefe)
                    escenario_valido = True
                except Exception:
                    escenario_valido = False

            if escenario_valido:
                print(f"Examen {examen_id} ya tiene un escenario válido.")
                continue

            res_tarjetas_mod = await sesion.execute(
                select(Tarjeta)
                .join(Sprint, Sprint.id == Tarjeta.sprint_id)
                .where(
                    Sprint.modulo_id == examen.modulo_id,
                    Sprint.es_examen == False,
                    Tarjeta.activa == True,
                )
                .limit(10)
            )
            tarjetas_modulo = list(res_tarjetas_mod.scalars())
            if len(tarjetas_modulo) < 10:
                print(
                    f"Saltando examen {examen_id}: solo hay {len(tarjetas_modulo)} tarjetas activas en el módulo {examen.modulo_id}."
                )
                continue

            decisiones = []
            for idx, tarjeta in enumerate(tarjetas_modulo, start=1):
                decisiones.append(
                    {
                        "orden": idx,
                        "tarjeta_id": str(tarjeta.id),
                        "hora_crisis": horas_crisis[idx - 1],
                        "replica_jefe": f"Decisión {idx}: ¿Con qué fundamento legal sostienes tu veredicto ante el comité de crisis?",
                        "fundamentos": [
                            {
                                "id": 1,
                                "texto": "Cumplimiento normativo aplicable, consentimiento informado y contención de riesgo legal.",
                                "es_correcta": True,
                            },
                            {
                                "id": 2,
                                "texto": "Criterio comercial de velocidad de despliegue por encima de la normativa vigente.",
                                "es_correcta": False,
                            },
                        ],
                    }
                )

            escenario_raw = {
                "nombre_jefe": "Lic. Rodrigo Voraz",
                "titulo_crisis": f"Crisis Legal en Producción (Módulo {examen.modulo_id})",
                "descripcion": "El sistema central enfrenta una auditoría e incidente crítico con riesgo de sanción regulatoria.",
                "hp_inicial": 100,
                "dano_por_golpe": 20,
                "segundos_decision": 15,
                "segundos_contraargumento": 8,
                "decisiones": decisiones,
            }
            escenario_validado = EscenarioJefe.model_validate(escenario_raw)
            examen.escenario_jefe = escenario_validado.model_dump(mode="json")
            await sesion.commit()
            print(f"Cargado escenario válido de jefe para Sprint {examen_id} (Examen).")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
