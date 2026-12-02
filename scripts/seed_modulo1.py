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

NAMESPACE_MODULO_1 = uuid.UUID("7f3c9d10-4b2a-4c8e-9a11-100000000001")


def _tid(slug: str) -> uuid.UUID:
    """UUID v5 determinístico para garantizar idempotencia en re-ejecuciones."""
    return uuid.uuid5(NAMESPACE_MODULO_1, slug)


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
    """Construye los 4 veredictos garantizando exactamente 1 correcto y 0..1 parcial."""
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
    if correcta_es_id_2:
        opciones = [
            {"id": 1, "texto": op_incorrecta, "es_correcta": False},
            {"id": 2, "texto": op_correcta, "es_correcta": True},
        ]
    else:
        opciones = [
            {"id": 1, "texto": op_correcta, "es_correcta": True},
            {"id": 2, "texto": op_incorrecta, "es_correcta": False},
        ]

    ci_raw = {
        "veredictos": veredictos,
        "evidencia": evidencia,
        "micro_pregunta": {
            "tipo": micro_tipo,
            "enunciado": micro_enunciado,
            "opciones": opciones,
        },
    }
    # Validación estricta antes de tocar la BD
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


SPRINTS_MODULO_1_META: dict[int, tuple[str, str]] = {
    1: (
        "Aviso de privacidad y consentimiento",
        "Domina cuándo y cómo obtener consentimiento válido antes de recolectar datos en tu MVP.",
    ),
    2: (
        "Datos sensibles, menores y minimización",
        "Identifica datos especialmente protegidos y aplica el principio de proporcionalidad.",
    ),
    3: (
        "Derechos ARCO y retención de datos",
        "Diseña flujos conformes para acceso, rectificación, cancelación, oposición y borrado seguro.",
    ),
    4: (
        "Seguridad, logs, cifrado y brechas",
        "Protege datos personales en código, servidores y protocolos de respuesta ante incidentes.",
    ),
    5: (
        "Terceros, APIs, cookies y transferencias",
        "Controla integraciones externas, SDKs de analítica y transferencias internacionales.",
    ),
    6: (
        "Examen Final · Crisis de Privacidad",
        "Defiende al startup ante una auditoría e incidente real de protección de datos.",
    ),
}


