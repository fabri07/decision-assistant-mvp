"""
Email Processor - Emails clasificados desde Gmail.
Clasifica, extrae, vincula a compras/costos.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class EmailProcessor(AutomationProcessor):
    name = "email_processor"
    
    CLASSIFICATIONS = {
        "proveedor": ["factura", "pedido", "entrega", "despacho", "cotización", "presupuesto"],
        "cliente": ["consulta", "pedido", "reclamo", "queja", "devolución"],
        "servicio": ["edenor", "metrogas", "telecom", "alquiler", "monotributo", "afip"],
        "banco": ["transferencia", "débito", "crédito", "resumen", "banco", "mercadopago"],
        "impuestos": ["afip", "arba", "iibb", "monotributo", "vencimiento"],
    }
    
    def classify(self, db, business_id, payload) -> str:
        data = payload.get("data", payload)
        text = f"{data.get('subject', '')} {data.get('body', '')} {data.get('from_email', '')}".lower()
        
        for category, keywords in self.CLASSIFICATIONS.items():
            if any(kw in text for kw in keywords):
                return category
        return "otro"
    
    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)
        return {
            "category": doc_type,
            "from_email": data.get("from_email", ""),
            "subject": data.get("subject", ""),
            "body": data.get("body", ""),
            "has_attachments": data.get("has_attachments", False),
            "attachment_urls": data.get("attachment_urls", []),
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        category = extracted.get("category")
        subject = extracted.get("subject", "").lower()
        body = extracted.get("body", "").lower()
        text = f"{subject} {body}"
        
        analysis = {
            "category": category,
            "is_urgent": False,
            "is_payment_due": False,
            "needs_response": False,
        }
        
        # Urgencia
        urgent_words = ["urgente", "vence", "último aviso", "intimación", "corte"]
        if any(w in text for w in urgent_words):
            analysis["is_urgent"] = True
        
        # Pago pendiente
        payment_words = ["pagar", "vencimiento", "factura", "deuda", "saldo"]
        if any(w in text for w in payment_words):
            analysis["is_payment_due"] = True
        
        # Necesita respuesta
        if category in ["proveedor", "cliente"]:
            response_words = ["responder", "confirmar", "cotización", "presupuesto"]
            if any(w in text for w in response_words):
                analysis["needs_response"] = True
        
        return analysis
    
    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []
        category = analysis.get("category")
        
        # A56 - Alerta pago pendiente
        if analysis.get("is_payment_due") or analysis.get("is_urgent"):
            decisions.append({
                "code": "A56_ALERT_PENDING_PAYMENT",
                "type": "A",
                "priority": 1,
                "impact": "alto",
                "rule": f"Email de {category}: pago pendiente/urgente",
                "diagnosis": f"Hay un pago pendiente o email urgente de {category}",
            })
        
        # B66 - Responder proveedor
        if analysis.get("needs_response") and category == "proveedor":
            decisions.append({
                "code": "B66_RESPOND_PROVIDER",
                "type": "B",
                "priority": 2,
                "impact": "normal",
                "rule": "Proveedor espera respuesta",
                "diagnosis": "Un proveedor envió un email que requiere respuesta (cotización/confirmación)",
                "risk": "Perder oportunidad o demorar compra necesaria",
                "benefit": "Mantener relación y no perder condiciones",
                "option_1": {
                    "title": "Responder ahora",
                    "action": "Revisar email y responder/confirmar",
                    "output": "Relación mantenida",
                },
                "option_2": {
                    "title": "Responder mañana",
                    "action": "Marcar para seguimiento",
                    "output": "Posible demora en entrega/condición",
                },
            })
        
        return decisions
