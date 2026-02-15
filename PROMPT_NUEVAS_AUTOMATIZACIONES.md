# Prompt para implementar 10 nuevas automatizaciones

## Contexto del proyecto

Tengo un proyecto full-stack con:
- **Frontend**: React 18 + Vite + Tailwind CSS en `frontend/`
- **Backend**: FastAPI + SQLAlchemy + SQLite en `backend/`
- **Arquitectura de automatizaciones**: Webhooks (n8n) → Celery tasks → Processors (4 etapas) → Decisiones en DB

### Arquitectura de procesamiento existente

El pipeline es: **Webhook recibe evento → crea AutomationEvent → encola Celery task → Processor ejecuta 4 etapas (classify → extract → analyze → decide) → persiste Decision en DB**

**Base class de procesadores** (`backend/app/automations/base.py`):
- Clase abstracta `AutomationProcessor` con atributo `name`
- Método `process(db, business_id, payload) -> Dict` que ejecuta las 4 etapas
- Métodos abstractos: `classify()`, `extract()`, `analyze()`, `decide()`
- `decide()` retorna `List[Dict]` donde cada dict tiene: `code`, `type`, `priority`, `impact`, `rule`, `diagnosis`, y opcionalmente `risk`, `benefit`, `option_1`, `option_2`
- Las decisiones se persisten como objetos `Decision` en la DB con `db.add()` + `db.commit()`

**Base class de conectores** (`backend/app/connectors/base.py`):
- Clase abstracta `BaseConnector` con atributo `channel`
- Métodos abstractos: `receive_event()`, `send_message()`, `normalize()`

**Registro de procesadores** (`backend/app/automations/__init__.py`):
- Función `get_processor(event_type)` con dict de factories
- Cada factory es una función simple que importa y retorna la instancia

**Webhooks** (`backend/app/routers/webhooks.py`):
- Cada webhook recibe un payload Pydantic (`WebhookPayload` base con `business_id`, `source`, `data`, `idempotency_key`)
- Función `create_event_and_enqueue()` maneja: rate limit → idempotency → AutomationEvent → Celery delay → TaskJob → WebhookResponse
- Respuesta estándar: `WebhookResponse(success, event_id, task_id, is_duplicate, message)`

**Modelo Decision** (`backend/app/models.py`):
- Campos: `id` (UUID), `business_id`, `decision_code`, `decision_type` (A/B/C), `priority_level` (1-4), `impact_level` (alto/normal), `rule`, `diagnosis`, `risk_if_no_action`, `expected_benefit`, `option_1` (JSON), `option_2` (JSON)

**Frontend** - Las automatizaciones se muestran en el sidebar izquierdo como constante hardcoded `AUTOMATIONS` en `frontend/src/components/LeftSidebar.jsx`, y las categorías rápidas en `frontend/src/components/CategoryButtons.jsx`.

### Códigos de decisión existentes (no duplicar)
- **Tipo A** (informativa): A1-A89 están usados. Usar A90+ para nuevos.
- **Tipo B** (requiere autorización): B1-B152 están usados. Usar B153+ para nuevos.
- **Tipo C** (derivación profesional): C1-C84 están usados. Usar C85+ para nuevos.

### Convenciones de naming
- Procesador: `class NombreProcessor(AutomationProcessor)` con `name = "nombre_en_snake_case"`
- Conector: `class NombreConnector(BaseConnector)` con `channel = "nombre"`
- Event type: `snake_case` (ej: `mercadolibre_event`, `bank_notification`)
- Decision code: `{TIPO}{NUMERO}_{DESCRIPCION_UPPER_SNAKE}` (ej: `A90_ML_SALES_SUMMARY`)
- Webhook endpoint: `/webhooks/nombre-con-guiones`

---

## TAREA: Implementar las siguientes 10 automatizaciones

### GRUPO A: Con n8n (6 automatizaciones con webhooks)

---

### 1. MercadoLibre — Monitorear ventas, stock, preguntas

**Archivos a crear:**
- `backend/app/connectors/mercadolibre.py` — Conector que normaliza eventos de MercadoLibre
- `backend/app/automations/mercadolibre_processor.py` — Procesador completo

**Archivo a modificar:**
- `backend/app/routers/webhooks.py` — Agregar endpoint `POST /webhooks/mercadolibre-event`
  - Crear schema `MercadoLibrePayload(WebhookPayload)` con campos: `event_subtype: str` (sale/question/stock_change), `item_id: str`, `order_id: Optional[str]`, `question_text: Optional[str]`, `quantity_sold: Optional[int]`, `price: Optional[float]`, `current_stock: Optional[int]`
