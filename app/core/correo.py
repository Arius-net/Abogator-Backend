from __future__ import annotations

import html as html_lib
import logging
from abc import ABC, abstractmethod
from urllib.parse import parse_qs, urlparse

logger = logging.getLogger(__name__)


def construir_enlace_recuperacion(
    frontend_url: str,
    api_base_url: str,
    token_raw: str,
) -> str:
    """
    Construye el enlace de recuperación usando FRONTEND_URL (web o deep link)
    sin duplicar '/restablecer'. Si FRONTEND_URL está vacío, usa API_BASE_URL
    como fallback o cadena vacía para mostrar solo el token visible.
    """
    base = (frontend_url or "").strip() or (api_base_url or "").strip()
    if not base:
        return ""
    if base.endswith("://"):
        return f"{base}restablecer?token={token_raw}"
    base_limpia = base.rstrip("/")
    if base_limpia.endswith("/restablecer") or base_limpia.endswith("://restablecer"):
        return f"{base_limpia}?token={token_raw}"
    return f"{base_limpia}/restablecer?token={token_raw}"


def _extraer_token(enlace: str, token: str | None) -> str | None:
    if token:
        return token
    if not enlace:
        return None
    valores = parse_qs(urlparse(enlace).query).get("token")
    return valores[0] if valores else None


def _construir_cuerpo_recuperacion(
    nombre: str,
    enlace: str,
    token: str | None = None,
) -> tuple[str, str]:
    """Construye cuerpo en texto plano y HTML con enlace y token visible (vigencia 30 min)."""
    token_visible = _extraer_token(enlace, token)

    lineas_texto = [f"Hola {nombre},", ""]
    if enlace:
        lineas_texto.extend(
            [
                "Usa el siguiente enlace para restablecer tu contraseña (válido 30 minutos):",
                "",
                enlace,
                "",
            ]
        )
    if token_visible:
        lineas_texto.extend(
            [
                "También puedes copiar y pegar este token en la app (válido 30 minutos):",
                "",
                token_visible,
                "",
            ]
        )
    lineas_texto.extend(
        [
            "Si no solicitaste esto, ignora este correo.",
            "",
            "— AboGator",
        ]
    )
    cuerpo_texto = "\n".join(lineas_texto)

    nombre_esc = html_lib.escape(nombre)
    partes_html = [f"<p>Hola {nombre_esc},</p>"]
    if enlace:
        enlace_esc = html_lib.escape(enlace, quote=True)
        partes_html.append(
            "<p>Usa el siguiente enlace para restablecer tu contraseña (válido 30 minutos):</p>"
            f'<p><a href="{enlace_esc}">{enlace_esc}</a></p>'
        )
    if token_visible:
        token_esc = html_lib.escape(token_visible)
        partes_html.append(
            "<p>También puedes copiar y pegar este token en la app (válido 30 minutos):</p>"
            f"<p><code>{token_esc}</code></p>"
        )
    partes_html.append("<p>Si no solicitaste esto, ignora este correo.</p><p>— AboGator</p>")
    cuerpo_html = "".join(partes_html)

    return cuerpo_texto, cuerpo_html


class CorreoProvider(ABC):
    """Interfaz de envío de correos."""

    @abstractmethod
    async def enviar_recuperacion(
        self,
        destinatario: str,
        nombre: str,
        enlace: str,
        token: str | None = None,
    ) -> None:
        """Envía el correo de recuperación de contraseña."""
        ...


class CorreoSimulado(CorreoProvider):
    """Registra en log en lugar de enviar. Útil en pruebas y local."""

    async def enviar_recuperacion(
        self,
        destinatario: str,
        nombre: str,
        enlace: str,
        token: str | None = None,
    ) -> None:
        prefijo = destinatario[:3] + "***"
        logger.info(
            "CORREO SIMULADO | recuperacion | destinatario=%s | enlace=%s",
            prefijo,
            enlace,
        )


class CorreoMailpit(CorreoProvider):
    """Envía a Mailpit via SMTP (local). No para producción."""

    async def enviar_recuperacion(
        self,
        destinatario: str,
        nombre: str,
        enlace: str,
        token: str | None = None,
    ) -> None:
        from email.mime.text import MIMEText

        import aiosmtplib

        from app.core.config import get_config

        cfg = get_config()
        cuerpo, _ = _construir_cuerpo_recuperacion(
            nombre=nombre,
            enlace=enlace,
            token=token,
        )
        msg = MIMEText(cuerpo, "plain", "utf-8")
        msg["Subject"] = "Restablece tu contraseña · AboGator"
        msg["From"] = cfg.CORREO_REMITENTE
        msg["To"] = destinatario

        await aiosmtplib.send(
            msg,
            hostname=cfg.MAILPIT_HOST,
            port=cfg.MAILPIT_PORT,
            start_tls=False,
        )


class CorreoWebhook(CorreoProvider):
    """Envía correos vía Webhook HTTPS (Google Apps Script, puerto 443)."""

    def __init__(
        self,
        webhook_url: str | None = None,
        webhook_secret: str | None = None,
    ) -> None:
        from app.core.config import get_config

        cfg = get_config()
        url = (webhook_url if webhook_url is not None else cfg.MAIL_WEBHOOK_URL).strip()
        secret = (
            webhook_secret if webhook_secret is not None else cfg.MAIL_WEBHOOK_SECRET
        ).strip()

        if not url or not secret:
            raise ValueError(
                "Configuración incompleta para CorreoWebhook: "
                "MAIL_WEBHOOK_URL y MAIL_WEBHOOK_SECRET son obligatorios."
            )

        self._url = url
        self._secret = secret

    async def enviar_correo(
        self,
        destinatario: str,
        asunto: str,
        cuerpo: str,
        html: str | None = None,
    ) -> None:
        import httpx

        payload: dict[str, str] = {
            "secret": self._secret,
            "to": destinatario,
            "subject": asunto,
            "body": cuerpo,
        }
        if html:
            payload["html"] = html

        async with httpx.AsyncClient(follow_redirects=True, timeout=15.0) as client:
            resp = await client.post(self._url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        if not isinstance(data, dict) or not data.get("ok"):
            error_remoto = (
                data.get("error", "respuesta_invalida")
                if isinstance(data, dict)
                else "respuesta_invalida"
            )
            logger.error("Error al enviar correo vía CorreoWebhook | error=%s", error_remoto)
            raise RuntimeError(f"Error al enviar correo vía webhook: {error_remoto}")

    async def enviar_recuperacion(
        self,
        destinatario: str,
        nombre: str,
        enlace: str,
        token: str | None = None,
    ) -> None:
        cuerpo_texto, cuerpo_html = _construir_cuerpo_recuperacion(
            nombre=nombre,
            enlace=enlace,
            token=token,
        )
        await self.enviar_correo(
            destinatario=destinatario,
            asunto="Restablece tu contraseña · AboGator",
            cuerpo=cuerpo_texto,
            html=cuerpo_html,
        )


class CorreoSES(CorreoProvider):
    async def enviar_recuperacion(
        self,
        destinatario: str,
        nombre: str,
        enlace: str,
        token: str | None = None,
    ) -> None:
        raise NotImplementedError("Proveedor SES aún no configurado. Ver 11_pendientes.md.")


def get_correo_provider() -> CorreoProvider:
    from app.core.config import get_config

    backend = get_config().CORREO_BACKEND
    if backend == "webhook":
        return CorreoWebhook()
    if backend == "ses":
        return CorreoSES()
    if backend == "mailpit":
        return CorreoMailpit()
    return CorreoSimulado()
