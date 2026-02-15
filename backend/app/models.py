import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, Index
from sqlalchemy.orm import relationship

from app.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


# =============================================================================
# AUTENTICACIÓN
# =============================================================================

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)

    # Identificación
    email = Column(String(255), unique=True, nullable=False, index=True)
    email_verified = Column(Boolean, default=False)
    phone = Column(String(20), unique=True, nullable=True, index=True)
    phone_verified = Column(Boolean, default=False)

    # Autenticación
    password_hash = Column(String(255), nullable=False)

    # Perfil
    name = Column(String(255), nullable=True)

    # Seguridad
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime, nullable=True)
    last_login = Column(DateTime, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True)  # Soft delete

    businesses = relationship("Business", back_populates="owner")
    verification_codes = relationship("VerificationCode", back_populates="user")
    refresh_tokens = relationship("RefreshToken", back_populates="user")
    auth_logs = relationship("AuthLog", back_populates="user")


class VerificationCode(Base):
    """Códigos de verificación para email y teléfono."""
    __tablename__ = "verification_codes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Tipo de verificación
    type = Column(String(20), nullable=False)  # 'email' o 'phone'

    # Código
    code = Column(String(10), nullable=False)

    # Expiración
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)

    # Metadata
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="verification_codes")


class RefreshToken(Base):
    """Tokens de refresco para sesiones persistentes."""
    __tablename__ = "refresh_tokens"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Token (hasheado)
    token_hash = Column(String(255), unique=True, nullable=False)

    # Expiración
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)

    # Metadata
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    device_info = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="refresh_tokens")


class AuthLog(Base):
    """Log de eventos de autenticación para auditoría."""
    __tablename__ = "auth_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Evento
    event_type = Column(String(50), nullable=False)  # 'login', 'logout', 'failed_login', etc
    success = Column(Boolean, nullable=False)

    # Contexto
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)

    # Detalles
    details = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="auth_logs")


# =============================================================================
# NEGOCIO
# =============================================================================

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
    conversations = relationship("Conversation", back_populates="business")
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

    decision_version = Column(Integer, default=1)
    source = Column(String(20), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="decisions")
    authorizations = relationship("Authorization", back_populates="decision")


class Authorization(Base):
    """Autorización de decisión con logging para ML training."""
    __tablename__ = "authorizations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    decision_id = Column(String(36), ForeignKey("decisions.id"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)

    chosen_option = Column(String(20), nullable=False)  # 'option_1', 'option_2', 'none'
    confirmed = Column(Boolean, default=False)
    confirmed_at = Column(DateTime, nullable=True)
    executed = Column(Boolean, default=False)
    executed_at = Column(DateTime, nullable=True)
    execution_status = Column(String(20), default="planned")
    failure_reason = Column(Text, nullable=True)
    execution_log = Column(JSON, nullable=True)
    user_feedback = Column(Text, nullable=True)

    # === Campos para ML Training ===
    context_snapshot = Column(JSON, nullable=True)
    data_quality_score = Column(Numeric(3, 2), nullable=True)
    ml_scores = Column(JSON, nullable=True)

    # Resultado observado (para feedback loop)
    outcome_measured = Column(Boolean, default=False)
    outcome_delta = Column(JSON, nullable=True)
    outcome_measured_at = Column(DateTime, nullable=True)

    # === Feedback del usuario (Good/Bad) ===
    feedback_rating = Column(String(10), nullable=True)
    feedback_comment = Column(Text, nullable=True)
    feedback_at = Column(DateTime, nullable=True)

    # Para reinforcement learning
    reward_signal = Column(Numeric(4, 2), nullable=True)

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


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    title = Column(String(255), nullable=True)
    type = Column(String(20), default="general")
    meta = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation")


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=True)
    channel = Column(String(20), nullable=False)
    role = Column(String(10), nullable=False)
    content = Column(Text, nullable=False)
    meta = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="messages")
    conversation = relationship("Conversation", back_populates="messages")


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


# =============================================================================
# MEMORIA DEL NEGOCIO
# =============================================================================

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


# =============================================================================
# NLP & ML
# =============================================================================

