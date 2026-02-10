import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, Index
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
    decisions = relationship("Decision", back_populates="business")
    weekly_metrics = relationship("WeeklyMetric", back_populates="business")
    products = relationship("Product", back_populates="business")
    procedures = relationship("Procedure", back_populates="business")
    integrations = relationship("Integration", back_populates="business")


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
    """Autorización de decisión con logging para ML training."""
    __tablename__ = "authorizations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    decision_id = Column(String(36), ForeignKey("decisions.id"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)

    chosen_option = Column(String(20), nullable=False)  # 'option_1', 'option_2', 'none'
    confirmed = Column(Boolean, default=False)
    executed = Column(Boolean, default=False)
    executed_at = Column(DateTime, nullable=True)
    execution_log = Column(JSON, nullable=True)
    user_feedback = Column(Text, nullable=True)
    
    # === Campos para ML Training ===
    # Snapshot del contexto al momento de la decisión
    context_snapshot = Column(JSON, nullable=True)
    
    # Calidad de datos usados (0.0 - 1.0)
    data_quality_score = Column(Numeric(3, 2), nullable=True)
    
    # Scores ML si se usaron
    ml_scores = Column(JSON, nullable=True)  # {"execution_prob": 0.7, "impact_score": 0.5}
    
    # Resultado observado (para feedback loop)
    outcome_measured = Column(Boolean, default=False)
    outcome_delta = Column(JSON, nullable=True)  # {"cash_delta": 5000, "sales_delta": 10}
    outcome_measured_at = Column(DateTime, nullable=True)
    
    # === Feedback del usuario (Good/Bad) ===
    feedback_rating = Column(String(10), nullable=True)  # 'good', 'bad', None
    feedback_comment = Column(Text, nullable=True)  # Comentario opcional
    feedback_at = Column(DateTime, nullable=True)
    
    # Para reinforcement learning
    reward_signal = Column(Numeric(4, 2), nullable=True)  # -1.0 a 1.0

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
    """
    Log detallado de cada decisión mostrada.
    Para auditoría y entrenamiento de modelos.
    """
    __tablename__ = "decision_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    
    # Mensaje original del usuario
    user_message = Column(Text, nullable=True)
    
    # Intención detectada
    detected_intent = Column(String(50), nullable=True)
    intent_confidence = Column(Numeric(5, 4), nullable=True)
    
    # Evaluación de reglas
    candidates_count = Column(Integer, default=0)  # Cuántas reglas aplicaron
    candidates_codes = Column(JSON, nullable=True)  # ["B01_CAJA", "B02_STOCK", ...]
    
    # Decisión seleccionada
    selected_decision_code = Column(String(50), nullable=True)
    selected_reason = Column(String(100), nullable=True)  # 'priority_1', 'highest_score', 'ml_ranking'
    
    # Scoring details
    scoring_details = Column(JSON, nullable=True)  # {"base": 10, "risk": 5, "urgency": 3...}
    
    # Guardia regulatoria
    regulatory_blocked = Column(Boolean, default=False)
    regulatory_reason = Column(String(100), nullable=True)
    regulatory_derivation = Column(String(50), nullable=True)
    
    # ML
    ml_used = Column(Boolean, default=False)
    ml_model_version = Column(String(50), nullable=True)
    
    # Datos de calidad
    data_quality_score = Column(Numeric(3, 2), nullable=True)
    
    # Contexto snapshot (para debugging y training)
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
    
    # Archivo
    original_filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)  # Path en storage
    mime_type = Column(String(100), nullable=True)
    file_size = Column(Integer, nullable=True)  # Bytes
    
    # Clasificación
    doc_type = Column(String(50), nullable=True)  # 'ventas', 'gastos', 'stock', 'factura', 'ticket'
    doc_type_confidence = Column(Numeric(3, 2), nullable=True)
    
    # Estado del pipeline
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    current_stage = Column(String(30), nullable=True)  # ingestion, classification, extraction...
    error_message = Column(Text, nullable=True)
    
    # Calidad
    quality_score = Column(Numeric(3, 2), nullable=True)
    
    # Fechas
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
    
    # Tipo de dato
    data_type = Column(String(30), nullable=False)  # 'sale', 'expense', 'product', 'cash_entry'
    
    # Datos extraídos (JSON flexible)
    raw_data = Column(JSON, nullable=False)  # Datos originales extraídos
    normalized_data = Column(JSON, nullable=True)  # Datos normalizados
    
    # Validación
    validation_errors = Column(JSON, nullable=True)  # Lista de errores
    is_valid = Column(Boolean, default=False)
    
    # Estado
    status = Column(String(20), default="pending")  # pending, validated, reviewed, upserted, rejected
    
    # Corrección humana
    human_reviewed = Column(Boolean, default=False)
    human_corrections = Column(JSON, nullable=True)  # Cambios manuales
    reviewed_by = Column(String(36), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    
    # Target
    target_table = Column(String(50), nullable=True)  # 'sales', 'expenses', 'products'
    target_id = Column(String(36), nullable=True)  # ID del registro creado/actualizado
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
    source = Column(String(30), nullable=False)  # gmail, whatsapp, drive, upload, n8n
    task_id = Column(String(100), nullable=True)  # Celery task ID
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AutomationEvent(Base):
    """Log de eventos recibidos de n8n y otras fuentes."""
    __tablename__ = "automation_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    integration_id = Column(String(36), ForeignKey("integrations.id"), nullable=True)

    # Evento
    event_type = Column(String(50), nullable=False)  # file_received, message, sheet_updated...
    source = Column(String(30), nullable=False)       # n8n, api, manual
    source_event_id = Column(String(100), nullable=True)  # ID externo

    # Payload
    payload = Column(JSON, nullable=True)
    idempotency_key = Column(String(64), nullable=True)

    # Procesamiento
    status = Column(String(20), default="received")  # received, processing, completed, failed
    task_id = Column(String(100), nullable=True)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)

    # Decisiones generadas
    decisions_generated = Column(JSON, nullable=True)  # [decision_ids]
    
    # Timing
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

    # Task info
    task_name = Column(String(100), nullable=False)  # app.tasks.etl.process_file
    queue = Column(String(30), nullable=True)  # etl, ml, notifications
    
    # Input/Output
    args = Column(JSON, nullable=True)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    
    # Status
    status = Column(String(20), default="pending")  # pending, running, completed, failed, retrying
    retries = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)

    __table_args__ = (
        Index("ix_jobs_business_status", "business_id", "status"),
    )