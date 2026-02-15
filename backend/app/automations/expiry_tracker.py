"""
Expiry Tracker Processor - Alertas de vencimiento de productos perecederos.
"""
from datetime import date, timedelta
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class ExpiryTrackerProcessor(AutomationProcessor):
    """Procesador de alertas de vencimiento de productos perecederos."""
    name = "expiry_check"

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Siempre es un chequeo diario."""
        return "daily_check"

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Consulta productos próximos a vencer en los próximos 7 días."""
        from app.models import ProductExpiry

        today = date.today()
        threshold = today + timedelta(days=7)

        products = db.query(ProductExpiry).filter(
            ProductExpiry.business_id == business_id,
            ProductExpiry.expiry_date <= threshold,
            ProductExpiry.alerted == False,
        ).order_by(ProductExpiry.expiry_date.asc()).all()

        result = []
        for p in products:
            days_until = (p.expiry_date - today).days
            result.append({
                "id": p.id,
                "product_name": p.product_name,
                "batch_id": p.batch_id,
                "expiry_date": p.expiry_date.isoformat(),
                "quantity": p.quantity,
                "category": p.category,
                "days_until_expiry": days_until,
            })

        return result

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Agrupa productos por urgencia de vencimiento."""
        analysis = {
            "total_products": len(extracted_data),
            "expired": [],      # ya vencidos
            "today": [],        # vencen hoy
            "in_1_3_days": [],   # vencen en 1-3 días
            "in_4_7_days": [],   # vencen en 4-7 días
            "alerts": [],
        }

        for product in extracted_data:
            days = product.get("days_until_expiry", 0)
            if days < 0:
                analysis["expired"].append(product)
            elif days == 0:
                analysis["today"].append(product)
            elif days <= 3:
                analysis["in_1_3_days"].append(product)
            else:
                analysis["in_4_7_days"].append(product)

        if analysis["expired"]:
            analysis["alerts"].append(f"{len(analysis['expired'])} producto(s) VENCIDO(s)")
        if analysis["today"]:
            analysis["alerts"].append(f"{len(analysis['today'])} producto(s) vencen HOY")

        return analysis

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones según urgencia de vencimiento."""
        decisions = []

        # Productos que vencen HOY (o ya vencidos)
        urgent_products = analysis.get("today", []) + analysis.get("expired", [])
        if urgent_products:
            names = ", ".join([p["product_name"] for p in urgent_products[:5]])
            total_qty = sum(p.get("quantity", 0) for p in urgent_products)
            decisions.append({
                "code": "A101_EXPIRY_ALERT_TODAY",
                "type": "A",
                "priority": 1,
                "impact": "alto",
                "rule": "Productos que vencen HOY o ya vencidos",
                "diagnosis": (
                    f"{len(urgent_products)} producto(s) vencen hoy o ya vencieron: {names}. "
                    f"Total: {total_qty} unidades."
                ),
                "risk": "Vender producto vencido = riesgo sanitario y legal",
                "benefit": "Retiro a tiempo evita problemas de salud y reputación",
            })

            # Marcar como alertados
            from app.models import ProductExpiry
            for p in urgent_products:
                db.query(ProductExpiry).filter(ProductExpiry.id == p["id"]).update({"alerted": True})

        # Productos que vencen en 1-3 días
        soon_products = analysis.get("in_1_3_days", [])
        if soon_products:
            names = ", ".join([p["product_name"] for p in soon_products[:5]])
            decisions.append({
                "code": "A102_EXPIRY_ALERT_3D",
                "type": "A",
                "priority": 2,
                "impact": "normal",
                "rule": "Productos que vencen en 1-3 días",
                "diagnosis": (
                    f"{len(soon_products)} producto(s) vencen pronto: {names}. "
                    f"Tiempo para actuar: 1-3 días."
                ),
                "risk": "Pérdida de mercadería si no se vende a tiempo",
                "benefit": "Tiempo para liquidar o donar antes de que expire",
            })

        # Liquidar productos por vencer
        all_expiring = urgent_products + soon_products
        if all_expiring:
            total_qty = sum(p.get("quantity", 0) for p in all_expiring)
            decisions.append({
                "code": "B162_EXPIRY_LIQUIDATE",
                "type": "B",
                "priority": 1,
                "impact": "alto" if urgent_products else "normal",
                "rule": "Productos por vencer requieren acción inmediata",
                "diagnosis": (
                    f"{len(all_expiring)} producto(s) ({total_qty} unidades) requieren liquidación. "
                    f"{'Algunos ya vencidos. ' if analysis.get('expired') else ''}"
                ),
                "risk": "Pérdida total del valor de la mercadería",
                "benefit": "Recuperar parte del valor y evitar desperdicio",
                "option_1": {"title": "Promoción descuento", "action": "discount_promo", "output": "Hacer promoción 2x1 o descuento 50%"},
                "option_2": {"title": "Donar", "action": "donate", "output": "Donar a comedor o banco de alimentos"},
            })

        # Ajustar compra futura
        if analysis.get("total_products", 0) > 3:
            decisions.append({
                "code": "B163_EXPIRY_ADJUST_PURCHASE",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": "Patrón de productos venciendo sugiere ajustar compras",
                "diagnosis": (
                    f"{analysis['total_products']} productos próximos a vencer. "
                    f"Posible sobre-stock o frecuencia de compra inadecuada."
                ),
                "risk": "Continuar comprando más de lo necesario aumenta desperdicio",
                "benefit": "Ajustar compras reduce merma y mejora rentabilidad",
                "option_1": {"title": "Reducir pedido", "action": "reduce_order", "output": "Reducir próximo pedido un 30%"},
                "option_2": {"title": "Aumentar frecuencia", "action": "increase_frequency", "output": "Mantener cantidad pero aumentar frecuencia de compra"},
            })

        return decisions