- `backend/app/automations/__init__.py` — Registrar `"mercadolibre_event": _get_mercadolibre_processor`

**Lógica del procesador:**
- `classify()`: Determinar subtipo → `"sale"`, `"question"`, `"stock_alert"`, `"reputation_change"`
- `extract()`: Extraer datos del payload según subtipo
- `analyze()`:
  - Ventas: calcular volumen diario, detectar productos estrella, detectar caídas
  - Preguntas: detectar preguntas sin responder >2h, preguntas repetitivas (oportunidad FAQ)
  - Stock: detectar stock bajo (<5 unidades), stock agotado
- `decide()`: Generar decisiones:
  - `A90_ML_SALES_SUMMARY` (tipo A, prioridad 3): Resumen de ventas del día en ML
  - `A91_ML_UNANSWERED_QUESTIONS` (tipo A, prioridad 2): Alerta preguntas sin responder
  - `B153_ML_RESTOCK_ITEM` (tipo B, prioridad 2): Reponer stock de producto que se está agotando — option_1: "Reponer ahora X unidades", option_2: "Pausar publicación hasta reponer"
  - `B154_ML_PRICE_COMPETITIVENESS` (tipo B, prioridad 3): Ajustar precio si competencia lo tiene más barato — option_1: "Bajar precio a $X", option_2: "Mantener precio y mejorar descripción"

---

### 2. Banco (notificaciones por email) — Detectar transferencias y pagos

**Archivos a crear:**
- `backend/app/connectors/bank.py` — Conector para normalizar notificaciones bancarias
- `backend/app/automations/bank_processor.py` — Procesador

**Archivo a modificar:**
- `backend/app/routers/webhooks.py` — Agregar endpoint `POST /webhooks/bank-notification`
  - Schema `BankNotificationPayload(WebhookPayload)` con: `bank_name: str`, `notification_type: str` (transfer_in/transfer_out/payment/debit), `amount: float`, `currency: str = "ARS"`, `description: str`, `sender_or_recipient: str`, `date: str`
- `backend/app/automations/__init__.py` — Registrar `"bank_notification": _get_bank_processor`

**Lógica del procesador:**
- `classify()`: `"income"`, `"expense"`, `"payment_received"`, `"debit_charge"`
- `extract()`: Parsear montos, detectar concepto, identificar remitente/destinatario
- `analyze()`:
  - Ingresos: acumular cobros del día, detectar pagos esperados que llegaron
  - Egresos: detectar débitos automáticos inesperados, detectar montos anormalmente altos
  - Flujo: comparar ingresos vs egresos del día
- `decide()`:
  - `A92_BANK_DAILY_FLOW` (tipo A, prioridad 3): Resumen de movimientos bancarios del día
  - `A93_BANK_UNEXPECTED_DEBIT` (tipo A, prioridad 1): Alerta débito inesperado o monto anormal
  - `B155_BANK_RECONCILE_PAYMENT` (tipo B, prioridad 2): Conciliar pago recibido con factura pendiente — option_1: "Marcar factura #X como pagada", option_2: "No coincide, revisar manualmente"

---

### 3. AFIP/Facturación electrónica — Alertas de vencimientos

**Archivos a crear:**
- `backend/app/connectors/afip.py` — Conector
- `backend/app/automations/afip_processor.py` — Procesador

**Archivo a modificar:**
- `backend/app/routers/webhooks.py` — Agregar endpoint `POST /webhooks/afip-alert`
  - Schema `AfipAlertPayload(WebhookPayload)` con: `alert_type: str` (vencimiento_iva/vencimiento_iibb/nueva_factura/retencion), `due_date: str`, `amount: Optional[float]`, `tax_type: str`, `period: str`, `description: str`
- `backend/app/automations/__init__.py` — Registrar `"afip_alert": _get_afip_processor`

**Lógica del procesador:**
- `classify()`: `"tax_deadline"`, `"invoice_received"`, `"retention_notice"`, `"payment_plan"`
- `analyze()`:
  - Vencimientos: calcular días restantes, priorizar por urgencia
  - Facturas: validar datos, detectar errores comunes
  - Retenciones: acumular saldo a favor
