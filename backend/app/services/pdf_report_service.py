"""
PDF Report Service - Genera reportes PDF con reportlab.
"""
import io
import logging
from datetime import date, timedelta
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class PDFReportService:
    """Servicio de generación de reportes PDF."""

    def generate_weekly_report(
        self, db: Session, business_id: str, reference_date: Optional[date] = None
    ) -> bytes:
        """Genera reporte semanal PDF."""
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        if reference_date is None:
            reference_date = date.today()

        week_start = reference_date - timedelta(days=reference_date.weekday())
        week_end = week_start + timedelta(days=6)

        # Obtener datos
        business = self._get_business(db, business_id)
        decisions = self._get_decisions(db, business_id, week_start, week_end)
        products = self._get_top_products(db, business_id)
        metrics = self._get_weekly_metrics(db, business_id, week_start)

        # Generar PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
        styles = getSampleStyleSheet()
        elements = []

        # Estilo título
        title_style = ParagraphStyle(
            "CustomTitle", parent=styles["Title"], fontSize=18, spaceAfter=20
        )
        subtitle_style = ParagraphStyle(
            "CustomSubtitle", parent=styles["Heading2"], fontSize=14, spaceAfter=12
        )
        normal_style = styles["Normal"]

        # 1. Header
        business_name = business.archetype if business else "Negocio"
        elements.append(Paragraph(f"Reporte Semanal - {business_name}", title_style))
        elements.append(Paragraph(
            f"Período: {week_start.strftime('%d/%m/%Y')} - {week_end.strftime('%d/%m/%Y')}",
            normal_style
        ))
        elements.append(Spacer(1, 20))

        # 2. Resumen ejecutivo
        elements.append(Paragraph("Resumen Ejecutivo", subtitle_style))
        sales = float(metrics.get("sales_total", 0)) if metrics else 0
        expenses = float(metrics.get("expenses_total", 0)) if metrics else 0
        margin = sales - expenses
        summary_data = [
            ["Concepto", "Monto"],
            ["Ventas totales", f"${sales:,.2f}"],
            ["Gastos totales", f"${expenses:,.2f}"],
            ["Margen", f"${margin:,.2f}"],
        ]
        summary_table = Table(summary_data, colWidths=[10 * cm, 6 * cm])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4A90D9")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 20))

        # 3. Top 5 productos
        elements.append(Paragraph("Top 5 Productos", subtitle_style))
        product_data = [["Producto", "Stock", "Precio"]]
        for p in products[:5]:
            product_data.append([
                p.name,
                str(p.stock_now or 0),
                f"${float(p.unit_price):,.2f}" if p.unit_price else "N/A",
            ])
        if len(product_data) > 1:
            product_table = Table(product_data, colWidths=[8 * cm, 4 * cm, 4 * cm])
            product_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4A90D9")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ]))
            elements.append(product_table)
        else:
            elements.append(Paragraph("No hay datos de productos disponibles.", normal_style))
        elements.append(Spacer(1, 20))

        # 4. Decisiones de la semana
        elements.append(Paragraph("Decisiones Generadas", subtitle_style))
        decision_data = [["Código", "Tipo", "Prioridad", "Diagnóstico"]]
        for d in decisions[:10]:
            decision_data.append([
                d.decision_code,
                d.decision_type,
                str(d.priority_level),
                (d.diagnosis or "")[:60] + ("..." if d.diagnosis and len(d.diagnosis) > 60 else ""),
            ])
        if len(decision_data) > 1:
            dec_table = Table(decision_data, colWidths=[4 * cm, 2 * cm, 2.5 * cm, 7.5 * cm])
            dec_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4A90D9")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            elements.append(dec_table)
        else:
            elements.append(Paragraph("No se generaron decisiones esta semana.", normal_style))
        elements.append(Spacer(1, 20))

        # 5. Footer
        elements.append(Spacer(1, 30))
        elements.append(Paragraph(
            f"Reporte generado automáticamente el {date.today().strftime('%d/%m/%Y')}",
            ParagraphStyle("Footer", parent=normal_style, fontSize=8, textColor=colors.grey),
        ))

        doc.build(elements)
        return buffer.getvalue()

    def generate_monthly_report(
        self, db: Session, business_id: str, reference_date: Optional[date] = None
    ) -> bytes:
        """Genera reporte mensual PDF (incluye todo del semanal + comparativa)."""
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        if reference_date is None:
            reference_date = date.today()

        month_start = reference_date.replace(day=1)
        if reference_date.month == 12:
            month_end = reference_date.replace(year=reference_date.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = reference_date.replace(month=reference_date.month + 1, day=1) - timedelta(days=1)

        # Mes anterior para comparativa
        prev_month_end = month_start - timedelta(days=1)
        prev_month_start = prev_month_end.replace(day=1)

        # Datos
        business = self._get_business(db, business_id)
        decisions = self._get_decisions(db, business_id, month_start, month_end)
        products = self._get_top_products(db, business_id)

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
        styles = getSampleStyleSheet()
        elements = []

        title_style = ParagraphStyle("CustomTitle", parent=styles["Title"], fontSize=18, spaceAfter=20)
        subtitle_style = ParagraphStyle("CustomSubtitle", parent=styles["Heading2"], fontSize=14, spaceAfter=12)
        normal_style = styles["Normal"]

        # Header
        business_name = business.archetype if business else "Negocio"
        elements.append(Paragraph(f"Reporte Mensual - {business_name}", title_style))
        elements.append(Paragraph(
            f"Período: {month_start.strftime('%d/%m/%Y')} - {month_end.strftime('%d/%m/%Y')}",
            normal_style
        ))
        elements.append(Spacer(1, 20))

        # Resumen del mes
        elements.append(Paragraph("Resumen del Mes", subtitle_style))
        elements.append(Paragraph(
            f"Total de decisiones generadas: {len(decisions)}",
            normal_style
        ))

        # Desglose por tipo
        type_a = sum(1 for d in decisions if d.decision_type == "A")
        type_b = sum(1 for d in decisions if d.decision_type == "B")
        type_c = sum(1 for d in decisions if d.decision_type == "C")
        type_data = [
            ["Tipo", "Cantidad", "Descripción"],
            ["A (Informativa)", str(type_a), "Alertas e información"],
            ["B (Requiere acción)", str(type_b), "Decisiones pendientes de autorización"],
            ["C (Derivación)", str(type_c), "Derivaciones a profesionales"],
        ]
        type_table = Table(type_data, colWidths=[5 * cm, 3 * cm, 8 * cm])
        type_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4A90D9")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ]))
        elements.append(type_table)
        elements.append(Spacer(1, 20))

        # Top productos
        elements.append(Paragraph("Top 5 Productos", subtitle_style))
        product_data = [["Producto", "Stock", "Costo", "Precio"]]
        for p in products[:5]:
            product_data.append([
                p.name,
                str(p.stock_now or 0),
                f"${float(p.unit_cost):,.2f}" if p.unit_cost else "N/A",
                f"${float(p.unit_price):,.2f}" if p.unit_price else "N/A",
            ])
        if len(product_data) > 1:
            p_table = Table(product_data, colWidths=[6 * cm, 3 * cm, 3.5 * cm, 3.5 * cm])
            p_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4A90D9")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ]))
            elements.append(p_table)
        elements.append(Spacer(1, 20))

        # Recomendaciones
        elements.append(Paragraph("Recomendaciones del Sistema", subtitle_style))
        high_priority = [d for d in decisions if d.priority_level <= 2]
        if high_priority:
            for d in high_priority[:5]:
                elements.append(Paragraph(
                    f"• [{d.decision_code}] {d.diagnosis or 'Sin diagnóstico'}",
                    normal_style
                ))
        else:
            elements.append(Paragraph("No hay recomendaciones de alta prioridad.", normal_style))
        elements.append(Spacer(1, 30))

        # Footer
        elements.append(Paragraph(
            f"Reporte generado automáticamente el {date.today().strftime('%d/%m/%Y')}",
            ParagraphStyle("Footer", parent=normal_style, fontSize=8, textColor=colors.grey),
        ))

        doc.build(elements)
        return buffer.getvalue()

    def generate_custom_report(
        self, db: Session, business_id: str, from_date: date, to_date: date
    ) -> bytes:
        """Genera reporte personalizado para un rango de fechas."""
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        business = self._get_business(db, business_id)
        decisions = self._get_decisions(db, business_id, from_date, to_date)

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
        styles = getSampleStyleSheet()
        elements = []

        title_style = ParagraphStyle("CustomTitle", parent=styles["Title"], fontSize=18, spaceAfter=20)
        subtitle_style = ParagraphStyle("CustomSubtitle", parent=styles["Heading2"], fontSize=14, spaceAfter=12)
        normal_style = styles["Normal"]

        business_name = business.archetype if business else "Negocio"
        elements.append(Paragraph(f"Reporte Personalizado - {business_name}", title_style))
        elements.append(Paragraph(
            f"Período: {from_date.strftime('%d/%m/%Y')} - {to_date.strftime('%d/%m/%Y')}",
            normal_style
        ))
        elements.append(Spacer(1, 20))

        # Decisiones del período
        elements.append(Paragraph(f"Decisiones ({len(decisions)} total)", subtitle_style))
        decision_data = [["Código", "Tipo", "Prioridad", "Impacto", "Diagnóstico"]]
        for d in decisions[:20]:
            decision_data.append([
                d.decision_code,
                d.decision_type,
                str(d.priority_level),
                d.impact_level,
                (d.diagnosis or "")[:50] + ("..." if d.diagnosis and len(d.diagnosis) > 50 else ""),
            ])
        if len(decision_data) > 1:
            dec_table = Table(decision_data, colWidths=[3.5 * cm, 1.5 * cm, 2 * cm, 2 * cm, 7 * cm])
            dec_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4A90D9")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            elements.append(dec_table)
        else:
            elements.append(Paragraph("No se encontraron decisiones en este período.", normal_style))

        elements.append(Spacer(1, 30))
        elements.append(Paragraph(
            f"Reporte generado automáticamente el {date.today().strftime('%d/%m/%Y')}",
            ParagraphStyle("Footer", parent=normal_style, fontSize=8, textColor=colors.grey),
        ))

        doc.build(elements)
        return buffer.getvalue()

    # === Helpers ===

    def _get_business(self, db: Session, business_id: str):
        from app.models import Business
        return db.query(Business).filter(Business.id == business_id).first()

    def _get_decisions(self, db: Session, business_id: str, start: date, end: date):
        from app.models import Decision
        return db.query(Decision).filter(
            Decision.business_id == business_id,
            Decision.created_at >= start,
            Decision.created_at <= end,
        ).order_by(Decision.priority_level.asc()).all()

    def _get_top_products(self, db: Session, business_id: str, limit: int = 5):
        from app.models import Product
        return db.query(Product).filter(
            Product.business_id == business_id,
            Product.active == True,
        ).order_by(Product.stock_now.desc()).limit(limit).all()

    def _get_weekly_metrics(self, db: Session, business_id: str, week_start: date):
        from app.models import WeeklyMetric
        metric = db.query(WeeklyMetric).filter(
            WeeklyMetric.business_id == business_id,
            WeeklyMetric.week_start == week_start,
        ).first()
        if metric:
            return {
                "sales_total": metric.sales_total,
                "purchases_total": metric.purchases_total,
                "expenses_total": metric.expenses_total,
            }
        return {}
