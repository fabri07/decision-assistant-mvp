"""
Competition Analyzer Processor - Compara precios con competidores.
"""
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class CompetitionAnalyzerProcessor(AutomationProcessor):
    """Procesador de análisis de competencia y comparación de precios."""
    name = "competitor_prices"

    MUCH_HIGHER_THRESHOLD = 0.20  # 20% más caro que competidor

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Siempre es comparación de precios."""
        return "price_comparison"

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Extrae precios del competidor y busca nuestros precios."""
        from app.models import CompetitorPrice, Product

        competitor_name = payload.get("competitor_name", "")
        products_data = payload.get("products", [])

        comparisons = []
        for item in products_data:
            product_name = item.get("product_name", "")
            competitor_price = item.get("price", 0.0)

            # Buscar nuestro precio
            our_product = db.query(Product).filter(
                Product.business_id == business_id,
                Product.name.ilike(f"%{product_name}%"),
                Product.active == True,
            ).first()

            our_price = float(our_product.unit_price) if our_product and our_product.unit_price else None

            # Guardar en tabla de competencia
            cp = CompetitorPrice(
                business_id=business_id,
                competitor_name=competitor_name,
                product_name=product_name,
                price=competitor_price,
                our_price=our_price,
                source=payload.get("source", "n8n"),
            )
            db.add(cp)

            comparisons.append({
                "product_name": product_name,
                "competitor_price": competitor_price,
                "our_price": our_price,
                "competitor_name": competitor_name,
            })

        db.flush()
        return comparisons

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Calcula diferencias, identifica oportunidades y amenazas."""
        analysis = {
            "total_products": len(extracted_data),
            "we_are_cheaper": [],
            "we_are_similar": [],
            "we_are_more_expensive": [],
            "much_more_expensive": [],
            "no_our_price": [],
            "competitor_name": "",
            "alerts": [],
        }

        for item in extracted_data:
            our_price = item.get("our_price")
            comp_price = item.get("competitor_price", 0)
            analysis["competitor_name"] = item.get("competitor_name", "")

            if our_price is None:
                analysis["no_our_price"].append(item)
                continue

            if comp_price <= 0:
                continue

            diff_pct = (our_price - comp_price) / comp_price

            item["diff_pct"] = diff_pct
            item["diff_abs"] = our_price - comp_price

            if diff_pct > self.MUCH_HIGHER_THRESHOLD:
                analysis["much_more_expensive"].append(item)
            elif diff_pct > 0.05:
                analysis["we_are_more_expensive"].append(item)
            elif diff_pct < -0.05:
                analysis["we_are_cheaper"].append(item)
            else:
                analysis["we_are_similar"].append(item)

        if analysis["much_more_expensive"]:
            names = ", ".join([p["product_name"] for p in analysis["much_more_expensive"][:3]])
            analysis["alerts"].append(f"Somos >20% más caros en: {names}")

        return analysis

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones basadas en comparación de precios."""
        decisions = []
        competitor = analysis.get("competitor_name", "competidor")

        # Resumen comparativo
        decisions.append({
            "code": "A103_COMPETITION_SUMMARY",
            "type": "A",
            "priority": 3,
            "impact": "normal",
            "rule": "Resumen comparativo de precios vs competencia",
            "diagnosis": (
                f"Comparación con {competitor}: "
                f"{len(analysis.get('we_are_cheaper', []))} productos más baratos, "
                f"{len(analysis.get('we_are_similar', []))} similares, "
                f"{len(analysis.get('we_are_more_expensive', []))} más caros, "
                f"{len(analysis.get('much_more_expensive', []))} mucho más caros (>20%)."
            ),
            "risk": "Perder clientes por precios no competitivos",
            "benefit": "Información para tomar decisiones de pricing informadas",
        })

        # Alerta: mucho más caros
        much_higher = analysis.get("much_more_expensive", [])
        if much_higher:
            names = ", ".join([f"{p['product_name']} (+{p.get('diff_pct', 0)*100:.0f}%)" for p in much_higher[:5]])
            decisions.append({
                "code": "A104_COMPETITION_MUCH_HIGHER",
                "type": "A",
                "priority": 2,
                "impact": "alto",
                "rule": "Precios significativamente más altos que competencia (>20%)",
                "diagnosis": (
                    f"{len(much_higher)} producto(s) son >20% más caros que {competitor}: {names}"
                ),
                "risk": "Clientes migran a competencia por diferencia de precio",
                "benefit": "Ajuste de precios puede recuperar competitividad",
            })

        # Ajustar precio
        expensive = analysis.get("we_are_more_expensive", []) + much_higher
        if expensive:
            top_item = expensive[0]
            decisions.append({
                "code": "B164_COMPETITION_ADJUST_PRICE",
                "type": "B",
                "priority": 2,
                "impact": "normal",
                "rule": "Ajustar precio para ser competitivo",
                "diagnosis": (
                    f"'{top_item['product_name']}': nuestro ${top_item.get('our_price', 0):.2f} "
                    f"vs {competitor} ${top_item.get('competitor_price', 0):.2f} "
                    f"(+{top_item.get('diff_pct', 0)*100:.0f}%)"
                ),
                "risk": "Seguir perdiendo ventas por precio",
                "benefit": "Precio competitivo aumenta volumen de ventas",
                "option_1": {"title": "Igualar precio", "action": "match_price", "output": f"Igualar precio del competidor"},
                "option_2": {"title": "Bajar un 10%", "action": "reduce_10pct", "output": "Bajar un 10% pero no igualar completamente"},
            })

        # Diferenciarse
        if expensive:
            decisions.append({
                "code": "B165_COMPETITION_DIFFERENTIATE",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": "Diferenciarse en vez de competir solo por precio",
                "diagnosis": (
                    f"{len(expensive)} producto(s) más caros que {competitor}. "
                    f"Alternativa: agregar valor en vez de bajar precio."
                ),
                "risk": "Bajar precio sin estrategia reduce margen sin garantizar más ventas",
                "benefit": "Diferenciación genera fidelización y mayor margen",
                "option_1": {"title": "Agregar valor", "action": "add_value", "output": "Agregar valor (envío gratis, combo, garantía)"},
                "option_2": {"title": "Mejorar presentación", "action": "improve_presentation", "output": "Mejorar presentación/packaging del producto"},
            })

        return decisions
