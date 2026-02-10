"""
POS Export Processor - CSV de ventas/stock desde punto de venta.
Detecta productos top/muertos, horas pico, rotación.
"""
from typing import Dict, Any, List
from collections import Counter
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor
from app.modelo import Product


class PosExportProcessor(AutomationProcessor):
    name = "pos_export"
    
    def classify(self, db, business_id, payload) -> str:
        data = payload.get("data", payload)
        text = str(data).lower()
        if any(w in text for w in ["stock", "inventario", "existencia"]):
            return "stock"
        return "ventas"
    
    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)
        rows = data.get("rows", [])
        
        return {
            "doc_type": doc_type,
            "row_count": len(rows),
            "rows": rows,
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        rows = extracted.get("rows", [])
        
        product_sales = Counter()
        product_revenue = Counter()
        hour_sales = Counter()
        
        for row in rows:
            product = row.get("producto") or row.get("product") or row.get("item", "")
            qty = float(row.get("cantidad") or row.get("quantity") or row.get("qty") or 1)
            total = float(row.get("total") or row.get("monto") or row.get("amount") or 0)
            hora = row.get("hora") or row.get("hour")
            
            if product:
                product_sales[product] += qty
                product_revenue[product] += total
            if hora:
                try:
                    hour_sales[int(str(hora).split(":")[0])] += 1
                except (ValueError, IndexError):
                    pass
        
        # Top y bottom productos
        top_products = product_sales.most_common(10)
        slow_products = product_sales.most_common()[-10:] if len(product_sales) > 10 else []
        
        # Horas pico
        peak_hours = hour_sales.most_common(3)
        
        # Comparar con DB
        dead_products = []
        db_products = db.query(Product).filter(
            Product.business_id == business_id,
            Product.active == True,
        ).all()
        
        sold_names = set(product_sales.keys())
        for p in db_products:
            if p.name not in sold_names and p.stock_now and p.stock_now > 0:
                dead_products.append({
                    "name": p.name,
                    "stock": p.stock_now,
                    "last_sale": p.last_sale.isoformat() if p.last_sale else None,
                })
        
        return {
            "total_rows": len(rows),
            "unique_products": len(product_sales),
            "top_products": [{"product": p, "qty": q} for p, q in top_products],
            "slow_products": [{"product": p, "qty": q} for p, q in slow_products],
            "dead_products": dead_products[:5],
            "peak_hours": [{"hour": h, "sales": s} for h, s in peak_hours],
            "total_revenue": sum(product_revenue.values()),
        }
    
    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []
        
        # A53 - Productos lentos
        dead = analysis.get("dead_products", [])
        if dead:
            names = ", ".join(d["name"][:15] for d in dead[:3])
            decisions.append({
                "code": "A53_DETECT_SLOW_PRODUCTS",
                "type": "A",
                "priority": 3,
                "impact": "normal",
                "rule": f"{len(dead)} productos sin venta con stock",
                "diagnosis": f"Productos sin movimiento: {names}. Ocupan capital y espacio.",
            })
        
        # B59 - Stockear más de los rápidos
        top = analysis.get("top_products", [])
        if top:
            top_name = top[0]["product"]
            decisions.append({
                "code": "B59_INCREASE_STOCK_FAST",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": f"Producto top: {top_name}",
                "diagnosis": f"{top_name} es tu producto más vendido. Asegurar stock.",
                "risk": "Quedarse sin stock del más vendido",
                "benefit": "Maximizar ventas del producto estrella",
                "option_1": {
                    "title": f"Aumentar stock de {top_name[:20]}",
                    "action": "Comprar 20% más en próximo pedido",
                    "output": "Menos quiebres de stock",
                },
                "option_2": {
                    "title": "Mantener nivel actual",
                    "action": "Seguir con mismo pedido",
                    "output": "Riesgo de faltante",
                },
            })
        
        # B60 - Sacar no rentables
        slow = analysis.get("slow_products", [])
        if slow and dead:
            decisions.append({
                "code": "B60_REMOVE_UNPROFITABLE",
                "type": "B",
                "priority": 4,
                "impact": "normal",
                "rule": f"{len(dead)} productos muertos detectados",
                "diagnosis": "Hay productos que ocupan espacio sin generar ventas",
                "risk": "Capital inmovilizado en productos que no rotan",
                "benefit": "Liberar capital y espacio para productos rentables",
                "option_1": {
                    "title": "Liquidar productos muertos",
                    "action": "Oferta del 30-50% para mover stock",
                    "output": "Recuperar parte del capital",
                },
                "option_2": {
                    "title": "Dejar de reponer",
                    "action": "No comprar más, vender lo que queda a precio normal",
                    "output": "Salida gradual",
                },
            })
        
        return decisions
