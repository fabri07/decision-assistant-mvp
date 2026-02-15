from datetime import date, datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, EmailStr, model_validator, ConfigDict


class UserBase(BaseModel):
    phone: str
    email: Optional[EmailStr] = None
    name: Optional[str] = None


class UserCreate(UserBase):
    @model_validator(mode='before')
    @classmethod
    def check_phone(cls, values):
        if isinstance(values, dict) and not values.get("phone"):
            raise ValueError("phone is required")
        return values


class UserLogin(BaseModel):
    identifier: str


class UserOut(UserBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    created_at: datetime


class AuthResponse(BaseModel):
    message: str
    user_id: str
    business_id: str


class BusinessBase(BaseModel):
    archetype: str
    employees: int = 1
    sales_daily_avg: Optional[float] = None
    rent_month: Optional[float] = None
    utilities_month: Optional[float] = None
    owner_withdrawals_month: Optional[float] = None
    cash_now: Optional[float] = None
    cash_min_safe: Optional[float] = None
    pain_point: Optional[str] = None
    onboarding_step: int = 0
    onboarding_completed: bool = False


class BusinessCreate(BusinessBase):
    owner_user_id: str


class BusinessOut(BusinessBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    owner_user_id: str
    created_at: datetime
    updated_at: datetime


class WeeklyMetricCreate(BaseModel):
    business_id: str
    week_start: date
    sales_total: Optional[float] = None
    purchases_total: Optional[float] = None
    expenses_total: Optional[float] = None


class WeeklyMetricOut(WeeklyMetricCreate):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    created_at: datetime


class ProductCreate(BaseModel):
    business_id: str
    name: str
    stock_now: Optional[int] = None
    stock_min: Optional[int] = None
    unit_cost: Optional[float] = None
    unit_price: Optional[float] = None
    last_sale: Optional[date] = None
    active: bool = True


class ProductOut(ProductCreate):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    created_at: datetime
    updated_at: datetime


class DecisionCreate(BaseModel):
    business_id: str
    week_start: date
    decision_code: str
    decision_type: str
    priority_level: int
    impact_level: str
    rule: str
    diagnosis: str
    risk_if_no_action: Optional[str] = None
    expected_benefit: Optional[str] = None
    option_1: Optional[Dict[str, Any]] = None
    option_2: Optional[Dict[str, Any]] = None
    do_not_do: Optional[Dict[str, Any]] = None
    blocked_by: Optional[str] = None
    blocks_lower_until: Optional[datetime] = None


class DecisionOut(DecisionCreate):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    created_at: datetime


class AuthorizationCreate(BaseModel):
    user_id: str
    chosen_option: str
    confirmed: bool = False


class AuthorizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    decision_id: str
    user_id: str
    chosen_option: str
    confirmed: bool
    executed: bool
    executed_at: Optional[datetime] = None
    execution_log: Optional[Dict[str, Any]] = None
    user_feedback: Optional[str] = None
    created_at: datetime


class ProcedureCreate(BaseModel):
    business_id: str
    title: str
    steps: list


class ProcedureOut(ProcedureCreate):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    times_used: int
    last_used: Optional[date] = None
    created_at: datetime
    updated_at: datetime



class ConversationCreate(BaseModel):
    business_id: str
    title: Optional[str] = None
    type: str = "general"
    meta: Optional[Dict[str, Any]] = None


class ConversationOut(ConversationCreate):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    business_id: str
    conversation_id: Optional[str] = None
    channel: str
    role: str
    content: str
    meta: Optional[Dict[str, Any]] = None


class MessageOut(MessageCreate):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    created_at: datetime


class IntegrationCreate(BaseModel):
    business_id: str
    provider: str
    status: str
    scopes: Dict[str, Any]
    authorized_by: Optional[str] = None
    authorized_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    meta: Optional[Dict[str, Any]] = None


class IntegrationOut(IntegrationCreate):
    model_config = ConfigDict(from_attributes=True)
    
    id: str


# =============================================================================
# INTEGRACIONES Y CREDENCIALES
# =============================================================================

class ServiceCredentialCreate(BaseModel):
    credential_type: str  # 'oauth_token', 'api_key', 'password'
    credential_data: Dict[str, Any]
    expires_at: Optional[datetime] = None


class ServiceCredentialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    business_id: str
    integration_id: str
    credential_type: str
    expires_at: Optional[datetime] = None
    last_used: Optional[datetime] = None
    created_at: datetime


class WebProfileCreate(BaseModel):
    site_name: str
    site_url: str
    login_method: str = "form"
    username: Optional[str] = None
    password: Optional[str] = None
    api_key: Optional[str] = None
    selectors: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None


class WebProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    business_id: str
    site_name: str
    site_url: str
    login_method: str
    active: bool
    last_login_at: Optional[datetime] = None
    has_credentials: bool = False
    notes: Optional[str] = None
    created_at: datetime


class IntegrationStatusOut(BaseModel):
    provider: str
    name: str
    icon: str
    status: str  # 'connected', 'disconnected', 'pending', 'expired'
    integration_id: Optional[str] = None
    connected_at: Optional[datetime] = None
    last_used: Optional[datetime] = None
    scopes: Optional[Dict[str, Any]] = None


class ConnectProviderRequest(BaseModel):
    scopes: Optional[Dict[str, Any]] = None
    credentials: Optional[Dict[str, Any]] = None


# =============================================================================
# CHAT
# =============================================================================

class ChatRequest(BaseModel):
    user_id: str
    business_id: str
    conversation_id: Optional[str] = None
    message: str
    category_hint: Optional[str] = None
    channel: str = "web"


class ChatResponse(BaseModel):
    agent_message: str
    decision: Optional[DecisionOut] = None
    missing_data: bool = False
    missing_fields: Optional[list] = None
    conversation_id: Optional[str] = None
    conversation_title: Optional[str] = None
    
    # Campo para confirmación cuando confianza NLP es baja
    needs_category_confirmation: Optional[bool] = None
    prediction_id: Optional[str] = None
    suggested_category: Optional[str] = None
    category_confidence: Optional[float] = None
    top_categories: Optional[list] = None
