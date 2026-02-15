"""
MercadoLibre Processor - Monitorea ventas, stock y preguntas de MercadoLibre.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class MercadoLibreProcessor(AutomationProcessor):
    """Procesador de eventos de MercadoLibre: ventas, preguntas, stock."""
    name = "mercadolibre_event"

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Clasifica subtipo de evento ML."""
        subtype = payload.get("event_subtype", "")
        valid_subtypes = {"sale", "question", "stock_change", "reputation_change"}
        if subtype in valid_subtypes:
            return subtype
        # Inferir por contenido
        if payload.get("question_text"):
            return "question"
        if payload.get("quantity_sold"):
            return "sale"
        if payload.get("current_stock") is not None:
            return "stock_alert"
        return "sale"

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Extrae datos según subtipo."""
        data = {
            "subtype": doc_type,
            "item_id": payload.get("item_id", ""),
        }

        if doc_type == "sale":
            data.update({
                "order_id": payload.get("order_id"),
                "quantity_sold": payload.get("quantity_sold", 0),
                "price": payload.get("price", 0.0),
                "total": (payload.get("quantity_sold", 0) or 0) * (payload.get("price", 0.0) or 0),
            })
        elif doc_type == "question":
            data.update({
                "question_text": payload.get("question_text", ""),
                "answered": False,
            })
        elif doc_type in ("stock_change", "stock_alert"):
            data.update({
                "current_stock": payload.get("current_stock", 0),
            })

        return data

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Analiza datos de ML: volumen, preguntas sin responder, stock bajo."""
        analysis = {
            "subtype": extracted_data.get("subtype"),
            "alerts": [],
            "metrics": {},
        }

        subtype = extracted_data.get("subtype")

        if subtype == "sale":
            quantity = extracted_data.get("quantity_sold", 0) or 0
            price = extracted_data.get("price", 0.0) or 0
            total = quantity * price
            analysis["metrics"] = {
                "quantity_sold": quantity,
                "price": price,
                "sale_total": total,
            }
            analysis["has_sale"] = True

        elif subtype == "question":
            question = extracted_data.get("question_text", "")
            analysis["has_unanswered_question"] = True
            analysis["question_text"] = question
            # Detectar preguntas sobre precio o disponibilidad
            lower_q = question.lower()
            analysis["is_price_inquiry"] = any(w in lower_q for w in ["precio", "cuesta", "vale", "oferta"])
            analysis["is_stock_inquiry"] = any(w in lower_q for w in ["disponible", "stock", "tenés", "hay"])

        elif subtype in ("stock_change", "stock_alert"):
            stock = extracted_data.get("current_stock", 0) or 0
            analysis["current_stock"] = stock
            analysis["stock_low"] = stock < 5
            analysis["stock_depleted"] = stock == 0
            if stock < 5:
                analysis["alerts"].append(f"Stock bajo: {stock} unidades para item {extracted_data.get('item_id')}")

        return analysis

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones basadas en el análisis de ML."""
        decisions = []
        subtype = analysis.get("subtype")

        if subtype == "sale" and analysis.get("has_sale"):
            metrics = analysis.get("metrics", {})
            decisions.append({
                "code": "A90_ML_SALES_SUMMARY",
                "type": "A",
                "priority": 3,
                "impact": "normal",
                "rule": "Resumen de venta registrada en MercadoLibre",
                "diagnosis": f"Venta de {metrics.get('quantity_sold', 0)} unidad(es) por ${metrics.get('sale_total', 0):.2f}",
                "risk": "Perder visibilidad sobre el volumen de ventas diario",
                "benefit": "Control en tiempo real del rendimiento de ventas en ML",
            })

        if subtype == "question" and analysis.get("has_unanswered_question"):
            decisions.append({
                "code": "A91_ML_UNANSWERED_QUESTIONS",
                "type": "A",
                "priority": 2,
                "impact": "normal",
                "rule": "Pregunta sin responder detectada en MercadoLibre",
                "diagnosis": f"Pregunta pendiente: '{analysis.get('question_text', '')[:100]}'",
                "risk": "Perder ventas por demora en respuesta; baja reputación en ML",
                "benefit": "Respuesta rápida mejora conversión y reputación",
            })

        if analysis.get("stock_low") or analysis.get("stock_depleted"):
            stock = analysis.get("current_stock", 0)
            decisions.append({
                "code": "B153_ML_RESTOCK_ITEM",
                "type": "B",
                "priority": 2,
                "impact": "alto" if stock == 0 else "normal",
                "rule": "Stock bajo o agotado detectado en MercadoLibre",
                "diagnosis": f"Stock actual: {stock} unidades. {'AGOTADO' if stock == 0 else 'Riesgo de quiebre'}",
                "risk": "Publicación pausada automáticamente; pérdida de posicionamiento",
                "benefit": "Mantener publicación activa y ventas continuas",
                "option_1": {"title": "Reponer stock", "action": "restock", "output": "Reponer ahora unidades del producto"},
                "option_2": {"title": "Pausar publicación", "action": "pause_listing", "output": "Pausar publicación hasta reponer"},
            })

        # Análisis de competitividad de precio (si hay datos de precio)
        if subtype == "sale" and analysis.get("metrics", {}).get("price"):
            decisions.append({
                "code": "B154_ML_PRICE_COMPETITIVENESS",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": "Revisar competitividad de precio en MercadoLibre",
                "diagnosis": f"Precio actual: ${analysis['metrics']['price']:.2f}. Verificar contra competencia.",
                "risk": "Perder ventas si el precio no es competitivo",
                "benefit": "Optimizar precio para maximizar ventas y margen",
                "option_1": {"title": "Ajustar precio", "action": "adjust_price", "output": "Bajar precio para ser más competitivo"},
                "option_2": {"title": "Mejorar publicación", "action": "improve_listing", "output": "Mantener precio y mejorar descripción/fotos"},
            })

        return decisions
