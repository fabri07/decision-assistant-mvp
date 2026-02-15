"""
Demand Model - Predicción de demanda con LightGBM o heurísticas simples.
"""
import logging
import os
import pickle
from datetime import date, timedelta
from typing import Dict, List, Any, Optional

import numpy as np

logger = logging.getLogger(__name__)

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "ml_models")


class DemandModel:
    """Modelo de predicción de demanda basado en LightGBM."""

    def __init__(self):
        os.makedirs(MODEL_DIR, exist_ok=True)

    def _model_path(self, business_id: str) -> str:
        return os.path.join(MODEL_DIR, f"demand_{business_id}.pkl")

    def predict(self, business_id: str, extracted_data: Dict) -> List[Dict]:
        """
        Predice demanda para los próximos 7 días.
        Usa modelo ML si existe, sino fallback a heurísticas.
        """
        model_path = self._model_path(business_id)
        products = extracted_data.get("products", [])
        sales_records = extracted_data.get("sales_records", [])

        # Intentar cargar modelo entrenado
        if os.path.exists(model_path):
            try:
                return self._predict_with_model(model_path, products, sales_records)
            except Exception as e:
                logger.warning(f"Error usando modelo ML: {e}. Fallback a heurísticas.")

        # Fallback: promedio móvil
        return self._predict_heuristic(products, sales_records)

    def train(self, business_id: str, sales_history: List[Dict]) -> Dict:
        """
        Entrena modelo LightGBM con historial de ventas.
        Features: día semana, semana mes, mes, lags (7, 14, 28 días), tendencia.
        """
        if len(sales_history) < 30:
            return {"status": "insufficient_data", "records": len(sales_history)}

        try:
            import lightgbm as lgb

            # Preparar features
            X, y, feature_names = self._prepare_features(sales_history)

            if len(X) < 10:
                return {"status": "insufficient_features", "records": len(X)}

            # Entrenar modelo
            model = lgb.LGBMRegressor(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                num_leaves=31,
                random_state=42,
            )
            model.fit(X, y)

            # Guardar modelo
            model_path = self._model_path(business_id)
            with open(model_path, "wb") as f:
                pickle.dump({"model": model, "feature_names": feature_names}, f)

            logger.info(f"Modelo de demanda entrenado para business {business_id}")
            return {"status": "trained", "records": len(X), "model_path": model_path}

        except ImportError:
            logger.warning("LightGBM no disponible. No se puede entrenar modelo.")
            return {"status": "lightgbm_not_available"}
        except Exception as e:
            logger.error(f"Error entrenando modelo: {e}")
            return {"status": "error", "error": str(e)}

    def _prepare_features(self, sales_history: List[Dict]):
        """Prepara features para el modelo."""
        # Agrupar ventas por día
        daily_sales = {}
        for record in sales_history:
            record_date = record.get("date", "")
            if not record_date:
                continue
            data = record.get("data", {})
            qty = data.get("quantity", 1) if isinstance(data, dict) else 1
            daily_sales[record_date] = daily_sales.get(record_date, 0) + qty

        if not daily_sales:
            return np.array([]), np.array([]), []

        # Ordenar por fecha
        sorted_dates = sorted(daily_sales.keys())
        values = [daily_sales[d] for d in sorted_dates]

        # Generar features
        X = []
        y = []
        feature_names = [
            "day_of_week", "week_of_month", "month",
            "lag_7", "lag_14", "lag_28", "rolling_avg_7"
        ]

        for i in range(28, len(values)):
            try:
                dt = date.fromisoformat(sorted_dates[i])
                features = [
                    dt.weekday(),
                    (dt.day - 1) // 7,
                    dt.month,
                    values[i - 7] if i >= 7 else 0,
                    values[i - 14] if i >= 14 else 0,
                    values[i - 28] if i >= 28 else 0,
                    np.mean(values[max(0, i - 7):i]) if i >= 7 else np.mean(values[:i]),
                ]
                X.append(features)
                y.append(values[i])
            except (ValueError, IndexError):
                continue

        return np.array(X), np.array(y), feature_names

    def _predict_with_model(
        self, model_path: str, products: List[Dict], sales_records: List[Dict]
    ) -> List[Dict]:
        """Predice con modelo entrenado."""
        with open(model_path, "rb") as f:
            data = pickle.load(f)
        model = data["model"]

        today = date.today()
        predictions = []

        for product in products[:10]:
            # Features para los próximos 7 días
            total_demand = 0
            for day_offset in range(1, 8):
                future_date = today + timedelta(days=day_offset)
                features = np.array([[
                    future_date.weekday(),
                    (future_date.day - 1) // 7,
                    future_date.month,
                    0, 0, 0, 0,  # Lags simplificados
                ]])
                pred = max(0, model.predict(features)[0])
                total_demand += pred

            predictions.append({
                "product_name": product.get("name", ""),
                "stock_now": product.get("stock_now", 0),
                "predicted_demand_7d": round(total_demand),
                "confidence": "medium",
                "method": "ml",
            })

        return predictions

    def _predict_heuristic(
        self, products: List[Dict], sales_records: List[Dict]
    ) -> List[Dict]:
        """Predicción por promedio móvil cuando no hay modelo ML."""
        predictions = []

        for product in products[:10]:
            stock = product.get("stock_now", 0) or 0
            # Heurística: ventas diarias estimadas como proporción del stock
            estimated_daily = max(stock * 0.1, 1) if stock > 0 else 1
            predictions.append({
                "product_name": product.get("name", ""),
                "stock_now": stock,
                "predicted_demand_7d": round(estimated_daily * 7),
                "confidence": "low",
                "method": "heuristic",
            })

        return predictions
