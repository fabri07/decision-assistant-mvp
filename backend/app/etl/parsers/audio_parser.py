"""
Audio Parser - Transcribe audio de WhatsApp y otros formatos.
Usa OpenAI Whisper para transcripción.
"""
import os
import logging
from typing import Dict, Any, Optional
from pathlib import Path
import tempfile

logger = logging.getLogger(__name__)

# Intentar import de whisper
try:
    import whisper
    WHISPER_AVAILABLE = True
    _model = None
except ImportError:
    WHISPER_AVAILABLE = False
    logger.warning("Whisper not installed. Audio transcription disabled.")

# Audio formats soportados
SUPPORTED_AUDIO_FORMATS = [".mp3", ".wav", ".ogg", ".m4a", ".opus", ".webm"]


def get_whisper_model(model_size: str = "base"):
    """
    Obtiene el modelo Whisper (lazy loading).
    Modelos: tiny, base, small, medium, large
    """
    global _model
    
    if not WHISPER_AVAILABLE:
        return None
    
    if _model is None:
        logger.info(f"Loading Whisper model: {model_size}")
        _model = whisper.load_model(model_size)
    
    return _model


def transcribe_audio(file_path: Path, language: str = "es") -> Dict[str, Any]:
    """
    Transcribe un archivo de audio.
    
    Args:
        file_path: Path al archivo de audio
        language: Idioma esperado (es = español)
        
    Returns:
        Dict con transcripción y metadata
    """
    result = {
        "text": "",
        "segments": [],
        "language": language,
        "duration": None,
        "confidence": None,
    }
    
    if not WHISPER_AVAILABLE:
        result["error"] = "Whisper not installed"
        return result
    
    ext = file_path.suffix.lower()
    if ext not in SUPPORTED_AUDIO_FORMATS:
        result["error"] = f"Unsupported audio format: {ext}"
        return result
    
    try:
        model = get_whisper_model()
        
        # Transcribir
        transcription = model.transcribe(
            str(file_path),
            language=language,
            task="transcribe",
        )
        
        result["text"] = transcription["text"].strip()
        result["language"] = transcription.get("language", language)
        
        # Segmentos (para audio largo)
        if "segments" in transcription:
            result["segments"] = [
                {
                    "start": seg["start"],
                    "end": seg["end"],
                    "text": seg["text"].strip(),
                }
                for seg in transcription["segments"]
            ]
            
            # Duración total
            if result["segments"]:
                result["duration"] = result["segments"][-1]["end"]
        
    except Exception as e:
        logger.error(f"Error transcribing audio: {e}")
        result["error"] = str(e)
    
    return result


def parse_voice_note(file_path: Path) -> Dict[str, Any]:
    """
    Parsea nota de voz de WhatsApp.
    Transcribe y extrae intenciones.
    """
    result = transcribe_audio(file_path)
    
    if result.get("text"):
        # Usar WhatsApp parser para detectar intenciones
        from app.etl.parsers.whatsapp_parser import detect_intent, QUANTITY_PATTERN
        
        text = result["text"]
        result["intent"] = detect_intent(text)
        
        # Buscar pedidos en el texto
        match = QUANTITY_PATTERN.search(text)
        if match:
            quantity_str, product = match.groups()
            try:
                result["extracted_order"] = {
                    "quantity": float(quantity_str.replace(",", ".")),
                    "product": product.strip(),
                }
            except ValueError:
                pass
    
    return result


def is_audio_file(filename: str) -> bool:
    """
    Verifica si el archivo es de audio soportado.
    """
    ext = Path(filename).suffix.lower()
    return ext in SUPPORTED_AUDIO_FORMATS
