"""
ETL Orchestrator
Ejecuta el pipeline completo para un archivo.
"""
from datetime import datetime
from typing import Dict, Optional
from sqlalchemy.orm import Session

from app.modelo import Attachment
from app.etl.ingestion import update_stage
from app.etl.classification import classify_document
from app.etl.extraction import extract_document
from app.etl.normalization import normalize_batch
from app.etl.validation import validate_batch


def process_attachment(
    db: Session,
    attachment_id: str,
) -> Dict:
    """
    Ejecuta el pipeline ETL completo para un attachment.
    
    Stages:
    0. Ingestion (ya hecho al subir)
    1. Classification
    2. Extraction
    3. Normalization
    4. Validation
    5-6. Staging y Upsert (manual o automático)
    
    Returns:
        Dict con resultados del pipeline
    """
    attachment = db.query(Attachment).filter(
        Attachment.id == attachment_id
    ).first()
    
    if not attachment:
        return {"success": False, "error": "Attachment not found"}
    
    results = {
        "attachment_id": attachment_id,
        "filename": attachment.original_filename,
        "stages": {},
    }
    
    try:
        # Stage 1: Classification
        doc_type, confidence = classify_document(db, attachment)
        results["stages"]["classification"] = {
            "doc_type": doc_type,
            "confidence": confidence,
        }
        
        if not doc_type:
            update_stage(db, attachment_id, "classification", "failed", "Could not classify")
            return {**results, "success": False, "error": "Could not classify document"}
        
        # Stage 2: Extraction
        staging_records = extract_document(db, attachment)
        results["stages"]["extraction"] = {
            "records_extracted": len(staging_records),
        }
        
        if not staging_records:
            update_stage(db, attachment_id, "extraction", "failed", "No data extracted")
            return {**results, "success": False, "error": "No data extracted"}
        
        # Stage 3: Normalization
        normalized_count = normalize_batch(db, attachment_id)
        results["stages"]["normalization"] = {
            "records_normalized": normalized_count,
        }
        
        # Stage 4: Validation
        validation_results = validate_batch(db, attachment_id)
        results["stages"]["validation"] = validation_results
        
        # Actualizar estado final
        if validation_results["valid"] > 0:
            update_stage(db, attachment_id, "completed", "completed")
            results["success"] = True
        else:
            update_stage(db, attachment_id, "validation", "failed", "All records invalid")
            results["success"] = False
            results["error"] = "All records failed validation"
        
        results["quality_score"] = validation_results["quality_score"]
        
    except Exception as e:
        update_stage(db, attachment_id, attachment.current_stage or "error", "failed", str(e))
        results["success"] = False
        results["error"] = str(e)
    
    return results


def get_pipeline_status(db: Session, attachment_id: str) -> Dict:
    """
    Obtiene el estado actual del pipeline para un attachment.
    """
    attachment = db.query(Attachment).filter(
        Attachment.id == attachment_id
    ).first()
    
    if not attachment:
        return {"error": "Attachment not found"}
    
    from app.modelo import StagingData
    
    staging_stats = db.query(StagingData).filter(
        StagingData.attachment_id == attachment_id
    ).all()
    
    valid = sum(1 for s in staging_stats if s.is_valid)
    invalid = sum(1 for s in staging_stats if not s.is_valid and s.status == "failed")
    pending = sum(1 for s in staging_stats if s.status == "pending")
    
    return {
        "attachment_id": attachment_id,
        "filename": attachment.original_filename,
        "status": attachment.status,
        "current_stage": attachment.current_stage,
        "doc_type": attachment.doc_type,
        "quality_score": float(attachment.quality_score) if attachment.quality_score else None,
        "error": attachment.error_message,
        "staging": {
            "total": len(staging_stats),
            "valid": valid,
            "invalid": invalid,
            "pending": pending,
        },
        "uploaded_at": attachment.uploaded_at.isoformat() if attachment.uploaded_at else None,
        "processed_at": attachment.processed_at.isoformat() if attachment.processed_at else None,
    }
