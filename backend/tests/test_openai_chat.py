"""
Tests para el servicio de OpenAI chat y la integración en /chat.
"""
import pytest
from unittest.mock import patch, MagicMock


# ── Test del servicio openai_chat_service ──


class TestGenerateChatResponse:
    """Tests para generate_chat_response con mocks."""

    def test_fallback_when_no_api_key(self):
        """Sin API key, usa build_agent_message local."""
        from app.services.openai_chat_service import generate_chat_response

        decision_payload = {
            "missing_data": True,
            "agent_message": "Necesito datos de caja.",
            "missing_fields": ["cash_now"],
        }

        with patch("app.services.openai_chat_service._get_client", return_value=None):
            result = generate_chat_response(
                conversation_history=[],
                context={},
                decision_payload=decision_payload,
                user_message="hola",
            )

        assert result["source"] == "local"
        assert "Necesito datos de caja" in result["message"]
        assert result["tokens_used"] is None

    def test_openai_success(self):
        """Con API key válida, usa OpenAI y devuelve respuesta."""
        from app.services.openai_chat_service import generate_chat_response

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Hola, te ayudo con tu negocio."
        mock_response.usage.total_tokens = 150

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch("app.services.openai_chat_service._get_client", return_value=mock_client):
            result = generate_chat_response(
                conversation_history=[],
                context={"cash_now": 50000, "archetype": "kiosco"},
                decision_payload=None,
                user_message="hola, necesito ayuda",
            )

        assert result["source"] == "openai"
        assert result["message"] == "Hola, te ayudo con tu negocio."
        assert result["tokens_used"] == 150
        assert result["latency_ms"] >= 0

    def test_openai_error_falls_back(self):
        """Si OpenAI falla, cae al fallback local."""
        from app.services.openai_chat_service import generate_chat_response

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API error")

        decision_payload = {
            "missing_data": True,
            "agent_message": "Decime tu caja.",
            "missing_fields": ["cash_now"],
        }

        with patch("app.services.openai_chat_service._get_client", return_value=mock_client):
            result = generate_chat_response(
                conversation_history=[],
                context={},
                decision_payload=decision_payload,
                user_message="ayuda",
            )

        assert result["source"] == "local"
        assert "error" in result

    def test_conversation_history_included(self):
        """El historial de conversación se pasa a OpenAI."""
        from app.services.openai_chat_service import generate_chat_response

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Respuesta con contexto"
        mock_response.usage.total_tokens = 200

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        history = [
            {"role": "user", "content": "tengo un kiosco"},
            {"role": "assistant", "content": "genial, contame más"},
        ]

        with patch("app.services.openai_chat_service._get_client", return_value=mock_client):
            result = generate_chat_response(
                conversation_history=history,
                context={},
                decision_payload=None,
                user_message="vendo $15000 por día",
            )

        # Verificar que se llamó con el historial
        call_args = mock_client.chat.completions.create.call_args
        messages = call_args.kwargs["messages"]
        # system + 2 history + 1 current = 4 messages
        assert len(messages) == 4
        assert messages[0]["role"] == "system"
        assert messages[1]["content"] == "tengo un kiosco"
        assert messages[3]["content"] == "vendo $15000 por día"


class TestBuildHelpers:
    """Tests para funciones helper del servicio."""

    def test_context_summary_with_data(self):
        from app.services.openai_chat_service import _build_context_summary

        summary = _build_context_summary({
            "cash_now": 50000,
            "sales_daily_avg": 15000,
            "archetype": "kiosco",
        })
        assert "50,000" in summary or "50000" in summary
        assert "kiosco" in summary

    def test_context_summary_empty(self):
        from app.services.openai_chat_service import _build_context_summary

        summary = _build_context_summary({})
        assert "Sin datos" in summary

    def test_decision_hint_missing_data(self):
        from app.services.openai_chat_service import _build_decision_hint

        hint = _build_decision_hint({
            "missing_data": True,
            "missing_fields": ["cash_now"],
            "agent_message": "Necesito caja",
        })
        assert "Faltan datos" in hint

    def test_decision_hint_with_options(self):
        from app.services.openai_chat_service import _build_decision_hint

        hint = _build_decision_hint({
            "rule": "regla test",
            "diagnosis": "diagnóstico test",
            "option_1": {"action": "hacer X"},
        })
        assert "regla test" in hint
        assert "hacer X" in hint


# ── Test de rate limiting ──


class TestRateLimit:
    def test_rate_limit_blocks_after_max(self):
        from app.routers.chat import _check_rate_limit, _rate_limits, RATE_LIMIT_MAX
        from fastapi import HTTPException
        import time

        test_user = "test_rate_limit_user"
        _rate_limits[test_user] = []

        # Llenar hasta el límite
        now = time.time()
        _rate_limits[test_user] = [now] * RATE_LIMIT_MAX

        with pytest.raises(HTTPException) as exc_info:
            _check_rate_limit(test_user)

        assert exc_info.value.status_code == 429

        # Cleanup
        del _rate_limits[test_user]


# ── Test de integración /chat ──


class TestChatEndpoint:
    """Tests de integración para POST /chat con OpenAI mock."""

    def test_chat_with_openai_mock(self, client, sample_user, sample_business):
        """POST /chat usa OpenAI y devuelve respuesta conversacional."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Te ayudo con tu kiosco."
        mock_response.usage.total_tokens = 100

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch("app.services.openai_chat_service._get_client", return_value=mock_client):
            resp = client.post("/chat", json={
                "user_id": sample_user.id,
                "business_id": sample_business.id,
                "message": "hola, necesito ayuda con mi kiosco",
                "channel": "web",
            })

        assert resp.status_code == 200
        data = resp.json()
        assert data["agent_message"] == "Te ayudo con tu kiosco."
        assert data["conversation_id"] is not None

    def test_chat_fallback_without_key(self, client, sample_user, sample_business):
        """Sin API key, el chat sigue funcionando con fallback local."""
        with patch("app.services.openai_chat_service._get_client", return_value=None):
            resp = client.post("/chat", json={
                "user_id": sample_user.id,
                "business_id": sample_business.id,
                "message": "hola",
                "channel": "web",
            })

        assert resp.status_code == 200
        data = resp.json()
        assert data["agent_message"]  # Tiene alguna respuesta
        assert data["conversation_id"] is not None
