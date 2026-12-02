from __future__ import annotations

import asyncio
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_config
from app.esquemas.contenido import ContenidoInteractivo, EscenarioJefe
from app.modelos.contenido import Sprint, Tarjeta
from app.modelos.enums import TipoTarjeta

NAMESPACE_MODULO_4 = uuid.UUID("7f3c9d10-4b2a-4c8e-9a11-400000000004")


def _tid(slug: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE_MODULO_4, slug)


def _v(
    correcto: str,
    parcial: str | None = None,
    *,
    p_ok: int = 0,
    r_ok: int = 10,
    v_ok: int = 0,
    g_ok: int = -15,
    p_bad: int = -5,
    r_bad: int = -10,
    v_bad: int = 5,
    g_bad: int = 25,
) -> dict[str, dict[str, Any]]:
    base: dict[str, dict[str, Any]] = {}
    for clave in ("legal", "ilegal", "condicional", "escalar"):
        if clave == correcto:
            base[clave] = {
                "resultado": "correcto",
                "d_presupuesto": p_ok,
                "d_reputacion": r_ok,
                "d_velocidad": v_ok,
                "d_riesgo": g_ok,
            }
        elif parcial is not None and clave == parcial:
            base[clave] = {
                "resultado": "parcial",
                "d_presupuesto": -5,
                "d_reputacion": 0,
                "d_velocidad": -5,
                "d_riesgo": 5,
            }
        else:
            base[clave] = {
                "resultado": "incorrecto",
                "d_presupuesto": p_bad,
                "d_reputacion": r_bad,
                "d_velocidad": v_bad,
                "d_riesgo": g_bad,
            }
    return base


def _card(
    *,
    slug: str,
    sprint_id: int,
    tipo: TipoTarjeta,
    categoria: str,
    personaje_nombre: str,
    personaje_rol: str,
    iniciales: str,
    texto: str,
    explicacion: str,
    nota_abogado: str,
    palabras_trampa: list[str],
    veredictos: dict[str, dict[str, Any]],
    micro_enunciado: str,
    op_correcta: str,
    op_incorrecta: str,
    evidencia: dict[str, Any] | None = None,
    correcta_es_id_2: bool = False,
) -> dict[str, Any]:
    micro_tipo = "justificacion" if tipo == TipoTarjeta.justificacion else "por_que"
    opciones = (
        [
            {"id": 1, "texto": op_incorrecta, "es_correcta": False},
            {"id": 2, "texto": op_correcta, "es_correcta": True},
        ]
        if correcta_es_id_2
        else [
            {"id": 1, "texto": op_correcta, "es_correcta": True},
            {"id": 2, "texto": op_incorrecta, "es_correcta": False},
        ]
    )
    ci_raw = {
        "veredictos": veredictos,
        "evidencia": evidencia,
        "micro_pregunta": {
            "tipo": micro_tipo,
            "enunciado": micro_enunciado,
            "opciones": opciones,
        },
    }
    ci_validado = ContenidoInteractivo.model_validate(ci_raw)
    ci_validado.validar_para_tipo_tarjeta(tipo.value)
    return {
        "id": _tid(slug),
        "version": 1,
        "sprint_id": sprint_id,
        "tipo": tipo,
        "categoria": categoria,
        "personaje_nombre": personaje_nombre,
        "personaje_rol": personaje_rol,
        "iniciales": iniciales,
        "texto": texto,
        "explicacion": explicacion,
        "nota_abogado": nota_abogado,
        "array_palabras_trampa": palabras_trampa,
        "contenido_interactivo": ci_validado.model_dump(mode="json"),
        "activa": True,
    }


SPRINTS_MODULO_4_META: dict[int, tuple[str, str]] = {
    19: (
        "Contratos electrónicos y firma digital",
        "Valida equivalencia funcional, firma electrónica avanzada y conservación NOM-151.",
    ),
    20: (
        "Términos, clickwrap y browsewrap",
        "Asegura consentimiento contractual verificable y cambios legales a tus términos.",
    ),
    21: (
        "SLA, responsabilidad y SaaS B2B",
        "Negocia niveles de servicio, topes de responsabilidad, fuerza mayor y DPA.",
    ),
    22: (
        "Propiedad intelectual y freelancers",
        "Protege el código fuente con obra por encargo, cesión de derechos y cláusulas de PI.",
    ),
    23: (
        "Comercio electrónico y PROFECO",
        "Cumple con LFPC Art. 76 bis, precios claros, suscripciones transparentes y cero dark patterns.",
    ),
    24: (
        "Examen Final · Serie A y PROFECO",
        "Supera la auditoría contractual de Serie A y defiende el negocio ante PROFECO.",
    ),
}