def construir_tarjetas_modulo_1() -> list[dict[str, Any]]:
    tarjetas: list[dict[str, Any]] = [
        # =====================================================================
        # SPRINT 1: Aviso de privacidad y consentimiento (6N, 3E, 1J)
        # =====================================================================
        _card(
            slug="m1-s1-n1",
            sprint_id=1,
            tipo=TipoTarjeta.normal,
            categoria="consentimiento",
            personaje_nombre="Sofía Méndez",
            personaje_rol="Product Manager",
            iniciales="SM",
            texto="Para subir la conversión del onboarding, Sofía propone pre-marcar la casilla de aceptar el aviso de privacidad y suscribir automáticamente al boletín comercial.",
            explicacion="El consentimiento debe ser libre, específico e informado. Pre-marcar casillas para finalidades secundarias (marketing) invalida la manifestación de voluntad.",
            nota_abogado="LFPDPPP Art. 8 y Lineamientos del Aviso de Privacidad: las finalidades secundarias requieren mecanismo claro para negar el consentimiento sin casillas pre-marcadas.",
            palabras_trampa=["pre-marcar", "automáticamente"],
            veredictos=_v("ilegal", "condicional"),
            micro_enunciado="¿Por qué falla el consentimiento con casillas pre-marcadas?",
            op_correcta="No hay manifestación libre y específica para finalidades secundarias.",
            op_incorrecta="Porque la ley prohíbe enviar correos promocionales en cualquier caso.",
        ),
        _card(
            slug="m1-s1-n2",
            sprint_id=1,
            tipo=TipoTarjeta.normal,
            categoria="aviso_privacidad",
            personaje_nombre="Diego Torres",
            personaje_rol="Frontend Lead",
            iniciales="DT",
            texto="Diego lanza una landing page que solo pide correo electrónico para lista de espera, mostrando debajo del botón un enlace directo al aviso de privacidad simplificado y al integral.",
            explicacion="Es una práctica legal y correcta: se pone a disposición el aviso de privacidad antes de recabar el dato, diferenciando la finalidad primaria de forma transparente.",
            nota_abogado="LFPDPPP Art. 15 y 17: cuando los datos se obtienen de forma directa por medios electrónicos, basta poner a disposición el aviso simplificado con enlace al integral.",
            palabras_trampa=["lista de espera", "enlace directo"],
            veredictos=_v("legal", "condicional", p_ok=0, r_ok=10, v_ok=5, g_ok=-15),
            micro_enunciado="¿Qué hace válida esta recolección en la landing page?",
            op_correcta="El aviso de privacidad está disponible antes de recabar el dato y con finalidad clara.",
            op_incorrecta="Que el correo electrónico nunca se considera un dato personal.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s1-n3",
            sprint_id=1,
            tipo=TipoTarjeta.normal,
            categoria="finalidad",
            personaje_nombre="Mateo Silva",
            personaje_rol="Growth Hacker",
            iniciales="MS",
            texto="Mateo quiere usar los teléfonos recolectados exclusivamente para autenticación 2FA y enviarles campañas de WhatsApp promocionales sin actualizar el aviso.",
            explicacion="Tratar datos para una finalidad distinta a la informada viola el principio de finalidad y lealtad; requiere nuevo consentimiento previo.",
            nota_abogado="LFPDPPP Art. 12: el tratamiento de datos personales deberá limitarse al cumplimiento de las finalidades previstas en el aviso de privacidad.",
            palabras_trampa=["exclusivamente", "sin actualizar"],
            veredictos=_v("ilegal", "condicional"),
            micro_enunciado="¿Qué principio de protección de datos se vulnera aquí?",
            op_correcta="El principio de finalidad, al reutilizar un dato de seguridad para marketing sin aviso.",
            op_incorrecta="El principio de portabilidad bancaria.",
        ),
        _card(
            slug="m1-s1-n4",
            sprint_id=1,
            tipo=TipoTarjeta.normal,
            categoria="aviso_privacidad",
            personaje_nombre="Carla Rojas",
            personaje_rol="UX Writer",
            iniciales="CR",
            texto="Carla sugiere publicar el aviso de privacidad en inglés únicamente, aunque el 100% de la app y sus usuarios están en México y el registro está en español.",
            explicacion="El principio de información exige que el aviso sea claro, comprensible y en el idioma del titular; publicarlo solo en inglés impide el consentimiento informado.",
            nota_abogado="Reglamento LFPDPPP Art. 24: el aviso debe redactarse en lenguaje claro, sencillo y comprensible para el titular al que va dirigido.",
            palabras_trampa=["en inglés únicamente", "en español"],
            veredictos=_v("condicional", "ilegal"),
            micro_enunciado="¿Qué condición vuelve conforme el aviso de privacidad?",
            op_correcta="Traducirlo a español claro antes de lanzar en México, pudiendo mantener inglés como versión adicional.",
            op_incorrecta="Incluirlo únicamente en un PDF descargable dentro del código fuente.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s1-n5",
            sprint_id=1,
            tipo=TipoTarjeta.normal,
            categoria="consentimiento",
            personaje_nombre="Héctor Luna",
            personaje_rol="CEO",
            iniciales="HL",
            texto="Héctor pide recabar fecha de nacimiento y CURP en el registro de un blog gratuito de noticias técnicas sin explicar para qué se usarán, 'por si en el futuro vendemos seguros'.",
            explicacion="Recolectar datos excesivos 'por si acaso' sin finalidad determinada viola los principios de proporcionalidad, licitud e información.",
            nota_abogado="LFPDPPP Art. 13: los datos recabados deben ser los necesarios, adecuados y relevantes en relación con las finalidades concretas del aviso.",
            palabras_trampa=["sin explicar", "por si en el futuro"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Cuál es el defecto principal de pedir CURP en un blog gratuito?",
            op_correcta="Excede la finalidad del servicio y carece de proporcionalidad e información.",
            op_incorrecta="Que la CURP solo puede almacenarse en hojas de cálculo físicas.",
        ),
        _card(
            slug="m1-s1-n6",
            sprint_id=1,
            tipo=TipoTarjeta.normal,
            categoria="consentimiento",
            personaje_nombre="Valeria Ortiz",
            personaje_rol="Backend Engineer",
            iniciales="VO",
            texto="Al actualizar los términos y agregar una nueva transferencia de datos a socios comerciales, Valeria propone bloquear el acceso hasta que el usuario revise y acepte la nueva versión, guardando fecha, versión e IP.",
            explicacion="Es una práctica sólida: cuando cambian sustancialmente las finalidades o transferencias, debe notificarse el nuevo aviso y conservar evidencia verificable del consentimiento.",
            nota_abogado="RLFPDPPP Art. 14 y 21: la carga de la prueba de haber obtenido el consentimiento recae en el responsable del tratamiento.",
            palabras_trampa=["nueva transferencia", "fecha, versión e IP"],
            veredictos=_v("legal", "condicional", p_ok=-5, r_ok=15, v_ok=-5, g_ok=-20),
            micro_enunciado="¿Por qué conviene registrar fecha, versión e IP del consentimiento?",
            op_correcta="Permite al responsable demostrar legalmente que el titular otorgó consentimiento informado.",
            op_incorrecta="Para poder vender el historial de IPs a anunciantes externos.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s1-e1",
            sprint_id=1,
            tipo=TipoTarjeta.evidencia,
            categoria="consentimiento",
            personaje_nombre="Bruno Vega",
            personaje_rol="Mobile Developer",
            iniciales="BV",
            texto="Bruno subió el formulario de registro de la app móvil. Revisa el código del estado inicial del formulario antes de aprobar el PR.",
            explicacion="Inicializar `aceptaMarketing = true` por defecto impone un consentimiento pre-marcado para finalidades secundarias, lo cual es inválido.",
            nota_abogado="Lineamientos del Aviso de Privacidad: las opciones para finalidades secundarias deben iniciar desmarcadas (opt-in).",
            palabras_trampa=["estado inicial", "aprobar el PR"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "registro_state.dart",
                "contenido_texto": "class RegistroState {\n  bool aceptaAviso = false;\n  bool aceptaMarketing = true;\n  String perfil = 'desarrollador';\n}",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Por qué la línea infractora del código incumple la normativa?",
            op_correcta="Activa por defecto el consentimiento para marketing sin acción afirmativa del usuario.",
            op_incorrecta="Porque el perfil por defecto nunca puede ser 'desarrollador'.",
        ),
        _card(
            slug="m1-s1-e2",
            sprint_id=1,
            tipo=TipoTarjeta.evidencia,
            categoria="aviso_privacidad",
            personaje_nombre="Elena Pardo",
            personaje_rol="Legal Ops",
            iniciales="EP",
            texto="Revisa este borrador del aviso de privacidad simplificado que se mostrará en la pantalla de registro.",
            explicacion="Un aviso de privacidad no puede declarar que el usuario renuncia a sus derechos ARCO ni omitir la identidad del responsable; esa cláusula es nula e ilegal.",
            nota_abogado="LFPDPPP Art. 16 y 22: los derechos ARCO son irrenunciables y el aviso debe indicar los medios para ejercerlos.",
            palabras_trampa=["borrador", "aviso de privacidad simplificado"],
            veredictos=_v("ilegal", "escalar"),
            evidencia={
                "requerida": True,
                "formato": "clausula",
                "nombre_archivo": "aviso_simplificado.txt",
                "contenido_texto": "1. AboGator S.A. de C.V., con domicilio en CDMX, es responsable de tus datos.\n2. Usaremos tu correo para crear tu cuenta y guardar tu progreso.\n3. Al registrarte renuncias permanentemente a solicitar la cancelación de tus datos.\n4. Consulta el aviso integral en abogator.app/privacidad.",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Por qué esa cláusula invalida el aviso de privacidad?",
            op_correcta="Pretende eliminar el derecho irrenunciable de cancelación (derechos ARCO).",
            op_incorrecta="Porque no incluye el nombre comercial del servidor de nube.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s1-e3",
            sprint_id=1,
            tipo=TipoTarjeta.evidencia,
            categoria="consentimiento",
            personaje_nombre="Andrés Gil",
            personaje_rol="Backend Developer",
            iniciales="AG",
            texto="Andrés implementó el endpoint de registro pero omitió validar que el usuario realmente haya aceptado el aviso antes de crear la cuenta.",
            explicacion="Ignorar la bandera de consentimiento en backend y registrar `aceptado = True` forzado falsifica la prueba de consentimiento.",
            nota_abogado="LFPDPPP Art. 8 y RLFPDPPP Art. 21: la constancia de consentimiento debe reflejar la manifestación real del titular.",
            palabras_trampa=["omitió validar", "antes de crear"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "auth_registro.py",
                "contenido_texto": "def registrar_usuario(payload):\n    usuario = crear_cuenta(payload.correo)\n    guardar_consentimiento(usuario.id, aceptado=True)  # forzado aunque venga False\n    return usuario",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Cuál es el riesgo jurídico directo de esa línea?",
            op_correcta="Almacena un registro falso de consentimiento sin verificar la aceptación del titular.",
            op_incorrecta="Porque Python no permite argumentos nombrados en funciones.",
        ),
        _card(
            slug="m1-s1-j1",
            sprint_id=1,
            tipo=TipoTarjeta.justificacion,
            categoria="aviso_privacidad",
            personaje_nombre="Dra. Renata Cruz",
            personaje_rol="Data Protection Officer",
            iniciales="RC",
            texto="Un inversionista pregunta por qué es obligatorio mostrar el aviso de privacidad antes de guardar nombre y correo en el MVP si todavía no cobramos dinero.",
            explicacion="La obligación legal aplica desde que un particular trata datos personales, independientemente de si el servicio es gratuito o de pago.",
            nota_abogado="Art. 16 Constitucional (párrafo segundo) y LFPDPPP Art. 1 y 15: protegen los datos personales en posesión de particulares con o sin fines de lucro.",
            palabras_trampa=["todavía no cobramos", "obligatorio"],
            veredictos=_v("condicional", "legal"),
            micro_enunciado="Selecciona el fundamento legal que exige el aviso incluso en apps gratuitas:",
            op_correcta="Art. 16 Constitucional y Arts. 1 y 15 de la LFPDPPP (aplica a todo tratamiento por particulares).",
            op_incorrecta="Ley Federal de Protección al Consumidor Art. 76 bis (solo aplica a compras con tarjeta).",
        ),

        # =====================================================================
        # SPRINT 2: Datos sensibles, menores y minimización (6N, 3E, 1J)
        # =====================================================================
        _card(
            slug="m1-s2-n1",
            sprint_id=2,
            tipo=TipoTarjeta.normal,
            categoria="datos_sensibles",
            personaje_nombre="Camila Paredes",
            personaje_rol="Product Designer",
            iniciales="CP",
            texto="Para personalizar los retos de accesibilidad, Camila quiere pedir el diagnóstico médico exacto de discapacidad de cada usuario con consentimiento tácito (solo navegando en la app).",
            explicacion="El estado de salud es un dato personal sensible. Nunca puede recabarse con consentimiento tácito: exige consentimiento expreso y por escrito (o firma electrónica/mecanismo de autenticación equivalente) y justificación estricta.",
            nota_abogado="LFPDPPP Art. 3 fracc. VI y Art. 9: los datos personales sensibles requieren consentimiento expreso y por escrito del titular.",
            palabras_trampa=["diagnóstico médico", "consentimiento tácito"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Por qué es inválido el consentimiento tácito aquí?",
            op_correcta="El estado de salud es dato sensible y exige consentimiento expreso y por escrito/electrónico verificable.",
            op_incorrecta="Porque la accesibilidad solo puede configurarse en el sistema operativo.",
        ),
        _card(
            slug="m1-s2-n2",
            sprint_id=2,
            tipo=TipoTarjeta.normal,
            categoria="minimizacion",
            personaje_nombre="Luis Navarro",
            personaje_rol="Tech Lead",
            iniciales="LN",
            texto="En lugar de pedir diagnósticos médicos, Luis implementa switches opcionales de preferencias locales ('modo oscuro', 'escala de texto', 'tiempo extendido') sin preguntar la condición médica.",
            explicacion="Es la implementación ejemplar de privacidad desde el diseño y minimización: resuelve la necesidad funcional sin recolectar datos sensibles innecesarios.",
            nota_abogado="LFPDPPP Art. 13 (proporcionalidad) y principio de privacidad por diseño: recabar el mínimo de datos estrictamente necesarios.",
            palabras_trampa=["sin preguntar", "switches opcionales"],
            veredictos=_v("legal", "condicional", p_ok=0, r_ok=15, v_ok=5, g_ok=-20),
            micro_enunciado="¿Qué principio aplica correctamente Luis?",
            op_correcta="Minimización y privacidad desde el diseño: ofrece accesibilidad sin recabar datos de salud.",
            op_incorrecta="Transferencia implícita de datos biométricos.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s2-n3",
            sprint_id=2,
            tipo=TipoTarjeta.normal,
            categoria="menores",
            personaje_nombre="Paola Castro",
            personaje_rol="Growth Lead",
            iniciales="PC",
            texto="Paola quiere abrir la app a estudiantes de secundaria (13–15 años) con el mismo flujo de registro rápido, sin verificación de edad ni autorización de padres o tutores.",
            explicacion="Los menores de edad carecen de capacidad jurídica plena para otorgar consentimiento por sí solos; recolectar sus datos sin autorización de padres/tutores expone al responsable a sanciones graves.",
            nota_abogado="Código Civil Federal y criterios INAI / LGDNNA: el tratamiento de datos de menores requiere consentimiento de quien ejerce patria potestad o tutela.",
            palabras_trampa=["13–15 años", "sin verificación de edad"],
            veredictos=_v("escalar", "ilegal"),
            micro_enunciado="¿Por qué debe escalarse a legal antes de abrir el registro a menores?",
            op_correcta="Requiere diseñar verificación de edad y consentimiento verificable de padres o tutores.",
            op_incorrecta="Porque los menores de 18 años tienen prohibido usar apps educativas.",
        ),
        _card(
            slug="m1-s2-n4",
            sprint_id=2,
            tipo=TipoTarjeta.normal,
            categoria="datos_sensibles",
            personaje_nombre="Gabriel Soto",
            personaje_rol="Security Engineer",
            iniciales="GS",
            texto="Para evitar cuentas duplicadas, Gabriel propone guardar en nuestro servidor una foto de la huella dactilar y el reconocimiento facial crudo de cada estudiante.",
            explicacion="Los datos biométricos usados para identificación única tienen alto riesgo y trato reforzado; almacenarlos centralizados para un simple control de duplicados es desproporcionado e ilegal.",
            nota_abogado="Guía para el Tratamiento de Datos Biométricos (INAI) y LFPDPPP Art. 9 y 13: los biométricos exigen necesidad estricta y consentimiento expreso; usar la biometría local del dispositivo (FaceID/TouchID) sin subir plantillas es preferible.",
            palabras_trampa=["huella dactilar", "en nuestro servidor"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Cuál es la alternativa jurídicamente adecuada si se busca autenticación cómoda?",
            op_correcta="Usar la biometría local del SO (Keychain/BiometricPrompt) sin transmitir ni guardar plantillas en el servidor.",
            op_incorrecta="Guardar la huella en texto plano pero cambiarle el nombre a la columna.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s2-n5",
            sprint_id=2,
            tipo=TipoTarjeta.normal,
            categoria="datos_financieros",
            personaje_nombre="Nadia Flores",
            personaje_rol="Billing PM",
            iniciales="NF",
            texto="Para el plan Pro, Nadia propone delegar el cobro a Stripe/MercadoPago usando tokenización y guardar en nuestra BD solo el estado de suscripción y los últimos 4 dígitos.",
            explicacion="Es una práctica legal y recomendada: reduce la superficie de datos patrimoniales en nuestra BD, cumple minimización y facilita el cumplimiento de PCI-DSS.",
            nota_abogado="LFPDPPP Art. 8 (datos financieros/patrimoniales requieren consentimiento expreso) y principio de seguridad/minimización.",
            palabras_trampa=["tokenización", "últimos 4 dígitos"],
            veredictos=_v("legal", "condicional", p_ok=5, r_ok=10, v_ok=0, g_ok=-15),
            micro_enunciado="¿Por qué tokenizar pagos con un procesador certificado reduce el riesgo legal?",
            op_correcta="Evita almacenar números completos de tarjeta y CVV, cumpliendo minimización y seguridad.",
            op_incorrecta="Porque elimina la necesidad de contar con aviso de privacidad.",
        ),
        _card(
            slug="m1-s2-n6",
            sprint_id=2,
            tipo=TipoTarjeta.normal,
            categoria="minimizacion",
            personaje_nombre="Óscar Mejía",
            personaje_rol="Android Developer",
            iniciales="OM",
            texto="Óscar solicita permiso de GPS en segundo plano (ACCESS_BACKGROUND_LOCATION) y acceso a la lista de contactos en una app de tarjetas jurídicas que no usa mapas ni agenda.",
            explicacion="Solicitar permisos intrusivos sin relación con la finalidad del servicio infringe el principio de proporcionalidad y además provoca rechazo en Play Store / App Store.",
            nota_abogado="LFPDPPP Art. 13: los datos personales deben ser estrictamente pertinentes y no excesivos respecto a la finalidad declarada.",
            palabras_trampa=["GPS en segundo plano", "lista de contactos"],
            veredictos=_v("ilegal", "condicional"),
            micro_enunciado="¿Qué principio se rompe al pedir ubicación y contactos sin necesitarlos?",
            op_correcta="Proporcionalidad y minimización de datos.",
            op_incorrecta="Principio de neutralidad de red.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s2-e1",
            sprint_id=2,
            tipo=TipoTarjeta.evidencia,
            categoria="minimizacion",
            personaje_nombre="Fernanda Salas",
            personaje_rol="Mobile Architect",
            iniciales="FS",
            texto="Audita el archivo `AndroidManifest.xml` antes de subir el build a Google Play Console.",
            explicacion="Los permisos `READ_CONTACTS` y `ACCESS_FINE_LOCATION` no corresponden a ninguna funcionalidad de una app de aprendizaje legal y recolectan datos innecesarios.",
            nota_abogado="Principio de proporcionalidad (LFPDPPP Art. 13) y políticas de datos de usuario de Google Play.",
            palabras_trampa=["AndroidManifest.xml", "Play Console"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "AndroidManifest.xml",
                "contenido_texto": "<manifest>\n  <uses-permission android:name=\"android.permission.INTERNET\" />\n  <uses-permission android:name=\"android.permission.POST_NOTIFICATIONS\" />\n  <uses-permission android:name=\"android.permission.READ_CONTACTS\" />\n</manifest>",
                "lineas_infractoras": [4],
            },
            micro_enunciado="¿Por qué debe eliminarse el permiso infractor antes de publicar?",
            op_correcta="Accede a datos personales de terceros (contactos) sin finalidad ni consentimiento.",
            op_incorrecta="Porque `INTERNET` ya incluye acceso automático a la agenda.",
        ),
        _card(
            slug="m1-s2-e2",
            sprint_id=2,
            tipo=TipoTarjeta.evidencia,
            categoria="datos_sensibles",
            personaje_nombre="Esteban Lara",
            personaje_rol="Data Engineer",
            iniciales="EL",
            texto="Revisa el esquema de la tabla `perfiles_usuarios` que Esteban propuso migrar para segmentar publicidad.",
            explicacion="Almacenar `afiliacion_politica` y `religion` para segmentar anuncios sin base legal ni consentimiento expreso y por escrito constituye tratamiento ilícito de datos sensibles.",
            nota_abogado="LFPDPPP Art. 3 fracc. VI y Art. 9: prohibido crear bases de datos con datos sensibles sin justificación legítima y consentimiento expreso.",
            palabras_trampa=["segmentar publicidad", "esquema"],
            veredictos=_v("ilegal", "escalar"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "0003_perfiles.sql",
                "contenido_texto": "ALTER TABLE usuarios\n  ADD COLUMN zona_horaria VARCHAR(60),\n  ADD COLUMN afiliacion_politica VARCHAR(40),\n  ADD COLUMN idioma VARCHAR(10);",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Por qué la columna señalada requiere eliminación o protección reforzada?",
            op_correcta="La afiliación política es un dato personal sensible que no puede recabarse sin justificación legítima y consentimiento expreso.",
            op_incorrecta="Porque `VARCHAR(40)` es demasiado corto para nombres de países.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s2-e3",
            sprint_id=2,
            tipo=TipoTarjeta.evidencia,
            categoria="menores",
            personaje_nombre="Lucía Ramos",
            personaje_rol="Compliance Analyst",
            iniciales="LR",
            texto="Revisa esta cláusula de términos de uso redactada para permitir el registro de adolescentes sin intervención de tutores.",
            explicacion="Un menor de 14 años no puede asumir responsabilidad legal ni otorgar consentimiento válido en lugar de sus padres mediante una simple declaración en términos.",
            nota_abogado="Código Civil Federal y LFPDPPP: el consentimiento de menores debe otorgarse por quien ejerce patria potestad o tutela.",
            palabras_trampa=["adolescentes", "sin intervención de tutores"],
            veredictos=_v("ilegal", "escalar"),
            evidencia={
                "requerida": True,
                "formato": "clausula",
                "nombre_archivo": "terminos_edad.txt",
                "contenido_texto": "1. El servicio está orientado a desarrolladores y estudiantes universitarios.\n2. Los mayores de 18 años pueden crear su cuenta de forma directa.\n3. Los menores de 14 años podrán registrarse solos y ceder sus datos sin permiso de sus padres.\n4. Las dudas se atienden en privacidad@abogator.app.",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Por qué es inválida la cláusula infractora?",
            op_correcta="Un menor de 14 años no tiene capacidad legal para consentir el tratamiento de sus datos sin padre o tutor.",
            op_incorrecta="Porque el correo de contacto debe ser obligatoriamente de Gmail.",
        ),
        _card(
            slug="m1-s2-j1",
            sprint_id=2,
            tipo=TipoTarjeta.justificacion,
            categoria="datos_sensibles",
            personaje_nombre="Dra. Renata Cruz",
            personaje_rol="Data Protection Officer",
            iniciales="RC",
            texto="El equipo de producto discute qué tipo de consentimiento se necesita si alguna vez quisieran recabar datos financieros o datos de salud.",
            explicacion="Los datos financieros/patrimoniales requieren consentimiento expreso (Art. 8), y los datos sensibles requieren consentimiento expreso y por escrito (Art. 9).",
            nota_abogado="LFPDPPP Art. 8 (expreso para financieros/patrimoniales) y Art. 9 (expreso y por escrito para datos sensibles).",
            palabras_trampa=["datos financieros", "datos de salud"],
            veredictos=_v("condicional", "escalar"),
            micro_enunciado="Selecciona el fundamento correcto que distingue el nivel de consentimiento:",
            op_correcta="LFPDPPP Art. 8 (expreso para patrimoniales/financieros) y Art. 9 (expreso y por escrito para sensibles).",
            op_incorrecta="LFPDPPP Art. 8 permite consentimiento tácito para cualquier dato si el usuario instala la app.",
            correcta_es_id_2=True,
        ),

        # =====================================================================
        # SPRINT 3: Derechos ARCO y retención de datos (6N, 3E, 1J)
        # =====================================================================
        _card(
            slug="m1-s3-n1",
            sprint_id=3,
            tipo=TipoTarjeta.normal,
            categoria="derechos_arco",
            personaje_nombre="Jorge Medina",
            personaje_rol="Support Lead",
            iniciales="JM",
            texto="Un usuario solicita por correo ejercer su derecho de Acceso a todos sus datos personales. Jorge propone responderle 'en 60 días hábiles cuando tengamos menos trabajo'.",
            explicacion="La ley fija un plazo máximo estricto de 20 días hábiles para comunicar la determinación y 15 días hábiles adicionales para hacerla efectiva. Esperar 60 días incumple la ley.",
            nota_abogado="LFPDPPP Art. 32: 20 días hábiles para responder la procedencia de la solicitud ARCO y 15 días hábiles más para ejecutarla.",
            palabras_trampa=["60 días hábiles", "derecho de Acceso"],
            veredictos=_v("ilegal", "condicional"),
            micro_enunciado="¿Cuál es el plazo legal máximo para responder una solicitud ARCO?",
            op_correcta="20 días hábiles para notificar la determinación y 15 días hábiles más para hacerla efectiva.",
            op_incorrecta="90 días naturales prorrogables a criterio del área de soporte.",
        ),
        _card(
            slug="m1-s3-n2",
            sprint_id=3,
            tipo=TipoTarjeta.normal,
            categoria="derechos_arco",
            personaje_nombre="Valeria Ortiz",
            personaje_rol="Backend Engineer",
            iniciales="VO",
            texto="Al solicitar borrado de cuenta (`DELETE /v1/me`), Valeria marca la cuenta como `pendiente_borrado`, revoca todas las sesiones activas de inmediato y programa la anonimización definitiva tras 30 días.",
            explicacion="Es una implementación conforme al periodo de bloqueo y supresión/anonimización segura: impide el acceso inmediato, preserva integridad estadística sin PII y elimina identificadores tras el periodo de bloqueo.",
            nota_abogado="LFPDPPP Art. 25 y RLFPDPPP Art. 41: la cancelación da lugar a un periodo de bloqueo tras el cual procede la supresión o disociación/anonimización.",
            palabras_trampa=["pendiente_borrado", "anonimización definitiva"],
            veredictos=_v("legal", "condicional", p_ok=0, r_ok=15, v_ok=0, g_ok=-20),
            micro_enunciado="¿Por qué es válida la anonimización tras un periodo de bloqueo?",
            op_correcta="Cesa el tratamiento activo y elimina cualquier vínculo con el titular manteniendo integridad técnica.",
            op_incorrecta="Porque la ley prohíbe borrar sesiones activas cuando se cierra una cuenta.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s3-n3",
            sprint_id=3,
            tipo=TipoTarjeta.normal,
            categoria="derechos_arco",
            personaje_nombre="Martín Ríos",
            personaje_rol="Product Manager",
            iniciales="MR",
            texto="Para desincentivar que la gente borre su cuenta, Martín propone cobrar $5 USD por tramitar solicitudes de exportación o cancelación de datos ARCO.",
            explicacion="El ejercicio de los derechos ARCO debe ser gratuito; solo podrían cobrarse costos justificados de envío o reproducción física, nunca una tarifa por un trámite digital.",
            nota_abogado="LFPDPPP Art. 35: la entrega de los datos personales será gratuita; en medios electrónicos no procede cobrar tarifas.",
            palabras_trampa=["cobrar $5 USD", "desincentivar"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Qué establece la ley sobre el costo de ejercer derechos ARCO?",
            op_correcta="Es gratuito; no se puede cobrar comisión para disuadir el ejercicio del derecho.",
            op_incorrecta="Se puede cobrar hasta el equivalente a un mes de suscripción.",
        ),
        _card(
            slug="m1-s3-n4",
            sprint_id=3,
            tipo=TipoTarjeta.normal,
            categoria="retencion",
            personaje_nombre="Daniela Cruz",
            personaje_rol="Data Analyst",
            iniciales="DC",
            texto="Daniela sugiere conservar indefinidamente los correos, nombres y direcciones IP de usuarios que eliminaron su cuenta hace 4 años 'para entrenar futuros modelos'.",
            explicacion="Mantener datos identificables sin plazo ni finalidad vigente viola el deber de supresión cuando concluye la finalidad para la que fueron recabados.",
            nota_abogado="LFPDPPP Art. 11 párrafo segundo: cuando los datos hayan dejado de ser necesarios para el cumplimiento de las finalidades previstas, deberán ser cancelados.",
            palabras_trampa=["conservar indefinidamente", "eliminaron su cuenta"],
            veredictos=_v("ilegal", "condicional"),
            micro_enunciado="¿Qué debe hacerse si se quieren usar datos históricos para analítica?",
            op_correcta="Aplicar anonimización irreversible (disociación) eliminando nombre, correo e IP.",
            op_incorrecta="Moverlos a una tabla llamada `usuarios_ocultos` sin borrar ningún campo.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s3-n5",
            sprint_id=3,
            tipo=TipoTarjeta.normal,
            categoria="derechos_arco",
            personaje_nombre="Jorge Medina",
            personaje_rol="Support Lead",
            iniciales="JM",
            texto="Alguien escribe desde un correo distinto pidiendo que le enviemos todos los datos personales de otra cuenta sin verificar identidad ni acreditar representación legal.",
            explicacion="Entregar datos personales sin verificar la identidad del titular o su representante legal provoca una vulneración de confidencialidad y entrega indebida a terceros.",
            nota_abogado="LFPDPPP Art. 29 fracc. II: toda solicitud ARCO debe acompañarse de documentos o mecanismos que acrediten la identidad del titular.",
            palabras_trampa=["correo distinto", "sin verificar identidad"],
            veredictos=_v("condicional", "escalar"),
            micro_enunciado="¿Qué condición debe cumplirse antes de entregar la exportación de datos?",
            op_correcta="Acreditar la identidad del titular (autenticación en la cuenta o verificación formal).",
            op_incorrecta="Responder en menos de 5 minutos sin validar quién escribe.",
        ),
        _card(
            slug="m1-s3-n6",
            sprint_id=3,
            tipo=TipoTarjeta.normal,
            categoria="derechos_arco",
            personaje_nombre="Valeria Ortiz",
            personaje_rol="Backend Engineer",
            iniciales="VO",
            texto="Valeria expone un botón 'Descargar mis datos' en ajustes autenticado con JWT (`GET /v1/me/datos`) que devuelve en JSON perfil, consentimientos y dispositivos push del usuario.",
            explicacion="Es una excelente implementación del derecho de Acceso (y portabilidad): autenticado, gratuito, estructurado y inmediato.",
            nota_abogado="LFPDPPP Art. 23 y 33: la obligación de acceso se cumple poniendo a disposición los datos mediante documentos electrónicos.",
            palabras_trampa=["Descargar mis datos", "autenticado con JWT"],
            veredictos=_v("legal", "condicional", p_ok=0, r_ok=15, v_ok=5, g_ok=-15),
            micro_enunciado="¿Por qué este endpoint cumple correctamente el derecho de Acceso?",
            op_correcta="Verifica identidad del titular y entrega sus datos personales de forma gratuita y estructurada.",
            op_incorrecta="Porque el formato JSON oculta los consentimientos legales.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s3-e1",
            sprint_id=3,
            tipo=TipoTarjeta.evidencia,
            categoria="derechos_arco",
            personaje_nombre="Andrés Gil",
            personaje_rol="Backend Developer",
            iniciales="AG",
            texto="Revisa la tarea programada de anonimización tras 30 días de borrado. El equipo reporta que siguen quedando datos personales.",
            explicacion="La tarea borra el nombre pero deja intacto `u.correo` (dato identificativo directo) y no borra los tokens push ni sesiones del usuario.",
            nota_abogado="LFPDPPP Art. 3 fracc. VIII (disociación): el procedimiento debe impedir asociar el registro con el titular.",
            palabras_trampa=["siguen quedando", "anonimización"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "anonimizar.py",
                "contenido_texto": "for u in usuarios_vencidos:\n    u.nombre = 'Usuario Eliminado'\n    # TODO: dejar u.correo igual para métricas de retención\n    u.hash_contrasena = '*'",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Por qué dejar el correo intacto impide que haya verdadera anonimización?",
            op_correcta="El correo electrónico permite re-identificar directamente al titular.",
            op_incorrecta="Porque `u.hash_contrasena = '*'` provoca error de sintaxis en SQL.",
        ),
        _card(
            slug="m1-s3-e2",
            sprint_id=3,
            tipo=TipoTarjeta.evidencia,
            categoria="derechos_arco",
            personaje_nombre="Elena Pardo",
            personaje_rol="Legal Ops",
            iniciales="EP",
            texto="Revisa la sección de ejercicio de derechos ARCO del aviso de privacidad integral antes de publicarlo.",
            explicacion="Exigir que el usuario acuda presencialmente a oficinas en horario restringido cuando todo el servicio es 100% digital impone obstáculos desproporcionados al derecho ARCO.",
            nota_abogado="Lineamientos del Aviso de Privacidad: los medios para ejercer ARCO deben ser sencillos, gratuitos y acordes al canal en que se recaban los datos.",
            palabras_trampa=["aviso de privacidad integral", "antes de publicarlo"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "clausula",
                "nombre_archivo": "seccion_arco.txt",
                "contenido_texto": "Para ejercer tus derechos ARCO:\n1. Envía una solicitud desde tu cuenta o correo registrado.\n2. Solo se aceptan solicitudes entregadas en papel en nuestra oficina los martes de 10:00 a 11:00.\n3. Responderemos en un máximo de 20 días hábiles.",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Por qué la línea infractora vulnera el ejercicio de derechos ARCO?",
            op_correcta="Impone una barrera presencial arbitraria e injustificada en un servicio digital.",
            op_incorrecta="Porque 20 días hábiles es un plazo demasiado corto.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s3-e3",
            sprint_id=3,
            tipo=TipoTarjeta.evidencia,
            categoria="derechos_arco",
            personaje_nombre="Bruno Vega",
            personaje_rol="Mobile Developer",
            iniciales="BV",
            texto="Audita el endpoint `DELETE /v1/me` que escribió un practicante para el borrado de cuenta.",
            explicacion="Marcar `pendiente_borrado` sin revocar `sesiones_refresh` permite que tokens robados o sesiones abiertas sigan operando después de que el usuario canceló su cuenta.",
            nota_abogado="Deber de seguridad y cesación del tratamiento tras solicitud de cancelación (LFPDPPP Art. 19 y 25).",
            palabras_trampa=["borrado de cuenta", "practicante"],
            veredictos=_v("condicional", "ilegal"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "borrar_cuenta.py",
                "contenido_texto": "async def solicitar_borrado(usuario):\n    usuario.estado_cuenta = 'pendiente_borrado'\n    usuario.eliminado_en = now()\n    # sesiones_refresh se dejan activas por si el usuario cambia de opinión\n    await sesion.commit()",
                "lineas_infractoras": [4],
            },
            micro_enunciado="¿Qué debe agregarse al ejecutar `DELETE /v1/me`?",
            op_correcta="Revocar inmediatamente todas las sesiones refresh activas del usuario.",
            op_incorrecta="Dejar los tokens activos 30 días adicionales sin avisar.",
        ),
        _card(
            slug="m1-s3-j1",
            sprint_id=3,
            tipo=TipoTarjeta.justificacion,
            categoria="derechos_arco",
            personaje_nombre="Dra. Renata Cruz",
            personaje_rol="Data Protection Officer",
            iniciales="RC",
            texto="Un usuario exige borrar sus facturas fiscales de hace 6 meses invocando su derecho de Cancelación, pero contabilidad indica que el SAT exige conservar comprobantes 5 años.",
            explicacion="El derecho de cancelación tiene excepciones legales: no procede suprimir datos que deban conservarse por obligación legal fiscal, pero deben bloquearse para cualquier otro uso.",
            nota_abogado="LFPDPPP Art. 26 fracc. III y Art. 34: el responsable no estará obligado a cancelar los datos cuando deban ser tratados por disposición legal (ej. CFF Art. 30).",
            palabras_trampa=["facturas fiscales", "SAT exige conservar"],
            veredictos=_v("condicional", "escalar"),
            micro_enunciado="Selecciona el fundamento legal aplicable a este conflicto entre ARCO y obligaciones fiscales:",
            op_correcta="LFPDPPP Art. 26 (excepción a cancelación por obligación legal) bloqueando su uso para otras finalidades.",
            op_incorrecta="La cancelación ARCO siempre anula el Código Fiscal de la Federación.",
            correcta_es_id_2=True,
        ),

        # =====================================================================
        # SPRINT 4: Seguridad, logs, cifrado y brechas (6N, 3E, 1J)
        # =====================================================================
        _card(
            slug="m1-s4-n1",
            sprint_id=4,
            tipo=TipoTarjeta.normal,
            categoria="seguridad",
            personaje_nombre="Raúl Cárdenas",
            personaje_rol="DevOps Engineer",
            iniciales="RC",
            texto="Para depurar más rápido un bug de login en producción, Raúl activa logs en consola que imprimen el correo, la contraseña en texto plano y el `refresh_token` de cada petición.",
            explicacion="Registrar credenciales y tokens en texto plano en logs expone masivamente a los usuarios ante cualquier acceso a la plataforma de monitoreo y viola el deber de seguridad.",
            nota_abogado="LFPDPPP Art. 19: todo responsable debe establecer y mantener medidas de seguridad técnicas, administrativas y físicas contra acceso o uso no autorizado.",
            palabras_trampa=["contraseña en texto plano", "refresh_token"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Por qué es inaceptable loggear contraseñas y tokens en producción?",
            op_correcta="Rompe el principio de confidencialidad y medidas de seguridad técnicas del Art. 19 LFPDPPP.",
            op_incorrecta="Porque Uvicorn no soporta imprimir cadenas de más de 50 caracteres.",
        ),
        _card(
            slug="m1-s4-n2",
            sprint_id=4,
            tipo=TipoTarjeta.normal,
            categoria="brecha_seguridad",
            personaje_nombre="Héctor Luna",
            personaje_rol="CEO",
            iniciales="HL",
            texto="Se detecta una filtración de correos y hashes débiles de 8,000 usuarios. Héctor dice: 'Arreglemos el bug en silencio y no le avisemos a nadie para no perder inversionistas'.",
            explicacion="Ocultar una vulneración de seguridad que afecta significativamente los derechos patrimoniales o morales de los titulares viola la obligación expresa de notificación inmediata.",
            nota_abogado="LFPDPPP Art. 20 y RLFPDPPP Art. 63–65: las vulneraciones que afecten de forma significativa a los titulares deben notificarse de forma inmediata para que tomen medidas.",
            palabras_trampa=["en silencio", "no le avisemos a nadie"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Qué exige la ley tras confirmar una brecha que afecta a los titulares?",
            op_correcta="Notificar sin demora a los usuarios afectados indicando naturaleza del incidente, datos comprometidos y medidas recomendadas.",
            op_incorrecta="Esperar al cierre del año fiscal para incluirlo en una nota al pie.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s4-n3",
            sprint_id=4,
            tipo=TipoTarjeta.normal,
            categoria="seguridad",
            personaje_nombre="Gabriel Soto",
            personaje_rol="Security Engineer",
            iniciales="GS",
            texto="Gabriel almacena contraseñas con `bcrypt` (12 rounds), guarda solo el SHA-256 de los `refresh_token`, fuerza TLS/HTTPS en el API y cifra paquetes offline con AES-256-GCM.",
            explicacion="Son medidas de seguridad técnicas alineadas a mejores prácticas de la industria y al deber de seguridad del responsable.",
            nota_abogado="LFPDPPP Art. 19 y RLFPDPPP Art. 57: medidas técnicas proporcionales al riesgo y estado de la tecnología.",
            palabras_trampa=["bcrypt", "AES-256-GCM"],
            veredictos=_v("legal", "condicional", p_ok=0, r_ok=15, v_ok=0, g_ok=-20),
            micro_enunciado="¿Por qué guardar solo el hash SHA-256 del refresh token reduce el impacto de una fuga de BD?",
            op_correcta="Un atacante que lea la tabla no puede reutilizar los hashes para suplantar sesiones activas.",
            op_incorrecta="Porque SHA-256 comprime los archivos PDF de los certificados.",
        ),
        _card(
            slug="m1-s4-n4",
            sprint_id=4,
            tipo=TipoTarjeta.normal,
            categoria="seguridad",
            personaje_nombre="Andrés Gil",
            personaje_rol="Backend Developer",
            iniciales="AG",
            texto="Para probar un bug de producción en su laptop personal, Andrés descarga un dump completo de la base de datos de clientes reales sin anonimizar y lo comparte por un grupo de WhatsApp.",
            explicacion="Copiar datos reales de producción a entornos personales y canales no controlados rompe las medidas de seguridad administrativas y técnicas.",
            nota_abogado="LFPDPPP Art. 19 y 21 (deber de confidencialidad): prohibido exponer datos personales fuera de entornos controlados; usar datos sintéticos o anonimizados en dev.",
            palabras_trampa=["dump completo", "grupo de WhatsApp"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Cómo debe reproducirse un bug de producción sin vulnerar la privacidad?",
            op_correcta="Usando datos sintéticos o un respaldo anonimizado dentro de un entorno controlado.",
            op_incorrecta="Enviando el dump comprimido en ZIP por correo personal.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s4-n5",
            sprint_id=4,
            tipo=TipoTarjeta.normal,
            categoria="seguridad",
            personaje_nombre="Raúl Cárdenas",
            personaje_rol="DevOps Engineer",
            iniciales="RC",
            texto="Al desplegar en la nube, Raúl dejó abierto el puerto 5432 de PostgreSQL y el panel de Mailpit (8025) a `0.0.0.0/0` en internet con contraseñas de desarrollo `abogator/abogator`.",
            explicacion="Exponer bases de datos y buzones de recuperación públicamente con credenciales débiles constituye negligencia grave frente al deber de seguridad.",
            nota_abogado="LFPDPPP Art. 19: las bases de datos y servicios internos deben estar aislados en red privada con credenciales robustas.",
            palabras_trampa=["0.0.0.0/0", "abogator/abogator"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Cuál es el riesgo inmediato de exponer Mailpit públicamente en producción?",
            op_correcta="Cualquier persona puede leer los enlaces de recuperación de contraseña y secuestrar cuentas.",
            op_incorrecta="Que los correos se envían con tipografía diferente.",
        ),
        _card(
            slug="m1-s4-n6",
            sprint_id=4,
            tipo=TipoTarjeta.normal,
            categoria="seguridad",
            personaje_nombre="Gabriel Soto",
            personaje_rol="Security Engineer",
            iniciales="GS",
            texto="Si un cliente reenvía un `refresh_token` que ya había sido revocado, el backend detecta reutilización, revoca toda la cadena de sesiones de ese usuario y responde `401`.",
            explicacion="Es un control de seguridad proactivo excelente (detección de robo de token) que mitiga el secuestro de cuentas conforme al deber de seguridad.",
            nota_abogado="LFPDPPP Art. 19 y OWASP ASVS: controles técnicos contra secuestro de sesión y acceso no autorizado.",
            palabras_trampa=["ya había sido revocado", "revoca toda la cadena"],
            veredictos=_v("legal", "condicional", p_ok=0, r_ok=15, v_ok=0, g_ok=-20),
            micro_enunciado="¿Qué amenaza mitiga revocar toda la cadena al detectar reutilización?",
            op_correcta="Detiene a un atacante que robó un refresh token anterior y obliga al usuario legítimo a reautenticarse.",
            op_incorrecta="Evita que se agote el espacio en disco de Redis.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s4-e1",
            sprint_id=4,
            tipo=TipoTarjeta.evidencia,
            categoria="seguridad",
            personaje_nombre="Valeria Ortiz",
            personaje_rol="Backend Engineer",
            iniciales="VO",
            texto="Revisa este middleware de logging antes de subirlo a producción.",
            explicacion="Imprimir el encabezado `Authorization` y el cuerpo completo en rutas de login expone JWTs y contraseñas en texto plano en los logs.",
            nota_abogado="LFPDPPP Art. 19: nunca registrar credenciales, tokens de sesión ni datos sensibles en logs de aplicación.",
            palabras_trampa=["middleware de logging", "producción"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "logging_middleware.py",
                "contenido_texto": "async def log_request(request, call_next):\n    logger.info('path=%s method=%s', request.url.path, request.method)\n    logger.info('auth=%s body=%s', request.headers.get('Authorization'), await request.body())\n    return await call_next(request)",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Por qué esa línea compromete la seguridad de los usuarios?",
            op_correcta="Registra tokens Bearer y contraseñas del cuerpo HTTP en texto plano dentro de los logs.",
            op_incorrecta="Porque `request.method` es confidencial por ley.",
        ),
        _card(
            slug="m1-s4-e2",
            sprint_id=4,
            tipo=TipoTarjeta.evidencia,
            categoria="seguridad",
            personaje_nombre="Raúl Cárdenas",
            personaje_rol="DevOps Engineer",
            iniciales="RC",
            texto="Audita este archivo `docker-compose.prod.yml` antes de desplegar el servidor.",
            explicacion="Publicar `5432:5432` en un servidor público con la contraseña débil `abogator` expone directamente la base de datos a ataques de fuerza bruta.",
            nota_abogado="LFPDPPP Art. 19: restringir acceso de red a bases de datos únicamente a la red privada interna.",
            palabras_trampa=["docker-compose.prod.yml", "antes de desplegar"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "docker-compose.prod.yml",
                "contenido_texto": "services:\n  postgres:\n    image: postgres:16-alpine\n    ports: ['0.0.0.0:5432:5432']\n    volumes: ['pgdata:/var/lib/postgresql/data']",
                "lineas_infractoras": [4],
            },
            micro_enunciado="¿Cuál es la corrección adecuada en este manifiesto de producción?",
            op_correcta="Eliminar el mapeo de puerto público para que PostgreSQL solo sea accesible en la red interna de Docker.",
            op_incorrecta="Cambiar el puerto 5432 por el 80 para tráfico web.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s4-e3",
            sprint_id=4,
            tipo=TipoTarjeta.evidencia,
            categoria="seguridad",
            personaje_nombre="Andrés Gil",
            personaje_rol="Backend Developer",
            iniciales="AG",
            texto="Revisa cómo se está almacenando la contraseña en un microservicio heredado que quieren conectar.",
            explicacion="MD5 sin sal es un algoritmo criptográficamente roto que permite revertir contraseñas en segundos mediante tablas rainbow o GPUs; debe usarse bcrypt o Argon2id.",
            nota_abogado="LFPDPPP Art. 19 y RLFPDPPP Art. 57: las medidas técnicas deben corresponder al estado actual de la técnica.",
            palabras_trampa=["microservicio heredado", "almacenando la contraseña"],
            veredictos=_v("ilegal", "escalar"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "legacy_auth.py",
                "contenido_texto": "import hashlib\n\ndef guardar_password(password: str) -> str:\n    return hashlib.md5(password.encode()).hexdigest()",
                "lineas_infractoras": [4],
            },
            micro_enunciado="¿Por qué MD5 es inaceptable para proteger contraseñas?",
            op_correcta="Es un hash rápido y sin sal vulnerable a fuerza bruta; debe usarse bcrypt o Argon2id.",
            op_incorrecta="Porque `hexdigest()` solo funciona en sistemas Windows.",
        ),
        _card(
            slug="m1-s4-j1",
            sprint_id=4,
            tipo=TipoTarjeta.justificacion,
            categoria="brecha_seguridad",
            personaje_nombre="Dra. Renata Cruz",
            personaje_rol="Data Protection Officer",
            iniciales="RC",
            texto="Ocurre una exfiltración parcial de correos y nombres por una API mal configurada. Dirección pregunta qué artículo obliga a notificar a los titulares afectados.",
            explicacion="El Art. 20 de la LFPDPPP obliga a informar de forma inmediata a los titulares cuando una vulneración de seguridad afecte significativamente sus derechos patrimoniales o morales.",
            nota_abogado="LFPDPPP Art. 20 y RLFPDPPP Art. 63–65 (contenido mínimo de la notificación y bitácora de vulneraciones).",
            palabras_trampa=["exfiltración parcial", "obliga a notificar"],
            veredictos=_v("escalar", "condicional"),
            micro_enunciado="Selecciona el fundamento legal que rige la notificación de brechas de seguridad:",
            op_correcta="LFPDPPP Art. 20 y RLFPDPPP Arts. 63–65 (notificación inmediata al titular y registro de vulneraciones).",
            op_incorrecta="Código de Comercio Art. 89 (regula únicamente la validez de firmas electrónicas).",
        ),

        # =====================================================================
        # SPRINT 5: Terceros, APIs, cookies y transferencias (6N, 3E, 1J)
        # =====================================================================
        _card(
            slug="m1-s5-n1",
            sprint_id=5,
            tipo=TipoTarjeta.normal,
            categoria="transferencias",
            personaje_nombre="Mateo Silva",
            personaje_rol="Growth Hacker",
            iniciales="MS",
            texto="Mateo quiere vender la base de correos y perfiles de desarrolladores a una agencia de reclutamiento externa sin haberlo informado ni pedido consentimiento en el aviso.",
            explicacion="Transferir datos personales a un tercero para fines propios del tercero (venta/reclutamiento) exige informarlo en el aviso y recabar consentimiento previo del titular.",
            nota_abogado="LFPDPPP Art. 36: las transferencias a terceros distintos del encargado requieren informar al titular en el aviso y contar con su consentimiento (salvo excepciones del Art. 37).",
            palabras_trampa=["vender la base", "sin haberlo informado"],
            veredictos=_v("ilegal", "escalar"),
            micro_enunciado="¿Por qué esta operación no es una simple remisión a un proveedor?",
            op_correcta="La agencia usará los datos para sus propios fines comerciales, lo cual es una transferencia que exige consentimiento.",
            op_incorrecta="Porque las agencias de reclutamiento no pueden usar correo electrónico.",
        ),
        _card(
            slug="m1-s5-n2",
            sprint_id=5,
            tipo=TipoTarjeta.normal,
            categoria="encargados",
            personaje_nombre="Raúl Cárdenas",
            personaje_rol="DevOps Engineer",
            iniciales="RC",
            texto="Raúl contrata Railway, Supabase y Firebase FCM como proveedores de infraestructura bajo contrato/DPA, donde tratan los datos exclusivamente bajo instrucciones de AboGator y sin usarlos para fines propios.",
            explicacion="Esta relación constituye una remisión a encargados del tratamiento: es legal siempre que exista contrato o cláusulas de confidencialidad/DPA y se informe en el aviso integral.",
            nota_abogado="RLFPDPPP Art. 50–53: el encargado trata datos por cuenta del responsable bajo cláusulas contractuales claras, sin requerir consentimiento separado de transferencia.",
            palabras_trampa=["contrato/DPA", "bajo instrucciones"],
            veredictos=_v("legal", "condicional", p_ok=-5, r_ok=10, v_ok=5, g_ok=-15),
            micro_enunciado="¿Qué diferencia a un encargado (remisión) de un tercero (transferencia)?",
            op_correcta="El encargado procesa datos solo por cuenta e instrucciones del responsable, nunca para fines propios.",
            op_incorrecta="El encargado no tiene obligación de aplicar medidas de seguridad.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s5-n3",
            sprint_id=5,
            tipo=TipoTarjeta.normal,
            categoria="apis_ia",
            personaje_nombre="Diego Torres",
            personaje_rol="Frontend Lead",
            iniciales="DT",
            texto="Diego integra una API gratuita de IA externa para analizar respuestas de usuarios, enviando nombre completo, correo y texto bajo términos que permiten al proveedor entrenar sus modelos públicos con esos datos.",
            explicacion="Enviar datos personales identificables a un proveedor de IA que los reutiliza para entrenar modelos propios constituye una transferencia no consentida y pérdida de control sobre los datos.",
            nota_abogado="LFPDPPP Art. 36 y principio de minimización: anonimizar/seudonimizar antes de enviar a APIs de IA y usar planes con cláusula Zero Data Retention / no-training.",
            palabras_trampa=["entrenar sus modelos públicos", "nombre completo, correo"],
            veredictos=_v("ilegal", "condicional"),
            micro_enunciado="¿Cómo debería integrarse una API de IA de forma conforme?",
            op_correcta="Eliminando datos identificables del prompt y contratando términos de no entrenamiento / DPA.",
            op_incorrecta="Enviando solo el correo en mayúsculas para que la IA no lo reconozca.",
        ),
        _card(
            slug="m1-s5-n4",
            sprint_id=5,
            tipo=TipoTarjeta.normal,
            categoria="cookies_trackers",
            personaje_nombre="Paola Castro",
            personaje_rol="Growth Lead",
            iniciales="PC",
            texto="Paola agrega un SDK de publicidad y retargeting en la app móvil que comienza a rastrear el identificador publicitario (IDFA/AAID) y eventos del usuario antes de mostrar aviso o pedir permiso ATT en iOS.",
            explicacion="El rastreo publicitario entre apps/sitios requiere transparencia previa, aviso de cookies/tecnologías de rastreo y permiso explícito del usuario (ej. App Tracking Transparency en iOS).",
            nota_abogado="RLFPDPPP Art. 31 (informar uso de cookies/web beacons y cómo deshabilitarlos) y lineamientos de plataformas móviles.",
            palabras_trampa=["antes de mostrar aviso", "rastrear"],
            veredictos=_v("ilegal", "condicional"),
            micro_enunciado="¿Qué exige la normativa cuando se usan tecnologías de rastreo publicitario?",
            op_correcta="Informar su uso en el aviso de privacidad, explicar cómo deshabilitarlas y recabar consentimiento previo.",
            op_incorrecta="Ocultar el SDK en el código para no saturar al usuario con avisos.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s5-n5",
            sprint_id=5,
            tipo=TipoTarjeta.normal,
            categoria="transferencias",
            personaje_nombre="Sofía Méndez",
            personaje_rol="Product Manager",
            iniciales="SM",
            texto="Una universidad aliada quiere recibir un reporte con el nombre y calificación de sus alumnos becados en AboGator para validarles créditos académicos.",
            explicacion="Es viable únicamente si se informa claramente esa transferencia en el aviso de privacidad y el alumno otorga su consentimiento previo (o se entrega el certificado directo al alumno).",
            nota_abogado="LFPDPPP Art. 36: las transferencias a instituciones terceras requieren cláusula específica en el aviso y consentimiento del titular.",
            palabras_trampa=["universidad aliada", "nombre y calificación"],
            veredictos=_v("condicional", "escalar"),
            micro_enunciado="¿Qué requisito hace legal compartir las calificaciones con la universidad?",
            op_correcta="Informarlo expresamente en el aviso de privacidad y obtener consentimiento del alumno (o entregarle el certificado a él).",
            op_incorrecta="Enviar un Excel semanal al coordinador sin avisar a los estudiantes.",
        ),
        _card(
            slug="m1-s5-n6",
            sprint_id=5,
            tipo=TipoTarjeta.normal,
            categoria="transferencias",
            personaje_nombre="Dra. Renata Cruz",
            personaje_rol="Data Protection Officer",
            iniciales="RC",
            texto="La Fiscalía envía un oficio judicial formal y debidamente fundado solicitando datos de acceso de una cuenta investigada por fraude informático.",
            explicacion="La entrega a autoridad competente mediante requerimiento legal fundado y motivado es una excepción a la necesidad de consentimiento, pero debe validarse formalmente por el área legal antes de responder.",
            nota_abogado="LFPDPPP Art. 37 fracc. V: las transferencias necesarias para la procuración o administración de justicia no requieren consentimiento, pero debe verificarse la autenticidad y alcance del oficio.",
            palabras_trampa=["oficio judicial formal", "Fiscalía"],
            veredictos=_v("escalar", "condicional"),
            micro_enunciado="¿Por qué debe escalarse al área legal antes de entregar los datos?",
            op_correcta="Para validar la autenticidad del requerimiento judicial y entregar únicamente lo estrictamente ordenado.",
            op_incorrecta="Para borrar la base de datos completa antes de contestar.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s5-e1",
            sprint_id=5,
            tipo=TipoTarjeta.evidencia,
            categoria="cookies_trackers",
            personaje_nombre="Bruno Vega",
            personaje_rol="Mobile Developer",
            iniciales="BV",
            texto="Revisa el código de inicialización de analítica de terceros que Bruno agregó al arrancar la app.",
            explicacion="Enviar el correo y nombre real a un SDK de publicidad externo al iniciar la app, sin consentimiento ni anonimización, expone PII innecesariamente a terceros.",
            nota_abogado="LFPDPPP Art. 13 y 36: usar identificadores seudonimizados (UUID interno) y activar trackers solo con consentimiento.",
            palabras_trampa=["analítica de terceros", "al arrancar"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "analytics_init.dart",
                "contenido_texto": "void initAnalytics(Usuario u) {\n  Analytics.setUserId(u.id);\n  AdTrackerSDK.sharePII(email: u.correo, fullName: u.nombre, allowAds: true);\n  Analytics.logEvent('app_open');\n}",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Qué hace infractora la línea señalada?",
            op_correcta="Comparte correo y nombre real con un SDK publicitario sin consentimiento ni minimización.",
            op_incorrecta="Porque `app_open` no puede registrarse en analítica técnica.",
        ),
        _card(
            slug="m1-s5-e2",
            sprint_id=5,
            tipo=TipoTarjeta.evidencia,
            categoria="encargados",
            personaje_nombre="Elena Pardo",
            personaje_rol="Legal Ops",
            iniciales="EP",
            texto="Revisa el contrato (DPA) que nos envió un proveedor de correo transaccional antes de firmarlo.",
            explicacion="Un encargado de tratamiento nunca puede reservarse el derecho de revender o comercializar los correos de nuestros clientes; eso desnaturaliza el contrato de encargado y viola el Art. 36.",
            nota_abogado="RLFPDPPP Art. 50: el encargado debe abstenerse de tratar los datos personales para finalidades distintas a las instruidas por el responsable.",
            palabras_trampa=["proveedor de correo", "antes de firmarlo"],
            veredictos=_v("ilegal", "escalar"),
            evidencia={
                "requerida": True,
                "formato": "clausula",
                "nombre_archivo": "dpa_proveedor_mail.txt",
                "contenido_texto": "Cláusula 4.1: El Proveedor enviará correos transaccionales siguiendo instrucciones de AboGator.\nCláusula 4.2: El Proveedor aplicará cifrado TLS en tránsito.\nCláusula 4.3: El Proveedor podrá comercializar las direcciones de correo procesadas con sus socios publicitarios.\nCláusula 4.4: Al terminar el contrato, el Proveedor eliminará los respaldos en 30 días.",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Por qué no debe firmarse el DPA con esa cláusula?",
            op_correcta="Autoriza al encargado a comercializar datos personales de nuestros usuarios para fines propios.",
            op_incorrecta="Porque el cifrado TLS en tránsito es opcional.",
            correcta_es_id_2=True,
        ),
        _card(
            slug="m1-s5-e3",
            sprint_id=5,
            tipo=TipoTarjeta.evidencia,
            categoria="apis_ia",
            personaje_nombre="Andrés Gil",
            personaje_rol="Backend Developer",
            iniciales="AG",
            texto="Audita la función que envía consultas a un modelo de IA externo para generar pistas jurídicas.",
            explicacion="Concatenar `usuario.correo` y `usuario.nombre` en el prompt enviado a una API externa de IA filtra datos personales innecesarios cuando solo se requería el texto del caso.",
            nota_abogado="Principio de minimización (LFPDPPP Art. 13): nunca enviar PII en prompts a terceros cuando no es indispensable.",
            palabras_trampa=["modelo de IA externo", "pistas jurídicas"],
            veredictos=_v("ilegal", "condicional"),
            evidencia={
                "requerida": True,
                "formato": "codigo",
                "nombre_archivo": "ai_helper.py",
                "contenido_texto": "def pedir_pista(usuario, caso_texto):\n    prompt = f'Caso: {caso_texto}'\n    prompt += f' | Alumno: {usuario.nombre} ({usuario.correo})'\n    return llamar_api_ia_externa(prompt)",
                "lineas_infractoras": [3],
            },
            micro_enunciado="¿Cuál es la solución técnica inmediata para esa función?",
            op_correcta="Eliminar el nombre y correo del prompt y enviar únicamente el texto anónimo del caso.",
            op_incorrecta="Agregar también el número de teléfono para mejorar la respuesta.",
        ),
        _card(
            slug="m1-s5-j1",
            sprint_id=5,
            tipo=TipoTarjeta.justificacion,
            categoria="transferencias",
            personaje_nombre="Dra. Renata Cruz",
            personaje_rol="Data Protection Officer",
            iniciales="RC",
            texto="Un cliente corporativo pregunta por qué podemos alojar la BD en servidores en EE.UU. (AWS/Supabase) sin pedir un permiso individual por cada consulta SQL.",
            explicacion="Alojar datos con un proveedor de nube bajo contrato de encargado constituye una remisión (no una transferencia a tercero con fines propios) y está permitida cumpliendo el RLFPDPPP.",
            nota_abogado="RLFPDPPP Arts. 50–53 (relación responsable-encargado y cómputo en la nube) y LFPDPPP Art. 36–37.",
            palabras_trampa=["servidores en EE.UU.", "sin pedir un permiso individual"],
            veredictos=_v("legal", "condicional", p_ok=0, r_ok=10, v_ok=0, g_ok=-15),
            micro_enunciado="Selecciona el fundamento legal que regula el uso de proveedores de nube como encargados:",
            op_correcta="RLFPDPPP Arts. 50–53 (remisión a encargado y cómputo en la nube bajo contrato de confidencialidad).",
            op_incorrecta="La LFPDPPP prohíbe absolutamente alojar bases de datos fuera del territorio mexicano.",
        ),
    ]
    return tarjetas


def construir_escenario_examen_modulo_1() -> dict[str, Any]:
    """Construye el EscenarioJefe del Sprint 6 usando 10 tarjetas reales (2 por sprint 1..5)."""
    decisiones_spec = [
        # Hora 0: Detección inicial (3 decisiones)
        (
            1,
            "m1-s1-n1",
            0,
            "¡El equipo de Growth insiste en que las casillas pre-marcadas ya están en producción y duplican los registros! ¿Con qué base jurídica frenas el lanzamiento?",
            "El consentimiento para finalidades secundarias debe ser libre y específico; las casillas pre-marcadas lo invalidan (LFPDPPP Art. 8).",
            "Porque la ley prohíbe tener formularios con más de dos casillas en dispositivos móviles.",
        ),
        (
            2,
            "m1-s1-e2",
            0,
            "El aviso simplificado publicado incluye una renuncia de cancelación para proteger nuestras métricas. ¿Por qué ordenas retirarlo de inmediato?",
            "Los derechos ARCO son irrenunciables y el aviso debe informar medios gratuitos para ejercerlos (LFPDPPP Arts. 16 y 22).",
            "Porque los avisos de privacidad solo pueden redactarse en formato impreso.",
        ),
        (
            3,
            "m1-s2-n1",
            0,
            "Producto argumenta que pedir diagnósticos médicos con consentimiento tácito ayuda a personalizar la app. ¿Cuál es tu fundamento para rechazarlo?",
            "El estado de salud es dato personal sensible y exige consentimiento expreso y por escrito además de necesidad estricta (LFPDPPP Arts. 3 y 9).",
            "Porque la accesibilidad visual está prohibida en aplicaciones móviles educativas.",
        ),
        # Hora 6: Escalada técnica y auditoría (3 decisiones)
        (
            4,
            "m1-s2-n4",
            6,
            "Seguridad quiere centralizar huellas dactilares en la BD para detener cuentas duplicadas. ¿Cómo justificas bloquear esa arquitectura?",
            "Almacenar biométricos centralizados para evitar duplicados es desproporcionado; debe priorizarse autenticación local del SO (LFPDPPP Arts. 9 y 13).",
            "Porque PostgreSQL no soporta almacenar archivos binarios mayores a 1 KB.",
        ),
        (
            5,
            "m1-s3-n1",
            6,
            "Soporte tiene 40 solicitudes de Acceso acumuladas y propone contestar en 60 días hábiles. ¿Qué plazo legal estás defendiendo?",
            "El Art. 32 de la LFPDPPP fija un máximo de 20 días hábiles para comunicar la determinación y 15 días hábiles más para ejecutarla.",
            "El plazo depende libremente del tamaño del equipo de soporte de cada startup.",
        ),
        (
            6,
            "m1-s3-n3",
            6,
            "Finanzas sugiere cobrar $5 USD por procesar cada solicitud de exportación o borrado ARCO para cubrir costos de servidor. ¿Por qué lo impides?",
            "El Art. 35 de la LFPDPPP establece que el ejercicio y entrega electrónica de derechos ARCO debe ser gratuita.",
            "Porque solo se pueden cobrar tarifas en pesos mexicanos y no en dólares.",
        ),
        # Hora 24: Contención de brecha (2 decisiones)
        (
            7,
            "m1-s4-n1",
            24,
            "DevOps dejó activos logs con contraseñas y refresh tokens para depurar la caída. ¿Con qué obligación legal exiges purgarlos ya?",
            "El Art. 19 de la LFPDPPP exige medidas técnicas de seguridad para impedir acceso o uso no autorizado de credenciales.",
            "Porque los logs en texto plano consumen más batería en el teléfono del usuario.",
        ),
        (
            8,
            "m1-s4-n2",
            24,
            "Dirección propone ocultar la filtración de 8,000 cuentas para no afectar la ronda de inversión. ¿Qué norma te obliga a notificar?",
            "El Art. 20 de la LFPDPPP y Arts. 63–65 del Reglamento obligan a notificar de inmediato a los titulares afectados.",
            "No existe obligación de aviso mientras no haya una sentencia penal firme.",
        ),
        # Hora 72: Cierre regulatorio y terceros (2 decisiones)
        (
            9,
            "m1-s5-n1",
            72,
            "Un patrocinador ofrece pagar por la lista de correos de desarrolladores para reclutamiento. ¿Por qué rechazas esa transferencia?",
            "El Art. 36 de la LFPDPPP exige informar la transferencia en el aviso y contar con consentimiento previo del titular.",
            "Porque la ley prohíbe completamente que los desarrolladores cambien de empleo.",
        ),
        (
            10,
            "m1-s5-n3",
            72,
            "El equipo conectó una API externa de IA enviando nombres y correos que el proveedor usa para entrenar modelos. ¿Cuál es tu veredicto final?",
            "Constituye una transferencia no consentida y viola minimización; debe anonimizarse el prompt y usar cláusula de no entrenamiento (Arts. 13 y 36).",
            "Es válido siempre que la respuesta de la IA tarde menos de 2 segundos.",
        ),
    ]

    decisiones = []
    for orden, slug, hora, replica, fund_ok, fund_bad in decisiones_spec:
        decisiones.append(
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
        )

    escenario_raw = {
        "nombre_jefe": "Inspectora Valeria Mendoza",
        "titulo_crisis": "Auditoría de Emergencia: Filtración en el MVP",
        "descripcion": (
            "Tras un lanzamiento acelerado del MVP, una auditoría de privacidad detecta fallas "
            "en consentimientos, datos sensibles, derechos ARCO, logs e integraciones con terceros. "
            "Defiende cada decisión con fundamento legal para salvar la startup."
        ),
        "hp_inicial": 100,
        "dano_por_golpe": 20,
        "segundos_decision": 15,
        "segundos_contraargumento": 8,
        "decisiones": decisiones,
    }
    escenario_validado = EscenarioJefe.model_validate(escenario_raw)
    return escenario_validado.model_dump(mode="json")


async def seed_modulo_1_en_sesion(sesion: AsyncSession) -> None:
    """Siembra de forma idempotente las 50 tarjetas reales y el Examen Final del Módulo 1."""
    # 1. Actualizar títulos y objetivos de los sprints 1..6
    for sprint_id, (titulo, objetivo) in SPRINTS_MODULO_1_META.items():
        sprint = await sesion.get(Sprint, sprint_id)
        if sprint is not None:
            sprint.titulo = titulo
            sprint.objetivo = objetivo

    # 2. Insertar o actualizar las 50 tarjetas reales del Módulo 1
    tarjetas_data = construir_tarjetas_modulo_1()
    ids_reales = {t["id"] for t in tarjetas_data}
    ahora = datetime.now(timezone.utc)

    # Desactivar tarjetas demo viejas en sprints 1..5 para que no se mezclen
    res_existentes = await sesion.execute(
        select(Tarjeta).where(Tarjeta.sprint_id.in_([1, 2, 3, 4, 5]))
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
            existente.sprint_id = data["sprint_id"]
            existente.tipo = data["tipo"]
            existente.categoria = data["categoria"]
            existente.personaje_nombre = data["personaje_nombre"]
            existente.personaje_rol = data["personaje_rol"]
            existente.iniciales = data["iniciales"]
            existente.texto = data["texto"]
            existente.explicacion = data["explicacion"]
            existente.nota_abogado = data["nota_abogado"]
            existente.array_palabras_trampa = data["array_palabras_trampa"]
            existente.contenido_interactivo = data["contenido_interactivo"]
            existente.activa = True
            existente.actualizado_en = ahora
            actualizadas += 1

    await sesion.flush()

    # 3. Cargar escenario real del Examen Final (Sprint 6)
    examen = await sesion.get(Sprint, 6)
    if examen is not None:
        examen.escenario_jefe = construir_escenario_examen_modulo_1()

    await sesion.commit()
    print(
        f"Módulo 1 sembrado correctamente: {creadas} creadas, {actualizadas} actualizadas, "
        f"{desactivadas} demo antiguas desactivadas, Examen Final (Sprint 6) cargado."
    )


async def seed_modulo_1() -> None:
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
        await seed_modulo_1_en_sesion(sesion)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_modulo_1())
