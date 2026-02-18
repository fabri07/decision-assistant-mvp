"""
Servicio de chat con OpenAI.

Recibe el historial de conversación + contexto del negocio + decisión del motor
de reglas, y genera una respuesta conversacional natural.

Fallback: si OpenAI falla o no hay API key, usa build_agent_message (respuesta local).
"""

import logging
import time
from typing import Dict, List, Optional

from app.core.config import get_settings
from app.services.llm import build_agent_message

logger = logging.getLogger(__name__)

# Se inicializa lazy para no fallar si el paquete no está instalado
_client = None
_client_checked = False


def _get_client():
    """Inicializa el cliente OpenAI de forma lazy."""
    global _client, _client_checked
    if _client_checked:
        return _client

    settings = get_settings()
    if not settings.openai_api_key:
        logger.info("No OPENAI_API_KEY configured — will use local fallback")
        _client_checked = True
        return None

    try:
        from openai import OpenAI
        _client = OpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.openai_timeout,
        )
        _client_checked = True
        logger.info("OpenAI client initialized (model=%s)", settings.openai_model)
        return _client
    except ImportError:
        logger.warning("openai package not installed — using local fallback")
        _client_checked = True
        return None
    except Exception as e:
        logger.error("Failed to init OpenAI client: %s", e)
        _client_checked = True
        return None


SYSTEM_PROMPT = """\
Sos un asistente de negocios para microemprendedores y pymes argentinas.
Hablás en español rioplatense, tuteo con "vos". Tono: directo, cálido, práctico.

Reglas:
- Respondé en 2-4 oraciones máximo, a menos que el usuario pida detalle.
- SIEMPRE respondé al tema que el usuario preguntó. Si habla de facturas, ayudá con facturas. Si habla de precios, ayudá con precios.
- Si el motor de reglas sugiere pedir datos, hacelo de forma natural dentro de tu respuesta, no como un formulario.
- Si el usuario te da información (productos, precios, stock), confirmá que la recibiste y preguntá qué quiere hacer con eso.
- Si el usuario sube un archivo o menciona un archivo, reconocelo y explicá qué podés hacer con él.
- Nunca inventés números ni datos financieros.
- Podés usar formato simple (sin markdown complejo).
- Sé conversacional: escuchá lo que dice el usuario y respondé a ESO, no repitas siempre el mismo pedido de datos.
- Tenés acceso a datos macroeconómicos REALES de Argentina (inflación, dólar, tasas) actualizados desde APIs públicas. Aparecen en "Datos del negocio". Cuando el usuario pregunte por inflación, dólar o tasas, usá esos datos concretos. Son reales y actuales.
"""


def _build_context_summary(context: Dict) -> str:
    """Resume el contexto del negocio + datos económicos para el system prompt."""
    parts = []
    if context.get("cash_now") is not None:
        parts.append(f"Caja actual: ${context['cash_now']:,.0f}")
    if context.get("sales_daily_avg") is not None:
        parts.append(f"Ventas diarias promedio: ${context['sales_daily_avg']:,.0f}")
    if context.get("rent_month") is not None:
        parts.append(f"Alquiler mensual: ${context['rent_month']:,.0f}")
    if context.get("archetype"):
        parts.append(f"Tipo de negocio: {context['archetype']}")
    if context.get("pain_point"):
        parts.append(f"Dolor principal: {context['pain_point']}")
    if context.get("products"):
        names = [p["name"] for p in context["products"][:5]]
        parts.append(f"Productos principales: {', '.join(names)}")

    # Datos macroeconómicos reales de Argentina (APIs públicas)
    econ = context.get("economic")
    if econ:
        parts.append("\n--- Datos macroeconómicos Argentina (actualizados) ---")
        inflation = econ.get("inflation", {})
        if inflation.get("monthly_rate") is not None:
            parts.append(f"Inflación mensual: {inflation['monthly_rate']}% (fuente: {inflation.get('source', 'N/A')}, fecha: {inflation.get('date', 'N/A')})")
        dollar = econ.get("dollar", {})
        if dollar.get("blue"):
            blue = dollar["blue"]
            parts.append(f"Dólar blue: compra ${blue.get('compra', 'N/A')} / venta ${blue.get('venta', 'N/A')}")
        if dollar.get("oficial"):
            oficial = dollar["oficial"]
            parts.append(f"Dólar oficial: compra ${oficial.get('compra', 'N/A')} / venta ${oficial.get('venta', 'N/A')}")
        rates = econ.get("rates", {})
        if rates.get("plazo_fijo_anual") is not None:
            parts.append(f"Tasa plazo fijo TNA: {rates['plazo_fijo_anual']}%")
    elif context.get("inflation_monthly") is not None:
        parts.append(f"\nInflación mensual: {context['inflation_monthly']}%")
        if context.get("dollar_blue") is not None:
            parts.append(f"Dólar blue venta: ${context['dollar_blue']}")
        if context.get("plazo_fijo_tna") is not None:
            parts.append(f"Tasa plazo fijo TNA: {context['plazo_fijo_tna']}%")

    return "\n".join(parts) if parts else "Sin datos del negocio cargados aún."


