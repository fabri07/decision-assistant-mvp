"""
Servicio de análisis periódico (semanal y mensual).
Agrega datos diarios, genera métricas y decisiones programadas.
"""
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    Business, WeeklyMetric, Decision, Authorization,
    Message, Reminder, PeriodicAnalysis, Product,
)
from app.services.decision_engine import evaluate_all_rules, calculate_data_quality_score


# =============================================================================
# HELPERS
# =============================================================================

def _build_context_from_db(db: Session, business_id: str) -> Dict:
    """Construye contexto completo del negocio desde la DB."""
    business = db.query(Business).filter(Business.id == business_id).first()
    if not business:
        return {}

    context = {
        "cash_now": float(business.cash_now) if business.cash_now else None,
        "sales_daily_avg": float(business.sales_daily_avg) if business.sales_daily_avg else None,
        "rent_month": float(business.rent_month) if business.rent_month else None,
        "utilities_month": float(business.utilities_month) if business.utilities_month else None,
        "owner_withdrawals_month": float(business.owner_withdrawals_month)
        if business.owner_withdrawals_month else None,
        "pain_point": business.pain_point,
        "archetype": business.archetype,
        "employees": business.employees,
    }
    return context


def _get_period_metrics(
    db: Session, business_id: str, start: date, end: date
) -> Dict:
    """Agrega métricas del período desde weekly_metrics."""
    metrics = db.query(WeeklyMetric).filter(
        WeeklyMetric.business_id == business_id,
        WeeklyMetric.week_start >= start,
        WeeklyMetric.week_start <= end,
    ).all()

    if not metrics:
        return {
            "weeks_with_data": 0,
            "total_sales": None,
            "total_purchases": None,
            "total_expenses": None,
            "avg_weekly_sales": None,
        }

    total_sales = sum(
        float(m.sales_total) for m in metrics if m.sales_total is not None
    )
    total_purchases = sum(
        float(m.purchases_total) for m in metrics if m.purchases_total is not None
    )
    total_expenses = sum(
        float(m.expenses_total) for m in metrics if m.expenses_total is not None
    )
    weeks = len(metrics)

    return {
        "weeks_with_data": weeks,
        "total_sales": total_sales or None,
        "total_purchases": total_purchases or None,
        "total_expenses": total_expenses or None,
        "avg_weekly_sales": round(total_sales / weeks, 2) if total_sales and weeks else None,
    }


def _get_period_decisions(
    db: Session, business_id: str, start: date, end: date
) -> List[Dict]:
    """Obtiene decisiones generadas en el período."""
    decisions = db.query(Decision).filter(
        Decision.business_id == business_id,
        Decision.week_start >= start,
        Decision.week_start <= end,
    ).order_by(Decision.created_at.desc()).all()

    result = []
    for d in decisions:
        auth = db.query(Authorization).filter(
            Authorization.decision_id == d.id
        ).first()

        result.append({
            "id": d.id,
            "code": d.decision_code,
            "type": d.decision_type,
            "priority": d.priority_level,
            "rule": d.rule,
            "diagnosis": d.diagnosis,
            "status": "autorizado" if auth and auth.confirmed else "pendiente",
            "chosen_option": auth.chosen_option if auth else None,
        })

    return result


def _count_messages(db: Session, business_id: str, start: date, end: date) -> Dict:
    """Cuenta mensajes del período."""
    start_dt = datetime.combine(start, datetime.min.time())
    end_dt = datetime.combine(end, datetime.max.time())

    total = db.query(func.count(Message.id)).filter(
        Message.business_id == business_id,
        Message.created_at >= start_dt,
        Message.created_at <= end_dt,
    ).scalar() or 0

    user_msgs = db.query(func.count(Message.id)).filter(
        Message.business_id == business_id,
        Message.role == "user",
        Message.created_at >= start_dt,
        Message.created_at <= end_dt,
    ).scalar() or 0

    return {"total": total, "user": user_msgs, "assistant": total - user_msgs}


# =============================================================================
# WEEKLY ANALYSIS
# =============================================================================

