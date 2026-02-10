"""
Web Scraper Processor - Monitoreo de precios de proveedores.
Compara precios, detecta oportunidades, alerta cambios.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor
from app.modelo import Product


class WebScraperProcessor(AutomationProcessor):
    name = "web_scraper"
    
    def classify(self, db, business_id, payload) -> str:
        return "price_monitoring"
    
    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)
        return {
            "provider_name": data.get("provider_name", ""),
            "provider_url": data.get("provider_url", ""),
            "products": data.get("products", []),
            # Cada producto: {name, old_price, new_price, category}
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        provider = extracted.get("provider_name")
        products = extracted.get("products", [])
        
        analysis = {
            "provider": provider,
            "total_products": len(products),
            "price_increases": [],
            "price_decreases": [],
            "new_products": [],
            "cheaper_alternatives": [],
        }
        
        for item in products:
            name = item.get("name", "")
            old_price = item.get("old_price")
            new_price = item.get("new_price")
            
            if old_price and new_price:
                try:
                    old_val = float(old_price)
                    new_val = float(new_price)
                    
                    if old_val > 0:
                        change = ((new_val - old_val) / old_val) * 100
                        
                        if change > 5:
                            analysis["price_increases"].append({
                                "product": name,
                                "old": old_val,
                                "new": new_val,
                                "change_pct": round(change, 1),
                            })
                        elif change < -5:
                            analysis["price_decreases"].append({
                                "product": name,
                                "old": old_val,
                                "new": new_val,
                                "change_pct": round(change, 1),
                            })
                except (ValueError, TypeError):
                    pass
            elif new_price and not old_price:
                analysis["new_products"].append({
                    "product": name,
                    "price": new_price,
                })
        
        # Comparar con compras actuales del negocio
        for item in products:
            name = item.get("name", "")
            new_price = item.get("new_price")
            
            if name and new_price:
                try:
                    price_val = float(new_price)
                    db_product = db.query(Product).filter(
                        Product.business_id == business_id,
                        Product.name.ilike(f"%{name[:15]}%"),
                    ).first()
                    
                    if db_product and db_product.unit_cost:
                        current_cost = float(db_product.unit_cost)
                        if price_val < current_cost * 0.9:  # 10% más barato
                            analysis["cheaper_alternatives"].append({
                                "product": name,
                                "current_cost": current_cost,
                                "alternative_price": price_val,
                                "savings_pct": round(((current_cost - price_val) / current_cost) * 100, 1),
                                "provider": provider,
                            })
                except (ValueError, TypeError):
                    pass
        
        return analysis
    
    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []
        provider = analysis.get("provider", "")
        
        # A57 - Price alert (increases)
        increases = analysis.get("price_increases", [])
        if increases:
            products_text = ", ".join(i["product"][:15] for i in increases[:3])
            decisions.append({
                "code": "A57_PRICE_ALERT",
                "type": "A",
                "priority": 2,
                "impact": "alto",
                "rule": f"Aumentos en {provider}: {products_text}",
                "diagnosis": f"{len(increases)} productos subieron de precio en {provider}",
            })
        
        # B67 - Switch to cheaper provider
        cheaper = analysis.get("cheaper_alternatives", [])
        if cheaper:
            best = cheaper[0]
            decisions.append({
                "code": "B67_SWITCH_TO_CHEAPER_PROVIDER",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": f"Alternativa más barata: {best['product']}",
                "diagnosis": f"{best['product']} disponible a ${best['alternative_price']:.0f} en {provider} (vs ${best['current_cost']:.0f} actual, -{best['savings_pct']}%)",
                "risk": "Seguir pagando más por el mismo producto",
                "benefit": f"Ahorro potencial del {best['savings_pct']}%",
                "option_1": {
                    "title": f"Comprar de {provider}",
                    "action": f"Hacer pedido a {provider} para probar",
                    "output": f"Ahorro ~{best['savings_pct']}%",
                },
                "option_2": {
                    "title": "Mantener proveedor actual",
                    "action": "Quedarse con el proveedor actual por confianza",
                    "output": "Mismo costo, misma calidad conocida",
                },
            })
        
        # Ofertas/oportunidades (bajaron de precio)
        decreases = analysis.get("price_decreases", [])
        if decreases:
            decisions.append({
                "code": "B68_BUNDLE_OPPORTUNITY",
                "type": "B",
                "priority": 4,
                "impact": "normal",
                "rule": f"{len(decreases)} productos bajaron en {provider}",
                "diagnosis": f"Hay {len(decreases)} productos con baja de precio en {provider}. Oportunidad de stockear.",
                "risk": "No aprovechar precios bajos",
                "benefit": "Comprar más barato y mejorar margen",
                "option_1": {
                    "title": "Aprovechar oferta",
                    "action": "Hacer pedido aprovechando precio bajo",
                    "output": "Mejor margen",
                },
                "option_2": {
                    "title": "No comprar",
                    "action": "Esperar a que se necesite",
                    "output": "Sin riesgo de sobrestock",
                },
            })
        
        return decisions
