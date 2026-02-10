"""
PDF Parser - Extrae texto y tablas de PDFs.
Usa PyMuPDF (fitz) para texto, pdfplumber para tablas.
"""
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Intentar imports
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logger.warning("PyMuPDF not installed. PDF text extraction disabled.")

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    logger.warning("pdfplumber not installed. PDF table extraction disabled.")


def extract_pdf_text(file_path: Path) -> str:
    """
    Extrae texto de un PDF.
    """
    if not PYMUPDF_AVAILABLE:
        return ""
    
    text_parts = []
    
    try:
        doc = fitz.open(str(file_path))
        for page in doc:
            text_parts.append(page.get_text())
        doc.close()
    except Exception as e:
        logger.error(f"Error extracting PDF text: {e}")
    
    return "\n".join(text_parts)


def extract_pdf_tables(file_path: Path) -> List[List[Dict[str, Any]]]:
    """
    Extrae tablas de un PDF.
    Retorna lista de tablas, cada tabla es lista de filas (dicts).
    """
    if not PDFPLUMBER_AVAILABLE:
        return []
    
    tables = []
    
    try:
        with pdfplumber.open(str(file_path)) as pdf:
            for page in pdf.pages:
                page_tables = page.extract_tables()
                for table in page_tables:
                    if table and len(table) > 1:
                        # Primera fila = headers
                        headers = [str(h).strip().lower().replace(" ", "_") if h else f"col_{i}" 
                                   for i, h in enumerate(table[0])]
                        
                        rows = []
                        for row in table[1:]:
                            if any(cell for cell in row):
                                row_dict = {}
                                for i, cell in enumerate(row):
                                    if i < len(headers):
                                        row_dict[headers[i]] = str(cell).strip() if cell else None
                                rows.append(row_dict)
                        
                        if rows:
                            tables.append(rows)
    except Exception as e:
        logger.error(f"Error extracting PDF tables: {e}")
    
    return tables


def parse_pdf(file_path: Path) -> Dict[str, Any]:
    """
    Parser principal de PDF.
    Extrae texto y tablas.
    """
    result = {
        "text": "",
        "tables": [],
        "rows": [],
        "metadata": {},
    }
    
    # Extraer texto
    result["text"] = extract_pdf_text(file_path)
    
    # Extraer tablas
    tables = extract_pdf_tables(file_path)
    result["tables"] = tables
    
    # Aplanar tablas a rows para StagingData
    for table in tables:
        result["rows"].extend(table)
    
    # Metadata
    if PYMUPDF_AVAILABLE:
        try:
            doc = fitz.open(str(file_path))
            result["metadata"] = {
                "page_count": doc.page_count,
                "title": doc.metadata.get("title"),
                "author": doc.metadata.get("author"),
            }
            doc.close()
        except Exception:
            pass
    
    return result


def detect_invoice_data(text: str) -> Dict[str, Any]:
    """
    Intenta detectar datos de factura desde texto de PDF.
    """
    import re
    
    data = {}
    
    # CUIT/CUIL
    cuit_match = re.search(r"CUIT[:\s]*(\d{2}-?\d{8}-?\d{1})", text, re.IGNORECASE)
    if cuit_match:
        data["cuit"] = cuit_match.group(1).replace("-", "")
    
    # Número de factura
    factura_match = re.search(r"(?:Factura|Comprobante|Nro)[:\s]*([A-Z]?\s*\d{4,}-\d{8,})", text, re.IGNORECASE)
    if factura_match:
        data["factura_nro"] = factura_match.group(1)
    
    # Total
    total_match = re.search(r"(?:TOTAL|Importe)[:\s]*\$?\s*([\d.,]+)", text, re.IGNORECASE)
    if total_match:
        total_str = total_match.group(1).replace(".", "").replace(",", ".")
        try:
            data["total"] = float(total_str)
        except ValueError:
            pass
    
    # Fecha
    fecha_match = re.search(r"(?:Fecha)[:\s]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", text, re.IGNORECASE)
    if fecha_match:
        data["fecha"] = fecha_match.group(1)
    
    return data
