"""
Image Scan Processor - OCR de tickets, pizarras, listas de precios.
Detecta discrepancias de precios y desorden visual.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor
from app.models import Product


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
        return {
            "image_type": doc_type,
            "ocr_text": data.get("ocr_text", data.get("text", "")),
            "items": data.get("items", []),
            "prices": data.get("prices", []),
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        items = extracted.get("items", [])
        
        analysis = {
            "image_type": extracted.get("image_type"),
            "item_count": len(items),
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
                if abs(price_val - db_price) > db_price * 0.05:  # >5% diferencia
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
                "rule": f"Precio exhibido ≠ precio sistema: {products}",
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
                "diagnosis": "Se detectó menú/pizarra. ¿Los precios están actualizados y legibles?",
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
