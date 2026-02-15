"""
Bank Processor - Detecta transferencias, pagos y débitos bancarios.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class BankProcessor(AutomationProcessor):
    """Procesador de notificaciones bancarias."""
    name = "bank_notification"

    # Umbral para considerar un monto como anormalmente alto
    HIGH_AMOUNT_THRESHOLD = 100000.0

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Clasifica tipo de movimiento bancario."""
        notification_type = payload.get("notification_type", "")
        mapping = {
            "transfer_in": "income",
            "transfer_out": "expense",
            "payment": "payment_received",
            "debit": "debit_charge",
        }
        return mapping.get(notification_type, "income")

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Extrae datos de la notificación bancaria."""
        return {
            "movement_type": doc_type,
            "bank_name": payload.get("bank_name", ""),
            "amount": payload.get("amount", 0.0),
            "currency": payload.get("currency", "ARS"),
            "description": payload.get("description", ""),
            "counterpart": payload.get("sender_or_recipient", ""),
            "date": payload.get("date", ""),
        }

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Analiza movimientos: detecta anomalías, acumula flujo."""
        analysis = {
            "movement_type": extracted_data.get("movement_type"),
            "amount": extracted_data.get("amount", 0.0),
            "currency": extracted_data.get("currency", "ARS"),
            "description": extracted_data.get("description", ""),
            "counterpart": extracted_data.get("counterpart", ""),
            "bank_name": extracted_data.get("bank_name", ""),
            "date": extracted_data.get("date", ""),
            "alerts": [],
        }

        amount = extracted_data.get("amount", 0.0) or 0.0
        movement_type = extracted_data.get("movement_type")

        # Detectar monto anormalmente alto
        analysis["is_high_amount"] = amount > self.HIGH_AMOUNT_THRESHOLD

        # Detectar débitos inesperados
        if movement_type == "debit_charge":
            description = (extracted_data.get("description") or "").lower()
            known_debits = ["alquiler", "luz", "gas", "internet", "telefono", "seguro"]
            analysis["is_expected_debit"] = any(d in description for d in known_debits)
            if not analysis["is_expected_debit"]:
                analysis["alerts"].append(f"Débito potencialmente inesperado: ${amount:.2f} - {description}")

        # Flujo del día
        if movement_type in ("income", "payment_received"):
            analysis["flow_direction"] = "in"
            analysis["flow_amount"] = amount
        else:
            analysis["flow_direction"] = "out"
            analysis["flow_amount"] = -amount

        return analysis

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones basadas en movimientos bancarios."""
        decisions = []
        movement_type = analysis.get("movement_type")
        amount = analysis.get("amount", 0.0)

        # Resumen de movimiento
        flow_dir = "Ingreso" if analysis.get("flow_direction") == "in" else "Egreso"
        decisions.append({
            "code": "A92_BANK_DAILY_FLOW",
            "type": "A",
            "priority": 3,
            "impact": "normal",
            "rule": "Registro de movimiento bancario del día",
            "diagnosis": (
                f"{flow_dir}: ${amount:.2f} {analysis.get('currency', 'ARS')} "
                f"- {analysis.get('description', 'Sin descripción')} "
                f"({analysis.get('counterpart', 'N/A')})"
            ),
            "risk": "Perder visibilidad del flujo de caja diario",
            "benefit": "Control financiero en tiempo real",
        })

        # Alerta débito inesperado o monto anormal
        if movement_type == "debit_charge" and (not analysis.get("is_expected_debit") or analysis.get("is_high_amount")):
            decisions.append({
                "code": "A93_BANK_UNEXPECTED_DEBIT",
                "type": "A",
                "priority": 1,
                "impact": "alto",
                "rule": "Débito inesperado o monto anormalmente alto detectado",
                "diagnosis": (
                    f"Débito de ${amount:.2f} - {analysis.get('description', '')}. "
                    f"{'Monto inusualmente alto. ' if analysis.get('is_high_amount') else ''}"
                    f"{'No coincide con débitos habituales.' if not analysis.get('is_expected_debit') else ''}"
                ),
                "risk": "Cargo no autorizado o error bancario puede pasar desapercibido",
                "benefit": "Detección temprana de cargos indebidos",
            })

        # Conciliar pago con factura
        if movement_type in ("income", "payment_received") and amount > 0:
            decisions.append({
                "code": "B155_BANK_RECONCILE_PAYMENT",
                "type": "B",
                "priority": 2,
                "impact": "normal",
                "rule": "Pago recibido pendiente de conciliación con factura",
                "diagnosis": (
                    f"Pago recibido: ${amount:.2f} de {analysis.get('counterpart', 'desconocido')}. "
                    f"Verificar si coincide con factura pendiente."
                ),
                "risk": "Pagos sin conciliar generan desorden contable",
                "benefit": "Conciliación automática reduce trabajo administrativo",
                "option_1": {"title": "Marcar como pagada", "action": "reconcile", "output": "Marcar factura correspondiente como pagada"},
                "option_2": {"title": "Revisar manualmente", "action": "manual_review", "output": "No coincide con factura conocida, revisar manualmente"},
            })

        return decisions