class NLPPrediction(Base):
    """Logging de predicciones NLP para entrenar el clasificador."""
    __tablename__ = "nlp_predictions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=True)

    original_text = Column(Text, nullable=False)
    normalized_text = Column(Text, nullable=True)

    predicted_category = Column(String(30), nullable=True)
    confidence_score = Column(Numeric(5, 4), nullable=True)
    all_scores = Column(JSON, nullable=True)

    extracted_money = Column(JSON, nullable=True)
    extracted_daily = Column(Numeric(12, 2), nullable=True)

    user_corrected = Column(Boolean, default=False)
    corrected_category = Column(String(30), nullable=True)

    method_used = Column(String(30), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    corrected_at = Column(DateTime, nullable=True)


class DecisionLog(Base):
    """Log detallado de cada decisión mostrada para auditoría y entrenamiento."""
    __tablename__ = "decision_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)

    user_message = Column(Text, nullable=True)

    detected_intent = Column(String(50), nullable=True)
    intent_confidence = Column(Numeric(5, 4), nullable=True)

    candidates_count = Column(Integer, default=0)
    candidates_codes = Column(JSON, nullable=True)

    selected_decision_code = Column(String(50), nullable=True)
    selected_reason = Column(String(100), nullable=True)

    scoring_details = Column(JSON, nullable=True)

    regulatory_blocked = Column(Boolean, default=False)
    regulatory_reason = Column(String(100), nullable=True)
    regulatory_derivation = Column(String(50), nullable=True)

    ml_used = Column(Boolean, default=False)
    ml_model_version = Column(String(50), nullable=True)

    data_quality_score = Column(Numeric(3, 2), nullable=True)
    context_snapshot = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)


# =============================================================================
# ETL PIPELINE
# =============================================================================

class Attachment(Base):
    """Metadatos de archivos subidos por usuarios."""
    __tablename__ = "attachments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)

    original_filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)
    mime_type = Column(String(100), nullable=True)
    file_size = Column(Integer, nullable=True)

    doc_type = Column(String(50), nullable=True)
    doc_type_confidence = Column(Numeric(3, 2), nullable=True)

    status = Column(String(20), default="pending")
    current_stage = Column(String(30), nullable=True)
    error_message = Column(Text, nullable=True)

    quality_score = Column(Numeric(3, 2), nullable=True)

    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)

    business = relationship("Business")
    staging_data = relationship("StagingData", back_populates="attachment")

    __table_args__ = (
        Index("ix_attachments_business_status", "business_id", "status"),
    )


class StagingData(Base):
    """Datos extraídos de archivos antes de upsert a tablas core."""
    __tablename__ = "staging_data"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    attachment_id = Column(String(36), ForeignKey("attachments.id"), nullable=False)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)

    data_type = Column(String(30), nullable=False)

    raw_data = Column(JSON, nullable=False)
    normalized_data = Column(JSON, nullable=True)

    validation_errors = Column(JSON, nullable=True)
    is_valid = Column(Boolean, default=False)

    status = Column(String(20), default="pending")

    human_reviewed = Column(Boolean, default=False)
    human_corrections = Column(JSON, nullable=True)
    reviewed_by = Column(String(36), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    target_table = Column(String(50), nullable=True)
    target_id = Column(String(36), nullable=True)
    upserted_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    attachment = relationship("Attachment", back_populates="staging_data")

    __table_args__ = (
        Index("ix_staging_business_status", "business_id", "status"),
    )


# =============================================================================
# AUTOMATION INFRASTRUCTURE
# =============================================================================

class IdempotencyKey(Base):
    """Previene reprocesamiento de eventos/archivos duplicados."""
    __tablename__ = "idempotency_keys"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    key = Column(String(64), unique=True, nullable=False, index=True)
    source = Column(String(30), nullable=False)
    task_id = Column(String(100), nullable=True)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    meta_data = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AutomationEvent(Base):
    """Log de eventos recibidos de n8n y otras fuentes."""
    __tablename__ = "automation_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    integration_id = Column(String(36), ForeignKey("integrations.id"), nullable=True)

    event_type = Column(String(50), nullable=False)
    source = Column(String(30), nullable=False)
    source_event_id = Column(String(100), nullable=True)

    payload = Column(JSON, nullable=True)
    idempotency_key = Column(String(64), nullable=True)

    status = Column(String(20), default="received")
    task_id = Column(String(100), nullable=True)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)

    decisions_generated = Column(JSON, nullable=True)

    received_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)

    __table_args__ = (
        Index("ix_events_business_status", "business_id", "status"),
        Index("ix_events_source", "source", "event_type"),
    )


