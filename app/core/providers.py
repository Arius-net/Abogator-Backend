from __future__ import annotations

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from typing import Any

from app.core.config import get_config

logger = logging.getLogger(__name__)


class PushErrorTransitorio(Exception):
    """Error temporal al enviar push (red, cuota, servicio no disponible). No desactiva el token."""


class PushProvider(ABC):
    @abstractmethod
    async def enviar(
        self,
        token: str,
        plataforma: str,
        titulo: str,
        cuerpo: str,
        datos: dict[str, Any] | None = None,
    ) -> bool:
        pass


class PushSimuladoProvider(PushProvider):
    async def enviar(
        self,
        token: str,
        plataforma: str,
        titulo: str,
        cuerpo: str,
        datos: dict[str, Any] | None = None,
    ) -> bool:
        if token.startswith("invalid_") or token == "token_invalido":
            return False
        logger.info(f"[PUSH SIMULADO] A {plataforma}:{token} - {titulo}: {cuerpo}")
        return True


class FCMAPNsProvider(PushProvider):
    """Proveedor real de notificaciones push vía Firebase Admin SDK (FCM HTTP v1)."""

    _app_inicializada: bool = False

    @classmethod
    def _asegurar_firebase_app(cls) -> Any:
        import firebase_admin
        from firebase_admin import credentials

        if firebase_admin._apps:
            cls._app_inicializada = True
            return firebase_admin.get_app()

        cfg = get_config()
        if cfg.FIREBASE_CREDENTIALS_JSON:
            info = json.loads(cfg.FIREBASE_CREDENTIALS_JSON)
            cred = credentials.Certificate(info)
            app_fb = firebase_admin.initialize_app(cred)
        elif cfg.FIREBASE_CREDENTIALS_PATH:
            cred = credentials.Certificate(cfg.FIREBASE_CREDENTIALS_PATH)
            app_fb = firebase_admin.initialize_app(cred)
        else:
            # Permite Application Default Credentials (GOOGLE_APPLICATION_CREDENTIALS)
            app_fb = firebase_admin.initialize_app()

        cls._app_inicializada = True
        return app_fb

    async def enviar(
        self,
        token: str,
        plataforma: str,
        titulo: str,
        cuerpo: str,
        datos: dict[str, Any] | None = None,
    ) -> bool:
        try:
            from firebase_admin import messaging
        except ImportError as exc:
            logger.error("firebase-admin no está instalado: %s", exc)
            raise PushErrorTransitorio("firebase-admin no instalado") from exc

        try:
            app_fb = self._asegurar_firebase_app()
        except Exception as exc:
            logger.error("Error inicializando Firebase Admin SDK: %s", exc)
            raise PushErrorTransitorio(str(exc)) from exc

        datos_str = {str(k): str(v) for k, v in (datos or {}).items() if v is not None}

        mensaje = messaging.Message(
            token=token,
            notification=messaging.Notification(title=titulo, body=cuerpo),
            data=datos_str or None,
            android=messaging.AndroidConfig(priority="high") if plataforma == "android" else None,
            apns=messaging.APNSConfig(
                payload=messaging.APNSPayload(
                    aps=messaging.Aps(sound="default"),
                )
            )
            if plataforma == "ios"
            else None,
        )

        try:
            message_id = await asyncio.to_thread(messaging.send, mensaje, app=app_fb)
            logger.info("[FCM] Push enviado (%s) id=%s", plataforma, message_id)
            return True
        except (messaging.UnregisteredError, messaging.SenderIdMismatchError) as exc:
            logger.warning("[FCM] Token inválido definitivo (%s): %s", plataforma, exc)
            return False
        except Exception as exc:
            logger.error("[FCM] Error transitorio al enviar push (%s): %s", plataforma, exc)
            raise PushErrorTransitorio(str(exc)) from exc


class CorreoProvider(ABC):
    @abstractmethod
    async def enviar(
        self, destinatario: str, asunto: str, cuerpo_html: str, cuerpo_texto: str
    ) -> bool:
        pass


class CorreoMailpitProvider(CorreoProvider):
    async def enviar(
        self, destinatario: str, asunto: str, cuerpo_html: str, cuerpo_texto: str
    ) -> bool:
        cfg = get_config()
        try:
            import aiosmtplib
            from email.message import EmailMessage

            msg = EmailMessage()
            msg["From"] = cfg.CORREO_REMITENTE
            msg["To"] = destinatario
            msg["Subject"] = asunto
            msg.set_content(cuerpo_texto)
            msg.add_alternative(cuerpo_html, subtype="html")

            await aiosmtplib.send(
                msg,
                hostname=cfg.MAILPIT_HOST,
                port=cfg.MAILPIT_PORT,
            )
            return True
        except Exception:
            logger.info(f"[CORREO MAILPIT FALLBACK] Para {destinatario}: {asunto}")
            return True


class CorreoWebhookProvider(CorreoProvider):
    """Envía correos mediante Webhook HTTPS (Google Apps Script, puerto 443)."""

    def __init__(
        self,
        webhook_url: str | None = None,
        webhook_secret: str | None = None,
    ) -> None:
        cfg = get_config()
        url = (webhook_url if webhook_url is not None else cfg.MAIL_WEBHOOK_URL).strip()
        secret = (
            webhook_secret if webhook_secret is not None else cfg.MAIL_WEBHOOK_SECRET
        ).strip()
        if not url or not secret:
            raise ValueError(
                "Configuración incompleta para CorreoWebhookProvider: "
                "MAIL_WEBHOOK_URL y MAIL_WEBHOOK_SECRET son obligatorios."
            )
        self._url = url
        self._secret = secret

    async def enviar(
        self, destinatario: str, asunto: str, cuerpo_html: str, cuerpo_texto: str
    ) -> bool:
        import httpx

        payload: dict[str, str] = {
            "secret": self._secret,
            "to": destinatario,
            "subject": asunto,
            "body": cuerpo_texto,
        }
        if cuerpo_html:
            payload["html"] = cuerpo_html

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
            logger.error("Error en CorreoWebhookProvider | error=%s", error_remoto)
            raise RuntimeError(f"Error al enviar correo vía webhook: {error_remoto}")
        return True


class AmazonSESProvider(CorreoProvider):
    async def enviar(
        self, destinatario: str, asunto: str, cuerpo_html: str, cuerpo_texto: str
    ) -> bool:
        logger.info(f"[CORREO SES] Para {destinatario}: {asunto}")
        return True


def get_push_provider() -> PushProvider:
    cfg = get_config()
    if cfg.PUSH_BACKEND == "real":
        return FCMAPNsProvider()
    return PushSimuladoProvider()


def get_correo_provider() -> CorreoProvider:
    cfg = get_config()
    if cfg.CORREO_BACKEND == "webhook":
        return CorreoWebhookProvider()
    if cfg.CORREO_BACKEND == "ses":
        return AmazonSESProvider()
    return CorreoMailpitProvider()
