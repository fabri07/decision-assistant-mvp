"""
Social Media Processor - Mensajes de Instagram/Facebook (DM, comentarios, menciones).
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class SocialMediaProcessor(AutomationProcessor):
    """Procesador de mensajes de redes sociales (Instagram/Facebook)."""
    name = "social_message"

    # Palabras clave para clasificación
    ORDER_KEYWORDS = ["precio", "disponible", "envío", "quiero", "comprar", "pedir", "cuánto", "cuesta"]
    COMPLAINT_KEYWORDS = ["problema", "no llegó", "mal estado", "reclamo", "queja", "devolver", "roto", "falla"]
    SPAM_KEYWORDS = ["ganá", "sorteo", "click aquí", "enlace", "gratis", "promo viral"]

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Clasifica intención del mensaje de redes sociales."""
        content = (payload.get("content") or "").lower()

        # Detectar spam primero
        if any(w in content for w in self.SPAM_KEYWORDS):
            return "spam"

        # Detectar reclamos
        if any(w in content for w in self.COMPLAINT_KEYWORDS):
            return "complaint"

        # Detectar intención de compra/pedido
        if any(w in content for w in self.ORDER_KEYWORDS):
            return "order_request"

        # Consulta de precio
        if any(w in content for w in ["precio", "cuesta", "vale", "cuánto"]):
            return "price_inquiry"

        return "general_inquiry"

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Extrae datos del mensaje de redes sociales."""
        return {
            "intent": doc_type,
            "platform": payload.get("platform", "instagram"),
            "message_type": payload.get("message_type", "dm"),
            "sender_name": payload.get("sender_name", ""),
            "sender_id": payload.get("sender_id", ""),
            "content": payload.get("content", ""),
            "post_id": payload.get("post_id"),
            "is_story_reply": payload.get("is_story_reply", False),
        }

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Analiza mensajes: detecta intenciones, urgencia, patrones."""
        analysis = {
            "intent": extracted_data.get("intent"),
            "platform": extracted_data.get("platform"),
            "message_type": extracted_data.get("message_type"),
            "sender_name": extracted_data.get("sender_name"),
            "content": extracted_data.get("content", ""),
            "alerts": [],
        }

        intent = extracted_data.get("intent")
        content = (extracted_data.get("content") or "").lower()

        # Detectar datos de pedido
        if intent == "order_request":
            analysis["order_data"] = {
                "has_product_mention": any(w in content for w in ["producto", "artículo", "item"]),
                "has_quantity": any(c.isdigit() for c in content),
                "has_delivery_info": any(w in content for w in ["envío", "dirección", "enviar", "entrega"]),
            }

        # Detectar urgencia en reclamos
        if intent == "complaint":
            analysis["complaint_urgency"] = "alta" if any(w in content for w in ["urgente", "ya", "inmediato", "ahora"]) else "normal"
            analysis["is_public"] = extracted_data.get("message_type") == "comment"
            if analysis["is_public"]:
                analysis["alerts"].append("Reclamo público visible para otros usuarios")

        # Mensaje sin responder
        analysis["needs_response"] = intent != "spam"

        return analysis

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones basadas en mensajes de redes sociales."""
        decisions = []
        intent = analysis.get("intent")
        platform = analysis.get("platform", "instagram")

        # Alerta mensajes sin responder
        if analysis.get("needs_response"):
            decisions.append({
                "code": "A96_SOCIAL_UNANSWERED",
                "type": "A",
                "priority": 2,
                "impact": "normal",
                "rule": "Mensaje de red social pendiente de respuesta",
                "diagnosis": (
                    f"Mensaje de {analysis.get('sender_name', 'usuario')} en {platform} "
                    f"({analysis.get('message_type', 'DM')}): "
                    f"'{analysis.get('content', '')[:80]}...'"
                ),
                "risk": "Demora en respuesta reduce engagement y satisfacción del cliente",
                "benefit": "Respuesta rápida mejora imagen de marca y conversión",
            })

        # Pedido detectado
        if intent == "order_request":
            order_data = analysis.get("order_data", {})
            decisions.append({
                "code": "A97_SOCIAL_ORDER_DETECTED",
                "type": "A",
                "priority": 2,
                "impact": "normal",
                "rule": "Intención de compra detectada en redes sociales",
                "diagnosis": (
                    f"Posible pedido de {analysis.get('sender_name', 'usuario')} en {platform}: "
                    f"'{analysis.get('content', '')[:100]}'. "
                    f"{'Menciona producto. ' if order_data.get('has_product_mention') else ''}"
                    f"{'Incluye cantidad. ' if order_data.get('has_quantity') else ''}"
                ),
                "risk": "Perder venta por no atender consulta de compra a tiempo",
                "benefit": "Convertir consulta en venta efectiva",
            })

        # Auto-respuesta para consultas frecuentes
        if intent in ("price_inquiry", "general_inquiry"):
            decisions.append({
                "code": "B157_SOCIAL_AUTO_RESPONSE",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": "Consulta frecuente en redes que podría auto-responderse",
                "diagnosis": (
                    f"Consulta de {analysis.get('sender_name', 'usuario')}: "
                    f"'{analysis.get('content', '')[:80]}'"
                ),
                "risk": "Acumulación de consultas sin responder",
                "benefit": "Respuesta inmediata mejora experiencia del cliente",
                "option_1": {"title": "Auto-respuesta con precios", "action": "auto_reply_prices", "output": "Activar auto-respuesta con lista de precios"},
                "option_2": {"title": "Responder con horarios", "action": "auto_reply_hours", "output": "Solo responder con horarios de atención"},
            })

        # Actuar sobre reclamo
        if intent == "complaint":
            urgency = analysis.get("complaint_urgency", "normal")
            is_public = analysis.get("is_public", False)
            decisions.append({
                "code": "B158_SOCIAL_COMPLAINT_ACTION",
                "type": "B",
                "priority": 2 if urgency == "alta" or is_public else 3,
                "impact": "alto" if is_public else "normal",
                "rule": f"Reclamo {'público' if is_public else 'privado'} en {platform}",
                "diagnosis": (
                    f"Reclamo de {analysis.get('sender_name', 'usuario')}: "
                    f"'{analysis.get('content', '')[:100]}'. "
                    f"{'PÚBLICO - visible para todos. ' if is_public else ''}"
                    f"Urgencia: {urgency}."
                ),
                "risk": "Reclamo no atendido puede escalar y dañar reputación",
                "benefit": "Resolución rápida convierte detractores en promotores",
                "option_1": {"title": "Responder públicamente", "action": "public_reply", "output": "Responder públicamente y ofrecer solución"},
                "option_2": {"title": "Contactar por privado", "action": "private_contact", "output": "Contactar por privado para resolver"},
            })

        return decisions