class TaskJob(Base):
    """Tracking de tareas Celery."""
    __tablename__ = "task_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    celery_task_id = Column(String(100), unique=True, nullable=False, index=True)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)

    task_name = Column(String(100), nullable=False)
    queue = Column(String(30), nullable=True)

    args = Column(JSON, nullable=True)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)

    status = Column(String(20), default="pending")
    retries = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)

    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)

    __table_args__ = (
        Index("ix_jobs_business_status", "business_id", "status"),
    )

# =============================================================================
# PERIODIC ANALYSIS & REMINDERS
# =============================================================================

class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)

    reminder_type = Column(String(20), nullable=False)
    status = Column(String(20), default="pending")
    due_date = Column(Date, nullable=False)
    message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    dismissed_at = Column(DateTime, nullable=True)
    acted_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_reminders_business_status", "business_id", "status"),
    )


# =============================================================================
# CREDENCIALES Y PERFILES EXTERNOS
# =============================================================================

class ServiceCredential(Base):
    """Credenciales encriptadas para servicios externos."""
    __tablename__ = "service_credentials"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    integration_id = Column(String(36), ForeignKey("integrations.id"), nullable=False)

    credential_type = Column(String(30), nullable=False)  # 'oauth_token', 'api_key', 'password'
    encrypted_data = Column(Text, nullable=False)          # Fernet encrypted JSON
    expires_at = Column(DateTime, nullable=True)
    last_used = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    integration = relationship("Integration")

    __table_args__ = (
        Index("ix_creds_business_integration", "business_id", "integration_id"),
    )


class WebProfile(Base):
    """Perfiles de login para sitios web genéricos."""
    __tablename__ = "web_profiles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)

    site_name = Column(String(100), nullable=False)    # "MercadoLibre", "Rappi Panel"
    site_url = Column(String(500), nullable=False)     # URL de login
    credential_id = Column(String(36), ForeignKey("service_credentials.id"), nullable=True)
    login_method = Column(String(30), default="form")  # 'form', 'oauth', 'api_key'
    selectors = Column(JSON, nullable=True)            # CSS selectors para campos login
    notes = Column(Text, nullable=True)

    active = Column(Boolean, default=True)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    credential = relationship("ServiceCredential")

    __table_args__ = (
        Index("ix_webprofiles_business", "business_id"),
    )


class PeriodicAnalysis(Base):
    __tablename__ = "periodic_analyses"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)

    analysis_type = Column(String(20), nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)

    summary = Column(JSON, nullable=True)
    decisions = Column(JSON, nullable=True)
    trends = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_periodic_business_type", "business_id", "analysis_type"),
    )


# =============================================================================
# NUEVAS AUTOMATIZACIONES
# =============================================================================

class ProductExpiry(Base):
    """Productos perecederos con fecha de vencimiento."""
    __tablename__ = "product_expiries"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    product_name = Column(String(255), nullable=False)
    batch_id = Column(String(100), nullable=True)
    expiry_date = Column(Date, nullable=False)
    quantity = Column(Integer, default=1)
    category = Column(String(50), nullable=True)  # lacteos, carnes, bebidas, etc
    alerted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_expiry_business_date", "business_id", "expiry_date"),
    )


class CompetitorPrice(Base):
    """Precios de competidores para análisis comparativo."""
    __tablename__ = "competitor_prices"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    competitor_name = Column(String(255), nullable=False)
    product_name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)
    our_price = Column(Float, nullable=True)
    source = Column(String(100), nullable=True)  # "manual", "scraper", "n8n"
    captured_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_competitor_business_name", "business_id", "competitor_name"),
    )

