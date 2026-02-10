from datetime import date
from typing import Any, Dict, Optional


from sqlalchemy.orm import Session

import app.models as models


def get_business(db: Session, business_id: str) -> Optional[models.Business]:
    return db.query(models.Business).filter(models.Business.id == business_id).first()


def get_latest_weekly_metric(db: Session, business_id: str) -> Optional[models.WeeklyMetric]:
    return (
        db.query(models.WeeklyMetric)
        .filter(models.WeeklyMetric.business_id == business_id)
        .order_by(models.WeeklyMetric.week_start.desc())
        .first()
    )


def get_active_products(db: Session, business_id: str, limit: int = 5) -> list[models.Product]:
    return (
        db.query(models.Product)
        .filter(models.Product.business_id == business_id, models.Product.active.is_(True))
        .order_by(models.Product.last_sale.desc().nullslast())
        .limit(limit)
        .all()
    )


def create_user(db: Session, phone: str, email: Optional[str], name: Optional[str]) -> models.User:
    user = models.User(phone=phone, email=email, name=name)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_identifier(db: Session, identifier: str) -> Optional[models.User]:
    return (
        db.query(models.User)
        .filter((models.User.phone == identifier) | (models.User.email == identifier))
        .first()
    )

def get_user_by_phone(db: Session, phone: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.phone == phone).first()


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()


def get_primary_business(db: Session, user_id: str) -> Optional[models.Business]:
    return db.query(models.Business).filter(models.Business.owner_user_id == user_id).first()

def create_business(
    db: Session,
    owner_user_id: str,
    archetype: str,
    employees: int = 1,
    sales_daily_avg: Optional[float] = None,
    rent_month: Optional[float] = None,
    utilities_month: Optional[float] = None,
    owner_withdrawals_month: Optional[float] = None,
    cash_now: Optional[float] = None,
    cash_min_safe: Optional[float] = None,
    pain_point: Optional[str] = None,
) -> models.Business:
    business = models.Business(
        owner_user_id=owner_user_id,
        archetype=archetype,
        employees=employees,
        sales_daily_avg=sales_daily_avg,
        rent_month=rent_month,
        utilities_month=utilities_month,
        owner_withdrawals_month=owner_withdrawals_month,
        cash_now=cash_now,
        cash_min_safe=cash_min_safe,
        pain_point=pain_point,
    )
    db.add(business)
    db.commit()
    db.refresh(business)
    return business


def create_message(
    db: Session,
    business_id: str,
    channel: str,
    role: str,
    content: str,
    meta: Optional[Dict[str, Any]] = None,
) -> models.Message:
    message = models.Message(
        business_id=business_id,
        channel=channel,
        role=role,
        content=content,
        meta=meta,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def create_decision(
    db: Session,
    business_id: str,
    week_start: date,
    decision_code: str,
    decision_type: str,
    priority_level: int,
    impact_level: str,
    rule: str,
    diagnosis: str,
    risk_if_no_action: Optional[str],
    expected_benefit: Optional[str],
    option_1: Dict[str, Any],
    option_2: Optional[Dict[str, Any]],
    do_not_do: Optional[Dict[str, Any]],
    blocked_by: Optional[str],
    blocks_lower_until: Optional[Any],
) -> models.Decision:
    decision = models.Decision(
        business_id=business_id,
        week_start=week_start,
        decision_code=decision_code,
        decision_type=decision_type,
        priority_level=priority_level,
        impact_level=impact_level,
        rule=rule,
        diagnosis=diagnosis,
        risk_if_no_action=risk_if_no_action,
        expected_benefit=expected_benefit,
        option_1=option_1,
        option_2=option_2,
        do_not_do=do_not_do,
        blocked_by=blocked_by,
        blocks_lower_until=blocks_lower_until,
    )
    db.add(decision)
    db.commit()
    db.refresh(decision)
    return decision


def authorize_decision(
    db: Session,
    decision_id: str,
    user_id: str,
    chosen_option: str,
    confirmed: bool,
) -> models.Authorization:
    authorization = models.Authorization(
        decision_id=decision_id,
        user_id=user_id,
        chosen_option=chosen_option,
        confirmed=confirmed,
    )
    db.add(authorization)
    db.commit()
    db.refresh(authorization)
    return authorization