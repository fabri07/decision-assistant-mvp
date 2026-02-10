"""
Supplier Invoice Processor - Facturas de proveedores/compras.
Detecta aumentos, compara proveedores, calcula márgenes.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor
from app.modelo import Product


class SupplierInvoiceProcessor(AutomationProcessor):
    name = "supplier_invoice"
    
    def classify(self, db, business_id, payload) -> str:
        return "compra"
    
    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)
        return {
            "provider": data.get("proveedor") or data.get("provider", ""),
            "products": data.get("products", data.get("items", [])),
            "total": data.get("total"),
            "shipping_cost": data.get("envio") or data.get("shipping", 0),
            "date": data.get("fecha") or data.get("date"),
            "raw": data,
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        products = extracted.get("products", [])
        shipping = float(extracted.get("shipping_cost", 0) or 0)
        
        analysis = {
            "provider": extracted.get("provider"),
            "product_count": len(products),
            "shipping_cost": shipping,
            "price_changes": [],
            "margin_alerts": [],
            "slow_repurchases": [],
        }
        
        for item in products:
            name = item.get("product") or item.get("nombre") or item.get("description", "")
            cost = float(item.get("price") or item.get("precio") or item.get("costo") or 0)
            qty = float(item.get("quantity") or item.get("cantidad") or 1)
            
            if not name or not cost:
                continue
            
            # Agregar costo de envío prorrateado
            if shipping > 0 and len(products) > 0:
                cost_with_shipping = cost + (shipping / len(products) / max(qty, 1))
            else:
                cost_with_shipping = cost
            
            # Buscar producto en DB
            db_product = db.query(Product).filter(
                Product.business_id == business_id,
                Product.name.ilike(f"%{name[:20]}%"),
            ).first()
            
            if db_product and db_product.unit_cost:
                old_cost = float(db_product.unit_cost)
                if old_cost > 0:
                    change_pct = ((cost_with_shipping - old_cost) / old_cost) * 100
                    
                    if abs(change_pct) > 5:
                        analysis["price_changes"].append({
                            "product": name,
                            "old_cost": old_cost,
                            "new_cost": cost_with_shipping,
                            "change_pct": round(change_pct, 1),
                        })
                    
                    # Margen
                    if db_product.unit_price:
                        sell_price = float(db_product.unit_price)
                        new_margin = ((sell_price - cost_with_shipping) / sell_price) * 100
                        if new_margin < 20:
                            analysis["margin_alerts"].append({
                                "product": name,
                                "margin_pct": round(new_margin, 1),
                                "cost": cost_with_shipping,
                                "price": sell_price,
                            })
        
        return analysis
    
    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []
        
        # B53 - Ajustar precio tras aumento
        for change in analysis.get("price_changes", []):
            if change["change_pct"] > 10:
                decisions.append({
                    "code": "B53_ADJUST_PRICE_AFTER_COST",
                    "type": "B",
                    "priority": 2,
                    "impact": "alto",
                    "rule": f"{change['product']}: costo subió {change['change_pct']}%",
                    "diagnosis": f"{change['product']} subió de ${change['old_cost']:.0f} a ${change['new_cost']:.0f} ({change['change_pct']}%)",
                    "risk": "Tu margen se reduce si no trasladás el aumento",
                    "benefit": "Mantener margen sano",
                    "option_1": {
                        "title": "Trasladar aumento a precio",
                        "action": f"Subir precio de venta para mantener margen",
                        "output": "Margen protegido",
                    },
                    "option_2": {
                        "title": "Absorber aumento",
                        "action": "No subir precio, absorber pérdida de margen",
                        "output": f"Margen baja ~{change['change_pct']}%",
                    },
                })
                break  # Una decisión global de precios
        
        # A51 - Erosión de margen
        if analysis.get("margin_alerts"):
            products_low = ", ".join(a["product"][:20] for a in analysis["margin_alerts"][:3])
            decisions.append({
                "code": "A51_DETECT_MARGIN_EROSION",
                "type": "A",
                "priority": 2,
                "impact": "alto",
                "rule": f"Margen bajo en: {products_low}",
                "diagnosis": f"{len(analysis['margin_alerts'])} productos con margen <20%",
            })
        
        # A60 - Shipping cost absorption
        if analysis.get("shipping_cost", 0) > 0:
            decisions.append({
                "code": "A60_DETECT_SHIPPING_ABSORPTION",
                "type": "A",
                "priority": 3,
                "impact": "normal",
                "rule": f"Costo de envío: ${analysis['shipping_cost']}",
                "diagnosis": f"El envío de ${analysis['shipping_cost']:.0f} no está trasladado al producto",
            })
        
        return decisions