- `decide()`:
  - `A94_AFIP_DEADLINE_7D` (tipo A, prioridad 2): Vencimiento impositivo en menos de 7 días
  - `A95_AFIP_DEADLINE_48H` (tipo A, prioridad 1, impacto alto): Vencimiento en menos de 48hs — urgente
  - `B156_AFIP_PREPARE_PAYMENT` (tipo B, prioridad 1): Preparar pago de obligación fiscal — option_1: "Reservar $X para pagar antes del vencimiento", option_2: "Consultar plan de pagos"
  - `C85_AFIP_TAX_COMPLEXITY` (tipo C, prioridad 2): Derivar a contador cuando la situación fiscal es compleja

---

### 4. Instagram/Facebook — Mensajes de clientes, pedidos por DM

**Archivos a crear:**
- `backend/app/connectors/instagram.py` — Conector para normalizar mensajes de IG/FB
- `backend/app/automations/social_media_processor.py` — Procesador

**Archivo a modificar:**
- `backend/app/routers/webhooks.py` — Agregar endpoint `POST /webhooks/social-message`
  - Schema `SocialMessagePayload(WebhookPayload)` con: `platform: str` (instagram/facebook), `message_type: str` (dm/comment/mention), `sender_name: str`, `sender_id: str`, `content: str`, `post_id: Optional[str]`, `is_story_reply: bool = False`
- `backend/app/automations/__init__.py` — Registrar `"social_message": _get_social_processor`

**Lógica del procesador:**
- `classify()`: `"order_request"`, `"price_inquiry"`, `"complaint"`, `"general_inquiry"`, `"spam"`
- `analyze()`:
  - Detectar intención de compra (palabras clave: "precio", "disponible", "envío", "quiero")
  - Detectar reclamos (palabras clave: "problema", "no llegó", "mal estado", "reclamo")
  - Contar mensajes sin responder
  - Detectar horarios pico de mensajes
- `decide()`:
  - `A96_SOCIAL_UNANSWERED` (tipo A, prioridad 2): Alerta mensajes sin responder >1h
  - `A97_SOCIAL_ORDER_DETECTED` (tipo A, prioridad 2): Pedido detectado en DM — incluir datos extraídos
  - `B157_SOCIAL_AUTO_RESPONSE` (tipo B, prioridad 3): Configurar respuesta automática para consultas frecuentes — option_1: "Activar auto-respuesta con precios", option_2: "Solo responder con horarios de atención"
  - `B158_SOCIAL_COMPLAINT_ACTION` (tipo B, prioridad 2): Actuar sobre reclamo en redes — option_1: "Responder públicamente y ofrecer solución", option_2: "Contactar por privado para resolver"

---

### 5. Telegram Bot — Canal alternativo para pedidos

**Archivos a crear:**
- `backend/app/connectors/telegram.py` — Conector
- `backend/app/automations/telegram_processor.py` — Procesador

**Archivo a modificar:**
- `backend/app/routers/webhooks.py` — Agregar endpoint `POST /webhooks/telegram-message`
  - Schema `TelegramPayload(WebhookPayload)` con: `chat_id: str`, `sender_name: str`, `content: str`, `is_group: bool = False`, `has_photo: bool = False`, `photo_url: Optional[str] = None`
- `backend/app/automations/__init__.py` — Registrar `"telegram_message": _get_telegram_processor`

**Lógica:** Similar a WhatsApp processor pero adaptado a Telegram:
- `classify()`: `"order"`, `"inquiry"`, `"complaint"`, `"general"`
- `analyze()`: Detectar intenciones, extraer pedidos, detectar urgencias
- `decide()`:
  - `A98_TELEGRAM_ORDER` (tipo A, prioridad 2): Nuevo pedido por Telegram
  - `B159_TELEGRAM_CONFIRM_ORDER` (tipo B, prioridad 2): Confirmar y procesar pedido — option_1: "Confirmar pedido y enviar precio", option_2: "Solicitar más detalles al cliente"

---

### 6. Rappi/PedidosYa — Monitorear pedidos de delivery

**Archivos a crear:**
- `backend/app/connectors/delivery.py` — Conector genérico para plataformas delivery
- `backend/app/automations/delivery_processor.py` — Procesador

**Archivo a modificar:**
- `backend/app/routers/webhooks.py` — Agregar endpoint `POST /webhooks/delivery-order`
  - Schema `DeliveryPayload(WebhookPayload)` con: `platform: str` (rappi/pedidosya/other), `order_id: str`, `order_status: str` (new/preparing/dispatched/delivered/cancelled), `items: list`, `total: float`, `customer_name: str`, `delivery_address: str`, `estimated_time: Optional[int]`
