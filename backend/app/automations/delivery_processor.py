"""
Delivery Processor - Monitorea pedidos de Rappi/PedidosYa y otras plataformas delivery.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class DeliveryProcessor(AutomationProcessor):
    """Procesador de pedidos de plataformas de delivery."""
    name = "delivery_order"

    CANCELLATION_THRESHOLD = 0.15  # 15% tasa de cancelación alta

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Clasifica tipo de evento delivery."""
        status = payload.get("order_status", "new")
        mapping = {
            "new": "new_order",
            "preparing": "status_update",
            "dispatched": "status_update",
            "delivered": "status_update",
            "cancelled": "cancellation",
            "rated": "rating_received",
        }
        return mapping.get(status, "new_order")

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Extrae datos del evento delivery."""
        return {
            "event_type": doc_type,
            "platform": payload.get("platform", "rappi"),
            "order_id": payload.get("order_id", ""),
            "order_status": payload.get("order_status", "new"),
            "items": payload.get("items", []),
            "total": payload.get("total", 0.0),
            "customer_name": payload.get("customer_name", ""),
            "delivery_address": payload.get("delivery_address", ""),
            "estimated_time": payload.get("estimated_time"),
            "items_count": len(payload.get("items", [])),
        }

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Analiza pedidos: stock, tiempos, cancelaciones, métricas."""
        analysis = {
            "event_type": extracted_data.get("event_type"),
            "platform": extracted_data.get("platform"),
            "order_id": extracted_data.get("order_id"),
            "total": extracted_data.get("total", 0.0),
            "items": extracted_data.get("items", []),
            "items_count": extracted_data.get("items_count", 0),
            "customer_name": extracted_data.get("customer_name"),
            "estimated_time": extracted_data.get("estimated_time"),
            "alerts": [],
        }

        event_type = extracted_data.get("event_type")

        if event_type == "new_order":
            # Verificar items del pedido
            analysis["order_total"] = extracted_data.get("total", 0.0)
            analysis["needs_preparation"] = True

        elif event_type == "cancellation":
            analysis["cancellation_reason"] = "Cancelado por cliente o plataforma"
            analysis["alerts"].append(f"Pedido {extracted_data.get('order_id')} cancelado")

        return analysis

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones basadas en eventos de delivery."""
        decisions = []
        event_type = analysis.get("event_type")
        platform = analysis.get("platform", "delivery")

        # Resumen de pedido/actividad
        if event_type in ("new_order", "status_update"):
            total = analysis.get("total", 0.0)
            decisions.append({
                "code": "A99_DELIVERY_DAILY_SUMMARY",
                "type": "A",
                "priority": 3,
                "impact": "normal",
                "rule": f"Actividad de delivery en {platform}",
                "diagnosis": (
                    f"Pedido #{analysis.get('order_id', 'N/A')} en {platform}: "
                    f"{analysis.get('items_count', 0)} items, total ${total:.2f}. "
                    f"Cliente: {analysis.get('customer_name', 'N/A')}"
                ),
                "risk": "Perder visibilidad sobre el flujo de pedidos delivery",
                "benefit": "Control en tiempo real de pedidos y métricas delivery",
            })

        # Alerta de cancelación
        if event_type == "cancellation":
            decisions.append({
                "code": "A100_DELIVERY_HIGH_CANCELLATION",
                "type": "A",
                "priority": 2,
                "impact": "normal",
                "rule": "Cancelación de pedido en plataforma delivery",
                "diagnosis": (
                    f"Pedido #{analysis.get('order_id', 'N/A')} cancelado en {platform}. "
                    f"Monitorear tasa de cancelación."
                ),
                "risk": "Alta tasa de cancelación reduce ranking en plataforma",
                "benefit": "Identificar y corregir causas de cancelación",
            })

        # Pausar item sin stock
        if event_type == "new_order" and analysis.get("items"):
            decisions.append({
                "code": "B160_DELIVERY_PAUSE_ITEM",
                "type": "B",
                "priority": 2,
                "impact": "normal",
                "rule": "Verificar stock de items del pedido delivery",
                "diagnosis": (
                    f"Pedido nuevo con {analysis.get('items_count', 0)} items. "
                    f"Verificar disponibilidad para evitar cancelación."
                ),
                "risk": "Aceptar pedido sin stock genera cancelación y penalización",
                "benefit": "Evitar cancelaciones por falta de stock",
                "option_1": {"title": "Pausar item sin stock", "action": "pause_item", "output": "Pausar item en plataforma hasta reponer"},
                "option_2": {"title": "Ofrecer alternativa", "action": "offer_alternative", "output": "Ofrecer alternativa similar al cliente"},
            })

        # Ajustar tiempo estimado
        if event_type == "new_order":
            est_time = analysis.get("estimated_time")
            decisions.append({
                "code": "B161_DELIVERY_ADJUST_TIME",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": "Revisar tiempo estimado de preparación",
                "diagnosis": (
                    f"Tiempo estimado actual: {est_time or 'no definido'} min. "
                    f"Pedido con {analysis.get('items_count', 0)} items."
                ),
                "risk": "Tiempo subestimado genera demoras y malas calificaciones",
                "benefit": "Tiempo realista mejora experiencia del cliente",
                "option_1": {"title": "Aumentar tiempo", "action": "increase_time", "output": "Aumentar tiempo estimado de preparación"},
                "option_2": {"title": "Mantener y optimizar", "action": "keep_time", "output": "Mantener tiempo y optimizar proceso de preparación"},
            })

        return decisions
