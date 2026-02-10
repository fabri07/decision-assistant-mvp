"""
Predictor de ejecución de opciones.

Predice si el usuario ejecutará opción 1 vs opción 2.
Usa features del contexto + decisión para predecir comportamiento.
"""
import os
import pickle
import logging
from typing import Optional, Dict, List, Tuple
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Intentar imports de catboost
try:
    from catboost import CatBoostClassifier
    CATBOOST_AVAILABLE = True
except ImportError:
    CATBOOST_AVAILABLE = False
    logger.warning("CatBoost not installed. ExecutionPredictor will use fallback.")


@dataclass
class PredictionResult:
    """Resultado de predicción de ejecución."""
    option_1_prob: float
    option_2_prob: float
    predicted_option: str
    confidence: float
    features_used: Dict


class ExecutionPredictor:
    """
    Predice qué opción elegirá/ejecutará el usuario.
    
    Features:
    - Contexto del negocio (cash, ventas, empleados)
    - Características de la decisión (tipo, prioridad, impacto)
    - Historial del usuario (preferencia pasada)
    """
    
    MODEL_DIR = Path(__file__).parent.parent.parent / "models"
    MODEL_FILE = "execution_predictor.pkl"
    
    # Features categóricos
    CAT_FEATURES = ["archetype", "decision_type", "decision_category", "impact_level"]
    
    def __init__(self):
        self.model: Optional[CatBoostClassifier] = None
        self.is_trained = False
        self.feature_names: List[str] = []
        
        self._load_model()
    
    def _load_model(self) -> bool:
        """Carga modelo desde disco."""
        if not CATBOOST_AVAILABLE:
            return False
            
        try:
            model_path = self.MODEL_DIR / self.MODEL_FILE
            if model_path.exists():
                with open(model_path, "rb") as f:
                    data = pickle.load(f)
                    self.model = data["model"]
                    self.feature_names = data["feature_names"]
                self.is_trained = True
                return True
        except Exception as e:
            logger.warning(f"Could not load execution predictor: {e}")
        return False
    
    def _save_model(self) -> bool:
        """Guarda modelo a disco."""
        try:
            self.MODEL_DIR.mkdir(parents=True, exist_ok=True)
            with open(self.MODEL_DIR / self.MODEL_FILE, "wb") as f:
                pickle.dump({
                    "model": self.model,
                    "feature_names": self.feature_names,
                }, f)
            return True
        except Exception as e:
            logger.error(f"Could not save model: {e}")
            return False
    
    def extract_features(
        self,
        context: Dict,
        decision_data: Dict,
    ) -> Dict:
        """
        Extrae features para predicción.
        """
        features = {
            # Contexto del negocio
            "cash_now": float(context.get("cash_now", 0) or 0),
            "cash_min_safe": float(context.get("cash_min_safe", 0) or 0),
            "sales_daily_avg": float(context.get("sales_daily_avg", 0) or 0),
            "rent_month": float(context.get("rent_month", 0) or 0),
            "employees": int(context.get("employees", 1) or 1),
            "archetype": context.get("archetype", "unknown"),
            
            # Ratios derivados
            "cash_ratio": 0.0,
            "rent_to_sales_ratio": 0.0,
            
            # Decisión
            "decision_type": decision_data.get("decision_type", "B"),
            "decision_category": decision_data.get("_intent_category", "unknown"),
            "priority_level": int(decision_data.get("priority_level", 4)),
            "impact_level": decision_data.get("impact_level", "normal"),
            
            # Data quality
            "data_quality_score": float(decision_data.get("_data_quality_score", 0.5) or 0.5),
        }
        
        # Calcular ratios
        if features["cash_min_safe"] > 0:
            features["cash_ratio"] = features["cash_now"] / features["cash_min_safe"]
        
        if features["sales_daily_avg"] > 0:
            features["rent_to_sales_ratio"] = features["rent_month"] / (features["sales_daily_avg"] * 30)
        
        return features
    
    def train(
        self,
        training_data: List[Dict],
        save: bool = True,
    ) -> Dict:
        """
        Entrena el modelo con datos de autorizaciones pasadas.
        
        Args:
            training_data: Lista de dicts con {features: Dict, label: 'option_1'|'option_2'}
            
        Returns:
            Métricas de entrenamiento
        """
        if not CATBOOST_AVAILABLE:
            return {"error": "CatBoost not installed"}
        
        if len(training_data) < 50:
            return {"error": "Need at least 50 examples"}
        
        # Preparar datos
        X = []
        y = []
        
        for item in training_data:
            features = item["features"]
            label = 1 if item["label"] == "option_1" else 0
            
            row = [features.get(f, 0) for f in self._get_feature_order()]
            X.append(row)
            y.append(label)
        
        self.feature_names = self._get_feature_order()
        
        # Entrenar
        cat_feature_indices = [
            i for i, f in enumerate(self.feature_names) 
            if f in self.CAT_FEATURES
        ]
        
        self.model = CatBoostClassifier(
            iterations=200,
            learning_rate=0.1,
            depth=4,
            cat_features=cat_feature_indices,
            verbose=False,
            random_seed=42,
        )
        
        self.model.fit(X, y)
        self.is_trained = True
        
        if save:
            self._save_model()
        
        # Métricas simples
        predictions = self.model.predict(X)
        accuracy = sum(p == y[i] for i, p in enumerate(predictions)) / len(y)
        
        return {
            "trained": True,
            "n_samples": len(training_data),
            "accuracy": accuracy,
        }
    
    def _get_feature_order(self) -> List[str]:
        """Orden consistente de features."""
        return [
            "cash_now", "cash_min_safe", "sales_daily_avg", "rent_month",
            "employees", "archetype", "cash_ratio", "rent_to_sales_ratio",
            "decision_type", "decision_category", "priority_level",
            "impact_level", "data_quality_score",
        ]
    
    def predict(
        self,
        context: Dict,
        decision_data: Dict,
    ) -> PredictionResult:
        """
        Predice qué opción elegirá el usuario.
        """
        features = self.extract_features(context, decision_data)
        
        if not self.is_trained or not CATBOOST_AVAILABLE:
            # Fallback: usar heurística simple
            return self._heuristic_predict(features)
        
        try:
            row = [features.get(f, 0) for f in self.feature_names]
            proba = self.model.predict_proba([row])[0]
            
            option_1_prob = float(proba[1])
            option_2_prob = float(proba[0])
            
            return PredictionResult(
                option_1_prob=option_1_prob,
                option_2_prob=option_2_prob,
                predicted_option="option_1" if option_1_prob > option_2_prob else "option_2",
                confidence=max(option_1_prob, option_2_prob),
                features_used=features,
            )
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return self._heuristic_predict(features)
    
    def _heuristic_predict(self, features: Dict) -> PredictionResult:
        """
        Predicción heurística cuando no hay modelo entrenado.
        Basado en patrones observados.
        """
        # Heurística: opción 1 suele ser más conservadora
        # Usuarios con menos cash tienden a elegir opción conservadora
        
        cash_ratio = features.get("cash_ratio", 1.0)
        priority = features.get("priority_level", 3)
        
        # Mayor urgencia y menos cash → más probable opción 1 (conservadora)
        if cash_ratio < 0.5 or priority == 1:
            option_1_prob = 0.7
        elif cash_ratio < 0.8:
            option_1_prob = 0.55
        else:
            option_1_prob = 0.5
        
        return PredictionResult(
            option_1_prob=option_1_prob,
            option_2_prob=1 - option_1_prob,
            predicted_option="option_1" if option_1_prob > 0.5 else "option_2",
            confidence=max(option_1_prob, 1 - option_1_prob),
            features_used=features,
        )