- `backend/app/automations/__init__.py` — Registrar `"delivery_order": _get_delivery_processor`

**Lógica del procesador:**
- `classify()`: `"new_order"`, `"cancellation"`, `"status_update"`, `"rating_received"`
- `analyze()`:
  - Pedidos nuevos: verificar stock de items, calcular tiempo preparación
  - Cancelaciones: detectar cancelaciones frecuentes, analizar motivos
  - Métricas: pedidos/hora, ticket promedio, productos más pedidos, tasa de cancelación
- `decide()`:
  - `A99_DELIVERY_DAILY_SUMMARY` (tipo A, prioridad 3): Resumen diario de delivery (pedidos, ingreso, cancelaciones)
  - `A100_DELIVERY_HIGH_CANCELLATION` (tipo A, prioridad 2): Alerta tasa de cancelación alta (>15%)
  - `B160_DELIVERY_PAUSE_ITEM` (tipo B, prioridad 2): Pausar item sin stock en plataforma delivery — option_1: "Pausar item hasta reponer", option_2: "Ofrecer alternativa similar"
  - `B161_DELIVERY_ADJUST_TIME` (tipo B, prioridad 3): Ajustar tiempo estimado de preparación — option_1: "Aumentar tiempo estimado a X min", option_2: "Mantener tiempo y optimizar proceso"

---

### GRUPO B: Internas sin n8n (4 automatizaciones)

---

### 7. Alertas de vencimiento de productos (perecederos)

**Archivos a crear:**
- `backend/app/automations/expiry_tracker.py` — Procesador

**Archivos a modificar:**
- `backend/app/models.py` — Agregar modelo `ProductExpiry`:
```python
class ProductExpiry(Base):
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
```
- `backend/app/routers/webhooks.py` — Agregar endpoint `POST /webhooks/expiry-check` para trigger manual o cron de n8n
- `backend/app/automations/__init__.py` — Registrar `"expiry_check": _get_expiry_processor`
- También agregar un endpoint REST en un nuevo router `backend/app/routers/expiry.py`:
  - `POST /expiry/register` — Registrar producto con vencimiento
  - `GET /expiry/list/{business_id}` — Listar productos por vencer
  - `DELETE /expiry/{id}` — Eliminar registro

**Lógica del procesador:**
- `classify()`: `"daily_check"`
- `extract()`: Consultar tabla `ProductExpiry` donde `expiry_date` está dentro de los próximos 7 días
- `analyze()`: Agrupar por urgencia: vencidos, vencen hoy, vencen en 1-3 días, vencen en 4-7 días
- `decide()`:
  - `A101_EXPIRY_ALERT_TODAY` (tipo A, prioridad 1, impacto alto): Productos que vencen HOY
  - `A102_EXPIRY_ALERT_3D` (tipo A, prioridad 2): Productos que vencen en 1-3 días
  - `B162_EXPIRY_LIQUIDATE` (tipo B, prioridad 1): Liquidar productos por vencer — option_1: "Hacer promoción 2x1 o descuento 50%", option_2: "Donar a comedor/banco de alimentos"
  - `B163_EXPIRY_ADJUST_PURCHASE` (tipo B, prioridad 3): Ajustar compra futura — option_1: "Reducir próximo pedido un 30%", option_2: "Mantener cantidad pero aumentar frecuencia"

---

### 8. Análisis de competencia — Comparar precios con competidores

**Archivos a crear:**
- `backend/app/automations/competition_analyzer.py` — Procesador

**Archivos a modificar:**
- `backend/app/models.py` — Agregar modelo `CompetitorPrice`:
```python
class CompetitorPrice(Base):
    __tablename__ = "competitor_prices"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    business_id = Column(String(36), ForeignKey("businesses.id"), nullable=False)
    competitor_name = Column(String(255), nullable=False)
    product_name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)
    our_price = Column(Float, nullable=True)
    source = Column(String(100), nullable=True)  # "manual", "scraper", "n8n"
    captured_at = Column(DateTime, default=datetime.utcnow)
```
- `backend/app/routers/webhooks.py` — Agregar `POST /webhooks/competitor-prices`
  - Schema `CompetitorPayload(WebhookPayload)` con: `competitor_name: str`, `products: list` (cada uno con `product_name`, `price`)
- `backend/app/automations/__init__.py` — Registrar `"competitor_prices": _get_competition_processor`