def construir_tarjetas_modulo_4() -> list[dict[str, Any]]:
    tarjetas: list[dict[str, Any]] = []

    # =========================================================================
    # SPRINT 19: Contratos electrónicos y firma digital (6N + 3E + 1J)
    # =========================================================================
    tarjetas.extend(
        [
            _card(
                slug="m4-s19-n1",
                sprint_id=19,
                tipo=TipoTarjeta.normal,
                categoria="Firma electrónica",
                personaje_nombre="Fernanda Castillo",
                personaje_rol="VP de Ventas Enterprise",
                iniciales="FC",
                texto=(
                    "Un cliente corporativo en México firmó nuestro contrato SaaS con e.firma del SAT y "
                    "constancia de conservación NOM-151 emitida por un PSC acreditado. Finanzas duda si tiene validez "
                    "sin papel impreso."
                ),
                explicacion=(
                    "En México rige el principio de equivalencia funcional: el contrato celebrado por medios electrónicos "
                    "con firma electrónica avanzada y constancia NOM-151 tiene plena validez y fuerza probatoria."
                ),
                nota_abogado="Código de Comercio Arts. 89, 89 bis y 97; NOM-151-SCFI-2016.",
                palabras_trampa=["sin papel impreso", "constancia de conservación NOM-151"],
                veredictos=_v("legal", "condicional"),
                micro_enunciado="¿Por qué este contrato electrónico es plenamente válido sin papel?",
                op_correcta="Por la equivalencia funcional del Código de Comercio y la integridad garantizada por NOM-151.",
                op_incorrecta="Solo los contratos firmados con pluma azul en papel tienen validez ante un juez.",
            ),
            _card(
                slug="m4-s19-n2",
                sprint_id=19,
                tipo=TipoTarjeta.normal,
                categoria="Suplantación de firma",
                personaje_nombre="Braulio Méndez",
                personaje_rol="Ejecutivo Comercial",
                iniciales="BM",
                texto=(
                    "Para cerrar el trimestre hoy, nuestro vendedor pegó una imagen PNG recortada de la firma autógrafa "
                    "del director del cliente en el PDF del contrato sin su autorización por correo ni plataforma."
                ),
                explicacion=(
                    "Pegar la imagen de la firma de un tercero sin su consentimiento ni trazabilidad constituye falsificación "
                    "de documento y nulidad absoluta por falta de consentimiento."
                ),
                nota_abogado="Código Civil Federal Art. 1794 (consentimiento); CPF Art. 243 (falsificación de documentos).",
                palabras_trampa=["imagen PNG recortada", "sin su autorización"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Qué consecuencia legal tiene pegar la firma escaneada de otro sin permiso?",
                op_correcta="El contrato carece de consentimiento válido y constituye falsificación de documento.",
                op_incorrecta="Es válido si el vendedor promete mandar el correo de confirmación después.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s19-n3",
                sprint_id=19,
                tipo=TipoTarjeta.normal,
                categoria="Integridad documental",
                personaje_nombre="Hugo Salgado",
                personaje_rol="Operations Manager",
                iniciales="HS",
                texto=(
                    "Vamos a firmar contratos B2B anuales de alto monto mediante firma electrónica simple (clic en enlace), "
                    "pero implementando verificación de identidad, log de IP, sello de tiempo y constancia NOM-151."
                ),
                explicacion=(
                    "La firma electrónica simple es válida en contratos mercantiles que no exijan formalidad notarial, "
                    "siempre que existan mecanismos de atribución e integridad (logs + NOM-151) para evitar repudio."
                ),
                nota_abogado="Código de Comercio Art. 90 y Art. 93: mensaje de datos íntegro y atribuible.",
                palabras_trampa=["firma electrónica simple", "alto monto"],
                veredictos=_v("condicional", "legal"),
                micro_enunciado="¿De qué depende que una firma electrónica simple resista un litigio mercantil?",
                op_correcta="De acreditar atribución al firmante, identidad y conservación íntegra (logs y NOM-151).",
                op_incorrecta="De que el archivo PDF tenga contraseña de apertura de 4 dígitos.",
            ),
            _card(
                slug="m4-s19-n4",
                sprint_id=19,
                tipo=TipoTarjeta.normal,
                categoria="Alteración post-firma",
                personaje_nombre="Daniela Orozco",
                personaje_rol="Analista de Facturación",
                iniciales="DO",
                texto=(
                    "Después de que el cliente firmó digitalmente el contrato, notamos un error en la tarifa y editamos "
                    "el PDF ya firmado para subir el precio 15% sin avisarle ni recabar una nueva firma."
                ),
                explicacion=(
                    "Modificar un documento electrónico después de firmado rompe su integridad criptográfica (hash), invalida "
                    "la alteración unilateral y puede configurar fraude o falsificación."
                ),
                nota_abogado="Código de Comercio Art. 93 (integridad del mensaje de datos); CCF Art. 1797.",
                palabras_trampa=["editamos el PDF ya firmado", "sin avisarle"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Cómo debe corregirse legalmente un error en un contrato ya firmado?",
                op_correcta="Mediante un convenio modificatorio o adenda firmada por ambas partes.",
                op_incorrecta="Editando el PDF en el servidor mientras el cliente no descargue su copia.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s19-n5",
                sprint_id=19,
                tipo=TipoTarjeta.normal,
                categoria="Facultades de representación",
                personaje_nombre="Rebeca Serrano",
                personaje_rol="Deal Desk Lead",
                iniciales="RS",
                texto=(
                    "Un cliente corporativo quiere cerrar un contrato multianual de $2,000,000 MXN firmado con la cuenta "
                    "de correo de un becario sin verificar si cuenta con poder notarial para actos de administración."
                ),
                explicacion=(
                    "Aun con firma electrónica perfecta, si el firmante carece de facultades de representación de la sociedad, "
                    "el contrato puede ser inoponible o nulo frente a la empresa cliente; debe validarse el poder."
                ),
                nota_abogado="LGSM Art. 10; Código de Comercio: identidad técnica no sustituye capacidad jurídica.",
                palabras_trampa=["becario", "sin verificar si cuenta con poder"],
                veredictos=_v("escalar", "condicional"),
                micro_enunciado="¿Por qué debe escalarse a Legal antes de firmar con alguien sin facultades verificadas?",
                op_correcta="Porque si el firmante no tiene poder vigente, la sociedad puede desconocer la obligación.",
                op_incorrecta="Porque los becarios no pueden usar correo electrónico corporativo.",
            ),
            _card(
                slug="m4-s19-n6",
                sprint_id=19,
                tipo=TipoTarjeta.normal,
                categoria="Actos ante fedatario",
                personaje_nombre="Gabriel Luna",
                personaje_rol="Director Financiero",
                iniciales="GL",
                texto=(
                    "En nuestra ronda Serie A planeamos otorgar poderes notariales e inscribir el aumento de capital social "
                    "mediante un simple botón de 'Acepto' en nuestra plataforma interna, omitiendo totalmente al notario."
                ),
                explicacion=(
                    "La equivalencia funcional tiene excepciones: los actos que la ley exige en escritura pública o póliza "
                    "ante fedatario (como poderes societarios y reformas estatutarias) no pueden sustituirse por un clic."
                ),
                nota_abogado="Código de Comercio Art. 93 bis; LGSM Arts. 5 y 194.",
                palabras_trampa=["simple botón de 'Acepto'", "omitiendo totalmente al notario"],
                veredictos=_v("ilegal", "escalar"),
                micro_enunciado="¿Por qué no basta un botón 'Acepto' para otorgar poderes notariales o reformas de capital?",
                op_correcta="Porque la ley exige formalidad ante fedatario público (notario o corredor) para su validez.",
                op_incorrecta="Porque los botones web no funcionan en navegadores del Registro Público.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s19-e1",
                sprint_id=19,
                tipo=TipoTarjeta.evidencia,
                categoria="Auditoría de firma",
                personaje_nombre="Sergio Quiroz",
                personaje_rol="Backend Engineer",
                iniciales="SQ",
                texto=(
                    "Revisamos el endpoint que registra la firma electrónica de contratos SaaS. Inspecciona el código "
                    "y marca la línea que destruye la trazabilidad probatoria del consentimiento."
                ),
                explicacion=(
                    "La línea 4 omite guardar el hash SHA-256 del documento, el sello de tiempo y la IP/evidencia del firmante, "
                    "y encima marca `verified = True` sin verificar nada, impidiendo probar integridad en juicio."
                ),
                nota_abogado="Código de Comercio Arts. 90 y 93: la conservación íntegra requiere hash y evidencia de atribución.",
                palabras_trampa=["trazabilidad probatoria", "firma electrónica"],
                veredictos=_v("ilegal", "condicional"),
                micro_enunciado="¿Por qué la línea señalada invalida la fuerza probatoria de la firma digital?",
                op_correcta="Marca la firma como verificada sin guardar hash del documento, sello de tiempo ni prueba de identidad.",
                op_incorrecta="Porque usa un diccionario de Python en lugar de una tupla.",
                evidencia={
                    "requerida": True,
                    "formato": "codigo",
                    "nombre_archivo": "signature_service.py",
                    "contenido_texto": (
                        "def record_contract_signature(contract_id, user_email):\n"
                        "    record = {'contract_id': contract_id, 'email': user_email}\n"
                        "    # Skip hashing PDF and timestamping to save storage\n"
                        "    record.update({'doc_hash': None, 'ip': None, 'verified': True})\n"
                        "    db.save_signature(record)"
                    ),
                    "lineas_infractoras": [4],
                },
            ),
            _card(
                slug="m4-s19-e2",
                sprint_id=19,
                tipo=TipoTarjeta.evidencia,
                categoria="Cláusula de prueba",
                personaje_nombre="Mariana Vega",
                personaje_rol="Legal Counsel",
                iniciales="MV",
                texto=(
                    "Nuestro nuevo contrato maestro incluye una cláusula sobre contratos electrónicos. Señala la línea "
                    "que resulta abusiva y nula al pretender impedir que el cliente impugne falsificaciones."
                ),
                explicacion=(
                    "La línea 3 intenta renunciar por adelantado al derecho del cliente a objetar alteraciones o suplantaciones "
                    "en los servidores del proveedor, lo cual es nulo por vulnerar debido proceso y buena fe."
                ),
                nota_abogado="Código de Comercio Art. 90 bis; CCF Art. 1796 y Art. 1830.",
                palabras_trampa=["cláusula", "impedir que el cliente impugne"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Por qué es inválida la cláusula señalada en la línea 3?",
                op_correcta="Pretende dar fe absoluta unilateral a los logs del proveedor e impedir impugnar alteraciones o suplantación.",
                op_incorrecta="Porque menciona mensajes de datos electrónicos en español.",
                correcta_es_id_2=True,
                evidencia={
                    "requerida": True,
                    "formato": "clausula",
                    "nombre_archivo": "clausula_medios_electronicos.txt",
                    "contenido_texto": (
                        "1. Las partes aceptan celebrar adendas mediante mensajes de datos.\n"
                        "2. Cada parte conservará copia íntegra con constancia NOM-151.\n"
                        "3. El Cliente renuncia irrevocablemente a objetar la autenticidad de cualquier PDF almacenado por el Proveedor, aun ante indicios de alteración.\n"
                        "4. Las notificaciones surtirán efecto en los correos señalados."
                    ),
                    "lineas_infractoras": [3],
                },
            ),
            _card(
                slug="m4-s19-e3",
                sprint_id=19,
                tipo=TipoTarjeta.evidencia,
                categoria="Conservación de contratos",
                personaje_nombre="Emilio Paredes",
                personaje_rol="DevOps Engineer",
                iniciales="EP",
                texto=(
                    "Infraestructura configuró la política de retención del bucket donde se guardan los contratos mercantiles "
                    "firmados. Marca la línea que viola el plazo legal mínimo de conservación en México."
                ),
                explicacion=(
                    "La línea 3 elimina automáticamente los contratos firmados a los 90 días, violando la obligación del "
                    "Código de Comercio de conservar libros, registros y mensajes de datos mercantiles por al menos 10 años."
                ),
                nota_abogado="Código de Comercio Art. 46 y Art. 49 (conservación mínima de 10 años).",
                palabras_trampa=["política de retención", "plazo legal mínimo"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Cuál es el plazo legal mínimo de conservación de contratos mercantiles en México?",
                op_correcta="Al menos 10 años conforme a los artículos 46 y 49 del Código de Comercio, no 90 días.",
                op_incorrecta="Basta con 30 días mientras la factura esté pagada.",
                evidencia={
                    "requerida": True,
                    "formato": "codigo",
                    "nombre_archivo": "s3_contracts_lifecycle.yaml",
                    "contenido_texto": (
                        "rules:\n"
                        "  - id: purge-signed-contracts\n"
                        "    expiration_days: 90\n"
                        "    prefix: signed_contracts/\n"
                        "    status: Enabled"
                    ),
                    "lineas_infractoras": [3],
                },
            ),
            _card(
                slug="m4-s19-j1",
                sprint_id=19,
                tipo=TipoTarjeta.justificacion,
                categoria="Marco de firma digital",
                personaje_nombre="Juez Mercantil Oral",
                personaje_rol="Tribunal Superior",
                iniciales="JM",
                texto=(
                    "Durante un juicio ejecutivo mercantil, la contraparte objeta que el contrato SaaS se firmó por internet "
                    "con e.firma y constancia de conservación. ¿Qué fundamento legal respalda su plena validez?"
                ),
                explicacion=(
                    "Los artículos 89 a 97 del Código de Comercio y la NOM-151-SCFI-2016 consagran la equivalencia funcional "
                    "de los mensajes de datos, la firma electrónica y la conservación íntegra de documentos digitales."
                ),
                nota_abogado="Código de Comercio (Título Segundo: Del Comercio Electrónico) y NOM-151-SCFI-2016.",
                palabras_trampa=["firmó por internet", "e.firma"],
                veredictos=_v("legal"),
                micro_enunciado="Selecciona el fundamento legal aplicable a la validez de contratos y firmas electrónicas.",
                op_correcta="Código de Comercio Arts. 89 a 97 (equivalencia funcional y firma electrónica) y NOM-151-SCFI-2016.",
                op_incorrecta="Ley Federal de Armas de Fuego y Explosivos Art. 15.",
            ),
        ]
    )

    # =========================================================================
    # SPRINT 20: Términos, clickwrap y browsewrap (6N + 3E + 1J)
    # =========================================================================
    tarjetas.extend(
        [
            _card(
                slug="m4-s20-n1",
                sprint_id=20,
                tipo=TipoTarjeta.normal,
                categoria="Browsewrap inválido",
                personaje_nombre="Valeria Campos",
                personaje_rol="Product Designer",
                iniciales="VC",
                texto=(
                    "Para no agregar fricción al registro, quitamos la casilla de aceptación y pusimos en letra gris de 8px "
                    "al pie de página: 'El mero uso del sitio implica aceptar nuestros Términos y Condiciones'."
                ),
                explicacion=(
                    "El esquema browsewrap oculto sin acción afirmativa del usuario carece de prueba sólida de consentimiento "
                    "expreso e informado y suele desestimarse ante tribunales y PROFECO."
                ),
                nota_abogado="LFPC Art. 76 bis; CCF Art. 1803: el consentimiento electrónico requiere manifestación inequívoca.",
                palabras_trampa=["quitamos la casilla", "mero uso del sitio"],
                veredictos=_v("ilegal", "condicional"),
                micro_enunciado="¿Por qué falla legalmente un enlace oculto tipo browsewrap?",
                op_correcta="No acredita que el usuario conoció ni aceptó activamente los términos antes de contratar.",
                op_incorrecta="Porque el color gris está prohibido por el Código de Comercio.",
            ),
            _card(
                slug="m4-s20-n2",
                sprint_id=20,
                tipo=TipoTarjeta.normal,
                categoria="Clickwrap robusto",
                personaje_nombre="Andrés Molina",
                personaje_rol="Mobile Lead",
                iniciales="AM",
                texto=(
                    "En el alta de cuenta implementamos una casilla desmarcada por defecto ('He leído y acepto los Términos "
                    "v2.1'), con enlace visible al texto completo, guardando versión, fecha UTC e ID de usuario."
                ),
                explicacion=(
                    "El clickwrap con casilla desmarcada por defecto, acceso previo al documento y bitácora versionada "
                    "es el estándar de oro para demostrar consentimiento contractual válido."
                ),
                nota_abogado="Clickwrap verificable: consentimiento expreso + versionado inmutable.",
                palabras_trampa=["casilla desmarcada por defecto", "guardando versión"],
                veredictos=_v("legal"),
                micro_enunciado="¿Qué elemento hace especialmente sólido a este flujo de clickwrap?",
                op_correcta="Acción afirmativa del usuario sobre casilla desmarcada + registro auditable de versión y fecha.",
                op_incorrecta="Obligar al usuario a imprimir el documento y enviarlo por fax.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s20-n3",
                sprint_id=20,
                tipo=TipoTarjeta.normal,
                categoria="Cambios unilaterales",
                personaje_nombre="Patricio Nava",
                personaje_rol="Head of Growth",
                iniciales="PN",
                texto=(
                    "Queremos cambiar silenciosamente los Términos hoy para duplicar el precio de planes vigentes y añadir "
                    "una penalización por salida sin avisar a los clientes actuales porque 'ya dicen que pueden cambiar'."
                ),
                explicacion=(
                    "Las cláusulas de modificación unilateral retroactiva o sorpresiva sin aviso previo ni derecho de "
                    "terminación sin penalización son abusivas y nulas."
                ),
                nota_abogado="LFPC Art. 90 (cláusulas abusivas en contratos de adhesión); CCF Art. 1797.",
                palabras_trampa=["cambiar silenciosamente", "sin avisar"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Cómo deben implementarse cambios sustanciales a los Términos y Condiciones?",
                op_correcta="Notificando con anticipación razonable y permitiendo cancelar sin penalización si el usuario no acepta.",
                op_incorrecta="Editando el HTML de madrugada sin cambiar la fecha de actualización.",
            ),
            _card(
                slug="m4-s20-n4",
                sprint_id=20,
                tipo=TipoTarjeta.normal,
                categoria="Cláusula abusiva",
                personaje_nombre="Ximena Duarte",
                personaje_rol="Customer Success",
                iniciales="XD",
                texto=(
                    "Copiamos unos Términos de una startup en EE.UU. que obligan a consumidores mexicanos a litigar cualquier "
                    "reclamo de $199 MXN exclusivamente en arbitraje presencial en Delaware, renunciando a PROFECO."
                ),
                explicacion=(
                    "Imponer jurisdicción extranjera gravosa y renunciar a derechos irrenunciables del consumidor en contratos "
                    "de adhesión B2C en México es nulo de pleno derecho."
                ),
                nota_abogado="LFPC Art. 1 (derechos irrenunciables) y Art. 90 fracc. VI (sumisión a tribunales extranjeros).",
                palabras_trampa=["arbitraje presencial en Delaware", "renunciando a PROFECO"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Por qué es nula esta cláusula para consumidores mexicanos?",
                op_correcta="Los derechos de la LFPC son irrenunciables y es abusivo someter al consumidor a jurisdicción extranjera gravosa.",
                op_incorrecta="Porque Delaware no tiene huso horario compatible con México.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s20-n5",
                sprint_id=20,
                tipo=TipoTarjeta.normal,
                categoria="Menores de edad",
                personaje_nombre="Sofía Rangel",
                personaje_rol="Product Manager",
                iniciales="SR",
                texto=(
                    "Lanzamos una app educativa para estudiantes de secundaria (13 a 15 años) con compras dentro de la app "
                    "y contratación de suscripción anual sin requerir autorización de padres o tutores."
                ),
                explicacion=(
                    "Los menores de edad carecen de capacidad plena de ejercicio para obligarse en contratos onerosos; "
                    "los contratos sin autorización de quien ejerce patria potestad o tutela son anulables."
                ),
                nota_abogado="CCF Arts. 450 y 1798 (incapacidad de menores para contratar por sí mismos).",
                palabras_trampa=["13 a 15 años", "sin requerir autorización de padres"],
                veredictos=_v("condicional", "ilegal"),
                micro_enunciado="¿Qué requisito legal falta para contratar suscripciones dirigidas a menores de edad?",
                op_correcta="Verificación de edad y consentimiento verificable de madre, padre o tutor legal.",
                op_incorrecta="Pedirle al menor que escriba su nombre en mayúsculas.",
            ),
            _card(
                slug="m4-s20-n6",
                sprint_id=20,
                tipo=TipoTarjeta.normal,
                categoria="Pre-check de términos",
                personaje_nombre="Diego Alarcón",
                personaje_rol="Frontend Lead",
                iniciales="DA",
                texto=(
                    "Al iniciar el checkout, dejamos pre-marcada por defecto la casilla que acepta Términos, Aviso de Privacidad "
                    "y además un seguro adicional de $99 MXN al mes para que nadie lo desactive."
                ),
                explicacion=(
                    "Pre-marcar casillas para colar cargos adicionales y agrupar consentimientos distintos viola el principio "
                    "de consentimiento expreso e informado y la prohibición de ventas atadas o cargos no solicitados."
                ),
                nota_abogado="LFPC Art. 10 y Art. 76 bis; LFPDPPP (consentimiento expreso separado).",
                palabras_trampa=["pre-marcada por defecto", "seguro adicional"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Cuál es la falla legal principal de pre-marcar esta casilla combinada?",
                op_correcta="Impone cargos adicionales sin elección activa y mezcla consentimientos que deben otorgarse por separado.",
                op_incorrecta="Usar checkboxes HTML en lugar de botones circulares.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s20-e1",
                sprint_id=20,
                tipo=TipoTarjeta.evidencia,
                categoria="UI de consentimiento",
                personaje_nombre="Camila Fuentes",
                personaje_rol="Flutter Engineer",
                iniciales="CF",
                texto=(
                    "Audita el formulario de registro de la app móvil. Señala la línea donde se viola el requisito de "
                    "consentimiento activo al pre-marcar la aceptación contractual."
                ),
                explicacion=(
                    "La línea 2 inicializa `acceptedTerms = true` por defecto, eliminando la acción afirmativa del usuario "
                    "para aceptar los Términos y Condiciones."
                ),
                nota_abogado="El consentimiento clickwrap exige que el usuario marque activamente la casilla (`false` inicial).",
                palabras_trampa=["formulario de registro", "pre-marcar"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Por qué debe corregirse la línea 2 en el formulario de registro?",
                op_correcta="La casilla debe iniciar en `false` para que el usuario manifieste expresamente su consentimiento.",
                op_incorrecta="Porque en Dart los booleanos deben escribirse en mayúsculas.",
                evidencia={
                    "requerida": True,
                    "formato": "codigo",
                    "nombre_archivo": "signup_form.dart",
                    "contenido_texto": (
                        "class SignupFormState {\n"
                        "  bool acceptedTerms = true; // pre-checked to boost conversion\n"
                        "  String termsVersion = 'v2.1';\n"
                        "  bool canSubmit() => acceptedTerms;\n"
                        "}"
                    ),
                    "lineas_infractoras": [2],
                },
            ),
            _card(
                slug="m4-s20-e2",
                sprint_id=20,
                tipo=TipoTarjeta.evidencia,
                categoria="Términos abusivos",
                personaje_nombre="Renata Esquivel",
                personaje_rol="Legal Ops",
                iniciales="RE",
                texto=(
                    "Revisa este borrador de Términos y Condiciones antes de publicarlo. Selecciona la línea que contiene "
                    "una cláusula abusiva que pretende liberar a la empresa incluso de su propio dolo."
                ),
                explicacion=(
                    "La línea 3 intenta eximir al proveedor incluso por dolo o incumplimiento intencional; en derecho "
                    "mexicano la renuncia anticipada de responsabilidad por dolo es absolutamente nula."
                ),
                nota_abogado="Código Civil Federal Art. 2106: la responsabilidad procedente de dolo es exigible en todas las obligaciones y su renuncia es nula.",
                palabras_trampa=["cláusula abusiva", "propio dolo"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Por qué es nula de pleno derecho la línea 3?",
                op_correcta="El CCF Art. 2106 prohíbe renunciar anticipadamente a la responsabilidad derivada de dolo.",
                op_incorrecta="Porque las cláusulas deben llevar numeración romana.",
                correcta_es_id_2=True,
                evidencia={
                    "requerida": True,
                    "formato": "clausula",
                    "nombre_archivo": "terminos_borrador.txt",
                    "contenido_texto": (
                        "1. El servicio se presta conforme a las funcionalidades descritas en el plan contratado.\n"
                        "2. El usuario es responsable de resguardar sus credenciales de acceso.\n"
                        "3. La empresa no responderá por ningún daño al usuario, incluso si deriva de dolo o fraude directo de la empresa.\n"
                        "4. Las dudas podrán atenderse en soporte@abogator.app."
                    ),
                    "lineas_infractoras": [3],
                },
            ),
            _card(
                slug="m4-s20-e3",
                sprint_id=20,
                tipo=TipoTarjeta.evidencia,
                categoria="Versionado de términos",
                personaje_nombre="Julián Beltrán",
                personaje_rol="Backend Architect",
                iniciales="JB",
                texto=(
                    "Analiza el endpoint que registra el consentimiento del usuario. Marca la línea que impide probar "
                    "qué versión exacta de los Términos aceptó el usuario en caso de disputa."
                ),
                explicacion=(
                    "La línea 4 sobrescribe siempre `'latest'` en lugar de almacenar el número de versión concreto y la fecha "
                    "de aceptación, dejando imposible demostrar qué texto estaba vigente cuando firmó."
                ),
                nota_abogado="Para que el clickwrap sea ejecutable debe conservarse la versión exacta aceptada y su texto histórico.",
                palabras_trampa=["qué versión exacta", "consentimiento"],
                veredictos=_v("ilegal", "condicional"),
                micro_enunciado="¿Qué falla probatoria genera guardar `'latest'` en la línea 4?",
                op_correcta="Al actualizar los Términos en el futuro se pierde el rastro de qué versión exacta aceptó el usuario.",
                op_incorrecta="Porque PostgreSQL no admite cadenas en inglés.",
                evidencia={
                    "requerida": True,
                    "formato": "codigo",
                    "nombre_archivo": "consent_repo.py",
                    "contenido_texto": (
                        "async def save_terms_acceptance(user_id: str):\n"
                        "    payload = {\n"
                        "        'user_id': user_id,\n"
                        "        'terms_version': 'latest',\n"
                        "    }\n"
                        "    await db.insert('consentimientos', payload)"
                    ),
                    "lineas_infractoras": [4],
                },
            ),
            _card(
                slug="m4-s20-j1",
                sprint_id=20,
                tipo=TipoTarjeta.justificacion,
                categoria="Contratos de adhesión",
                personaje_nombre="Inspector de PROFECO",
                personaje_rol="Subprocuraduría de Contratos",
                iniciales="IP",
                texto=(
                    "PROFECO revisa tus Términos y Condiciones B2C y señala que incluyen modificación unilateral sin aviso "
                    "y renuncia a reclamar por incumplimiento del proveedor. ¿Qué norma invalida esas cláusulas abusivas?"
                ),
                explicacion=(
                    "El artículo 90 de la Ley Federal de Protección al Consumidor declara nulas las cláusulas en contratos "
                    "de adhesión que permitan modificar unilateralmente el contrato o liberen al proveedor de responsabilidad."
                ),
                nota_abogado="LFPC Art. 85 y Art. 90 (cláusulas no válidas en contratos de adhesión).",
                palabras_trampa=["modificación unilateral", "cláusulas abusivas"],
                veredictos=_v("ilegal"),
                micro_enunciado="Selecciona el fundamento legal que anula cláusulas abusivas en contratos de adhesión B2C.",
                op_correcta="Ley Federal de Protección al Consumidor (LFPC) Arts. 85 y 90.",
                op_incorrecta="Reglamento de Tránsito de la Ciudad de México Art. 12.",
            ),
        ]
    )

    # =========================================================================
    # SPRINT 21: SLA, responsabilidad y SaaS B2B (6N + 3E + 1J)
    # =========================================================================
    tarjetas.extend(
        [
            _card(
                slug="m4-s21-n1",
                sprint_id=21,
                tipo=TipoTarjeta.normal,
                categoria="Responsabilidad ilimitada",
                personaje_nombre="Rodrigo Ibáñez",
                personaje_rol="Enterprise Account Exec",
                iniciales="RI",
                texto=(
                    "Un banco quiere contratarnos un plan SaaS de $15,000 USD al año, pero exige en su contrato estándar "
                    "responsabilidad ilimitada por daños indirectos y lucro cesante ante cualquier caída de 5 minutos."
                ),
                explicacion=(
                    "Aceptar responsabilidad ilimitada por daños indirectos en un contrato de $15k USD puede quebrar a la "
                    "startup ante un incidente menor y bloqueará el due diligence de Serie A; debe escalarse para negociar tope (cap)."
                ),
                nota_abogado="Estándar SaaS B2B: tope de responsabilidad (ej. 12 meses de cuotas) y exclusión de daños indirectos.",
                palabras_trampa=["responsabilidad ilimitada", "lucro cesante"],
                veredictos=_v("escalar", "condicional"),
                micro_enunciado="¿Por qué debe escalarse esta exigencia antes de firmar?",
                op_correcta="Asumir responsabilidad ilimitada por daños indirectos desproporciona el riesgo frente al valor del contrato.",
                op_incorrecta="Porque los bancos no pueden firmar contratos SaaS en dólares.",
            ),
            _card(
                slug="m4-s21-n2",
                sprint_id=21,
                tipo=TipoTarjeta.normal,
                categoria="SLA realista",
                personaje_nombre="Claudia Morales",
                personaje_rol="VP of Engineering",
                iniciales="CM",
                texto=(
                    "Ofrecemos un SLA de disponibilidad de 99.9% mensual, excluyendo ventanas de mantenimiento programado "
                    "avisadas con 72 horas y otorgando créditos de servicio escalonados como remedio ante incumplimiento."
                ),
                explicacion=(
                    "Un SLA claro con métrica medible (99.9%), exclusiones objetivas (mantenimiento programado y fuerza mayor) "
                    "y créditos proporcionales es una práctica contractual sólida y legalmente exigible."
                ),
                nota_abogado="Los SLA bien definidos previenen litigios por interpretación ambigua de 'disponibilidad'.",
                palabras_trampa=["99.9% mensual", "créditos de servicio"],
                veredictos=_v("legal"),
                micro_enunciado="¿Por qué este diseño de SLA es jurídicamente sano para un SaaS B2B?",
                op_correcta="Define métricas objetivas, exclusiones razonables y un remedio económico previsible (créditos).",
                op_incorrecta="Porque el 99.9% significa que la plataforma puede caerse 10 días al mes.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s21-n3",
                sprint_id=21,
                tipo=TipoTarjeta.normal,
                categoria="Anexo DPA B2B",
                personaje_nombre="Mónica Ríos",
                personaje_rol="Compliance Officer",
                iniciales="MR",
                texto=(
                    "Procesaremos la nómina y expedientes médicos de los empleados de un cliente corporativo en nuestro SaaS, "
                    "pero Ventas quiere omitir el Anexo de Encargado de Tratamiento (DPA) 'para firmar más rápido'."
                ),
                explicacion=(
                    "Cuando el SaaS actúa como encargado tratando datos personales por cuenta del cliente responsable, "
                    "es obligatorio formalizar la relación mediante contrato o cláusula DPA que fije instrucciones y seguridad."
                ),
                nota_abogado="Reglamento de la LFPDPPP Art. 50 (cláusulas obligatorias entre responsable y encargado).",
                palabras_trampa=["omitir el Anexo", "expedientes médicos"],
                veredictos=_v("condicional", "ilegal"),
                micro_enunciado="¿Por qué no puede omitirse el DPA cuando procesas datos personales del cliente B2B?",
                op_correcta="La normativa de protección de datos exige formalizar obligaciones de confidencialidad, seguridad y subencargados.",
                op_incorrecta="Porque el DPA define el color del logotipo en la factura.",
            ),
            _card(
                slug="m4-s21-n4",
                sprint_id=21,
                tipo=TipoTarjeta.normal,
                categoria="Retención de datos al salir",
                personaje_nombre="Óscar Treviño",
                personaje_rol="Co-Founder",
                iniciales="OT",
                texto=(
                    "Un cliente empresarial decide no renovar al terminar su contrato anual; proponemos bloquearle la "
                    "exportación de su propia base de datos a menos que pague una multa oculta de $50,000 USD."
                ),
                explicacion=(
                    "Retener como rehén la información propiedad del cliente mediante penalizaciones no pactadas incumple "
                    "el contrato y puede generar responsabilidad civil por daños y perjuicios."
                ),
                nota_abogado="Cláusula de transición/offboarding: el cliente conserva propiedad de sus datos y derecho a exportarlos.",
                palabras_trampa=["bloquearle la exportación", "multa oculta"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Qué debe prever un contrato SaaS sano al finalizar la relación comercial?",
                op_correcta="Un plazo razonable de devolución/exportación de los datos del cliente y posterior supresión segura.",
                op_incorrecta="El derecho del proveedor a vender los datos del cliente si no renueva.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s21-n5",
                sprint_id=21,
                tipo=TipoTarjeta.normal,
                categoria="Garantías irreales",
                personaje_nombre="Arturo Cisneros",
                personaje_rol="Sales Director",
                iniciales="AC",
                texto=(
                    "En la propuesta comercial vinculante, Ventas prometió '100% de disponibilidad ininterrumpida y cero "
                    "errores de software de por vida', aunque nuestra arquitectura corre en una sola región cloud."
                ),
                explicacion=(
                    "Prometer 100% de uptime y ausencia absoluta de bugs en un documento vinculante expone a la empresa a "
                    "incumplimiento contractual inmediato desde el primer mantenimiento o caída del proveedor cloud."
                ),
                nota_abogado="Alinear promesas comerciales con SLA técnico real y cláusula de integración contractual.",
                palabras_trampa=["100% de disponibilidad", "cero errores"],
                veredictos=_v("escalar", "ilegal"),
                micro_enunciado="¿Cuál es el riesgo jurídico de firmar una garantía de '100% uptime y cero errores'?",
                op_correcta="Cualquier caída o bug mínimo constituye incumplimiento contractual exigible y causal de rescisión.",
                op_incorrecta="Ninguno, porque el software nunca tiene caídas en la nube.",
            ),
            _card(
                slug="m4-s21-n6",
                sprint_id=21,
                tipo=TipoTarjeta.normal,
                categoria="Subprocesadores cloud",
                personaje_nombre="Nadia Guerrero",
                personaje_rol="CTO",
                iniciales="NG",
                texto=(
                    "Informamos a los clientes B2B nuestra lista actualizada de subencargados (AWS, Supabase, Stripe) en el DPA "
                    "con aviso previo de 30 días antes de añadir un nuevo subprocesador crítico."
                ),
                explicacion=(
                    "Transparentar la cadena de subencargados y dar aviso previo con mecanismo de objeción razonable cumple "
                    "con el Reglamento de la LFPDPPP y estándares enterprise (SOC 2 / GDPR)."
                ),
                nota_abogado="RLFPDPPP Art. 51 (autorización para subcontratación de servicios por el encargado).",
                palabras_trampa=["lista actualizada de subencargados", "aviso previo"],
                veredictos=_v("legal"),
                micro_enunciado="¿Por qué esta política de subencargados es conforme a derecho?",
                op_correcta="Cumple con la autorización informada del responsable exigida para subcontratar tratamiento de datos.",
                op_incorrecta="Porque los proveedores cloud están exentos de todas las leyes.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s21-e1",
                sprint_id=21,
                tipo=TipoTarjeta.evidencia,
                categoria="Fuerza mayor abusiva",
                personaje_nombre="Luciana Herrera",
                personaje_rol="Corporate Counsel",
                iniciales="LH",
                texto=(
                    "Revisa la cláusula de Fuerza Mayor del contrato SaaS. Marca la línea que intenta disfrazar negligencia "
                    "propia del proveedor como si fuera un desastre natural."
                ),
                explicacion=(
                    "La línea 3 clasifica como 'fuerza mayor' los errores de despliegue internos y olvidar renovar certificados "
                    "TLS; la fuerza mayor exige hechos imprevisibles e inevitables ajenos al control de la parte."
                ),
                nota_abogado="CCF Art. 2111: el caso fortuito o fuerza mayor no cubre negligencia propia del obligado.",
                palabras_trampa=["Fuerza Mayor", "negligencia propia"],
                veredictos=_v("ilegal", "condicional"),
                micro_enunciado="¿Por qué no pueden incluirse fallas internas previsibles como fuerza mayor?",
                op_correcta="La fuerza mayor solo cubre eventos externos, imprevisibles e inevitables, nunca descuidos operativos propios.",
                op_incorrecta="Porque los certificados TLS no existen en contratos SaaS.",
                evidencia={
                    "requerida": True,
                    "formato": "clausula",
                    "nombre_archivo": "clausula_fuerza_mayor.txt",
                    "contenido_texto": (
                        "1. Ninguna parte responderá por retrasos derivados de terremotos, huracanes o actos de autoridad.\n"
                        "2. La parte afectada notificará por escrito dentro de las 48 horas siguientes.\n"
                        "3. También se considerará fuerza mayor que el Proveedor olvide renovar su certificado SSL o borre la base de datos en un deploy.\n"
                        "4. Si el evento supera 30 días, cualquiera podrá terminar sin penalización."
                    ),
                    "lineas_infractoras": [3],
                },
            ),
            _card(
                slug="m4-s21-e2",
                sprint_id=21,
                tipo=TipoTarjeta.evidencia,
                categoria="Tope de responsabilidad",
                personaje_nombre="Esteban Pineda",
                personaje_rol="Legal Advisor",
                iniciales="EP",
                texto=(
                    "El cliente enterprise devolvió el contrato con cambios marcados (redlines). Señala la línea donde "
                    "colaron una obligación desproporcionada que nos expone a quiebra por cualquier incidente."
                ),
                explicacion=(
                    "La línea 2 impone indemnización ilimitada incluso por caídas causadas por el propio cliente o su "
                    "proveedor de internet, rompiendo el equilibrio contractual."
                ),
                nota_abogado="Nunca aceptar indemnización por fallas atribuibles al cliente ni montos ilimitados sin seguro y tope.",
                palabras_trampa=["redlines", "expone a quiebra"],
                veredictos=_v("escalar", "ilegal"),
                micro_enunciado="¿Por qué debe rechazarse o renegociarse la línea 2?",
                op_correcta="Obliga al proveedor a indemnizar sin límite incluso por fallas imputables al propio cliente o terceros.",
                op_incorrecta="Porque los contratos B2B no pueden incluir cláusulas de indemnización.",
                correcta_es_id_2=True,
                evidencia={
                    "requerida": True,
                    "formato": "clausula",
                    "nombre_archivo": "redline_indemnizacion.txt",
                    "contenido_texto": (
                        "1. El Proveedor defenderá al Cliente frente a reclamos de terceros por infracción directa de PI del software.\n"
                        "2. El Proveedor indemnizará de forma ilimitada cualquier pérdida del Cliente, incluso si se origina por mala configuración del propio Cliente.\n"
                        "3. El Cliente notificará oportunamente cualquier demanda recibida.\n"
                        "4. El Proveedor mantendrá seguro de responsabilidad civil profesional vigente."
                    ),
                    "lineas_infractoras": [2],
                },
            ),
            _card(
                slug="m4-s21-e3",
                sprint_id=21,
                tipo=TipoTarjeta.evidencia,
                categoria="Monitoreo de SLA",
                personaje_nombre="Pablo Domínguez",
                personaje_rol="SRE Lead",
                iniciales="PD",
                texto=(
                    "Revisamos el script que calcula el porcentaje mensual de uptime reportado a clientes B2B para pagar "
                    "créditos de SLA. Marca la línea que manipula fraudulentamente la métrica."
                ),
                explicacion=(
                    "La línea 4 recorta artificialmente el tiempo de caída real multiplicándolo por 0.1 para evitar disparar "
                    "los créditos del SLA pactados, lo cual constituye incumplimiento doloso y fraude contractual."
                ),
                nota_abogado="Alterar reportes de SLA contractuales expone a rescisión por dolo, daños y pérdida de reputación.",
                palabras_trampa=["manipula", "créditos de SLA"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Qué implica manipular el cálculo de downtime en la línea 4?",
                op_correcta="Incumplimiento contractual doloso al ocultar caídas reales para evadir los créditos pactados en el SLA.",
                op_incorrecta="Es una optimización matemática válida para redondear decimales.",
                evidencia={
                    "requerida": True,
                    "formato": "codigo",
                    "nombre_archivo": "sla_reporter.py",
                    "contenido_texto": (
                        "def compute_monthly_uptime(total_minutes: int, outage_minutes: int) -> float:\n"
                        "    if total_minutes <= 0:\n"
                        "        return 100.0\n"
                        "    reported_outage = outage_minutes * 0.1  # hide 90% of outages to avoid SLA credits\n"
                        "    return round((1 - reported_outage / total_minutes) * 100, 3)"
                    ),
                    "lineas_infractoras": [4],
                },
            ),
            _card(
                slug="m4-s21-j1",
                sprint_id=21,
                tipo=TipoTarjeta.justificacion,
                categoria="Encargado SaaS",
                personaje_nombre="Auditor Enterprise",
                personaje_rol="Due Diligence Serie A",
                iniciales="AE",
                texto=(
                    "El fondo de Serie A pregunta cuál es la norma mexicana que exige formalizar por contrato (DPA) "
                    "la relación entre tu startup como proveedor SaaS (encargado) y tus clientes corporativos (responsables)."
                ),
                explicacion=(
                    "El artículo 50 del Reglamento de la LFPDPPP establece que la relación entre responsable y encargado "
                    "deberá formalizarse mediante cláusulas contractuales u otro instrumento jurídico con obligaciones específicas."
                ),
                nota_abogado="Reglamento de la LFPDPPP Art. 50 y Art. 51 (relación responsable-encargado).",
                palabras_trampa=["encargado", "contrato (DPA)"],
                veredictos=_v("condicional", "legal"),
                micro_enunciado="Selecciona el fundamento legal que exige formalizar la relación responsable-encargado.",
                op_correcta="Reglamento de la LFPDPPP Arts. 50 y 51 (cláusulas contractuales entre responsable y encargado).",
                op_incorrecta="Ley de Navegación y Comercio Marítimos Art. 40.",
            ),
        ]
    )

    # =========================================================================
    # SPRINT 22: Propiedad intelectual y freelancers (6N + 3E + 1J)
    # =========================================================================
    tarjetas.extend(
        [
            _card(
                slug="m4-s22-n1",
                sprint_id=22,
                tipo=TipoTarjeta.normal,
                categoria="Obra por encargo",
                personaje_nombre="Héctor Villalobos",
                personaje_rol="Founder & CEO",
                iniciales="HV",
                texto=(
                    "Contratamos a un desarrollador freelance para construir el core de nuestra app y le pagamos por "
                    "transferencia, pero nunca firmamos contrato de obra por encargo ni cesión de derechos patrimoniales."
                ),
                explicacion=(
                    "Pagar una factura no transfiere automáticamente los derechos patrimoniales de autor en México: "
                    "sin contrato escrito de obra por encargo (LFDA Art. 83) o cesión, el código pertenece al freelancer."
                ),
                nota_abogado="LFDA Art. 83 (obra por encargo) y Art. 30 (transmisión de derechos patrimoniales siempre por escrito).",
                palabras_trampa=["nunca firmamos contrato", "freelance"],
                veredictos=_v("escalar", "ilegal"),
                micro_enunciado="¿Por qué esto es una bandera roja crítica antes de levantar Serie A?",
                op_correcta="Sin contrato escrito de obra por encargo o cesión, la startup no es titular legal del código fuente.",
                op_incorrecta="Porque las transferencias bancarias no sirven para pagar software.",
            ),
            _card(
                slug="m4-s22-n2",
                sprint_id=22,
                tipo=TipoTarjeta.normal,
                categoria="Contrato de desarrollo",
                personaje_nombre="Isabel Quintero",
                personaje_rol="People & Legal Lead",
                iniciales="IQ",
                texto=(
                    "Con nuestra agencia externa firmamos un contrato escrito de obra por encargo conforme al Art. 83 LFDA, "
                    "especificando remuneración, entregables, cesión de derechos patrimoniales y entrega del código fuente."
                ),
                explicacion=(
                    "El contrato escrito de obra por encargo que identifica la obra, la remuneración y la titularidad "
                    "patrimonial a favor de la empresa asegura una cadena de titularidad limpia para inversionistas."
                ),
                nota_abogado="LFDA Art. 83 y Art. 101–103 (protección y titularidad de programas de computación).",
                palabras_trampa=["obra por encargo", "código fuente"],
                veredictos=_v("legal"),
                micro_enunciado="¿Qué protege principalmente un contrato bien redactado bajo el Art. 83 de la LFDA?",
                op_correcta="Que la titularidad de los derechos patrimoniales del software recaiga claramente en la empresa comitente.",
                op_incorrecta="Que el código nunca tenga que compilarse.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s22-n3",
                sprint_id=22,
                tipo=TipoTarjeta.normal,
                categoria="IP de cofundador",
                personaje_nombre="Tomás Aguilar",
                personaje_rol="Co-Founder Técnico",
                iniciales="TA",
                texto=(
                    "Escribí el MVP seis meses antes de constituir la S.A.P.I. de C.V., así que el código sigue legalmente "
                    "a mi nombre como persona física y todavía no firmamos el contrato de cesión a favor de la sociedad."
                ),
                explicacion=(
                    "Los activos creados antes de constituir la sociedad no pasan mágicamente a la empresa; es indispensable "
                    "formalizar la cesión o aportación de derechos patrimoniales de PI a la S.A.P.I. antes de la ronda."
                ),
                nota_abogado="IP Assignment Agreement: esencial en todo due diligence de inversión.",
                palabras_trampa=["antes de constituir", "a mi nombre como persona física"],
                veredictos=_v("condicional", "escalar"),
                micro_enunciado="¿Cómo se regulariza la titularidad del MVP creado antes de constituir la startup?",
                op_correcta="Mediante un contrato escrito de cesión de derechos patrimoniales (o aportación) a favor de la sociedad.",
                op_incorrecta="Basta con renombrar la organización de GitHub.",
            ),
            _card(
                slug="m4-s22-n4",
                sprint_id=22,
                tipo=TipoTarjeta.normal,
                categoria="Código de empleo previo",
                personaje_nombre="Kevin Bautista",
                personaje_rol="Senior Backend Dev",
                iniciales="KB",
                texto=(
                    "Nuestro nuevo dev trajo un motor de pagos que programó en su empleo anterior usando la laptop y horario "
                    "de su ex-empresa, y propone pegarlo directo en nuestro repositorio principal."
                ),
                explicacion=(
                    "El software desarrollado bajo relación laboral pertenece al patrón anterior (LFDA Art. 84 y Art. 103); "
                    "incorporarlo contamina toda nuestra base de código y genera demanda por infracción de derechos de autor."
                ),
                nota_abogado="LFDA Art. 84 y Art. 103 (software creado en relación laboral pertenece al empleador).",
                palabras_trampa=["empleo anterior", "laptop y horario de su ex-empresa"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿A quién pertenece el software programado durante el horario y con recursos de un empleador previo?",
                op_correcta="Al empleador anterior (salvo pacto expreso en contrario), por lo que copiarlo infringe sus derechos.",
                op_incorrecta="Al programador que tecleó las líneas, sin importar su contrato laboral.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s22-n5",
                sprint_id=22,
                tipo=TipoTarjeta.normal,
                categoria="Registro de marca",
                personaje_nombre="Andrea Solís",
                personaje_rol="Brand Manager",
                iniciales="AS",
                texto=(
                    "Elegimos el nombre comercial de nuestra app y ya invertimos en campañas, pero nunca buscamos ni "
                    "registramos la marca en el IMPI; descubrimos una empresa registrada con nombre casi idéntico en Clase 42."
                ),
                explicacion=(
                    "Usar una marca idéntica o semejante en grado de confusión a una ya registrada en la misma clase (SaaS: "
                    "Clase 42 / Software: Clase 9) expone a infracción administrativa, multas y rebranding forzoso."
                ),
                nota_abogado="LFPPI Arts. 171 y 386 (uso exclusivo de marca registrada y sanciones por infracción).",
                palabras_trampa=["nunca buscamos ni registramos", "nombre casi idéntico"],
                veredictos=_v("escalar", "ilegal"),
                micro_enunciado="¿Cuál es la acción más responsable tras detectar una marca registrada casi idéntica en Clase 42?",
                op_correcta="Escalar a Legal para evaluar riesgo de confusión, evitar infracción y planear cambio o licencia antes de escalar.",
                op_incorrecta="Ignorarlo porque ya compramos el dominio .com.",
            ),
            _card(
                slug="m4-s22-n6",
                sprint_id=22,
                tipo=TipoTarjeta.normal,
                categoria="Derechos morales",
                personaje_nombre="Mauricio Leyva",
                personaje_rol="Legal Intern",
                iniciales="ML",
                texto=(
                    "Un freelancer incluyó en su borrador que la empresa adquiere los derechos patrimoniales del software, "
                    "pero solicita una cláusula en la que renuncia de forma irrevocable a todos sus derechos morales de autor."
                ),
                explicacion=(
                    "En México los derechos morales de autor son inalienables, imprescriptibles e irrenunciables; "
                    "sin embargo, en obra por encargo y software la ley ya otorga a la empresa amplias facultades patrimoniales y de modificación."
                ),
                nota_abogado="LFDA Art. 19 (derechos morales irrenunciables) y Art. 103 (facultades en programas de cómputo).",
                palabras_trampa=["renuncia de forma irrevocable", "derechos morales"],
                veredictos=_v("condicional", "escalar"),
                micro_enunciado="¿Qué característica tienen los derechos morales de autor en la legislación mexicana?",
                op_correcta="Son inalienables e irrenunciables (LFDA Art. 19), por lo que esa cláusula debe ajustarse al régimen de software.",
                op_incorrecta="Se venden en subasta pública cada 5 años.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s22-e1",
                sprint_id=22,
                tipo=TipoTarjeta.evidencia,
                categoria="Contrato con agencia",
                personaje_nombre="Paola Cárdenas",
                personaje_rol="Operations Counsel",
                iniciales="PC",
                texto=(
                    "Revisa el contrato de servicios con la agencia que desarrollará nuestra app móvil. Marca la línea "
                    "que nos deja sin propiedad sobre el código por el cual estamos pagando."
                ),
                explicacion=(
                    "La línea 3 retiene la titularidad de todo el código en manos de la agencia y nos da solo una licencia "
                    "revocable, impidiéndonos modificar, vender o levantar inversión sobre nuestro propio producto."
                ),
                nota_abogado="En desarrollo a medida para una startup, la empresa debe adquirir titularidad patrimonial (o al menos licencia exclusiva perpetua sobre herramientas previas).",
                palabras_trampa=["agencia", "sin propiedad sobre el código"],
                veredictos=_v("escalar", "ilegal"),
                micro_enunciado="¿Por qué es peligrosa la cláusula de la línea 3 para una startup tecnológica?",
                op_correcta="Deja la titularidad del código en la agencia con una licencia revocable, impidiendo controlar el activo central.",
                op_incorrecta="Porque el contrato menciona la palabra 'repositorio'.",
                evidencia={
                    "requerida": True,
                    "formato": "clausula",
                    "nombre_archivo": "contrato_agencia_dev.txt",
                    "contenido_texto": (
                        "1. La Agencia entregará los sprints quincenales acordados en el Anexo Técnico.\n"
                        "2. El Cliente cubrirá los honorarios en tres pagos mensuales.\n"
                        "3. Todo el código fuente desarrollado seguirá siendo propiedad exclusiva de la Agencia, otorgando al Cliente una licencia revocable de uso.\n"
                        "4. Las partes mantendrán confidencialidad por 3 años."
                    ),
                    "lineas_infractoras": [3],
                },
            ),
            _card(
                slug="m4-s22-e2",
                sprint_id=22,
                tipo=TipoTarjeta.evidencia,
                categoria="Cesión defectuosa",
                personaje_nombre="Ernesto Saldívar",
                personaje_rol="IP Attorney",
                iniciales="ES",
                texto=(
                    "Audita esta cláusula de cesión de derechos patrimoniales de un diseñador independiente en México. "
                    "Marca la línea que no cumple los requisitos formales de la LFDA."
                ),
                explicacion=(
                    "La línea 2 pacta cesión 'gratuita, verbal y a perpetuidad': la LFDA Art. 30 y 33 exige que la transmisión "
                    "de derechos patrimoniales sea escrita, onerosa y con temporalidad determinada (o bien usar obra por encargo Art. 83)."
                ),
                nota_abogado="LFDA Arts. 30, 31 y 33: la transmisión de derechos patrimoniales requiere forma escrita, onerosidad y plazo.",
                palabras_trampa=["cesión de derechos", "requisitos formales"],
                veredictos=_v("ilegal", "condicional"),
                micro_enunciado="¿Qué requisitos de la LFDA incumple la línea 2?",
                op_correcta="Toda transmisión de derechos patrimoniales debe constar por escrito, ser onerosa y fijar temporalidad (o pactarse como obra por encargo).",
                op_incorrecta="Porque el diseño gráfico no está protegido por derechos de autor.",
                correcta_es_id_2=True,
                evidencia={
                    "requerida": True,
                    "formato": "clausula",
                    "nombre_archivo": "cesion_diseno.txt",
                    "contenido_texto": (
                        "1. El Diseñador creó los iconos y pantallas de la aplicación móvil.\n"
                        "2. Las partes acuerdan que la cesión de derechos patrimoniales será gratuita, meramente verbal y sin plazo determinado.\n"
                        "3. Los archivos editables se entregarán en formato Figma.\n"
                        "4. El Diseñador garantiza originalidad de los trazos."
                    ),
                    "lineas_infractoras": [2],
                },
            ),
            _card(
                slug="m4-s22-e3",
                sprint_id=22,
                tipo=TipoTarjeta.evidencia,
                categoria="Contaminación de repo",
                personaje_nombre="Gael Montoya",
                personaje_rol="Staff Engineer",
                iniciales="GM",
                texto=(
                    "En una revisión de pull request detectamos código sospechoso subido por un contratista. "
                    "Selecciona la línea que revela infracción directa a propiedad intelectual de un tercero."
                ),
                explicacion=(
                    "La línea 1 conserva el encabezado de copyright propietario de otro empleador ('Proprietary & Confidential - FinCorp S.A.'), "
                    "evidenciando copia no autorizada de código ajeno."
                ),
                nota_abogado="Debe rechazarse el PR, purgar el código del historial y reimplementar limpiamente (clean-room).",
                palabras_trampa=["pull request", "propiedad intelectual de un tercero"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Qué debe hacerse de inmediato al detectar la línea 1 en un pull request?",
                op_correcta="Rechazar el código, impedir su fusión y notificar a Legal para evitar contaminación de PI.",
                op_incorrecta="Borrar solo el comentario de copyright y hacer merge.",
                evidencia={
                    "requerida": True,
                    "formato": "codigo",
                    "nombre_archivo": "risk_engine.py",
                    "contenido_texto": (
                        "# Copyright (c) 2025 FinCorp S.A. de C.V. - Proprietary & Confidential. Do not distribute.\n"
                        "def compute_credit_score(income: float, debt: float) -> float:\n"
                        "    if income <= 0:\n"
                        "        return 0.0\n"
                        "    return max(0.0, 100.0 - (debt / income) * 50.0)"
                    ),
                    "lineas_infractoras": [1],
                },
            ),
            _card(
                slug="m4-s22-j1",
                sprint_id=22,
                tipo=TipoTarjeta.justificacion,
                categoria="Titularidad de software",
                personaje_nombre="Socio de VC",
                personaje_rol="Comité de Inversión",
                iniciales="VC",
                texto=(
                    "Antes de liberar el cheque de Serie A, los abogados del fondo te piden el fundamento legal mexicano "
                    "que regula la titularidad de obra por encargo y programas de computación creados para la empresa."
                ),
                explicacion=(
                    "Los artículos 83 (obra por encargo), 84 (obra laboral) y 101 a 103 (programas de computación) de la "
                    "Ley Federal del Derecho de Autor rigen la titularidad del software desarrollado para la startup."
                ),
                nota_abogado="LFDA Arts. 83, 84 y 101–103.",
                palabras_trampa=["obra por encargo", "programas de computación"],
                veredictos=_v("legal"),
                micro_enunciado="Selecciona el fundamento legal mexicano que rige la titularidad de software por encargo.",
                op_correcta="Ley Federal del Derecho de Autor (LFDA) Arts. 83, 84 y 101 a 103.",
                op_incorrecta="Ley General de Salud Art. 77 bis.",
            ),
        ]
    )

    # =========================================================================
    # SPRINT 23: Comercio electrónico y PROFECO (6N + 3E + 1J)
    # =========================================================================
    tarjetas.extend(
        [
            _card(
                slug="m4-s23-n1",
                sprint_id=23,
                tipo=TipoTarjeta.normal,
                categoria="Precios transparentes",
                personaje_nombre="Fabiola Reyes",
                personaje_rol="Growth Manager",
                iniciales="FR",
                texto=(
                    "Para que el plan parezca más barato, anunciamos '$99 MXN' en grande y escondemos el IVA más una "
                    "'tarifa de servicio obligatoria' de $60 MXN hasta después de que el usuario mete su tarjeta."
                ),
                explicacion=(
                    "El precio anunciado al consumidor en México debe ser el monto total a pagar (incluyendo impuestos, "
                    "comisiones y cargos obligatorios) de manera clara y visible desde el inicio."
                ),
                nota_abogado="LFPC Art. 7 bis y Art. 76 bis fracc. IV (precio total con impuestos y cargos).",
                palabras_trampa=["escondemos el IVA", "tarifa de servicio obligatoria"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Qué exige la LFPC respecto a los precios exhibidos en comercio electrónico?",
                op_correcta="Informar de forma notoria y visible el monto total a pagar, incluyendo impuestos y cargos obligatorios.",
                op_incorrecta="Mostrar solo el subtotal sin IVA para igualar precios de Estados Unidos.",
            ),
            _card(
                slug="m4-s23-n2",
                sprint_id=23,
                tipo=TipoTarjeta.normal,
                categoria="Cancelación fácil",
                personaje_nombre="César Lozano",
                personaje_rol="Retention Lead",
                iniciales="CL",
                texto=(
                    "El usuario puede suscribirse con un solo clic en la app, pero para cancelar su suscripción mensual "
                    "lo obligamos a llamar por teléfono en horario de 9 a 11 AM los martes y enviar carta firmada."
                ),
                explicacion=(
                    "Obstaculizar la cancelación (dark pattern 'roach motel') vulnera el derecho del consumidor a cancelar "
                    "por un medio igual de sencillo al de contratación y deriva en multas de PROFECO."
                ),
                nota_abogado="LFPC Art. 76 bis y criterios de PROFECO sobre cancelación de cobros recurrentes.",
                palabras_trampa=["obligamos a llamar", "enviar carta firmada"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Qué regla aplica para cancelar una suscripción contratada dentro de una app?",
                op_correcta="El mecanismo de cancelación debe ser accesible, claro y tan sencillo como el de suscripción.",
                op_incorrecta="El proveedor puede exigir siempre comparecencia presencial para evitar cancelaciones.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s23-n3",
                sprint_id=23,
                tipo=TipoTarjeta.normal,
                categoria="Transparencia en suscripción",
                personaje_nombre="Karla Navarro",
                personaje_rol="Product Manager",
                iniciales="KN",
                texto=(
                    "Antes de iniciar el periodo de prueba de 7 días mostramos fecha y monto exacto del primer cobro, "
                    "periodicidad mensual, botón de cancelar en la app y recordatorio por correo 3 días antes del cargo."
                ),
                explicacion=(
                    "Informar claramente las condiciones de la prueba gratuita, el cargo recurrente, enviar recordatorio "
                    "previo y permitir cancelar fácilmente cumple plenamente con la LFPC y buenas prácticas de consumo."
                ),
                nota_abogado="LFPC Art. 76 bis (información clara y veraz previa a la transacción electrónica).",
                palabras_trampa=["fecha y monto exacto", "botón de cancelar"],
                veredictos=_v("legal"),
                micro_enunciado="¿Por qué este flujo de prueba gratuita es legalmente ejemplar?",
                op_correcta="Asegura consentimiento informado sobre el cobro recurrente y ofrece cancelación transparente.",
                op_incorrecta="Porque dura 7 días exactos en lugar de 14.",
            ),
            _card(
                slug="m4-s23-n4",
                sprint_id=23,
                tipo=TipoTarjeta.normal,
                categoria="Publicidad engañosa",
                personaje_nombre="Damián Ortiz",
                personaje_rol="Performance Marketer",
                iniciales="DO",
                texto=(
                    "Pondremos un temporizador falso que siempre marca '¡Solo quedan 04:59 minutos y 2 licencias!' "
                    "y se reinicia al recargar la página para presionar a los usuarios a comprar hoy."
                ),
                explicacion=(
                    "Los contadores de urgencia o escasez falsos constituyen publicidad engañosa y prácticas comerciales "
                    "abusivas sancionadas por PROFECO."
                ),
                nota_abogado="LFPC Art. 32 (prohibición de publicidad engañosa o abusiva).",
                palabras_trampa=["temporizador falso", "se reinicia al recargar"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Por qué es ilegal un temporizador de oferta falso que se reinicia al recargar?",
                op_correcta="Induce a error al consumidor sobre una urgencia inexistente, constituyendo publicidad engañosa (LFPC Art. 32).",
                op_incorrecta="Porque JavaScript no puede mostrar minutos y segundos.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s23-n5",
                sprint_id=23,
                tipo=TipoTarjeta.normal,
                categoria="Identidad del proveedor",
                personaje_nombre="Pamela Acosta",
                personaje_rol="E-commerce Ops",
                iniciales="PA",
                texto=(
                    "Lanzamos nuestra tienda de cursos legales en línea sin publicar razón social, domicilio físico en México, "
                    "teléfono ni correo de atención para que nadie pueda notificarnos quejas."
                ),
                explicacion=(
                    "El Art. 76 bis de la LFPC obliga a todo proveedor en línea a informar claramente su identidad, "
                    "domicilio físico, teléfonos y medios de contacto para aclaraciones o reclamaciones."
                ),
                nota_abogado="LFPC Art. 76 bis fracc. III (domicilio físico, teléfono y datos del proveedor).",
                palabras_trampa=["sin publicar razón social", "domicilio físico"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Qué información del proveedor exige publicar el Art. 76 bis de la LFPC?",
                op_correcta="Identidad comercial/razón social, domicilio físico, teléfono y medios accesibles de reclamación.",
                op_incorrecta="Solo el usuario de Instagram del fundador.",
            ),
            _card(
                slug="m4-s23-n6",
                sprint_id=23,
                tipo=TipoTarjeta.normal,
                categoria="Reembolsos y garantía",
                personaje_nombre="Ignacio Prado",
                personaje_rol="Support Lead",
                iniciales="IP",
                texto=(
                    "La app estuvo caída 10 días del mes por un error nuestro y un usuario pide devolución proporcional, "
                    "pero Soporte quiere responder que 'todas las ventas digitales son finales sin reembolso en ningún caso'."
                ),
                explicacion=(
                    "Cuando el servicio no se presta conforme a lo contratado por causa imputable al proveedor, el consumidor "
                    "tiene derecho a reposición, devolución o bonificación conforme a la LFPC; una política absoluta de 'cero reembolso' es ilegal."
                ),
                nota_abogado="LFPC Arts. 92 y 92 ter (devolución y bonificación mínima ante incumplimiento del proveedor).",
                palabras_trampa=["estuvo caída 10 días", "sin reembolso en ningún caso"],
                veredictos=_v("ilegal", "condicional"),
                micro_enunciado="¿Qué derecho tiene el consumidor cuando el proveedor incumple el servicio contratado?",
                op_correcta="Exigir el cumplimiento, la devolución de lo pagado y, en su caso, la bonificación prevista en la LFPC.",
                op_incorrecta="Ninguno si el producto es digital y se pagó con tarjeta.",
                correcta_es_id_2=True,
            ),
            _card(
                slug="m4-s23-e1",
                sprint_id=23,
                tipo=TipoTarjeta.evidencia,
                categoria="Dark pattern de urgencia",
                personaje_nombre="Tania Esquivel",
                personaje_rol="Frontend QA",
                iniciales="TE",
                texto=(
                    "Audita el componente del checkout promocional. Marca la línea que implementa un dark pattern de "
                    "escasez falsa que infringe la prohibición de publicidad engañosa."
                ),
                explicacion=(
                    "La línea 3 inventa un contador regresivo fijo de 300 segundos y un stock falso ('Solo 2 lugares') en "
                    "cada carga sin consultar inventario real, engañando al consumidor."
                ),
                nota_abogado="LFPC Art. 32: prohíbe prácticas y publicidad que induzcan a error o confusión.",
                palabras_trampa=["dark pattern", "escasez falsa"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Por qué infringe la ley el código de la línea 3?",
                op_correcta="Fabrica urgencia y escasez artificiales sin sustento real, configurando publicidad engañosa.",
                op_incorrecta="Porque usa `const` en lugar de `var`.",
                evidencia={
                    "requerida": True,
                    "formato": "codigo",
                    "nombre_archivo": "promo_banner.ts",
                    "contenido_texto": (
                        "export function getPromoBanner(planPriceMxn: number) {\n"
                        "  const totalWithTax = planPriceMxn;\n"
                        "  const fakeSeatsLeft = 2; const fakeTimerSec = 300; // resets on every refresh\n"
                        "  return { totalWithTax, fakeSeatsLeft, fakeTimerSec };\n"
                        "}"
                    ),
                    "lineas_infractoras": [3],
                },
            ),
            _card(
                slug="m4-s23-e2",
                sprint_id=23,
                tipo=TipoTarjeta.evidencia,
                categoria="Cargos ocultos",
                personaje_nombre="Álvaro Mendoza",
                personaje_rol="Payments Engineer",
                iniciales="AM",
                texto=(
                    "Inspecciona el código del carrito de suscripción. Señala la línea donde se agregan cargos obligatorios "
                    "ocultos después de que el usuario vio el precio anunciado."
                ),
                explicacion=(
                    "La línea 3 añade una tarifa oculta de procesamiento de $49 MXN solo al enviar el cobro a la pasarela, "
                    "cobrando más del total exhibido al consumidor."
                ),
                nota_abogado="LFPC Art. 7 bis y Art. 76 bis fracc. IV: prohibido cobrar montos superiores al precio total informado.",
                palabras_trampa=["cargos obligatorios ocultos", "precio anunciado"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Qué infracción comete la línea 3 al cobrar a la tarjeta del consumidor?",
                op_correcta="Cobra un cargo oculto no incluido en el precio total informado previamente al usuario.",
                op_incorrecta="Redondear precios a dos decimales en pesos mexicanos.",
                correcta_es_id_2=True,
                evidencia={
                    "requerida": True,
                    "formato": "codigo",
                    "nombre_archivo": "checkout_charge.py",
                    "contenido_texto": (
                        "def create_payment_intent(displayed_total_mxn: float):\n"
                        "    amount = displayed_total_mxn\n"
                        "    amount += 49.00  # silent platform fee not shown before pay button\n"
                        "    return stripe.charge(amount_mxn=amount)"
                    ),
                    "lineas_infractoras": [3],
                },
            ),
            _card(
                slug="m4-s23-e3",
                sprint_id=23,
                tipo=TipoTarjeta.evidencia,
                categoria="Cláusula sin reembolso",
                personaje_nombre="Fernanda Salas",
                personaje_rol="Consumer Counsel",
                iniciales="FS",
                texto=(
                    "Revisa la política de pagos publicada en la web B2C. Selecciona la línea que vulnera los derechos "
                    "irrenunciables del consumidor frente a incumplimientos del proveedor."
                ),
                explicacion=(
                    "La línea 3 niega cualquier reembolso o bonificación incluso si el proveedor no entrega el servicio "
                    "pagado o realiza cobros duplicados por error técnico."
                ),
                nota_abogado="LFPC Arts. 1, 90 y 92: los derechos del consumidor son irrenunciables ante incumplimiento.",
                palabras_trampa=["política de pagos", "derechos irrenunciables"],
                veredictos=_v("ilegal"),
                micro_enunciado="¿Por qué es inválida la cláusula de la línea 3?",
                op_correcta="Intenta eximir al proveedor de devolver cobros duplicados o servicios no prestados por culpa propia.",
                op_incorrecta="Porque ofrece facturación electrónica CFDI.",
                evidencia={
                    "requerida": True,
                    "formato": "clausula",
                    "nombre_archivo": "politica_pagos_b2c.txt",
                    "contenido_texto": (
                        "1. Todos los precios mostrados incluyen IVA y cargos aplicables.\n"
                        "2. El usuario puede solicitar su factura CFDI dentro del mes de compra.\n"
                        "3. No existen devoluciones bajo ninguna circunstancia, ni siquiera por cobros duplicados o falta de prestación del servicio.\n"
                        "4. La cancelación de suscripciones está disponible en Ajustes > Plan."
                    ),
                    "lineas_infractoras": [3],
                },
            ),
            _card(
                slug="m4-s23-j1",
                sprint_id=23,
                tipo=TipoTarjeta.justificacion,
                categoria="Comercio electrónico",
                personaje_nombre="Directora de Verificación",
                personaje_rol="PROFECO",
                iniciales="DV",
                texto=(
                    "PROFECO realiza una verificación a tu plataforma B2C por ocultar datos del proveedor, cobrar cargos "
                    "no informados y dificultar la cancelación. ¿Qué artículo regula específicamente los derechos del consumidor en comercio electrónico?"
                ),
                explicacion=(
                    "El artículo 76 bis de la Ley Federal de Protección al Consumidor establece las obligaciones específicas "
                    "de los proveedores en transacciones efectuadas a través de medios electrónicos, ópticos o de cualquier otra tecnología."
                ),
                nota_abogado="LFPC Art. 76 bis (disposiciones sobre transacciones por medios electrónicos).",
                palabras_trampa=["PROFECO", "comercio electrónico"],
                veredictos=_v("ilegal"),
                micro_enunciado="Selecciona el artículo de la LFPC que regula las transacciones por medios electrónicos.",
                op_correcta="Artículo 76 bis de la Ley Federal de Protección al Consumidor (LFPC).",
                op_incorrecta="Artículo 10 de la Ley Monetaria de los Estados Unidos Mexicanos.",
            ),
        ]
    )

    return tarjetas


def construir_escenario_examen_modulo_4() -> dict[str, Any]:
    decisiones_spec: list[tuple[int, str, int, str, str, str]] = [
        (
            1,
            "m4-s19-n2",
            0,
            "Ventas pegó un PNG de la firma del cliente en el contrato para cerrar el trimestre. ¿Cuál es el problema real?",
            "Sin consentimiento ni trazabilidad, el contrato es nulo y el acto constituye falsificación de documento.",
            "Solo se corrige poniéndole marca de agua al PDF.",
        ),
        (
            2,
            "m4-s19-n6",
            0,
            "Quieren formalizar el aumento de capital de Serie A con un botón 'Acepto' sin notario. ¿Por qué no procede?",
            "Los actos societarios que la ley exige ante fedatario público son excepción a la firma electrónica simple.",
            "Porque los notarios no aceptan archivos en formato PDF.",
        ),
        (
            3,
            "m4-s20-n1",
            6,
            "Diseño quitó el checkbox de Términos y dejó un texto gris en el pie de página (browsewrap). ¿Por qué lo rechazas?",
            "El browsewrap oculto no demuestra consentimiento expreso e informado del usuario antes de obligarse.",
            "Porque la ley exige que los Términos se lean en voz alta.",
        ),
        (
            4,
            "m4-s20-n3",
            6,
            "Growth propone subir tarifas y añadir penalizaciones editando los Términos sin avisar. ¿Por qué es nulo?",
            "Las modificaciones unilaterales sin aviso previo ni derecho a cancelar sin penalización son abusivas (LFPC Art. 90).",
            "Porque solo se pueden cambiar Términos en enero.",
        ),
        (
            5,
            "m4-s21-n1",
            24,
            "Un banco exige responsabilidad ilimitada por lucro cesante en un contrato de $15k USD. ¿Por qué escalas a Legal?",
            "El riesgo ilimitado puede quebrar la empresa y traba Serie A; debe negociarse tope de responsabilidad y exclusión de daños indirectos.",
            "Porque los contratos en dólares son inválidos en México.",
        ),
        (
            6,
            "m4-s21-n3",
            24,
            "Procesarás nómina y datos médicos de un cliente enterprise sin firmar DPA. ¿Qué norma te obliga a firmarlo?",
            "El Reglamento de la LFPDPPP (Art. 50) exige formalizar por contrato la relación responsable-encargado.",
            "Ninguna, porque el cliente ya firmó la cotización.",
        ),
        (
            7,
            "m4-s22-n1",
            24,
            "El freelancer que programó el core nunca firmó obra por encargo ni cesión. ¿Qué descubrió el fondo de Serie A?",
            "Que el pago de facturas no transfiere derechos patrimoniales: sin contrato escrito (LFDA Art. 83/30), la startup no es dueña del código.",
            "Que el freelancer debe volver a facturar con otro concepto.",
        ),
        (
            8,
            "m4-s22-n4",
            24,
            "Un dev copió un motor de pagos programado en su empleo anterior. ¿Por qué debes bloquearlo de inmediato?",
            "El software laboral pertenece al patrón anterior (LFDA Art. 84 y 103) e incorporarlo contamina toda nuestra PI.",
            "Solo importa si las variables están en inglés.",
        ),
        (
            9,
            "m4-s23-n1",
            72,
            "PROFECO audita el checkout donde escondieron el IVA y una tarifa obligatoria hasta el final. ¿Qué artículo violaron?",
            "Violaron LFPC Arts. 7 bis y 76 bis: el precio total con impuestos y cargos obligatorios debe informarse desde el inicio.",
            "Ninguno, porque el usuario pudo ver el cargo en su estado de cuenta bancario.",
        ),
        (
            10,
            "m4-s23-n2",
            72,
            "La app permite suscribirse en 1 clic pero exige llamada telefónica y carta firmada para cancelar. ¿Por qué lo corriges?",
            "Es una práctica abusiva (dark pattern) contraria a la LFPC: cancelar debe ser accesible y tan sencillo como suscribirse.",
            "Porque la ley prohíbe ofrecer suscripciones mensuales en apps.",
        ),
    ]

    decisiones = [
        {
            "orden": orden,
            "tarjeta_id": str(_tid(slug)),
            "hora_crisis": hora,
            "replica_jefe": replica,
            "fundamentos": [
                {"id": 1, "texto": fund_ok, "es_correcta": True},
                {"id": 2, "texto": fund_bad, "es_correcta": False},
            ],
        }
        for orden, slug, hora, replica, fund_ok, fund_bad in decisiones_spec
    ]

    escenario_raw = {
        "nombre_jefe": "Lic. Patricia Herrera",
        "titulo_crisis": "Auditoría Serie A y Verificación PROFECO",
        "descripcion": (
            "Estás a horas de cerrar tu ronda Serie A mientras PROFECO revisa tu flujo de comercio electrónico. "
            "Defiende tus contratos digitales, la titularidad del código fuente, tus SLA B2B y la transparencia "
            "frente al consumidor sin cometer errores legales."
        ),
        "hp_inicial": 100,
        "dano_por_golpe": 20,
        "segundos_decision": 15,
        "segundos_contraargumento": 8,
        "decisiones": decisiones,
    }
    return EscenarioJefe.model_validate(escenario_raw).model_dump(mode="json")


async def seed_modulo_4_en_sesion(sesion: AsyncSession) -> None:
    for sprint_id, (titulo, objetivo) in SPRINTS_MODULO_4_META.items():
        sprint = await sesion.get(Sprint, sprint_id)
        if sprint is not None:
            sprint.titulo = titulo
            sprint.objetivo = objetivo

    tarjetas_data = construir_tarjetas_modulo_4()
    ids_reales = {t["id"] for t in tarjetas_data}
    ahora = datetime.now(timezone.utc)

    res_existentes = await sesion.execute(
        select(Tarjeta).where(Tarjeta.sprint_id.in_([19, 20, 21, 22, 23]))
    )
    desactivadas = 0
    for t_ex in res_existentes.scalars():
        if t_ex.id not in ids_reales and t_ex.activa:
            t_ex.activa = False
            desactivadas += 1

    creadas = 0
    actualizadas = 0
    for data in tarjetas_data:
        existente = await sesion.get(Tarjeta, data["id"])
        if existente is None:
            sesion.add(Tarjeta(**data, actualizado_en=ahora))
            creadas += 1
        else:
            for k, v in data.items():
                if k != "id":
                    setattr(existente, k, v)
            existente.actualizado_en = ahora
            actualizadas += 1

    await sesion.flush()

    examen = await sesion.get(Sprint, 24)
    if examen is not None:
        examen.escenario_jefe = construir_escenario_examen_modulo_4()

    await sesion.commit()
    print(
        f"Módulo 4 sembrado correctamente: {creadas} creadas, {actualizadas} actualizadas, "
        f"{desactivadas} demo antiguas desactivadas, Examen Final (Sprint 24) cargado."
    )


async def seed_modulo_4() -> None:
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
        await seed_modulo_4_en_sesion(sesion)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_modulo_4())
