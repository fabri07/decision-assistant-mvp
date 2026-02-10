"""
Base Automation Processor.
Clase abstracta para todos los procesadores de automatización.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.modelo import Decision
from app.core.structured_logging import AutomationLogger


class AutomationProcessor(ABC):
    """Base class for all automation processors."""
    
    name: str = "base"
    
    def process(
        self,
        db: Session,
        business_id: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Pipeline completo de procesamiento:
        1. Classify → qué tipo de input
        2. Extract → sacar datos
        3. Analyze → detectar anomalías, comparar
        4. Decide → generar decisiones
        """
        logger = AutomationLogger(f"automation.{self.name}", business_id)
        
        result = {
            "processor": self.name,
            "business_id": business_id,
            "success": False,
            "decisions": [],
            "analysis": {},
        }
        
        try:
            # 1. Classify
            logger.stage("classify", "Classifying input")
            doc_type = self.classify(db, business_id, payload)
            result["doc_type"] = doc_type
            
            # 2. Extract
            logger.stage("extract", f"Extracting data (type: {doc_type})")
            extracted = self.extract(db, business_id, payload, doc_type)
            result["extracted_count"] = len(extracted) if isinstance(extracted, list) else 1
            
            # 3. Analyze
            logger.stage("analyze", "Analyzing data")
            analysis = self.analyze(db, business_id, extracted)
            result["analysis"] = analysis
            
            # 4. Decide
            logger.stage("decide", "Generating decisions")
            decisions = self.decide(db, business_id, analysis)
            result["decisions"] = [d.get("code") for d in decisions]
            
            # Crear decisiones en DB
            created_ids = []
            for dec_data in decisions:
                decision = Decision(
                    business_id=business_id,
                    decision_code=dec_data["code"],
                    decision_type=dec_data.get("type", "A"),
                    priority_level=dec_data.get("priority", 4),
                    impact_level=dec_data.get("impact", "normal"),
                    rule=dec_data.get("rule", ""),
                    diagnosis=dec_data.get("diagnosis", ""),
                    risk_if_no_action=dec_data.get("risk"),
                    expected_benefit=dec_data.get("benefit"),
                    option_1=dec_data.get("option_1"),
                    option_2=dec_data.get("option_2"),
                )
                db.add(decision)
                db.flush()
                created_ids.append(decision.id)
            
            db.commit()
            
            result["success"] = True
            result["decision_ids"] = created_ids
            
            logger.info(f"Completed: {len(decisions)} decisions generated")
            
        except Exception as e:
            logger.error(f"Processing failed: {e}")
            result["error"] = str(e)
            db.rollback()
        
        return result
    
    @abstractmethod
    def classify(self, db: Session, business_id: str, payload: Dict) -> str:
        """Clasifica el tipo de input."""
        pass
    
    @abstractmethod
    def extract(self, db: Session, business_id: str, payload: Dict, doc_type: str) -> Any:
        """Extrae datos del input."""
        pass
    
    @abstractmethod
    def analyze(self, db: Session, business_id: str, extracted_data: Any) -> Dict:
        """Analiza datos y detecta anomalías."""
        pass
    
    @abstractmethod
    def decide(self, db: Session, business_id: str, analysis: Dict) -> List[Dict]:
        """Genera decisiones basadas en el análisis."""
        pass
