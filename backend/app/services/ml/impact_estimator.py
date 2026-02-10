"""
Estimador de impacto de decisiones.

Predice el delta de caja/ventas esperado si se ejecuta la decisión.
Usa LightGBM para regresión.
"""
import os
import pickle
import logging
from typing import Optional, Dict, List
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Intentar import de lightgbm
try:
    import lightgbm as lgb
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False
    logger.warning("LightGBM not installed. ImpactEstimator will use fallback.")


@dataclass
class ImpactEstimate:
    """Estimación de impacto de una decisión."""
    cash_delta_estimate: float      # Cambio esperado en caja (ARS)
    sales_delta_estimate: float     # Cambio esperado en ventas diarias (%)
    confidence: float               # Confianza en la estimación
    features_used: Dict
    method: str                     # 'ml' o 'heuristic'


class ImpactEstimator:
    """
    Estima el impacto de ejecutar una decisión.
    
    Targets:
    - cash_delta: cambio en caja a 2-4 semanas
    - sales_delta: cambio en ventas (%)
    """
    
    MODEL_DIR = Path(__file__).parent.parent.parent / "models"
    CASH_MODEL_FILE = "impact_cash.pkl"
    SALES_MODEL_FILE = "impact_sales.pkl"
    
    def __init__(self):
        self.cash_model = None
        self.sales_model = None
        self.is_trained = False
        self.feature_names: List[str] = []
        
        self._load_models()
    
    def _load_models(self) -> bool:
        """Carga modelos desde disco."""
        if not LIGHTGBM_AVAILABLE:
            return False
        
        try:
            cash_path = self.MODEL_DIR / self.CASH_MODEL_FILE
            if cash_path.exists():
                self.cash_model = lgb.Booster(model_file=str(cash_path))
                self.is_trained = True
                return True
        except Exception as e:
            logger.warning(f"Could not load impact models: {e}")
        return False
    
    def _save_models(self) -> bool:
        """Guarda modelos a disco."""
        try:
            self.MODEL_DIR.mkdir(parents=True, exist_ok=True)
            if self.cash_model:
                self.cash_model.save_model(str(self.MODEL_DIR / self.CASH_MODEL_FILE))
            if self.sales_model:
                self.sales_model.save_model(str(self.MODEL_DIR / self.SALES_MODEL_FILE))
            return True
        except Exception as e:
            logger.error(f"Could not save models: {e}")
            return False
    
    def extract_features(
        self,
        context: Dict,
        decision_data: Dict,
    ) -> Dict:
        """Extrae features para predicción de impacto."""
        features = {
            # Contexto
            "cash_now": float(context.get("cash_now", 0) or 0),
            "cash_min_safe": float(context.get("cash_min_safe", 0) or 0),
            "sales_daily_avg": float(context.get("sales_daily_avg", 0) or 0),
            "rent_month": float(context.get("rent_month", 0) or 0),
            "utilities_month": float(context.get("utilities_month", 0) or 0),
            "employees": int(context.get("employees", 1) or 1),
            
            # Ratios
            "cash_ratio": 0.0,
            "fixed_costs_ratio": 0.0,
            
            # Económicos
            "inflacion_mensual": float(context.get("inflacion_mensual", 5) or 5),
            "dolar_blue": float(context.get("dolar_blue", 1000) or 1000),
            
            # Decisión
            "priority_level": int(decision_data.get("priority_level", 3)),
            "is_type_a": 1 if decision_data.get("decision_type") == "A" else 0,
            "is_type_b": 1 if decision_data.get("decision_type") == "B" else 0,
            "is_caja": 1 if "caja" in str(decision_data.get("decision_code", "")).lower() else 0,
            "is_precios": 1 if "precio" in str(decision_data.get("decision_code", "")).lower() else 0,
            
            # Data quality
            "data_quality": float(decision_data.get("_data_quality_score", 0.5) or 0.5),
        }
        
        # Calcular ratios
        if features["cash_min_safe"] > 0:
            features["cash_ratio"] = features["cash_now"] / features["cash_min_safe"]
        
        ventas_mes = features["sales_daily_avg"] * 30
        if ventas_mes > 0:
            costos_fijos = features["rent_month"] + features["utilities_month"]
            features["fixed_costs_ratio"] = costos_fijos / ventas_mes
        
        return features
    
    def train(
        self,
        training_data: List[Dict],
        save: bool = True,
    ) -> Dict:
        """
        Entrena los modelos de impacto.
        
        Args:
            training_data: Lista de {features, cash_delta, sales_delta}
        """
        if not LIGHTGBM_AVAILABLE:
            return {"error": "LightGBM not installed"}
        
        if len(training_data) < 100:
            return {"error": "Need at least 100 examples with outcomes"}
        
        # Preparar datos
        feature_order = self._get_feature_order()
        X = []
        y_cash = []
        y_sales = []
        
        for item in training_data:
            row = [item["features"].get(f, 0) for f in feature_order]
            X.append(row)
            y_cash.append(item.get("cash_delta", 0))
            y_sales.append(item.get("sales_delta", 0))
        
        self.feature_names = feature_order
        
        # Entrenar modelo de cash
        train_data = lgb.Dataset(X, label=y_cash)
        params = {
            "objective": "regression",
            "metric": "rmse",
            "learning_rate": 0.05,
            "num_leaves": 15,
            "verbose": -1,
        }
        self.cash_model = lgb.train(params, train_data, num_boost_round=100)
        
        # Entrenar modelo de sales
        train_data_sales = lgb.Dataset(X, label=y_sales)
        self.sales_model = lgb.train(params, train_data_sales, num_boost_round=100)
        
        self.is_trained = True
        
        if save:
            self._save_models()
        
        return {
            "trained": True,
            "n_samples": len(training_data),
        }
    
    def _get_feature_order(self) -> List[str]:
        """Orden consistente de features."""
        return [
            "cash_now", "cash_min_safe", "sales_daily_avg", "rent_month",
            "utilities_month", "employees", "cash_ratio", "fixed_costs_ratio",
            "inflacion_mensual", "dolar_blue", "priority_level",
            "is_type_a", "is_type_b", "is_caja", "is_precios", "data_quality",
        ]
    
    def estimate(
        self,
        context: Dict,
        decision_data: Dict,
    ) -> ImpactEstimate:
        """
        Estima el impacto de una decisión.
        """
        features = self.extract_features(context, decision_data)
        
        if not self.is_trained or not LIGHTGBM_AVAILABLE:
            return self._heuristic_estimate(features, decision_data)
        
        try:
            row = [[features.get(f, 0) for f in self.feature_names]]
            
            cash_delta = float(self.cash_model.predict(row)[0])
            sales_delta = float(self.sales_model.predict(row)[0]) if self.sales_model else 0
            
            return ImpactEstimate(
                cash_delta_estimate=cash_delta,
                sales_delta_estimate=sales_delta,
                confidence=0.7,  # Placeholder - calcular en producción
                features_used=features,
                method="ml",
            )
        except Exception as e:
            logger.error(f"Estimation error: {e}")
            return self._heuristic_estimate(features, decision_data)
    
    def _heuristic_estimate(
        self,
        features: Dict,
        decision_data: Dict,
    ) -> ImpactEstimate:
        """
        Estimación heurística cuando no hay modelo ML.
        Basada en impactos típicos por tipo de decisión.
        """
        # Impactos base por categoría (% de caja actual)
        category_impacts = {
            "caja": (0.1, 0.0),      # 10% mejora caja, 0% ventas
            "precios": (0.05, 0.08), # 5% caja, 8% ventas
            "stock": (0.03, 0.05),   # 3% caja, 5% ventas
            "gastos": (0.07, 0.0),   # 7% caja por ahorro
            "compras": (0.02, 0.03), # 2% caja, 3% ventas
        }
        
        decision_code = str(decision_data.get("decision_code", "")).lower()
        
        cash_pct = 0.02
        sales_pct = 0.02
        
        for cat, (c, s) in category_impacts.items():
            if cat in decision_code:
                cash_pct = c
                sales_pct = s
                break
        
        # Ajustar por prioridad
        priority = features.get("priority_level", 3)
        priority_mult = {1: 2.0, 2: 1.5, 3: 1.0, 4: 0.7}.get(priority, 1.0)
        
        cash_now = features.get("cash_now", 0)
        sales_daily = features.get("sales_daily_avg", 0)
        
        cash_delta = cash_now * cash_pct * priority_mult
        sales_delta = sales_pct * priority_mult * 100  # Convertir a %
        
        return ImpactEstimate(
            cash_delta_estimate=cash_delta,
            sales_delta_estimate=sales_delta,
            confidence=0.4,  # Baja confianza para heurística
            features_used=features,
            method="heuristic",
        )


