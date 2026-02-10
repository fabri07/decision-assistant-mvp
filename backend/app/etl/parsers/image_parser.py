"""
Image Parser - OCR para tickets, facturas, pizarras, listas de precios.
Usa EasyOCR o Tesseract.
"""
import re
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Intentar imports de OCR
try:
    import easyocr
    EASYOCR_AVAILABLE = True
    _reader = None
except ImportError:
    EASYOCR_AVAILABLE = False
    logger.warning("EasyOCR not installed. Using Tesseract fallback.")

try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logger.warning("Tesseract/PIL not installed. Image OCR disabled.")


# Formatos de imagen soportados
SUPPORTED_IMAGE_FORMATS = [".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"]


def get_easyocr_reader(languages: List[str] = None):
    """
    Obtiene el reader de EasyOCR (lazy loading).
    """
    global _reader
    
    if not EASYOCR_AVAILABLE:
        return None
    
    if languages is None:
        languages = ["es", "en"]
    
    if _reader is None:
        logger.info(f"Loading EasyOCR with languages: {languages}")
        _reader = easyocr.Reader(languages, gpu=False)
    
    return _reader


def ocr_with_easyocr(file_path: Path) -> Dict[str, Any]:
    """
    OCR usando EasyOCR.
    """
    result = {
        "text": "",
        "lines": [],
        "confidence": 0.0,
    }
    
    reader = get_easyocr_reader()
    if not reader:
        result["error"] = "EasyOCR not available"
        return result
    
    try:
        detections = reader.readtext(str(file_path))
        
        lines = []
        total_confidence = 0
        
        for bbox, text, confidence in detections:
            lines.append({
                "text": text,
                "confidence": confidence,
                "bbox": bbox,
            })
            total_confidence += confidence
        
        result["lines"] = lines
        result["text"] = " ".join(line["text"] for line in lines)
        result["confidence"] = total_confidence / len(lines) if lines else 0
        
    except Exception as e:
        logger.error(f"EasyOCR error: {e}")
        result["error"] = str(e)
    
    return result


def ocr_with_tesseract(file_path: Path) -> Dict[str, Any]:
    """
    OCR usando Tesseract (fallback).
    """
    result = {
        "text": "",
        "lines": [],
        "confidence": 0.0,
    }
    
    if not TESSERACT_AVAILABLE:
        result["error"] = "Tesseract not available"
        return result
    
    try:
        image = Image.open(str(file_path))
        
        # OCR con español
        text = pytesseract.image_to_string(image, lang="spa")
        
        result["text"] = text.strip()
        result["lines"] = [{"text": line, "confidence": 0.5} for line in text.split("\n") if line.strip()]
        result["confidence"] = 0.5  # Tesseract no da confidence fácil
        
    except Exception as e:
        logger.error(f"Tesseract error: {e}")
        result["error"] = str(e)
    
    return result


def extract_ticket_data(ocr_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extrae datos estructurados de un ticket/factura.
    """
    text = ocr_result.get("text", "")
    
    data = {
        "type": "ticket",
        "items": [],
        "total": None,
        "date": None,
        "business_name": None,
    }
    
    # Buscar total
    total_patterns = [
        r"TOTAL[:\s]*\$?\s*([\d.,]+)",
        r"TOT[:\s]*\$?\s*([\d.,]+)",
        r"A\s*PAGAR[:\s]*\$?\s*([\d.,]+)",
    ]
    
    for pattern in total_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            total_str = match.group(1).replace(".", "").replace(",", ".")
            try:
                data["total"] = float(total_str)
            except ValueError:
                pass
            break
    
    # Buscar fecha
    fecha_match = re.search(r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", text)
    if fecha_match:
        data["date"] = fecha_match.group(1)
    
    # Buscar items (líneas con precio)
    item_pattern = re.compile(r"(\d+)\s*[xX]?\s*(.+?)\s+\$?\s*([\d.,]+)")
    for match in item_pattern.finditer(text):
        qty, desc, price = match.groups()
        try:
            data["items"].append({
                "quantity": int(qty),
                "description": desc.strip()[:50],
                "price": float(price.replace(".", "").replace(",", ".")),
            })
        except ValueError:
            pass
    
    return data


def extract_price_list(ocr_result: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extrae lista de precios de una imagen.
    """
    text = ocr_result.get("text", "")
    items = []
    
    # Patrón: producto ... precio
    patterns = [
        r"([A-Za-záéíóúñÁÉÍÓÚÑ\s]+?)[\s\.\-]+\$?\s*([\d.,]+)",
        r"(.+?)\s+\$\s*([\d.,]+)",
    ]
    
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            name, price = match.groups()
            name = name.strip()
            
            if len(name) > 2 and len(name) < 50:  # Filtrar ruido
                try:
                    items.append({
                        "product": name,
                        "price": float(price.replace(".", "").replace(",", ".")),
                    })
                except ValueError:
                    pass
    
    return items


def parse_image(file_path: Path, image_type: str = "auto") -> Dict[str, Any]:
    """
    Parser principal de imágenes.
    
    Args:
        file_path: Path a la imagen
        image_type: 'ticket', 'pricelist', 'auto'
    """
    result = {
        "raw_ocr": {},
        "extracted_data": {},
        "image_type": image_type,
    }
    
    # OCR
    if EASYOCR_AVAILABLE:
        result["raw_ocr"] = ocr_with_easyocr(file_path)
    elif TESSERACT_AVAILABLE:
        result["raw_ocr"] = ocr_with_tesseract(file_path)
    else:
        result["error"] = "No OCR engine available"
        return result
    
    # Extraer datos según tipo
    text = result["raw_ocr"].get("text", "").lower()
    
    if image_type == "auto":
        # Detectar tipo
        if any(w in text for w in ["total", "subtotal", "ticket", "comprobante"]):
            image_type = "ticket"
        elif any(w in text for w in ["precio", "lista", "oferta"]):
            image_type = "pricelist"
        else:
            image_type = "generic"
    
    result["image_type"] = image_type
    
    if image_type == "ticket":
        result["extracted_data"] = extract_ticket_data(result["raw_ocr"])
    elif image_type == "pricelist":
        result["extracted_data"] = {
            "type": "price_list",
            "items": extract_price_list(result["raw_ocr"]),
        }
    else:
        result["extracted_data"] = {
            "type": "generic",
            "text": result["raw_ocr"].get("text", ""),
        }
    
    return result


def is_image_file(filename: str) -> bool:
    """
    Verifica si el archivo es una imagen soportada.
    """
    ext = Path(filename).suffix.lower()
    return ext in SUPPORTED_IMAGE_FORMATS
