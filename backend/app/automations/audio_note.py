"""
Audio Note Processor - WhatsApp voice notes / audios.
Transcribe con Whisper real (API o local), detecta intención y urgencia,
sugiere procedimientos.
"""
import logging
from pathlib import Path
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor

logger = logging.getLogger(__name__)


class AudioNoteProcessor(AutomationProcessor):
    name = "audio_note"

    STRESS_KEYWORDS = ["urgente", "ya", "ahora", "problema", "grave", "no puedo",
                       "roto", "falla", "no funciona", "ayuda", "necesito"]

    TASK_KEYWORDS = ["hay que", "tengo que", "falta", "hacer", "comprar", "llamar",
                     "pagar", "cobrar", "revisar", "preparar", "limpiar", "ordenar"]

    def classify(self, db, business_id, payload) -> str:
        return "voice_note"

    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)

        # Si ya tiene transcripción (fue transcrito antes), usarla
        if data.get("transcription") or data.get("content"):
            return {
                "transcription": data.get("transcription", data.get("content", "")),
                "duration": data.get("duration"),
                "sender": data.get("sender", ""),
                "source": "pre_transcribed",
            }

        # Intentar transcripción real desde archivo
        file_path = data.get("file_path") or data.get("storage_path")
        if file_path:
            transcription = self._transcribe_file(file_path)
            return {
                "transcription": transcription.get("text", ""),
                "duration": transcription.get("duration"),
                "segments": transcription.get("segments", []),
                "sender": data.get("sender", ""),
                "source": transcription.get("source", "unknown"),
                "language": transcription.get("language", "es"),
            }

        return {
            "transcription": "",
            "duration": None,
            "sender": data.get("sender", ""),
            "source": "no_audio",
        }

    def _transcribe_file(self, file_path: str) -> Dict:
        """Transcribe audio usando Whisper API o local."""
        path = Path(file_path)
        if not path.exists():
            return {"text": "", "error": "File not found", "source": "error"}

        # Opción 1: Whisper API (OpenAI)
        result = self._transcribe_via_api(path)
        if result:
            return result

        # Opción 2: Whisper local
        result = self._transcribe_via_local(path)
        if result:
            return result

        return {"text": "", "error": "No transcription engine available", "source": "none"}

    def _transcribe_via_api(self, file_path: Path) -> Dict:
        """Transcripción usando OpenAI Whisper API."""
        from app.core.config import get_settings
        settings = get_settings()

        if not settings.openai_api_key:
            return None

        try:
            import httpx
            with open(file_path, "rb") as f:
                response = httpx.post(
                    "https://api.openai.com/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    files={"file": (file_path.name, f, "audio/mpeg")},
                    data={"model": "whisper-1", "language": "es", "response_format": "verbose_json"},
                    timeout=120,
                )

            if response.status_code == 200:
                data = response.json()
                return {
                    "text": data.get("text", ""),
                    "duration": data.get("duration"),
                    "language": data.get("language", "es"),
                    "segments": [
                        {"start": s["start"], "end": s["end"], "text": s["text"]}
                        for s in data.get("segments", [])
                    ],
                    "source": "whisper_api",
                }
            else:
                logger.warning(f"Whisper API returned {response.status_code}")
                return None
        except ImportError:
            logger.warning("httpx not installed for Whisper API")
            return None
        except Exception as e:
            logger.error(f"Whisper API error: {e}")
            return None

    def _transcribe_via_local(self, file_path: Path) -> Dict:
        """Transcripción usando whisper local."""
        try:
            from app.etl.parsers.audio_parser import transcribe_audio, WHISPER_AVAILABLE
            if not WHISPER_AVAILABLE:
                return None

            result = transcribe_audio(file_path, language="es")
            if result.get("error"):
                return None

            result["source"] = "whisper_local"
            return result
        except Exception as e:
            logger.error(f"Local Whisper error: {e}")
            return None

    def analyze(self, db, business_id, extracted) -> Dict:
        text = extracted.get("transcription", "").lower()

        # Detectar estrés/urgencia
        stress_signals = [kw for kw in self.STRESS_KEYWORDS if kw in text]

        # Detectar tareas implícitas
        task_signals = [kw for kw in self.TASK_KEYWORDS if kw in text]

        # Extraer tareas potenciales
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
            "transcription_source": extracted.get("source", "unknown"),
            "stress_signals": stress_signals,
            "task_signals": task_signals,
            "extracted_tasks": tasks[:5],
            "urgency": urgency,
            "duration": extracted.get("duration"),
            "language": extracted.get("language", "es"),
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