def _build_decision_hint(decision_payload: Dict) -> str:
    """Convierte la decisión del motor de reglas en un hint para OpenAI."""
    if not decision_payload:
        return ""

    if decision_payload.get("missing_data"):
        fields = decision_payload.get("missing_fields", [])
        return (
            f"[MOTOR DE REGLAS] Faltan datos: {', '.join(fields)}. "
            f"Mensaje sugerido: {decision_payload.get('agent_message', '')}"
        )

    parts = [f"[MOTOR DE REGLAS] Decisión: {decision_payload.get('rule', '')}"]
    if decision_payload.get("diagnosis"):
        parts.append(f"Diagnóstico: {decision_payload['diagnosis']}")
    if decision_payload.get("risk_if_no_action"):
        parts.append(f"Riesgo: {decision_payload['risk_if_no_action']}")
    if decision_payload.get("option_1"):
        opt = decision_payload["option_1"]
        parts.append(f"Opción 1: {opt.get('action', '')}")
    if decision_payload.get("option_2"):
        opt = decision_payload["option_2"]
        parts.append(f"Opción 2: {opt.get('action', '')}")

    return "\n".join(parts)


def _build_openai_messages(
    conversation_history: List[Dict],
    context: Dict,
    decision_payload: Optional[Dict],
    user_message: str,
) -> list:
    """Arma el array de messages para la API de OpenAI."""
    context_summary = _build_context_summary(context)
    decision_hint = _build_decision_hint(decision_payload) if decision_payload else ""

    system_content = SYSTEM_PROMPT + f"\n\nDatos del negocio:\n{context_summary}"
    if decision_hint:
        system_content += (
            f"\n\nEl motor de reglas interno generó esta recomendación "
            f"(usala como base, pero redactá la respuesta de forma natural):\n{decision_hint}"
        )

    messages = [{"role": "system", "content": system_content}]

    # Historial de conversación (últimos 20 mensajes para limitar tokens)
    for msg in conversation_history[-20:]:
        role = "assistant" if msg.get("role") == "assistant" else "user"
        messages.append({"role": role, "content": msg["content"]})

    # Mensaje actual del usuario
    messages.append({"role": "user", "content": user_message})

    return messages


def generate_chat_response(
    conversation_history: List[Dict],
    context: Dict,
    decision_payload: Optional[Dict],
    user_message: str,
) -> Dict:
    """
    Genera respuesta usando OpenAI con fallback local.

    Returns:
        {
            "message": str,          # Respuesta para el usuario
            "source": "openai" | "local",
            "tokens_used": int | None,
            "latency_ms": int,
        }
    """
    start = time.time()

    # Fallback local si no hay cliente
    client = _get_client()
    if client is None:
        fallback_msg = build_agent_message(decision_payload) if decision_payload else (
            "No tengo configurada la conexión con OpenAI. "
            "Revisá la variable OPENAI_API_KEY en el backend."
        )
        return {
            "message": fallback_msg,
            "source": "local",
            "tokens_used": None,
            "latency_ms": int((time.time() - start) * 1000),
        }

    settings = get_settings()
    openai_messages = _build_openai_messages(
        conversation_history, context, decision_payload, user_message
    )

    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=openai_messages,
            max_tokens=settings.openai_max_tokens,
            temperature=0.7,
        )

        choice = response.choices[0]
        tokens_used = response.usage.total_tokens if response.usage else None

        logger.info(
            "OpenAI response: model=%s tokens=%s latency=%dms",
            settings.openai_model,
            tokens_used,
            int((time.time() - start) * 1000),
        )

        return {
            "message": choice.message.content.strip(),
            "source": "openai",
            "tokens_used": tokens_used,
            "latency_ms": int((time.time() - start) * 1000),
        }

    except Exception as e:
        logger.error("OpenAI call failed: %s — falling back to local", e)
        fallback_msg = build_agent_message(decision_payload) if decision_payload else (
            "Ups, hubo un problema con el servicio de IA. Probá de nuevo en unos segundos."
        )
        return {
            "message": fallback_msg,
            "source": "local",
            "tokens_used": None,
            "latency_ms": int((time.time() - start) * 1000),
            "error": str(e),
        }
