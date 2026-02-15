"""
Reports Router - Endpoints para generación de reportes PDF.
"""
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.pdf_report_service import PDFReportService

router = APIRouter(prefix="/reports", tags=["reports"])

pdf_service = PDFReportService()


@router.get("/weekly/{business_id}")
def get_weekly_report(
    business_id: str,
    db: Session = Depends(get_db),
):
    """Genera y descarga reporte semanal PDF."""
    try:
        pdf_bytes = pdf_service.generate_weekly_report(db, business_id)
        filename = f"reporte_semanal_{business_id[:8]}_{date.today().isoformat()}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando reporte: {str(e)}")


@router.get("/monthly/{business_id}")
def get_monthly_report(
    business_id: str,
    db: Session = Depends(get_db),
):
    """Genera y descarga reporte mensual PDF."""
    try:
        pdf_bytes = pdf_service.generate_monthly_report(db, business_id)
        filename = f"reporte_mensual_{business_id[:8]}_{date.today().isoformat()}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando reporte: {str(e)}")


@router.get("/custom/{business_id}")
def get_custom_report(
    business_id: str,
    from_date: str = Query(..., alias="from", description="Fecha inicio YYYY-MM-DD"),
    to_date: str = Query(..., alias="to", description="Fecha fin YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    """Genera y descarga reporte personalizado PDF para un rango de fechas."""
    try:
        start = datetime.strptime(from_date, "%Y-%m-%d").date()
        end = datetime.strptime(to_date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha inválido. Usar YYYY-MM-DD")

    if start > end:
        raise HTTPException(status_code=400, detail="Fecha inicio debe ser anterior a fecha fin")

    try:
        pdf_bytes = pdf_service.generate_custom_report(db, business_id, start, end)
        filename = f"reporte_custom_{business_id[:8]}_{from_date}_{to_date}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando reporte: {str(e)}")