def generate_weekly_analysis(db: Session, business_id: str) -> Dict:
    """
    Genera análisis semanal. Agrega últimos 7 días de datos,
    evalúa reglas aplicables y genera resumen de decisiones.
    """
    today = date.today()
    week_start = today - timedelta(days=7)

    # Check if we already have an analysis for this period
    existing = db.query(PeriodicAnalysis).filter(
        PeriodicAnalysis.business_id == business_id,
        PeriodicAnalysis.analysis_type == "weekly",
        PeriodicAnalysis.period_start == week_start,
        PeriodicAnalysis.period_end == today,
    ).first()

    if existing:
        return {
            "id": existing.id,
            "type": "weekly",
            "period_start": existing.period_start.isoformat(),
            "period_end": existing.period_end.isoformat(),
            "summary": existing.summary,
            "decisions": existing.decisions,
            "trends": existing.trends,
            "cached": True,
        }

    # Build fresh analysis
    context = _build_context_from_db(db, business_id)
    metrics = _get_period_metrics(db, business_id, week_start, today)
    decisions = _get_period_decisions(db, business_id, week_start, today)
    messages = _count_messages(db, business_id, week_start, today)

    # Get applicable rules for current context
    applicable_rules = []
    try:
        rules = evaluate_all_rules(context)
        applicable_rules = [
            {"code": r.code, "name": r.name, "priority": r.priority, "category": r.category}
            for r in rules[:5]
        ]
    except Exception:
        pass

    # Previous week comparison
    prev_start = week_start - timedelta(days=7)
    prev_metrics = _get_period_metrics(db, business_id, prev_start, week_start)

    trends = {}
    if metrics["total_sales"] and prev_metrics.get("total_sales"):
        change = ((metrics["total_sales"] - prev_metrics["total_sales"])
                  / prev_metrics["total_sales"]) * 100
        trends["sales_change_pct"] = round(change, 1)
    if metrics["total_expenses"] and prev_metrics.get("total_expenses"):
        change = ((metrics["total_expenses"] - prev_metrics["total_expenses"])
                  / prev_metrics["total_expenses"]) * 100
        trends["expenses_change_pct"] = round(change, 1)

    summary = {
        "metrics": metrics,
        "messages": messages,
        "applicable_rules": applicable_rules,
        "data_quality": calculate_data_quality_score(context) if context else 0,
        "cash_now": context.get("cash_now"),
    }

    # Persist analysis
    analysis = PeriodicAnalysis(
        business_id=business_id,
        analysis_type="weekly",
        period_start=week_start,
        period_end=today,
        summary=summary,
        decisions=decisions,
        trends=trends,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return {
        "id": analysis.id,
        "type": "weekly",
        "period_start": week_start.isoformat(),
        "period_end": today.isoformat(),
        "summary": summary,
        "decisions": decisions,
        "trends": trends,
        "cached": False,
    }


# =============================================================================
# MONTHLY ANALYSIS
# =============================================================================

def generate_monthly_analysis(db: Session, business_id: str) -> Dict:
    """
    Genera análisis mensual a partir de 4 semanas de datos.
    Computa tendencias y genera recomendaciones estratégicas.
    """
    today = date.today()
    month_start = today - timedelta(days=28)

    # Check cache
    existing = db.query(PeriodicAnalysis).filter(
        PeriodicAnalysis.business_id == business_id,
        PeriodicAnalysis.analysis_type == "monthly",
        PeriodicAnalysis.period_start == month_start,
        PeriodicAnalysis.period_end == today,
    ).first()

    if existing:
        return {
            "id": existing.id,
            "type": "monthly",
            "period_start": existing.period_start.isoformat(),
            "period_end": existing.period_end.isoformat(),
            "summary": existing.summary,
            "decisions": existing.decisions,
            "trends": existing.trends,
            "cached": True,
        }

    context = _build_context_from_db(db, business_id)
    metrics = _get_period_metrics(db, business_id, month_start, today)
    decisions = _get_period_decisions(db, business_id, month_start, today)
    messages = _count_messages(db, business_id, month_start, today)

    # Weekly breakdown for trends
    weekly_breakdown = []
    for i in range(4):
        w_start = month_start + timedelta(days=i * 7)
        w_end = w_start + timedelta(days=7)
        w_metrics = _get_period_metrics(db, business_id, w_start, w_end)
        weekly_breakdown.append({
            "week": i + 1,
            "start": w_start.isoformat(),
            "end": w_end.isoformat(),
            "sales": w_metrics.get("total_sales"),
            "expenses": w_metrics.get("total_expenses"),
            "purchases": w_metrics.get("total_purchases"),
        })

    # Calculate trends
    trends = {"weekly_breakdown": weekly_breakdown}

    # Sales trend (first week vs last week)
    first_sales = weekly_breakdown[0].get("sales")
    last_sales = weekly_breakdown[-1].get("sales")
    if first_sales and last_sales and first_sales > 0:
        trends["sales_trend_pct"] = round(
            ((last_sales - first_sales) / first_sales) * 100, 1
        )

    # Decision stats
    total_decisions = len(decisions)
    authorized = sum(1 for d in decisions if d["status"] == "autorizado")
    pending = total_decisions - authorized
    trends["decision_stats"] = {
        "total": total_decisions,
        "authorized": authorized,
        "pending": pending,
        "authorization_rate": round(authorized / total_decisions * 100, 1) if total_decisions else 0,
    }

    # Previous month comparison
    prev_start = month_start - timedelta(days=28)
    prev_metrics = _get_period_metrics(db, business_id, prev_start, month_start)
    if metrics["total_sales"] and prev_metrics.get("total_sales"):
        trends["monthly_sales_change_pct"] = round(
            ((metrics["total_sales"] - prev_metrics["total_sales"])
             / prev_metrics["total_sales"]) * 100, 1
        )

    # Products snapshot
    products = db.query(Product).filter(
        Product.business_id == business_id,
        Product.active.is_(True),
    ).all()
    low_stock = [
        {"name": p.name, "stock_now": p.stock_now, "stock_min": p.stock_min}
        for p in products
        if p.stock_now is not None and p.stock_min is not None and p.stock_now <= p.stock_min
    ]

    summary = {
        "metrics": metrics,
        "messages": messages,
        "low_stock_products": low_stock,
        "data_quality": calculate_data_quality_score(context) if context else 0,
        "cash_now": context.get("cash_now"),
    }

    analysis = PeriodicAnalysis(
        business_id=business_id,
        analysis_type="monthly",
        period_start=month_start,
        period_end=today,
        summary=summary,
        decisions=decisions,
        trends=trends,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return {
        "id": analysis.id,
        "type": "monthly",
        "period_start": month_start.isoformat(),
        "period_end": today.isoformat(),
        "summary": summary,
        "decisions": decisions,
        "trends": trends,
        "cached": False,
    }


# =============================================================================
# REMINDERS
# =============================================================================

def get_pending_reminders(db: Session, business_id: str) -> List[Dict]:
    """Obtiene recordatorios pendientes para un negocio."""
    today = date.today()

    reminders = db.query(Reminder).filter(
        Reminder.business_id == business_id,
        Reminder.status == "pending",
        Reminder.due_date <= today,
    ).order_by(Reminder.due_date.desc()).all()

    return [
        {
            "id": r.id,
            "type": r.reminder_type,
            "due_date": r.due_date.isoformat(),
            "message": r.message,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in reminders
    ]


def ensure_reminders(db: Session, business_id: str) -> None:
    """
    Crea recordatorios pendientes si no existen para la próxima semana/mes.
    Se llama automáticamente al cargar el chat.
    """
    today = date.today()

    # --- Weekly reminder (next Monday) ---
    days_until_monday = (7 - today.weekday()) % 7
    if days_until_monday == 0:
        days_until_monday = 7
    next_monday = today + timedelta(days=days_until_monday)

    existing_weekly = db.query(Reminder).filter(
        Reminder.business_id == business_id,
        Reminder.reminder_type == "weekly",
        Reminder.due_date == next_monday,
    ).first()

    if not existing_weekly:
        db.add(Reminder(
            business_id=business_id,
            reminder_type="weekly",
            due_date=next_monday,
            message="📊 Es momento de revisar tu resumen semanal. Mirá cómo fue tu semana y tomá decisiones.",
        ))

    # --- Monthly reminder (1st of next month) ---
    if today.month == 12:
        next_month_1st = date(today.year + 1, 1, 1)
    else:
        next_month_1st = date(today.year, today.month + 1, 1)

    existing_monthly = db.query(Reminder).filter(
        Reminder.business_id == business_id,
        Reminder.reminder_type == "monthly",
        Reminder.due_date == next_month_1st,
    ).first()

    if not existing_monthly:
        db.add(Reminder(
            business_id=business_id,
            reminder_type="monthly",
            due_date=next_month_1st,
            message="📈 Revisión mensual disponible. Analizá tendencias de las últimas 4 semanas.",
        ))

    db.commit()


def dismiss_reminder(db: Session, reminder_id: str) -> bool:
    """Descarta un recordatorio."""
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        return False
    reminder.status = "dismissed"
    reminder.dismissed_at = datetime.utcnow()
    db.commit()
    return True


def act_on_reminder(db: Session, reminder_id: str) -> bool:
    """Marca un recordatorio como actuado."""
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        return False
    reminder.status = "acted"
    reminder.acted_at = datetime.utcnow()
    db.commit()
    return True
