"""
Webhook Gateway - Endpoints para n8n y fuentes externas.
Recibe eventos, valida idempotency, encola tareas Celery.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.core.idempotency import compute_idempotency_key, check_idempotency, register_idempotency
from app.core.structured_logging import check_rate_limit, AutomationLogger
from app.models import AutomationEvent, TaskJob

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


# === Schemas ===

class WebhookPayload(BaseModel):
    business_id: str
    source: str = "n8n"
    source_event_id: Optional[str] = None
    integration_id: Optional[str] = None
    idempotency_key: Optional[str] = None
    data: Dict[str, Any] = {}


class FileReceivedPayload(WebhookPayload):
    filename: str
    file_url: Optional[str] = None
    file_base64: Optional[str] = None
    doc_type_hint: Optional[str] = None


class MessagePayload(WebhookPayload):
    channel: str = "whatsapp"  # whatsapp, sms, email
    sender: str = ""
    content: str = ""
    is_audio: bool = False
    audio_url: Optional[str] = None


class SheetPayload(WebhookPayload):
    sheet_url: str = ""
    sheet_name: Optional[str] = None
    range: Optional[str] = None
    change_type: str = "update"  # update, insert, delete


class EmailPayload(WebhookPayload):
    from_email: str = ""
    subject: str = ""
    body: Optional[str] = None
    has_attachments: bool = False
    attachment_urls: list = []


class PriceAlertPayload(WebhookPayload):
    provider_name: str = ""
    provider_url: str = ""
    products: list = []  # [{name, old_price, new_price}]


class MercadoLibrePayload(WebhookPayload):
    event_subtype: str = "sale"  # sale/question/stock_change
    item_id: str = ""
    order_id: Optional[str] = None
    question_text: Optional[str] = None
    quantity_sold: Optional[int] = None
    price: Optional[float] = None
    current_stock: Optional[int] = None


class BankNotificationPayload(WebhookPayload):
    bank_name: str = ""
    notification_type: str = "transfer_in"  # transfer_in/transfer_out/payment/debit
    amount: float = 0.0
    currency: str = "ARS"
    description: str = ""
    sender_or_recipient: str = ""
    date: str = ""


class AfipAlertPayload(WebhookPayload):
    alert_type: str = "vencimiento_iva"  # vencimiento_iva/vencimiento_iibb/nueva_factura/retencion
    due_date: str = ""
    amount: Optional[float] = None
    tax_type: str = ""
    period: str = ""
    description: str = ""


class SocialMessagePayload(WebhookPayload):
    platform: str = "instagram"  # instagram/facebook
    message_type: str = "dm"  # dm/comment/mention
    sender_name: str = ""
    sender_id: str = ""
    content: str = ""
    post_id: Optional[str] = None
    is_story_reply: bool = False


class TelegramPayload(WebhookPayload):
    chat_id: str = ""
    sender_name: str = ""
    content: str = ""
    is_group: bool = False
    has_photo: bool = False
    photo_url: Optional[str] = None


class DeliveryPayload(WebhookPayload):
    platform: str = "rappi"  # rappi/pedidosya/other
    order_id: str = ""
    order_status: str = "new"  # new/preparing/dispatched/delivered/cancelled
    items: list = []
    total: float = 0.0
    customer_name: str = ""
    delivery_address: str = ""
    estimated_time: Optional[int] = None


class CompetitorPayload(WebhookPayload):
    competitor_name: str = ""
    products: list = []  # [{product_name, price}]


class ExpiryCheckPayload(WebhookPayload):
    pass  # Solo necesita business_id


class DemandPredictionPayload(WebhookPayload):
    pass  # Trigger semanal, solo necesita business_id


class WebhookResponse(BaseModel):
    success: bool
    event_id: Optional[str] = None
    task_id: Optional[str] = None
    is_duplicate: bool = False
    message: Optional[str] = None


# === Helper ===

def create_event_and_enqueue(
    db: Session,
    event_type: str,
    payload: WebhookPayload,
) -> WebhookResponse:
    """Crea evento, verifica idempotency, encola tarea."""
    
    # Rate limit
    if not check_rate_limit(payload.business_id, max_requests=100, window_seconds=3600):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    # Idempotency check
    idem_key = payload.idempotency_key
    if idem_key:
        is_dup, existing_task = check_idempotency(db, idem_key)
        if is_dup:
            return WebhookResponse(
                success=True,
                is_duplicate=True,
                task_id=existing_task,
                message="Event already processed",
            )
    
    # Crear evento
    event = AutomationEvent(
        business_id=payload.business_id,
        integration_id=payload.integration_id,
        event_type=event_type,
        source=payload.source,
        source_event_id=payload.source_event_id,
        payload=payload.data,
        idempotency_key=idem_key,
        status="received",
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    
    # Encolar tarea Celery
    from app.tasks.etl import process_automation
    
    task = process_automation.delay(
        event_id=event.id,
        business_id=payload.business_id,
        event_type=event_type,
        payload=payload.data,
    )
    
    # Registrar TaskJob
    job = TaskJob(
        celery_task_id=task.id,
        business_id=payload.business_id,
        task_name=f"automation.{event_type}",
        queue="etl",
        args={"event_id": event.id, "event_type": event_type},
    )
    db.add(job)
    
    # Actualizar evento con task_id
    event.task_id = task.id
    event.status = "queued"
    db.commit()
    
    # Registrar idempotency
    if idem_key:
        register_idempotency(db, idem_key, payload.source, task.id, payload.business_id)
    
    return WebhookResponse(
        success=True,
        event_id=event.id,
        task_id=task.id,
        message=f"Event queued for processing",
    )


# === Endpoints ===

@router.post("/file-received", response_model=WebhookResponse)
def webhook_file_received(
    payload: FileReceivedPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Nuevo archivo recibido (Gmail adjunto, Google Drive, upload).
    
    Procesamiento:
    1. Clasificar tipo de documento
    2. ETL: extraer → normalizar → validar
    3. Analizar: comparar histórico, detectar anomalías
    4. Generar decisiones si corresponde
    """
    payload.data.update({
        "filename": payload.filename,
        "file_url": payload.file_url,
        "doc_type_hint": payload.doc_type_hint,
    })
    return create_event_and_enqueue(db, "file_received", payload)


