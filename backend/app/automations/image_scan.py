"""
Image Scan Processor - OCR real de tickets, pizarras, listas de precios.
Usa EasyOCR o Tesseract para OCR real. Detecta discrepancias de precios.
"""
import logging
from pathlib import Path
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor
from app.models import Product

logger = logging.getLogger(__name__)


class ImageScanProcessor(AutomationProcessor):
    name = "image_scan"

    def classify(self, db, business_id, payload) -> str:
        data = payload.get("data", payload)
        text = str(data).lower()

        if any(w in text for w in ["ticket", "factura", "recibo"]):
            return "ticket"
        if any(w in text for w in ["precio", "lista", "tarifa"]):
            return "price_list"
        if any(w in text for w in ["pizarra", "menu", "menú"]):
            return "menu_board"
        return "general_image"

    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)

        # Si ya viene con OCR procesado, usar esos datos
        if data.get("ocr_text") or data.get("items"):
            return {
                "image_type": doc_type,
                "ocr_text": data.get("ocr_text", data.get("text", "")),
                "items": data.get("items", []),
                "prices": data.get("prices", []),
                "source": "pre_processed",
            }

        # Intentar OCR real desde archivo
        file_path = data.get("file_path") or data.get("storage_path")
        if file_path:
            ocr_result = self._perform_ocr(file_path, doc_type)
            return {
                "image_type": ocr_result.get("image_type", doc_type),
                "ocr_text": ocr_result.get("text", ""),
                "items": ocr_result.get("items", []),
                "prices": ocr_result.get("prices", []),
                "confidence": ocr_result.get("confidence", 0),
                "source": ocr_result.get("source", "unknown"),
                "raw_lines": ocr_result.get("lines", []),
            }

        return {
            "image_type": doc_type,
            "ocr_text": "",
            "items": [],
            "prices": [],
            "source": "no_image",
        }

    def _perform_ocr(self, file_path: str, doc_type: str) -> Dict:
        """Realiza OCR real usando EasyOCR o Tesseract."""
        path = Path(file_path)
        if not path.exists():
            return {"text": "", "error": "File not found", "source": "error"}

        try:
            from app.etl.parsers.image_parser import (
                parse_image,
                EASYOCR_AVAILABLE,
                TESSERACT_AVAILABLE,
            )

            if not EASYOCR_AVAILABLE and not TESSERACT_AVAILABLE:
                logger.warning("No OCR engine available")
                return {"text": "", "error": "No OCR engine available", "source": "none"}

            # Mapear doc_type a image_type del parser
            type_map = {
                "ticket": "ticket",
                "price_list": "pricelist",
                "menu_board": "pricelist",
                "general_image": "auto",
            }
            image_type = type_map.get(doc_type, "auto")

            result = parse_image(path, image_type=image_type)
            ocr = result.get("raw_ocr", {})
            extracted = result.get("extracted_data", {})

            items = []
            if extracted.get("items"):
                items = [
                    {
                        "product": item.get("description") or item.get("product", ""),
                        "name": item.get("description") or item.get("product", ""),
                        "price": item.get("price"),
                        "precio": item.get("price"),
                        "quantity": item.get("quantity"),
                    }
                    for item in extracted["items"]
                ]

            return {
                "text": ocr.get("text", ""),
                "lines": ocr.get("lines", []),
                "confidence": ocr.get("confidence", 0),
                "image_type": result.get("image_type", doc_type),
                "items": items,
                "total": extracted.get("total"),
                "date": extracted.get("date"),
                "source": "easyocr" if EASYOCR_AVAILABLE else "tesseract",
            }

        except Exception as e:
            logger.error(f"OCR processing error: {e}")
            return {"text": "", "error": str(e), "source": "error"}

    def analyze(self, db, business_id, extracted) -> Dict:
        items = extracted.get("items", [])

        analysis = {
            "image_type": extracted.get("image_type"),
            "item_count": len(items),
            "ocr_source": extracted.get("source", "unknown"),
            "ocr_confidence": extracted.get("confidence", 0),
            "price_mismatches": [],
            "quality_issues": [],
        }

        # Comparar precios con DB
        for item in items:
            name = item.get("product") or item.get("name") or item.get("item", "")
            price = item.get("price") or item.get("precio")

            if not name or not price:
                continue

            try:
                price_val = float(str(price).replace("$", "").replace(".", "").replace(",", "."))
            except (ValueError, TypeError):
                continue

            db_product = db.query(Product).filter(
                Product.business_id == business_id,
                Product.name.ilike(f"%{name[:15]}%"),
            ).first()

            if db_product and db_product.unit_price:
                db_price = float(db_product.unit_price)
                if abs(price_val - db_price) > db_price * 0.05:
                    analysis["price_mismatches"].append({
                        "product": name,
                        "displayed_price": price_val,
                        "system_price": db_price,
                        "diff_pct": round(((price_val - db_price) / db_price) * 100, 1),
                    })

        # Calidad del OCR
        ocr_text = extracted.get("ocr_text", "")
        if len(ocr_text) < 10 and items:
            analysis["quality_issues"].append("low_ocr_quality")

        confidence = extracted.get("confidence", 0)
        if confidence and confidence < 0.5:
            analysis["quality_issues"].append("low_confidence")

        return analysis

    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []

        # B64 - Corregir discrepancia de precios
        mismatches = analysis.get("price_mismatches", [])
        if mismatches:
            products = ", ".join(m["product"][:15] for m in mismatches[:3])
            decisions.append({
                "code": "B64_CORRECT_PRICE_MISMATCH",
                "type": "B",
                "priority": 2,
                "impact": "alto",
                "rule": f"Precio exhibido != precio sistema: {products}",
                "diagnosis": f"{len(mismatches)} productos con precio incorrecto en exhibición",
                "risk": "Cobrar de menos = pérdida. Cobrar de más = reclamos.",
                "benefit": "Precios consistentes en todos los canales",
                "option_1": {
                    "title": "Actualizar precios exhibidos",
                    "action": "Corregir la pizarra/cartel con precios del sistema",
                    "output": "Precios consistentes",
                },
                "option_2": {
                    "title": "Actualizar precios en sistema",
                    "action": "Si los precios exhibidos son correctos, actualizar sistema",
                    "output": "Sistema al día",
                },
            })

        # B65 - Mejorar orden visual
        if analysis.get("image_type") == "menu_board":
            decisions.append({
                "code": "B65_IMPROVE_VISUAL_ORDER",
                "type": "B",
                "priority": 4,
                "impact": "normal",
                "rule": "Menú/pizarra detectado",
                "diagnosis": "Se detectó menú/pizarra. Los precios están actualizados y legibles?",
                "risk": "Información desactualizada confunde clientes",
                "benefit": "Mejor experiencia del cliente",
                "option_1": {
                    "title": "Revisar y actualizar",
                    "action": "Verificar todos los precios y legibilidad",
                    "output": "Pizarra actualizada",
                },
                "option_2": {
                    "title": "Dejar como está",
                    "action": "No hacer cambios",
                    "output": "Posible confusión",
                },
            })

        return decisions
