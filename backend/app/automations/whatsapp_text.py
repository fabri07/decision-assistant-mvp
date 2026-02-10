"""
WhatsApp Text Processor - Mensajes de WhatsApp.
Clasifica intención, extrae señales, detecta problemas recurrentes.
"""
from typing import Dict, Any, List
from collections import Counter
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class WhatsAppProcessor(AutomationProcessor):
    name = "whatsapp_text"
    
    SIGNAL_PATTERNS = {
        "sin_stock": ["no hay", "no tengo", "se acabó", "no queda", "faltante"],
        "caro": ["caro", "muy caro", "precio alto", "mucho", "sale mucho"],
        "tarde": ["tarde", "demora", "lento", "tarda", "esperar"],
        "reclamo": ["reclamo", "queja", "malo", "problema", "error", "fallido"],
        "pedido": ["quiero", "necesito", "me mandás", "pedido", "encargo", "reservar"],
        "consulta_precio": ["cuánto sale", "precio", "cuánto está", "cuánto cuesta"],
        "consulta_horario": ["horario", "abierto", "cerrado", "abrís", "cerrás"],
        "consulta_stock": ["tenés", "hay", "tienen", "disponible"],
    }
    
    def classify(self, db, business_id, payload) -> str:
        content = payload.get("content", "").lower()
        
        for intent, keywords in self.SIGNAL_PATTERNS.items():
            if any(kw in content for kw in keywords):
                if intent in ["reclamo"]:
                    return "reclamo"
                if intent in ["pedido"]:
                    return "pedido"
                if intent.startswith("consulta"):
                    return "consulta"
        return "general"
    
    def extract(self, db, business_id, payload, doc_type) -> Dict:
        content = payload.get("content", "")
        sender = payload.get("sender", "")
        
        signals = []
        for signal, keywords in self.SIGNAL_PATTERNS.items():
            for kw in keywords:
                if kw in content.lower():
                    signals.append(signal)
                    break
        
        return {
            "intent": doc_type,
            "content": content,
            "sender": sender,
            "signals": signals,
            "is_audio": payload.get("is_audio", False),
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        signals = extracted.get("signals", [])
        intent = extracted.get("intent")
        
        analysis = {
            "intent": intent,
            "signals": signals,
            "risk_level": "low",
            "lost_sale_risk": False,
            "operational_issue": False,
        }
        
        # Evaluar riesgo
        if "reclamo" in signals:
            analysis["risk_level"] = "high"
            analysis["operational_issue"] = True
        
        if "sin_stock" in signals or "caro" in signals:
            analysis["lost_sale_risk"] = True
        
        if "tarde" in signals:
            analysis["operational_issue"] = True
            analysis["risk_level"] = "medium"
        
        return analysis
    
    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []
        signals = analysis.get("signals", [])
        intent = analysis.get("intent")
        
        # B61 - Fix recurring complaint
        if analysis.get("operational_issue"):
            signal_text = ", ".join(signals[:3])
            decisions.append({
                "code": "B61_FIX_RECURRING_COMPLAINT",
                "type": "B",
                "priority": 2,
                "impact": "alto",
                "rule": f"Señal operativa: {signal_text}",
                "diagnosis": f"Se detectó un problema operativo por WhatsApp: {signal_text}",
                "risk": "Clientes insatisfechos, pérdida de confianza",
                "benefit": "Resolver antes de que escale",
                "option_1": {
                    "title": "Resolver ahora",
                    "action": "Atender el problema y responder al cliente",
                    "output": "Cliente retenido, problema documentado",
                },
                "option_2": {
                    "title": "Crear protocolo",
                    "action": "Documentar solución para que no se repita",
                    "output": "Prevención para el futuro",
                },
            })
        
        # A54 - Operational risk alert
        if analysis.get("risk_level") == "high":
            decisions.append({
                "code": "A54_ALERT_OPERATIONAL_RISK",
                "type": "A",
                "priority": 2,
                "impact": "alto",
                "rule": "Reclamo detectado por WhatsApp",
                "diagnosis": "Un cliente expresó un reclamo. Requiere atención inmediata.",
            })
        
        # B62 - Improve attention flow
        if analysis.get("lost_sale_risk"):
            decisions.append({
                "code": "B62_IMPROVE_ATTENTION_FLOW",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": "Posible venta perdida por WhatsApp",
                "diagnosis": "Un cliente consultó y hay señales de venta perdida (stock/precio)",
                "risk": "Perder ventas por problemas de comunicación",
                "benefit": "Mejorar tasa de conversión",
                "option_1": {
                    "title": "Respuesta rápida estándar",
                    "action": "Crear respuestas predefinidas para consultas frecuentes",
                    "output": "Tiempo de respuesta <5min",
                },
                "option_2": {
                    "title": "Revisar precios/stock",
                    "action": "Verificar que precios y stock sean competitivos",
                    "output": "Menos ventas perdidas",
                },
            })
        
        return decisions
