"""
Clasificador de intención basado en TF-IDF + Logistic Regression.

Complementa spaCy para mejorar precisión con datos propios.
Entrena con ejemplos del sistema y correcciones de usuarios.
"""
import os
import pickle
import logging
from typing import Optional, Tuple, Dict, List
from pathlib import Path

logger = logging.getLogger(__name__)

# Intentar imports de sklearn
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import classification_report
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("scikit-learn not installed. IntentClassifier will use fallback.")


class IntentClassifier:
    """
    Clasificador de intención ML basado en TF-IDF + Logistic Regression.
    
    Ventajas sobre keywords:
    - Aprende de ejemplos específicos del dominio
    - Detecta sinónimos y variaciones
    - Mejora con correcciones de usuarios
    
    Uso:
        classifier = IntentClassifier()
        classifier.train(texts, labels)
        category, confidence = classifier.predict("quiero ver mi caja")
    """
    
    MODEL_DIR = Path(__file__).parent.parent.parent / "models"
    VECTORIZER_FILE = "intent_vectorizer.pkl"
    MODEL_FILE = "intent_classifier.pkl"
    
    def __init__(self):
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.model: Optional[LogisticRegression] = None
        self.categories: List[str] = []
        self.is_trained = False
        
        # Intentar cargar modelo existente
        self._load_model()
    
    def _load_model(self) -> bool:
        """Carga modelo desde disco si existe."""
        if not SKLEARN_AVAILABLE:
            return False
            
        try:
            vec_path = self.MODEL_DIR / self.VECTORIZER_FILE
            model_path = self.MODEL_DIR / self.MODEL_FILE
            
            if vec_path.exists() and model_path.exists():
                with open(vec_path, "rb") as f:
                    self.vectorizer = pickle.load(f)
                with open(model_path, "rb") as f:
                    data = pickle.load(f)
                    self.model = data["model"]
                    self.categories = data["categories"]
                self.is_trained = True
                logger.info("Intent classifier loaded successfully")
                return True
        except Exception as e:
            logger.warning(f"Could not load intent classifier: {e}")
        
        return False
    
    def _save_model(self) -> bool:
        """Guarda modelo a disco."""
        try:
            self.MODEL_DIR.mkdir(parents=True, exist_ok=True)
            
            vec_path = self.MODEL_DIR / self.VECTORIZER_FILE
            model_path = self.MODEL_DIR / self.MODEL_FILE
            
            with open(vec_path, "wb") as f:
                pickle.dump(self.vectorizer, f)
            with open(model_path, "wb") as f:
                pickle.dump({
                    "model": self.model,
                    "categories": self.categories,
                }, f)
            
            logger.info("Intent classifier saved successfully")
            return True
        except Exception as e:
            logger.error(f"Could not save intent classifier: {e}")
            return False
    
    def train(
        self,
        texts: List[str],
        labels: List[str],
        test_size: float = 0.2,
        save: bool = True,
    ) -> Dict:
        """
        Entrena el clasificador con ejemplos.
        
        Args:
            texts: Lista de textos de entrenamiento
            labels: Labels correspondientes (categorías)
            test_size: Proporción para test
            save: Si guardar a disco
            
        Returns:
            Dict con métricas de entrenamiento
        """
        if not SKLEARN_AVAILABLE:
            return {"error": "scikit-learn not installed"}
        
        if len(texts) < 10:
            return {"error": "Need at least 10 examples to train"}
        
        # Crear vectorizer
        self.vectorizer = TfidfVectorizer(
            max_features=5000,
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.95,
            strip_accents="unicode",
            lowercase=True,
        )
        
        # Transformar textos
        X = self.vectorizer.fit_transform(texts)
        
        # Split train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, labels, test_size=test_size, random_state=42, stratify=labels
        )
        
        # Entrenar modelo
        self.model = LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            C=1.0,
            random_state=42,
        )
        self.model.fit(X_train, y_train)
        
        # Guardar categorías
        self.categories = list(set(labels))
        self.is_trained = True
        
        # Evaluar
        y_pred = self.model.predict(X_test)
        report = classification_report(y_test, y_pred, output_dict=True)
        
        # Guardar si corresponde
        if save:
            self._save_model()
        
        return {
            "trained": True,
            "n_samples": len(texts),
            "n_categories": len(self.categories),
            "accuracy": report["accuracy"],
            "categories": self.categories,
        }
    
    def predict(self, text: str) -> Tuple[Optional[str], float]:
        """
        Predice la categoría de un texto.
        
        Returns:
            Tupla (categoría, confianza) o (None, 0.0) si no está entrenado
        """
        if not self.is_trained or not SKLEARN_AVAILABLE:
            return None, 0.0
        
        try:
            X = self.vectorizer.transform([text])
            proba = self.model.predict_proba(X)[0]
            max_idx = proba.argmax()
            
            category = self.model.classes_[max_idx]
            confidence = proba[max_idx]
            
            return category, float(confidence)
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return None, 0.0
    
    def predict_top_n(self, text: str, n: int = 3) -> List[Tuple[str, float]]:
        """
        Retorna las top N categorías más probables.
        """
        if not self.is_trained or not SKLEARN_AVAILABLE:
            return []
        
        try:
            X = self.vectorizer.transform([text])
            proba = self.model.predict_proba(X)[0]
            
            # Ordenar por probabilidad
            indices = proba.argsort()[::-1][:n]
            
            results = [
                (self.model.classes_[i], float(proba[i]))
                for i in indices
            ]
            return results
        except Exception:
            return []
    
    def add_training_example(self, text: str, label: str) -> None:
        """
        Agrega un ejemplo de entrenamiento para reentrenar después.
        (Los ejemplos se guardan en DB, este es solo placeholder)
        """
        # En producción, esto guardaría en NLPPrediction con corrected_category
        pass


def get_training_data_from_db(db) -> Tuple[List[str], List[str]]:
    """
    Obtiene datos de entrenamiento desde la base de datos.
    Usa NLPPrediction con correcciones de usuarios.
    """
    from app.modelo import NLPPrediction
    
    # Predicciones confirmadas (no corregidas)
    confirmed = db.query(NLPPrediction).filter(
        NLPPrediction.user_corrected == False,
        NLPPrediction.predicted_category.isnot(None),
        NLPPrediction.confidence_score >= 0.7,
    ).all()
    
    # Predicciones corregidas por usuarios (alta calidad)
    corrected = db.query(NLPPrediction).filter(
        NLPPrediction.user_corrected == True,
        NLPPrediction.corrected_category.isnot(None),
    ).all()
    
    texts = []
    labels = []
    
    for pred in confirmed:
        texts.append(pred.original_text)
        labels.append(pred.predicted_category)
    
    # Correcciones valen más (las agregamos 3 veces)
    for pred in corrected:
        for _ in range(3):
            texts.append(pred.original_text)
            labels.append(pred.corrected_category)
    
    return texts, labels


# Singleton para reusar
_classifier_instance: Optional[IntentClassifier] = None


def get_intent_classifier() -> IntentClassifier:
    """Obtiene instancia singleton del clasificador."""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = IntentClassifier()
    return _classifier_instance
