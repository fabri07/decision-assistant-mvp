"""
Service Invoice Processor - Facturas de luz, gas, agua, internet, alquiler.
Detecta anomalías en costos fijos y genera decisiones.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.automations.base import AutomationProcessor
from app.models import WeeklyMetric


class ServiceInvoiceProcessor(AutomationProcessor):
    name = "service_invoice"
    
    SERVICE_KEYWORDS = {
        "luz": ["edenor", "edesur", "electricidad", "luz", "kwh", "energía"],
        "gas": ["metrogas", "camuzzi", "gas natural", "gas "],
        "agua": ["aysa", "agua", "saneamiento"],
        "internet": ["telecom", "movistar", "personal", "fibertel", "internet", "wifi"],
        "alquiler": ["alquiler", "locación", "renta"],
        "telefono": ["telecom", "claro", "personal", "movistar", "celular"],
    }
    
    def classify(self, db, business_id, payload) -> str:
        text = str(payload).lower()
        for service, keywords in self.SERVICE_KEYWORDS.items():
            if any(kw in text for kw in keywords):
                return service
        return "servicio_generico"
    
    def extract(self, db, business_id, payload, doc_type) -> Dict:
        """Extrae monto, fecha, período, proveedor."""
        data = payload.get("data", payload)
        
        return {
            "service_type": doc_type,
            "amount": data.get("total") or data.get("amount") or data.get("monto"),
            "period": data.get("periodo") or data.get("period"),
            "date": data.get("fecha") or data.get("date"),
            "provider": data.get("proveedor") or data.get("provider"),
            "raw": data,
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        """Compara con histórico y detecta anomalías."""
        amount = extracted.get("amount")
        service_type = extracted.get("service_type")
        
        analysis = {
            "service_type": service_type,
            "current_amount": amount,
            "anomalies": [],
            "comparisons": {},
        }
        
        if not amount:
            return analysis
        
        # Obtener gastos históricos del negocio
        recent_metrics = db.query(WeeklyMetric).filter(
            WeeklyMetric.business_id == business_id
        ).order_by(WeeklyMetric.week_start.desc()).limit(12).all()
        
        if recent_metrics:
            avg_expenses = sum(float(m.expenses_total or 0) for m in recent_metrics) / len(recent_metrics)
            
            if avg_expenses > 0:
                cost_ratio = float(amount) / avg_expenses
                analysis["comparisons"]["pct_of_avg_expenses"] = round(cost_ratio * 100, 1)
        
        # Heurísticas de anomalía
        if amount and float(amount) > 0:
            # Spike detection (simulado — en prod comparar con facturas anteriores del mismo servicio)
            analysis["estimated_monthly_cost"] = float(amount)
            
            # Si el costo es alto relativo a gastos promedio
            if analysis["comparisons"].get("pct_of_avg_expenses", 0) > 30:
                analysis["anomalies"].append({
                    "type": "high_cost_ratio",
                    "message": f"El servicio de {service_type} representa >30% de gastos promedio",
                    "severity": "warning",
                })
        
        return analysis
    
    def decide(self, db, business_id, analysis) -> List[Dict]:
        """Genera decisiones basadas en el análisis."""
        decisions = []
        anomalies = analysis.get("anomalies", [])
        service = analysis.get("service_type", "servicio")
        amount = analysis.get("current_amount")
        
        # A50 - Alerta de spike
        if any(a["type"] == "high_cost_ratio" for a in anomalies):
            decisions.append({
                "code": "A50_ALERT_COST_SPIKE",
                "type": "A",
                "priority": 2,
                "impact": "alto",
                "rule": f"Factura de {service}: ${amount} — anomalía detectada",
                "diagnosis": f"El costo de {service} es alto respecto a tu promedio de gastos",
                "risk": "Si no revisás, seguís pagando de más",
                "benefit": "Identificar ahorro posible",
            })
        
        # B50 - Reducir costo de servicio
        if amount and float(amount) > 5000:
            decisions.append({
                "code": "B50_REDUCE_SERVICE_COST",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": f"Factura de {service}: ${amount}",
                "diagnosis": f"Tu factura de {service} fue de ${amount}. Podés optimizar.",
                "risk": "Seguir pagando el mismo monto sin revisar",
                "benefit": "Posible ahorro mensual",
                "option_1": {
                    "title": f"Revisar plan de {service}",
                    "action": f"Contactar proveedor y negociar mejor tarifa",
                    "output": "Posible reducción 10-20%",
                },
                "option_2": {
                    "title": "Mantener actual",
                    "action": "No hacer cambios por ahora",
                    "output": "Mismo costo mensual",
                },
            })
        
        # B51 - Ajustar horario
        if service == "luz" and amount and float(amount) > 15000:
            decisions.append({
                "code": "B51_ADJUST_OPENING_HOURS",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": f"Factura de luz alta: ${amount}",
                "diagnosis": "La factura de luz es alta. Revisar horarios de operación.",
                "risk": "Costos fijos altos que erosionan margen",
                "benefit": "Reducir factura de luz ajustando horarios",
                "option_1": {
                    "title": "Ajustar horario de apertura",
                    "action": "Abrir 1h más tarde o cerrar 1h antes",
                    "output": "Ahorro estimado 10-15% en luz",
                },
                "option_2": {
                    "title": "Optimizar equipos",
                    "action": "Apagar equipos no esenciales fuera de pico",
                    "output": "Ahorro 5-10%",
                },
            })
        
        return decisions