def get_training_data_from_db(db) -> List[Dict]:
    """
    Obtiene datos de entrenamiento desde Authorization.
    """
    from app.modelo import Authorization, Decision
    
    # Autorizaciones ejecutadas con opción elegida
    auths = db.query(Authorization).filter(
        Authorization.executed == True,
        Authorization.chosen_option.in_(["option_1", "option_2"]),
        Authorization.context_snapshot.isnot(None),
    ).limit(5000).all()
    
    training_data = []
    for auth in auths:
        if auth.context_snapshot:
            # Obtener datos de la decisión
            decision = db.query(Decision).filter(Decision.id == auth.decision_id).first()
            if decision:
                decision_data = {
                    "decision_type": decision.decision_type,
                    "_intent_category": decision.decision_code.split("_")[0] if decision.decision_code else "unknown",
                    "priority_level": decision.priority_level,
                    "impact_level": decision.impact_level,
                    "_data_quality_score": auth.data_quality_score,
                }
                
                predictor = ExecutionPredictor()
                features = predictor.extract_features(auth.context_snapshot, decision_data)
                
                training_data.append({
                    "features": features,
                    "label": auth.chosen_option,
                })
    
    return training_data


# Singleton
_predictor_instance: Optional[ExecutionPredictor] = None


def get_execution_predictor() -> ExecutionPredictor:
    """Obtiene instancia singleton."""
    global _predictor_instance
    if _predictor_instance is None:
        _predictor_instance = ExecutionPredictor()
    return _predictor_instance
