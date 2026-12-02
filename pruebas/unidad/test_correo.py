from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.correo import (
    CorreoMailpit,
    CorreoWebhook,
    _construir_cuerpo_recuperacion,
    construir_enlace_recuperacion,
    get_correo_provider,
)
from app.core.providers import (
    CorreoWebhookProvider,
    get_correo_provider as get_providers_correo_provider,
)


def _mock_httpx_client(json_response: dict) -> tuple[MagicMock, AsyncMock]:
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json = MagicMock(return_value=json_response)

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    mock_cls = MagicMock(return_value=mock_client)
    return mock_cls, mock_client


class TestCorreoWebhook:
    @pytest.mark.asyncio
    async def test_correo_webhook_exitoso(self) -> None:
        mock_cls, mock_client = _mock_httpx_client({"ok": True, "remaining_quota": 99})
        webhook = CorreoWebhook(
            webhook_url="https://script.google.com/macros/s/demo/exec",
            webhook_secret="super-secreto-webhook",
        )

        with patch("httpx.AsyncClient", mock_cls):
            await webhook.enviar_recuperacion(
                destinatario="usuaria@ejemplo.com",
                nombre="Ana",
                enlace="abogator://restablecer?token=tok_visible_123",
                token="tok_visible_123",
            )

        mock_cls.assert_called_once_with(follow_redirects=True, timeout=15.0)
        mock_client.post.assert_awaited_once()
        url_llamada = mock_client.post.await_args.args[0]
        payload = mock_client.post.await_args.kwargs["json"]

        assert url_llamada == "https://script.google.com/macros/s/demo/exec"
        assert payload["secret"] == "super-secreto-webhook"
        assert payload["to"] == "usuaria@ejemplo.com"
        assert "Restablece tu contraseña" in payload["subject"]
        assert "abogator://restablecer?token=tok_visible_123" in payload["body"]
        assert "tok_visible_123" in payload["body"]
        assert "30 minutos" in payload["body"]
        assert "tok_visible_123" in payload["html"]

    @pytest.mark.asyncio
    async def test_correo_webhook_error_logico_lanza_runtime_error(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        secreto = "secreto-ultra-privado-xyz"
        token = "token-recuperacion-secreto-999"
        mock_cls, _ = _mock_httpx_client({"ok": False, "error": "unauthorized"})
        webhook = CorreoWebhook(
            webhook_url="https://script.google.com/macros/s/demo/exec",
            webhook_secret=secreto,
        )

        with (
            caplog.at_level(logging.ERROR),
            patch("httpx.AsyncClient", mock_cls),
            pytest.raises(RuntimeError, match="unauthorized") as exc_info,
        ):
            await webhook.enviar_recuperacion(
                destinatario="usuaria@ejemplo.com",
                nombre="Ana",
                enlace=f"abogator://restablecer?token={token}",
                token=token,
            )

        assert secreto not in str(exc_info.value)
        assert token not in str(exc_info.value)
        assert secreto not in caplog.text
        assert token not in caplog.text

    @pytest.mark.parametrize(
        ("url", "secret"),
        [
            ("", "secreto-ok"),
            ("https://script.google.com/macros/s/demo/exec", ""),
            ("", ""),
            ("   ", "   "),
        ],
    )
    def test_correo_webhook_sin_config_lanza_value_error(self, url: str, secret: str) -> None:
        with pytest.raises(ValueError) as exc_info:
            CorreoWebhook(webhook_url=url, webhook_secret=secret)

        if secret.strip():
            assert secret.strip() not in str(exc_info.value)

    def test_factory_devuelve_correo_webhook(self) -> None:
        fake_cfg = SimpleNamespace(
            CORREO_BACKEND="webhook",
            MAIL_WEBHOOK_URL="https://script.google.com/macros/s/demo/exec",
            MAIL_WEBHOOK_SECRET="secreto-factory",
        )
        with patch("app.core.config.get_config", return_value=fake_cfg):
            prov = get_correo_provider()
        assert isinstance(prov, CorreoWebhook)

    def test_factory_default_mailpit_intacto(self) -> None:
        fake_cfg = SimpleNamespace(CORREO_BACKEND="mailpit")
        with patch("app.core.config.get_config", return_value=fake_cfg):
            prov = get_correo_provider()
        assert isinstance(prov, CorreoMailpit)


class TestCorreoWebhookProviderEnProviders:
    @pytest.mark.asyncio
    async def test_providers_webhook_exitoso_y_factory(self) -> None:
        mock_cls, mock_client = _mock_httpx_client({"ok": True, "remaining_quota": 50})
        fake_cfg = SimpleNamespace(
            CORREO_BACKEND="webhook",
            MAIL_WEBHOOK_URL="https://script.google.com/macros/s/demo/exec",
            MAIL_WEBHOOK_SECRET="secreto-providers",
        )
        with patch("app.core.providers.get_config", return_value=fake_cfg):
            prov = get_providers_correo_provider()
        assert isinstance(prov, CorreoWebhookProvider)

        with patch("httpx.AsyncClient", mock_cls):
            ok = await prov.enviar(
                destinatario="dev@ejemplo.com",
                asunto="Prueba",
                cuerpo_html="<p>Hola</p>",
                cuerpo_texto="Hola",
            )
        assert ok is True
        mock_cls.assert_called_once_with(follow_redirects=True, timeout=15.0)
        assert mock_client.post.await_args.kwargs["json"]["secret"] == "secreto-providers"

    @pytest.mark.asyncio
    async def test_providers_webhook_error_logico(self) -> None:
        mock_cls, _ = _mock_httpx_client({"ok": False, "error": "missing_fields"})
        prov = CorreoWebhookProvider(
            webhook_url="https://script.google.com/macros/s/demo/exec",
            webhook_secret="secreto-providers",
        )
        with patch("httpx.AsyncClient", mock_cls), pytest.raises(RuntimeError, match="missing_fields"):
            await prov.enviar("dev@ejemplo.com", "Prueba", "<p>Hola</p>", "Hola")

    def test_providers_webhook_sin_config_lanza_value_error(self) -> None:
        with pytest.raises(ValueError):
            CorreoWebhookProvider(webhook_url="", webhook_secret="secreto")


class TestEnlaceYCuerpoRecuperacion:
    @pytest.mark.parametrize(
        ("frontend_url", "api_base_url", "esperado"),
        [
            ("abogator://", "", "abogator://restablecer?token=abc123"),
            ("abogator://restablecer", "", "abogator://restablecer?token=abc123"),
            ("abogator://restablecer/", "", "abogator://restablecer?token=abc123"),
            ("https://app.abogator.com", "", "https://app.abogator.com/restablecer?token=abc123"),
            ("https://app.abogator.com/", "", "https://app.abogator.com/restablecer?token=abc123"),
            (
                "https://app.abogator.com/restablecer",
                "",
                "https://app.abogator.com/restablecer?token=abc123",
            ),
            (
                "https://app.abogator.com/restablecer/",
                "",
                "https://app.abogator.com/restablecer?token=abc123",
            ),
            ("", "https://api.abogator.com", "https://api.abogator.com/restablecer?token=abc123"),
            ("", "", ""),
        ],
    )
    def test_construir_enlace_recuperacion(
        self,
        frontend_url: str,
        api_base_url: str,
        esperado: str,
    ) -> None:
        assert construir_enlace_recuperacion(frontend_url, api_base_url, "abc123") == esperado

    def test_cuerpo_sin_enlace_muestra_token_y_vigencia(self) -> None:
        texto, html = _construir_cuerpo_recuperacion("Ana", "", token="tok_manual_777")
        assert "tok_manual_777" in texto
        assert "30 minutos" in texto
        assert "tok_manual_777" in html

    @pytest.mark.parametrize(
        ("raw_token", "esperado"),
        [
            ("  abc123_XYZ-9 \n", "abc123_XYZ-9"),
            ("abc123_XYZ-9/", "abc123_XYZ-9"),
            ("abogator://restablecer?token=abc123_XYZ-9", "abc123_XYZ-9"),
            ("abogator://restablecer?token=abc123_XYZ-9/", "abc123_XYZ-9"),
            ("https://app.abogator.com/restablecer?token=abc123_XYZ-9", "abc123_XYZ-9"),
        ],
    )
    def test_restablecer_input_normaliza_token(self, raw_token: str, esperado: str) -> None:
        from app.esquemas.auth import RestablecerInput

        datos = RestablecerInput(token=raw_token, nueva_contrasena="Password123")
        assert datos.token == esperado
