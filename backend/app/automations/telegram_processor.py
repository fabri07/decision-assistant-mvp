"""
Telegram Processor - Canal alternativo para pedidos y consultas vía Telegram Bot.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class TelegramProcessor(AutomationProcessor):
    """Procesador de mensajes de Telegram Bot."""
    name = "telegram_message"

    ORDER_KEYWORDS = ["pedir", "quiero", "pedido", "ordenar", "comprar", "enviar", "delivery"]
    COMPLAINT_KEYWORDS = ["problema", "reclamo", "queja", "no llegó", "mal", "devolver"]
    INQUIRY_KEYWORDS = ["precio", "disponible", "horario", "abierto", "menú", "carta"]

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Clasifica intención del mensaje de Telegram."""
        content = (payload.get("content") or "").lower()

        if any(w in content for w in self.COMPLAINT_KEYWORDS):
            return "complaint"
        if any(w in content for w in self.ORDER_KEYWORDS):
            return "order"
        if any(w in content for w in self.INQUIRY_KEYWORDS):
            return "inquiry"
        return "general"

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Extrae datos del mensaje de Telegram."""
        return {
            "intent": doc_type,
            "chat_id": payload.get("chat_id", ""),
            "sender_name": payload.get("sender_name", ""),
            "content": payload.get("content", ""),
            "is_group": payload.get("is_group", False),
            "has_photo": payload.get("has_photo", False),
            "photo_url": payload.get("photo_url"),
        }

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Analiza mensaje: detecta pedidos, urgencias, intenciones."""
        analysis = {
            "intent": extracted_data.get("intent"),
            "sender_name": extracted_data.get("sender_name"),
            "content": extracted_data.get("content", ""),
            "chat_id": extracted_data.get("chat_id"),
            "is_group": extracted_data.get("is_group"),
            "alerts": [],
        }

        content = (extracted_data.get("content") or "").lower()
        intent = extracted_data.get("intent")

        if intent == "order":
            # Extraer datos del pedido
            analysis["order_data"] = {
                "has_quantity": any(c.isdigit() for c in content),
                "has_address": any(w in content for w in ["dirección", "calle", "enviar a", "entrega"]),
                "has_photo": extracted_data.get("has_photo", False),
            }
            analysis["alerts"].append(f"Nuevo pedido de {extracted_data.get('sender_name', 'cliente')}")

        if intent == "complaint":
            analysis["is_urgent"] = any(w in content for w in ["urgente", "ya", "ahora"])

        return analysis

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones basadas en mensajes de Telegram."""
        decisions = []
        intent = analysis.get("intent")

        if intent == "order":
            order_data = analysis.get("order_data", {})
            decisions.append({
                "code": "A98_TELEGRAM_ORDER",
                "type": "A",
                "priority": 2,
                "impact": "normal",
                "rule": "Nuevo pedido recibido por Telegram",
                "diagnosis": (
                    f"Pedido de {analysis.get('sender_name', 'cliente')}: "
                    f"'{analysis.get('content', '')[:100]}'. "
                    f"{'Incluye cantidad. ' if order_data.get('has_quantity') else ''}"
                    f"{'Incluye dirección. ' if order_data.get('has_address') else ''}"
                    f"{'Incluye foto. ' if order_data.get('has_photo') else ''}"
                ),
                "risk": "Perder venta por demora en atención",
                "benefit": "Nuevo canal de ventas activo y eficiente",
            })

            decisions.append({
                "code": "B159_TELEGRAM_CONFIRM_ORDER",
                "type": "B",
                "priority": 2,
                "impact": "normal",
                "rule": "Confirmar y procesar pedido recibido por Telegram",
                "diagnosis": (
                    f"Pedido pendiente de confirmación de {analysis.get('sender_name', 'cliente')}. "
                    f"Chat ID: {analysis.get('chat_id', 'N/A')}"
                ),
                "risk": "Cliente sin respuesta puede buscar otra opción",
                "benefit": "Confirmación rápida asegura la venta",
                "option_1": {"title": "Confirmar pedido", "action": "confirm_order", "output": "Confirmar pedido y enviar precio total"},
                "option_2": {"title": "Solicitar más detalles", "action": "request_details", "output": "Solicitar más detalles al cliente antes de confirmar"},
            })

        return decisions
