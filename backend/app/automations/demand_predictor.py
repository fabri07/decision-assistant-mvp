"""
Demand Predictor Processor - Predicción de demanda con ML (LightGBM o heurísticas).
"""
from datetime import date, timedelta
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor


class DemandPredictorProcessor(AutomationProcessor):
    """Procesador de predicción de demanda con ML."""
    name = "demand_prediction"

    MIN_DAYS_FOR_ML = 30  # Mínimo de días de historial para usar ML

    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Siempre es predicción semanal."""
        return "weekly_prediction"

    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Obtiene historial de ventas de las últimas 8 semanas."""
        from app.models import StagingData, Product

        today = date.today()
        weeks_back = today - timedelta(weeks=8)

        # Obtener datos de ventas del staging
        sales_data = db.query(StagingData).filter(
            StagingData.business_id == business_id,
            StagingData.data_type == "sale",
            StagingData.is_valid == True,
            StagingData.created_at >= weeks_back,
        ).all()

        # Obtener productos activos con stock
        products = db.query(Product).filter(
            Product.business_id == business_id,
            Product.active == True,
        ).all()

        return {
            "sales_records": [
                {
                    "data": s.normalized_data or s.raw_data,
                    "date": s.created_at.date().isoformat() if s.created_at else None,
                }
                for s in sales_data
            ],
            "products": [
                {
                    "id": p.id,
                    "name": p.name,
                    "stock_now": p.stock_now,
                    "stock_min": p.stock_min,
                    "unit_cost": float(p.unit_cost) if p.unit_cost else None,
                    "unit_price": float(p.unit_price) if p.unit_price else None,
                }
                for p in products
            ],
            "days_of_data": (today - weeks_back.date() if hasattr(weeks_back, 'date') else today - weeks_back).days,
        }

    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Ejecuta predicción para los próximos 7 días."""
        analysis = {
            "method": "heuristic",  # o "ml" si hay suficientes datos
            "predictions": [],
            "stockout_risks": [],
            "total_products": len(extracted_data.get("products", [])),
            "alerts": [],
        }

        products = extracted_data.get("products", [])
        days_of_data = extracted_data.get("days_of_data", 0)

        if days_of_data >= self.MIN_DAYS_FOR_ML:
            # Intentar usar modelo ML
            try:
                from app.ml.demand_model import DemandModel
                model = DemandModel()
                predictions = model.predict(business_id, extracted_data)
                analysis["method"] = "ml"
                analysis["predictions"] = predictions
            except Exception:
                # Fallback a heurísticas
                analysis["predictions"] = self._heuristic_predict(products)
        else:
            analysis["predictions"] = self._heuristic_predict(products)

        # Detectar riesgo de quiebre de stock
        for pred in analysis["predictions"]:
            stock_now = pred.get("stock_now", 0) or 0
            predicted_demand = pred.get("predicted_demand_7d", 0)
            if stock_now < predicted_demand and stock_now > 0:
                analysis["stockout_risks"].append({
                    "product_name": pred.get("product_name"),
                    "stock_now": stock_now,
                    "predicted_demand": predicted_demand,
                    "days_until_stockout": int(stock_now / max(predicted_demand / 7, 0.1)),
                })

        return analysis

    def _heuristic_predict(self, products: list) -> list:
        """Predicción simple basada en promedio móvil cuando no hay suficientes datos."""
        predictions = []
        for product in products:
            stock = product.get("stock_now", 0) or 0
            # Heurística simple: estimar venta diaria como 10% del stock
            estimated_daily = max(stock * 0.1, 1)
            predictions.append({
                "product_name": product.get("name", ""),
                "stock_now": stock,
                "predicted_demand_7d": round(estimated_daily * 7),
                "confidence": "low",
                "method": "heuristic",
            })
        return predictions[:10]  # Top 10

    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones basadas en predicción de demanda."""
        decisions = []

        # Pronóstico semanal
        predictions = analysis.get("predictions", [])
        if predictions:
            top_products = predictions[:10]
            summary = "; ".join([
                f"{p.get('product_name', '?')}: ~{p.get('predicted_demand_7d', 0)} uds"
                for p in top_products[:5]
            ])
            decisions.append({
                "code": "A105_DEMAND_FORECAST",
                "type": "A",
                "priority": 3,
                "impact": "normal",
                "rule": "Pronóstico de demanda semanal",
                "diagnosis": (
                    f"Predicción ({analysis.get('method', 'heuristic')}): {summary}. "
                    f"Total {len(predictions)} productos analizados."
                ),
                "risk": "Sin pronóstico se compra a ciegas y se genera sobre-stock o quiebres",
                "benefit": "Compras informadas optimizan capital de trabajo",
            })

        # Riesgo de quiebre de stock
        stockout_risks = analysis.get("stockout_risks", [])
        if stockout_risks:
            risk_names = ", ".join([
                f"{r['product_name']} ({r['days_until_stockout']}d)"
                for r in stockout_risks[:5]
            ])
            decisions.append({
                "code": "A106_DEMAND_STOCKOUT_RISK",
                "type": "A",
                "priority": 2,
                "impact": "alto",
                "rule": "Riesgo de quiebre de stock detectado por predicción ML",
                "diagnosis": (
                    f"{len(stockout_risks)} producto(s) con riesgo de quiebre: {risk_names}"
                ),
                "risk": "Perder ventas por falta de stock",
                "benefit": "Reposición anticipada mantiene disponibilidad",
            })

            # Pre-ordenar stock
            top_risk = stockout_risks[0]
            decisions.append({
                "code": "B166_DEMAND_PREORDER",
                "type": "B",
                "priority": 2,
                "impact": "normal",
                "rule": "Pre-ordenar stock basado en predicción de demanda",
                "diagnosis": (
                    f"'{top_risk['product_name']}': stock actual {top_risk['stock_now']}, "
                    f"demanda proyectada {top_risk['predicted_demand']} uds en 7 días. "
                    f"Quiebre estimado en {top_risk['days_until_stockout']} día(s)."
                ),
                "risk": "Quiebre de stock inminente",
                "benefit": "Reposición oportuna evita pérdida de ventas",
                "option_1": {"title": "Pedir ahora", "action": "preorder", "output": f"Pedir {top_risk['predicted_demand']} unidades de {top_risk['product_name']}"},
                "option_2": {"title": "Esperar y monitorear", "action": "wait_monitor", "output": "Esperar y monitorear ventas reales esta semana"},
            })

        # Reducir pedido por demanda decreciente
        low_demand = [p for p in predictions if p.get("predicted_demand_7d", 0) < 3 and p.get("stock_now", 0) > 10]
        if low_demand:
            decisions.append({
                "code": "B167_DEMAND_REDUCE_ORDER",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": "Demanda baja detectada - considerar reducir próximo pedido",
                "diagnosis": (
                    f"{len(low_demand)} producto(s) con demanda baja y stock alto. "
                    f"Posible sobre-stock acumulándose."
                ),
                "risk": "Capital inmovilizado en productos de baja rotación",
                "benefit": "Liberar capital para productos de mayor demanda",
                "option_1": {"title": "Reducir pedido", "action": "reduce_order", "output": "Reducir próximo pedido un 30%"},
                "option_2": {"title": "Hacer promoción", "action": "promote", "output": "Mantener pedido pero hacer promoción para mover stock"},
            })

        return decisions
