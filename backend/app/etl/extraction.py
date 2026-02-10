"""
ETL Stage 2: Extraction (Multi-format)
Extrae datos de archivos según su tipo usando parsers especializados.
"""
import csv
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from sqlalchemy.orm import Session
import logging

from app.models import Attachment, StagingData
from app.etl.ingestion import update_stage

logger = logging.getLogger(__name__)

# Intentar import de openpyxl para Excel
try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

# Importar parsers especializados
from app.etl.parsers.pdf_parser import parse_pdf, detect_invoice_data, PYMUPDF_AVAILABLE
from app.etl.parsers.structured_parser import parse_json, parse_xml, detect_data_type_from_structure
from app.etl.parsers.whatsapp_parser import parse_whatsapp_export, parse_whatsapp_text
from app.etl.parsers.audio_parser import transcribe_audio, parse_voice_note, is_audio_file, WHISPER_AVAILABLE
from app.etl.parsers.image_parser import parse_image, is_image_file, EASYOCR_AVAILABLE, TESSERACT_AVAILABLE


def extract_csv(file_path: Path) -> List[Dict[str, Any]]:
    """Extrae datos de archivo CSV."""
    rows = []
    
    # Detectar encoding y delimiter
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        sample = f.read(4096)
        f.seek(0)
        
        # Detectar delimiter
        if "\t" in sample:
            delimiter = "\t"
        elif ";" in sample:
            delimiter = ";"
        else:
            delimiter = ","
        
        reader = csv.DictReader(f, delimiter=delimiter)
        for row in reader:
            # Limpiar keys
            clean_row = {
                k.strip().lower().replace(" ", "_"): v.strip() if v else None
                for k, v in row.items() if k
            }
            rows.append(clean_row)
    
    return rows


def extract_excel(file_path: Path, sheet_name: Optional[str] = None) -> List[Dict[str, Any]]:
    """Extrae datos de archivo Excel."""
    if not OPENPYXL_AVAILABLE:
        return []
    
    wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    
    if sheet_name and sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
    else:
        ws = wb.active
    
    rows = list(ws.iter_rows(values_only=True))
    
    if len(rows) < 2:
        return []
    
    headers = [str(h).strip().lower().replace(" ", "_") if h else f"col_{i}" 
               for i, h in enumerate(rows[0])]
    
    data = []
    for row in rows[1:]:
        if any(cell is not None for cell in row):
            row_dict = {}
            for i, value in enumerate(row):
                if i < len(headers):
                    if isinstance(value, datetime):
                        value = value.isoformat()
                    row_dict[headers[i]] = value
            data.append(row_dict)
    
    wb.close()
    return data


def extract_text(file_path: Path) -> str:
    """Extrae texto de archivo .txt."""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def infer_data_type(row: Dict[str, Any], doc_type: str) -> str:
    """Infiere el tipo de dato de una fila."""
    keys = set(k.lower() for k in row.keys())
    
    if any(k in keys for k in ["producto", "product", "item", "articulo"]):
        if any(k in keys for k in ["cantidad", "quantity", "qty", "vendido"]):
            return "sale"
        return "product"
    
    if any(k in keys for k in ["gasto", "expense", "pago", "proveedor"]):
        return "expense"
    
    if any(k in keys for k in ["stock", "inventario", "existencia"]):
        return "product"
    
    if any(k in keys for k in ["caja", "arqueo", "efectivo"]):
        return "cash_entry"
    
    # Tipos especiales de parsers
    if any(k in keys for k in ["raw_text", "extracted_order", "intent"]):
        return "message"
    
    if any(k in keys for k in ["transcription", "audio_text"]):
        return "voice_note"
    
    if any(k in keys for k in ["ocr_text", "ticket_items", "total"]):
        return "receipt"
    
    type_mapping = {
        "ventas": "sale",
        "gastos": "expense",
        "stock": "product",
        "caja": "cash_entry",
        "nomina": "payroll",
        "factura": "invoice",
        "ticket": "receipt",
    }
    
    return type_mapping.get(doc_type, "unknown")