**Lógica del procesador:**
- `classify()`: `"price_comparison"`
- `extract()`: Extraer precios del competidor, buscar nuestros precios correspondientes en `Product` table
- `analyze()`: Calcular diferencia %, identificar donde somos más caros, donde somos más baratos, margen de maniobra
- `decide()`:
  - `A103_COMPETITION_SUMMARY` (tipo A, prioridad 3): Resumen comparativo de precios vs competencia
  - `A104_COMPETITION_MUCH_HIGHER` (tipo A, prioridad 2): Alerta: somos >20% más caros en X productos
  - `B164_COMPETITION_ADJUST_PRICE` (tipo B, prioridad 2): Ajustar precio para ser competitivo — option_1: "Igualar precio del competidor", option_2: "Bajar un 10% pero no igualar"
  - `B165_COMPETITION_DIFFERENTIATE` (tipo B, prioridad 3): Diferenciarse en vez de bajar precio — option_1: "Agregar valor (envío gratis, combo)", option_2: "Mejorar presentación/packaging"

---

### 9. Predicción de demanda — ML con scikit-learn/catboost/lightgbm

**Archivos a crear:**
- `backend/app/automations/demand_predictor.py` — Procesador con modelo ML
- `backend/app/ml/demand_model.py` — Modelo ML de predicción

**Archivos a modificar:**
- `backend/app/routers/webhooks.py` — Agregar `POST /webhooks/demand-prediction` para trigger semanal
- `backend/app/automations/__init__.py` — Registrar `"demand_prediction": _get_demand_processor`

**Lógica del modelo ML** (`backend/app/ml/demand_model.py`):
- Usar `lightgbm.LGBMRegressor` como modelo principal
- Features: día de la semana, semana del mes, mes, historial de ventas (lag 7, 14, 28 días), tendencia, estacionalidad
- Target: cantidad vendida por producto por día
- Entrenar con datos históricos de `SalesRecord` o `StagingData`
- Si no hay suficientes datos (<30 días), usar heurísticas simples (promedio móvil)
- Guardar modelo serializado en disco (`backend/ml_models/demand_{business_id}.pkl`)

**Lógica del procesador:**
- `classify()`: `"weekly_prediction"`
- `extract()`: Obtener historial de ventas de las últimas 8 semanas
- `analyze()`: Ejecutar predicción para los próximos 7 días, comparar con stock actual
- `decide()`:
  - `A105_DEMAND_FORECAST` (tipo A, prioridad 3): Pronóstico de demanda semanal (top 10 productos)
  - `A106_DEMAND_STOCKOUT_RISK` (tipo A, prioridad 2): Riesgo de quiebre de stock en X productos (stock actual < demanda proyectada)
  - `B166_DEMAND_PREORDER` (tipo B, prioridad 2): Pre-ordenar stock basado en predicción — option_1: "Pedir X unidades de [producto] para cubrir demanda proyectada", option_2: "Esperar y monitorear ventas reales esta semana"
  - `B167_DEMAND_REDUCE_ORDER` (tipo B, prioridad 3): Reducir pedido por demanda decreciente — option_1: "Reducir próximo pedido un X%", option_2: "Mantener pedido pero hacer promoción para mover stock"

---

### 10. Reportes PDF automáticos — Generar resúmenes exportables

**Archivos a crear:**
- `backend/app/services/pdf_report_service.py` — Servicio de generación de PDFs
- `backend/app/routers/reports.py` — Router con endpoints de reportes

**Archivos a modificar:**
- `backend/app/main.py` — Agregar `app.include_router(reports.router)`

**Dependencia nueva en requirements.txt:** `reportlab>=4.0.0` (o `weasyprint>=60.0`)

**Endpoints del router:**
- `GET /reports/weekly/{business_id}` — Generar y descargar reporte semanal PDF
- `GET /reports/monthly/{business_id}` — Generar y descargar reporte mensual PDF
- `GET /reports/custom/{business_id}?from=YYYY-MM-DD&to=YYYY-MM-DD` — Reporte personalizado

**Contenido del PDF semanal:**
1. Header con nombre del negocio y período
2. Resumen ejecutivo (ventas totales, gastos, margen)
3. Top 5 productos vendidos (tabla)
4. Decisiones tomadas en la semana (tabla)
5. Alertas activas
6. Gráfico simple de ventas por día (barras con reportlab)
7. Footer con fecha de generación

**Contenido del PDF mensual:**
- Todo lo del semanal +
- Comparativa con mes anterior
- Evolución de KPIs
- Desglose de costos fijos vs variables
- Recomendaciones generadas por el sistema

**Respuesta**: `FileResponse` con `media_type="application/pdf"`