@router.post("/whatsapp-message", response_model=WebhookResponse)
def webhook_whatsapp_message(
    payload: MessagePayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Mensaje de WhatsApp.
    
    Procesamiento:
    1. Clasificar intención (pedido, reclamo, consulta)
    2. Extraer señales ("no hay stock", "caro", etc.)
    3. Si es audio, transcribir con Whisper
    4. Generar decisiones si corresponde
    """
    payload.data.update({
        "channel": payload.channel,
        "sender": payload.sender,
        "content": payload.content,
        "is_audio": payload.is_audio,
        "audio_url": payload.audio_url,
    })
    return create_event_and_enqueue(db, "whatsapp_message", payload)


@router.post("/sheet-updated", response_model=WebhookResponse)
def webhook_sheet_updated(
    payload: SheetPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Cambio en Google Sheet.
    
    Procesamiento:
    1. Descargar datos actualizados
    2. Validar estructura y detectar errores
    3. Consolidar con DB interna
    4. Calcular KPIs y detectar patrones
    """
    payload.data.update({
        "sheet_url": payload.sheet_url,
        "sheet_name": payload.sheet_name,
        "range": payload.range,
        "change_type": payload.change_type,
    })
    return create_event_and_enqueue(db, "sheet_updated", payload)


@router.post("/email-received", response_model=WebhookResponse)
def webhook_email_received(
    payload: EmailPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Email clasificado recibido.
    
    Procesamiento:
    1. Clasificar (proveedor, cliente, servicio)
    2. Extraer adjuntos → pipeline ETL
    3. Vincular a compras/costos
    4. Detectar urgencias
    """
    payload.data.update({
        "from_email": payload.from_email,
        "subject": payload.subject,
        "body": payload.body,
        "has_attachments": payload.has_attachments,
        "attachment_urls": payload.attachment_urls,
    })
    return create_event_and_enqueue(db, "email_received", payload)


@router.post("/price-alert", response_model=WebhookResponse)
def webhook_price_alert(
    payload: PriceAlertPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Alerta de cambio de precios de proveedor.
    
    Procesamiento:
    1. Comparar precios vs compras reales
    2. Detectar oportunidades
    3. Alertar si hay proveedores más baratos
    """
    payload.data.update({
        "provider_name": payload.provider_name,
        "provider_url": payload.provider_url,
        "products": payload.products,
    })
    return create_event_and_enqueue(db, "price_alert", payload)


@router.post("/mercadolibre-event", response_model=WebhookResponse)
def webhook_mercadolibre_event(
    payload: MercadoLibrePayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Evento de MercadoLibre (venta, pregunta, cambio de stock).
    """
    payload.data.update({
        "event_subtype": payload.event_subtype,
        "item_id": payload.item_id,
        "order_id": payload.order_id,
        "question_text": payload.question_text,
        "quantity_sold": payload.quantity_sold,
        "price": payload.price,
        "current_stock": payload.current_stock,
    })
    return create_event_and_enqueue(db, "mercadolibre_event", payload)


@router.post("/bank-notification", response_model=WebhookResponse)
def webhook_bank_notification(
    payload: BankNotificationPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Notificación bancaria (transferencia, pago, débito).
    """
    payload.data.update({
        "bank_name": payload.bank_name,
        "notification_type": payload.notification_type,
        "amount": payload.amount,
        "currency": payload.currency,
        "description": payload.description,
        "sender_or_recipient": payload.sender_or_recipient,
        "date": payload.date,
    })
    return create_event_and_enqueue(db, "bank_notification", payload)


@router.post("/afip-alert", response_model=WebhookResponse)
def webhook_afip_alert(
    payload: AfipAlertPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Alerta de AFIP (vencimiento, factura, retención).
    """
    payload.data.update({
        "alert_type": payload.alert_type,
        "due_date": payload.due_date,
        "amount": payload.amount,
        "tax_type": payload.tax_type,
        "period": payload.period,
        "description": payload.description,
    })
    return create_event_and_enqueue(db, "afip_alert", payload)


@router.post("/social-message", response_model=WebhookResponse)
def webhook_social_message(
    payload: SocialMessagePayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Mensaje de Instagram/Facebook (DM, comentario, mención).
    """
    payload.data.update({
        "platform": payload.platform,
        "message_type": payload.message_type,
        "sender_name": payload.sender_name,
        "sender_id": payload.sender_id,
        "content": payload.content,
        "post_id": payload.post_id,
        "is_story_reply": payload.is_story_reply,
    })
    return create_event_and_enqueue(db, "social_message", payload)


@router.post("/telegram-message", response_model=WebhookResponse)
def webhook_telegram_message(
    payload: TelegramPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Mensaje de Telegram Bot.
    """
    payload.data.update({
        "chat_id": payload.chat_id,
        "sender_name": payload.sender_name,
        "content": payload.content,
        "is_group": payload.is_group,
        "has_photo": payload.has_photo,
        "photo_url": payload.photo_url,
    })
    return create_event_and_enqueue(db, "telegram_message", payload)


@router.post("/delivery-order", response_model=WebhookResponse)
def webhook_delivery_order(
    payload: DeliveryPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Pedido de plataforma delivery (Rappi, PedidosYa).
    """
    payload.data.update({
        "platform": payload.platform,
        "order_id": payload.order_id,
        "order_status": payload.order_status,
        "items": payload.items,
        "total": payload.total,
        "customer_name": payload.customer_name,
        "delivery_address": payload.delivery_address,
        "estimated_time": payload.estimated_time,
    })
    return create_event_and_enqueue(db, "delivery_order", payload)


@router.post("/expiry-check", response_model=WebhookResponse)
def webhook_expiry_check(
    payload: ExpiryCheckPayload,
    db: Session = Depends(get_db),
):
    """
    Trigger manual o cron: Chequeo de productos por vencer.
    """
    return create_event_and_enqueue(db, "expiry_check", payload)


@router.post("/competitor-prices", response_model=WebhookResponse)
def webhook_competitor_prices(
    payload: CompetitorPayload,
    db: Session = Depends(get_db),
):
    """
    n8n trigger: Precios de competidores capturados.
    """
    payload.data.update({
        "competitor_name": payload.competitor_name,
        "products": payload.products,
    })
    return create_event_and_enqueue(db, "competitor_prices", payload)


@router.post("/demand-prediction", response_model=WebhookResponse)
def webhook_demand_prediction(
    payload: DemandPredictionPayload,
    db: Session = Depends(get_db),
):
    """
    Trigger semanal: Ejecutar predicción de demanda.
    """
    return create_event_and_enqueue(db, "demand_prediction", payload)


# === Status ===

@router.get("/event/{event_id}")
def get_event_status(
    event_id: str,
    db: Session = Depends(get_db),
):
    """Obtiene estado de un evento."""
    event = db.query(AutomationEvent).filter(
        AutomationEvent.id == event_id
    ).first()
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    return {
        "event_id": event.id,
        "status": event.status,
        "event_type": event.event_type,
        "result": event.result,
        "decisions_generated": event.decisions_generated,
        "error": event.error,
        "duration_ms": event.duration_ms,
        "received_at": event.received_at.isoformat() if event.received_at else None,
        "completed_at": event.completed_at.isoformat() if event.completed_at else None,
    }


@router.get("/events/{business_id}")
def list_events(
    business_id: str,
    status: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Lista eventos de un negocio."""
    query = db.query(AutomationEvent).filter(
        AutomationEvent.business_id == business_id
    )
    if status:
        query = query.filter(AutomationEvent.status == status)
    
    events = query.order_by(AutomationEvent.received_at.desc()).limit(limit).all()
    
    return {
        "business_id": business_id,
        "count": len(events),
        "events": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "source": e.source,
                "status": e.status,
                "received_at": e.received_at.isoformat() if e.received_at else None,
            }
            for e in events
        ],
    }