def extract_document(
    db: Session,
    attachment: Attachment,
) -> List[StagingData]:
    """
    Extrae datos del documento usando el parser apropiado.
    Soporta: CSV, Excel, PDF, JSON, XML, WhatsApp, Audio, Imágenes.
    """
    update_stage(db, attachment.id, "extraction")
    
    file_path = Path(attachment.storage_path)
    
    if not file_path.exists():
        update_stage(db, attachment.id, "extraction", "failed", "File not found")
        return []
    
    mime = attachment.mime_type or ""
    ext = file_path.suffix.lower()
    rows = []
    
    try:
        # === ESTRUCTURADOS ===
        if "csv" in mime or ext == ".csv":
            rows = extract_csv(file_path)
            
        elif "spreadsheet" in mime or ext in [".xlsx", ".xls"]:
            rows = extract_excel(file_path)
            
        # === SEMI-ESTRUCTURADOS ===
        elif "pdf" in mime or ext == ".pdf":
            result = parse_pdf(file_path)
            if result.get("rows"):
                rows = result["rows"]
            elif result.get("text"):
                # Intentar extraer datos de factura
                invoice_data = detect_invoice_data(result["text"])
                if invoice_data:
                    rows = [invoice_data]
                else:
                    rows = [{"raw_text": result["text"]}]
                    
        elif "json" in mime or ext == ".json":
            result = parse_json(file_path)
            rows = result.get("rows", [])
            
        elif "xml" in mime or ext == ".xml":
            result = parse_xml(file_path)
            rows = result.get("rows", [])
            
        # === NO ESTRUCTURADOS ===
        elif "text/plain" in mime or ext == ".txt":
            text = extract_text(file_path)
            # Detectar si es export de WhatsApp
            if "[" in text[:100] and (":" in text[:200] or "-" in text[:200]):
                result = parse_whatsapp_export(file_path)
                if result.get("extracted_orders"):
                    rows = result["extracted_orders"]
                elif result.get("messages"):
                    rows = result["messages"]
                else:
                    rows = [{"raw_text": text}]
            else:
                # Texto plano normal
                wa_result = parse_whatsapp_text(text)
                if wa_result and wa_result[0].get("intent"):
                    rows = wa_result
                else:
                    rows = [{"raw_text": text}]
                    
        elif is_audio_file(file_path.name):
            if WHISPER_AVAILABLE:
                result = parse_voice_note(file_path)
                rows = [{
                    "transcription": result.get("text", ""),
                    "intent": result.get("intent"),
                    "extracted_order": result.get("extracted_order"),
                    "duration": result.get("duration"),
                }]
            else:
                update_stage(db, attachment.id, "extraction", "failed", "Whisper not installed")
                return []
                
        elif is_image_file(file_path.name):
            if EASYOCR_AVAILABLE or TESSERACT_AVAILABLE:
                result = parse_image(file_path)
                extracted = result.get("extracted_data", {})
                
                if extracted.get("items"):
                    rows = extracted["items"]
                else:
                    rows = [{
                        "image_type": result.get("image_type"),
                        "ocr_text": result.get("raw_ocr", {}).get("text", ""),
                        **extracted,
                    }]
            else:
                update_stage(db, attachment.id, "extraction", "failed", "No OCR engine available")
                return []
        else:
            update_stage(db, attachment.id, "extraction", "failed", f"Unsupported type: {mime}")
            return []
            
    except Exception as e:
        logger.error(f"Extraction error for {attachment.id}: {e}")
        update_stage(db, attachment.id, "extraction", "failed", str(e))
        return []
    
    # Crear StagingData para cada fila
    staging_records = []
    
    for row in rows:
        if not row:
            continue
            
        data_type = infer_data_type(row, attachment.doc_type or "")
        
        staging = StagingData(
            attachment_id=attachment.id,
            business_id=attachment.business_id,
            data_type=data_type,
            raw_data=row,
            status="pending",
        )
        
        db.add(staging)
        staging_records.append(staging)
    
    db.commit()
    
    return staging_records


def get_supported_formats() -> Dict[str, Any]:
    """
    Retorna formatos soportados y disponibilidad de parsers.
    """
    return {
        "structured": {
            "csv": True,
            "excel": OPENPYXL_AVAILABLE,
            "json": True,
            "xml": True,
        },
        "semi_structured": {
            "pdf_text": PYMUPDF_AVAILABLE,
            "pdf_tables": hasattr(__import__('sys'), 'modules') and 'pdfplumber' in __import__('sys').modules,
        },
        "unstructured": {
            "whatsapp": True,
            "audio": WHISPER_AVAILABLE,
            "image_ocr": EASYOCR_AVAILABLE or TESSERACT_AVAILABLE,
        },
    }