---

## Modificaciones globales al finalizar

### Frontend — `frontend/src/components/LeftSidebar.jsx`
Agregar a la constante `AUTOMATIONS`:

```javascript
{
  id: "mercadolibre",
  icon: "🛍️",
  label: "MercadoLibre",
  description: "Ventas y preguntas",
  status: "pendiente",
  tasks: ["Monitorear ventas", "Alertar preguntas", "Control de stock"]
},
{
  id: "bank",
  icon: "🏦",
  label: "Banco",
  description: "Movimientos y pagos",
  status: "pendiente",
  tasks: ["Detectar transferencias", "Conciliar pagos", "Alertas débitos"]
},
{
  id: "afip",
  icon: "📋",
  label: "AFIP",
  description: "Impuestos y facturas",
  status: "pendiente",
  tasks: ["Vencimientos impositivos", "Facturas electrónicas", "Retenciones"]
},
{
  id: "social",
  icon: "📱",
  label: "Instagram/Facebook",
  description: "Redes sociales",
  status: "pendiente",
  tasks: ["Mensajes DM", "Pedidos por redes", "Detección reclamos"]
},
{
  id: "telegram",
  icon: "✈️",
  label: "Telegram",
  description: "Bot de pedidos",
  status: "pendiente",
  tasks: ["Recibir pedidos", "Consultas de clientes"]
},
{
  id: "delivery",
  icon: "🛵",
  label: "Rappi/PedidosYa",
  description: "Pedidos delivery",
  status: "pendiente",
  tasks: ["Nuevos pedidos", "Cancelaciones", "Métricas delivery"]
},
{
  id: "expiry",
  icon: "⏰",
  label: "Vencimientos",
  description: "Productos perecederos",
  status: "pendiente",
  tasks: ["Alertas vencimiento", "Liquidación automática"]
},
{
  id: "competition",
  icon: "🏪",
  label: "Competencia",
  description: "Análisis de precios",
  status: "pendiente",
  tasks: ["Comparar precios", "Detectar oportunidades"]
},
{
  id: "demand",
  icon: "📈",
  label: "Predicción demanda",
  description: "ML forecasting",
  status: "pendiente",
  tasks: ["Pronóstico semanal", "Alertas quiebre stock"]
},
{
  id: "reports",
  icon: "📄",
  label: "Reportes PDF",
  description: "Resúmenes exportables",
  status: "pendiente",
  tasks: ["Reporte semanal", "Reporte mensual", "Reporte personalizado"]
}
```

### Backend — Resumen de archivos nuevos a crear:

```
backend/app/connectors/mercadolibre.py
backend/app/connectors/bank.py
backend/app/connectors/afip.py
backend/app/connectors/instagram.py
backend/app/connectors/telegram.py
backend/app/connectors/delivery.py
backend/app/automations/mercadolibre_processor.py
backend/app/automations/bank_processor.py
backend/app/automations/afip_processor.py
backend/app/automations/social_media_processor.py
backend/app/automations/telegram_processor.py
backend/app/automations/delivery_processor.py
backend/app/automations/expiry_tracker.py
backend/app/automations/competition_analyzer.py
backend/app/automations/demand_predictor.py
backend/app/ml/demand_model.py
backend/app/services/pdf_report_service.py
backend/app/routers/reports.py
backend/app/routers/expiry.py
```

### Backend — Archivos existentes a modificar:
- `backend/app/routers/webhooks.py` — 8 nuevos endpoints
- `backend/app/automations/__init__.py` — 8 nuevos registros en el factory
- `backend/app/models.py` — 2 nuevos modelos (ProductExpiry, CompetitorPrice)
- `backend/app/main.py` — Incluir routers nuevos (reports, expiry)
- `backend/requirements.txt` — Agregar `reportlab>=4.0.0`
- `frontend/src/components/LeftSidebar.jsx` — 10 nuevas entradas en AUTOMATIONS

### IMPORTANTE:
- Cada procesador DEBE heredar de `AutomationProcessor` y seguir el pipeline de 4 etapas
- Cada conector DEBE heredar de `BaseConnector`
- Cada webhook DEBE usar `create_event_and_enqueue()` y retornar `WebhookResponse`
- Los códigos de decisión NO deben duplicar los existentes (empezar desde A90, B153, C85)
- Los option_1 y option_2 de decisiones tipo B deben tener formato `{"title": str, "action": str, "output": str}`
- Mantener el estilo de código existente: type hints, docstrings en español, imports absolutos
