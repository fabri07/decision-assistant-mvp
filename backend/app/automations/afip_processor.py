"""
AFIP Processor - Alertas de vencimientos impositivos y facturación electrónica.
"""
from datetime import datetime, date
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class AfipProcessor(AutomationProcessor):
    """Procesador de alertas AFIP: vencimientos, facturas, retenciones."""
    name = "afip_alert"

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Clasifica tipo de alerta AFIP."""
        alert_type = payload.get("alert_type", "")
        mapping = {
            "vencimiento_iva": "tax_deadline",
            "vencimiento_iibb": "tax_deadline",
            "nueva_factura": "invoice_received",
            "retencion": "retention_notice",
            "plan_pagos": "payment_plan",
        }
        return mapping.get(alert_type, "tax_deadline")

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Extrae datos de la alerta AFIP."""
        return {
            "alert_type": doc_type,
            "original_type": payload.get("alert_type", ""),
            "due_date": payload.get("due_date", ""),
            "amount": payload.get("amount"),
            "tax_type": payload.get("tax_type", ""),
            "period": payload.get("period", ""),
            "description": payload.get("description", ""),
        }

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Analiza urgencia de vencimientos y valida datos fiscales."""
        analysis = {
            "alert_type": extracted_data.get("alert_type"),
            "tax_type": extracted_data.get("tax_type", ""),
            "period": extracted_data.get("period", ""),
            "amount": extracted_data.get("amount"),
            "description": extracted_data.get("description", ""),
            "days_until_due": None,
            "urgency": "normal",
            "alerts": [],
        }

        # Calcular días hasta vencimiento
        due_date_str = extracted_data.get("due_date", "")
        if due_date_str:
            try:
                due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
                days_until = (due_date - date.today()).days
                analysis["days_until_due"] = days_until
                analysis["due_date"] = due_date_str

                if days_until < 0:
                    analysis["urgency"] = "vencido"
                    analysis["alerts"].append(f"VENCIDO hace {abs(days_until)} días")
                elif days_until <= 2:
                    analysis["urgency"] = "critico"
                    analysis["alerts"].append(f"Vence en {days_until} días - URGENTE")
                elif days_until <= 7:
                    analysis["urgency"] = "alto"
                    analysis["alerts"].append(f"Vence en {days_until} días")
                else:
                    analysis["urgency"] = "normal"
            except ValueError:
                analysis["alerts"].append(f"Fecha de vencimiento no válida: {due_date_str}")

        # Complejidad fiscal
        complex_types = ["retencion", "plan_pagos"]
        analysis["is_complex"] = extracted_data.get("original_type", "") in complex_types

        return analysis

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones según urgencia y tipo de obligación fiscal."""
        decisions = []
        days = analysis.get("days_until_due")
        tax_type = analysis.get("tax_type", "")
        amount = analysis.get("amount")
        urgency = analysis.get("urgency", "normal")

        # Vencimiento en menos de 7 días
        if days is not None and 2 < days <= 7:
            decisions.append({
                "code": "A94_AFIP_DEADLINE_7D",
                "type": "A",
                "priority": 2,
                "impact": "normal",
                "rule": "Vencimiento impositivo en menos de 7 días",
                "diagnosis": (
                    f"Obligación: {tax_type} - {analysis.get('period', '')}. "
                    f"Vence en {days} días. "
                    f"{'Monto: $' + f'{amount:.2f}' if amount else 'Monto a confirmar'}"
                ),
                "risk": "Recargos e intereses por pago fuera de término",
                "benefit": "Pago a tiempo evita multas y mantiene situación fiscal regular",
            })

        # Vencimiento en menos de 48hs (urgente)
        if days is not None and days <= 2:
            decisions.append({
                "code": "A95_AFIP_DEADLINE_48H",
                "type": "A",
                "priority": 1,
                "impact": "alto",
                "rule": "Vencimiento impositivo URGENTE en menos de 48 horas",
                "diagnosis": (
                    f"URGENTE: {tax_type} - {analysis.get('period', '')}. "
                    f"{'VENCIDO' if days < 0 else f'Vence en {days} día(s)'}. "
                    f"{'Monto: $' + f'{amount:.2f}' if amount else 'Monto a confirmar'}"
                ),
                "risk": "Multa automática + intereses resarcitorios + inhabilitación para operar",
                "benefit": "Evitar sanciones y mantener CUIT habilitado",
            })

        # Preparar pago
        if urgency in ("critico", "alto") and amount:
            decisions.append({
                "code": "B156_AFIP_PREPARE_PAYMENT",
                "type": "B",
                "priority": 1,
                "impact": "alto" if urgency == "critico" else "normal",
                "rule": "Preparar pago de obligación fiscal próxima a vencer",
                "diagnosis": (
                    f"Obligación: {tax_type} por ${amount:.2f}. "
                    f"{'Vence en ' + str(days) + ' día(s)' if days and days >= 0 else 'VENCIDO'}."
                ),
                "risk": "Recargos acumulados y posible inhabilitación fiscal",
                "benefit": "Pago oportuno mantiene situación fiscal regular",
                "option_1": {"title": "Reservar fondos", "action": "reserve_funds", "output": f"Reservar ${amount:.2f} para pagar antes del vencimiento"},
                "option_2": {"title": "Consultar plan de pagos", "action": "payment_plan", "output": "Consultar opciones de plan de pagos con AFIP"},
            })

        # Derivar a contador si es complejo
        if analysis.get("is_complex"):
            decisions.append({
                "code": "C85_AFIP_TAX_COMPLEXITY",
                "type": "C",
                "priority": 2,
                "impact": "normal",
                "rule": "Situación fiscal compleja requiere asesoramiento profesional",
                "diagnosis": (
                    f"Tipo de obligación compleja: {analysis.get('description', tax_type)}. "
                    f"Se recomienda derivar a contador para manejo adecuado."
                ),
                "risk": "Error en liquidación puede generar multas significativas",
                "benefit": "Asesoramiento profesional asegura cumplimiento correcto",
            })

        return decisions