def get_training_data_from_db(db) -> List[Dict]:
    """
    Obtiene datos de autorizaciones con outcome medido.
    """
    from app.modelo import Authorization, Decision
    
    auths = db.query(Authorization).filter(
        Authorization.outcome_measured == True,
        Authorization.outcome_delta.isnot(None),
        Authorization.context_snapshot.isnot(None),
    ).limit(5000).all()
    
    training_data = []
    estimator = ImpactEstimator()
    
    for auth in auths:
        decision = db.query(Decision).filter(Decision.id == auth.decision_id).first()
        if decision and auth.context_snapshot and auth.outcome_delta:
            decision_data = {
                "decision_type": decision.decision_type,
                "decision_code": decision.decision_code,
                "priority_level": decision.priority_level,
                "_data_quality_score": auth.data_quality_score,
            }
            
            features = estimator.extract_features(auth.context_snapshot, decision_data)
            
            training_data.append({
                "features": features,
                "cash_delta": auth.outcome_delta.get("cash_delta", 0),
                "sales_delta": auth.outcome_delta.get("sales_delta", 0),
            })
    
    return training_data


# Singleton
_estimator_instance: Optional[ImpactEstimator] = None


def get_impact_estimator() -> ImpactEstimator:
    """Obtiene instancia singleton."""
    global _estimator_instance
    if _estimator_instance is None:
        _estimator_instance = ImpactEstimator()
    return _estimator_instance
