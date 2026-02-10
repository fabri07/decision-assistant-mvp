"""
Audio Note Processor - WhatsApp voice notes / audios.
Transcribe, detecta intención y urgencia, sugiere procedimientos.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class AudioNoteProcessor(AutomationProcessor):
    name = "audio_note"
    
    STRESS_KEYWORDS = ["urgente", "ya", "ahora", "problema", "grave", "no puedo", 
                       "roto", "falla", "no funciona", "ayuda", "necesito"]
    
    TASK_KEYWORDS = ["hay que", "tengo que", "falta", "hacer", "comprar", "llamar",
                     "pagar", "cobrar", "revisar", "preparar", "limpiar", "ordenar"]
    
    def classify(self, db, business_id, payload) -> str:
        # Por defecto es nota de voz; si hay transcripción analizar
        return "voice_note"
    
    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)
        return {
            "transcription": data.get("transcription", data.get("content", "")),
            "duration": data.get("duration"),
            "sender": data.get("sender", ""),
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        text = extracted.get("transcription", "").lower()
        
        # Detectar estrés/urgencia
        stress_signals = [kw for kw in self.STRESS_KEYWORDS if kw in text]
        
        # Detectar tareas implícitas
        task_signals = [kw for kw in self.TASK_KEYWORDS if kw in text]
        
        # Extraer tareas potenciales (frases que empiezan con keyword)
        tasks = []
        for sentence in text.replace(".", "\n").replace(",", "\n").split("\n"):
            sentence = sentence.strip()
            if any(sentence.startswith(kw) for kw in self.TASK_KEYWORDS):
                tasks.append(sentence[:80])
        
        urgency = "low"
        if len(stress_signals) >= 3:
            urgency = "high"
        elif len(stress_signals) >= 1:
            urgency = "medium"
        
        return {
            "transcription_length": len(text),
            "stress_signals": stress_signals,
            "task_signals": task_signals,
            "extracted_tasks": tasks[:5],
            "urgency": urgency,
        }
    
    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []
        tasks = analysis.get("extracted_tasks", [])
        urgency = analysis.get("urgency")
        
        # A55 - Crear procedimiento desde audio
        if tasks:
            task_list = "; ".join(tasks[:3])
            decisions.append({
                "code": "A55_CREATE_PROCEDURE_FROM_AUDIO",
                "type": "A",
                "priority": 3,
                "impact": "normal",
                "rule": f"Tareas detectadas en audio: {len(tasks)}",
                "diagnosis": f"Se detectaron tareas en la nota de voz: {task_list}",
            })
        
        # B63 - Simplificar operación
        if urgency in ["medium", "high"] and analysis.get("stress_signals"):
            signals = ", ".join(analysis["stress_signals"][:3])
            decisions.append({
                "code": "B63_SIMPLIFY_OPERATION",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": f"Estrés detectado: {signals}",
                "diagnosis": f"Se detectó nivel de estrés '{urgency}' en la nota de voz",
                "risk": "Sobrecarga operativa puede causar errores",
                "benefit": "Reducir complejidad operativa",
                "option_1": {
                    "title": "Crear checklist simplificado",
                    "action": "Convertir las tareas detectadas en un checklist priorizado",
                    "output": "Operación más ordenada",
                },
                "option_2": {
                    "title": "Delegar tareas",
                    "action": "Identificar qué tareas se pueden delegar",
                    "output": "Menos carga para el dueño",
                },
            })
        
        return decisions
