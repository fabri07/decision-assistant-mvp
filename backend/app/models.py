import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    email = Column(String(255), nullable=True)
    name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    businesses = relationship("Business", back_populates="owner")


class Business(Base):
    __tablename__ = "businesses"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    owner_user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    archetype = Column(String(50), nullable=False)
    employees = Column(Integer, default=1)

    sales_daily_avg = Column(Numeric(12, 2), nullable=True)
    rent_month = Column(Numeric(12, 2), nullable=True)
    utilities_month = Column(Numeric(12, 2), nullable=True)
    owner_withdrawals_month = Column(Numeric(12, 2), nullable=True)

    cash_now = Column(Numeric(12, 2), nullable=True)
    cash_min_safe = Column(Numeric(12, 2), nullable=True)

    pain_point = Column(String(100), nullable=True)
    onboarding_step = Column(Integer, default=0)
    onboarding_completed = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="businesses")
    messages = relationship("Message", back_populates="business")
    decisions = relationship("Decision", back_populates="business")
    weekly_metrics = relationship("WeeklyMetric", back_populates="business")
    products = relationship("Product", back_populates="business")
    procedures = relationship("Procedure", back_populates="business")
    integrations = relationship("Integration", back_populates="business")
    memory_daily = relationship("BusinessMemoryDaily", backref="business")
    memory_facts = relationship("BusinessMemoryFact", backref="business")


class WeeklyMetric(Base):
    __tablename__ = "weekly_metrics"
    __table_args__ = (UniqueConstraint("business_id", "week_start", name="uq_weekly_metrics_business"),)

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    week_start = Column(Date, nullable=False)

    sales_total = Column(Numeric(12, 2), nullable=True)
    purchases_total = Column(Numeric(12, 2), nullable=True)
    expenses_total = Column(Numeric(12, 2), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="weekly_metrics")


class Product(Base):
    __tablename__ = "products"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    name = Column(String(255), nullable=False)

    stock_now = Column(Integer, nullable=True)
    stock_min = Column(Integer, nullable=True)

    unit_cost = Column(Numeric(10, 2), nullable=True)
    unit_price = Column(Numeric(10, 2), nullable=True)

    last_sale = Column(Date, nullable=True)
    active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="products")


class Decision(Base):
    __tablename__ = "decisions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    week_start = Column(Date, nullable=False, default=date.today)

    decision_code = Column(String(50), nullable=False)
    decision_type = Column(String(1), nullable=False)
    priority_level = Column(Integer, nullable=False)
    impact_level = Column(String(10), nullable=False)

    rule = Column(Text, nullable=False)
    diagnosis = Column(Text, nullable=False)
    risk_if_no_action = Column(Text, nullable=True)
    expected_benefit = Column(Text, nullable=True)

    option_1 = Column(JSON, nullable=True)
    option_2 = Column(JSON, nullable=True)
    do_not_do = Column(JSON, nullable=True)

    blocked_by = Column(String(36), nullable=True)
    blocks_lower_until = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="decisions")
    authorizations = relationship("Authorization", back_populates="decision")


class Authorization(Base):
    __tablename__ = "authorizations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    decision_id = Column(String(36), ForeignKey("decisions.id"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)

    chosen_option = Column(String(20), nullable=False)
    confirmed = Column(Boolean, default=False)
    executed = Column(Boolean, default=False)
    executed_at = Column(DateTime, nullable=True)
    execution_log = Column(JSON, nullable=True)
    user_feedback = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    decision = relationship("Decision", back_populates="authorizations")


class Procedure(Base):
    __tablename__ = "procedures"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    title = Column(String(255), nullable=False)
    steps = Column(JSON, nullable=False)
    times_used = Column(Integer, default=0)
    last_used = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="procedures")


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    channel = Column(String(20), nullable=False)
    role = Column(String(10), nullable=False)
    content = Column(Text, nullable=False)
    meta = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="messages")


class Integration(Base):
    __tablename__ = "integrations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    provider = Column(String(30), nullable=False)
    status = Column(String(20), nullable=False)
    scopes = Column(JSON, nullable=False)
    authorized_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    authorized_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    meta = Column(JSON, nullable=True)

    business = relationship("Business", back_populates="integrations")


class BusinessMemoryDaily(Base):
    __tablename__ = "business_memory_daily"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    day = Column(Date, nullable=False, default=date.today)
    decisions_taken = Column(JSON, nullable=True)
    new_facts = Column(JSON, nullable=True)
    pending_items = Column(JSON, nullable=True)
    alerts = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class BusinessMemoryFact(Base):
    __tablename__ = "business_memory_facts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    fact = Column(Text, nullable=False)
    source = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)