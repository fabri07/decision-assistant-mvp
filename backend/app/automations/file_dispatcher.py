"""
File Dispatcher - Routes incoming files to the correct processor.
Excel POS files are routed to Claude by Excel when available.
"""
from typing import Dict, Any, List
from pathlib import Path
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class FileDispatcher(AutomationProcessor):
    """
    Dispatcher que clasifica archivos y los enruta al procesador correcto.
    """
    name = "file_dispatcher"

    # Mapeo extensión → procesador
    PROCESSOR_MAP = {
        # Facturas
        ".pdf": "invoice",
        # Hojas de cálculo
        ".xlsx": "spreadsheet",
        ".xls": "spreadsheet",
        ".csv": "pos_export",
        # JSON/XML
        ".json": "structured",
        ".xml": "structured",
        # Imágenes
        ".jpg": "image",
        ".jpeg": "image",
        ".png": "image",
        # Audio
        ".mp3": "audio",
        ".ogg": "audio",
        ".m4a": "audio",
        ".opus": "audio",
        # Texto
        ".txt": "text",
    }

    def classify(self, db, business_id, payload) -> str:
        filename = payload.get("filename", "")
        ext = Path(filename).suffix.lower()

        # Usar hint si está disponible
        hint = payload.get("doc_type_hint")
        if hint:
            return hint

        # Si es Excel y el hint dice POS, rutear a Claude by Excel
        if ext in (".xlsx", ".xls"):
            content_hint = str(payload.get("data", "")).lower()
            if any(w in content_hint for w in ["venta", "pos", "inventario", "stock"]):
                return "pos_excel"

        return self.PROCESSOR_MAP.get(ext, "unknown")

    def extract(self, db, business_id, payload, doc_type) -> Any:
        return {"doc_type": doc_type, "payload": payload}

    def analyze(self, db, business_id, extracted_data) -> Dict:
        return extracted_data

    def decide(self, db, business_id, analysis) -> List[Dict]:
        return []

    def process(self, db, business_id, payload) -> Dict:
        """Override para despachar al procesador correcto. Excel POS va a Claude by Excel."""
        doc_type = self.classify(db, business_id, payload)

        # Si es Excel POS, usar Claude by Excel
        if doc_type == "pos_excel":
            from app.automations.pos_export import PosExportProcessor
            processor = PosExportProcessor()
            file_path = payload.get("file_path") or payload.get("storage_path")
            if file_path:
                return processor.process_excel(db, business_id, file_path)
            # Si no hay file_path, caer a procesamiento normal de spreadsheet
            doc_type = "spreadsheet"

        processor = self._get_sub_processor(doc_type)

        if processor:
            return processor.process(db, business_id, payload)

        return {
            "processor": "file_dispatcher",
            "success": False,
            "error": f"No processor for doc_type: {doc_type}",
        }

    def _get_sub_processor(self, doc_type: str):
        from app.automations.service_invoice import ServiceInvoiceProcessor
        from app.automations.supplier_invoice import SupplierInvoiceProcessor
        from app.automations.finance_sheet import FinanceSheetProcessor
        from app.automations.pos_export import PosExportProcessor
        from app.automations.image_scan import ImageScanProcessor
        from app.automations.audio_note import AudioNoteProcessor
        from app.automations.whatsapp_text import WhatsAppProcessor

        mapping = {
            "invoice": ServiceInvoiceProcessor(),
            "supplier_invoice": SupplierInvoiceProcessor(),
            "spreadsheet": FinanceSheetProcessor(),
            "pos_export": PosExportProcessor(),
            "image": ImageScanProcessor(),
            "audio": AudioNoteProcessor(),
            "text": WhatsAppProcessor(),
        }
        return mapping.get(doc_type)
