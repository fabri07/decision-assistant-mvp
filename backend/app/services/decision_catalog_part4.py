"""
Catálogo de decisiones - Parte 4: Automatizaciones
~30 decisiones nuevas generadas por procesadores de automatización.
"""
from app.services.decision_catalog import DecisionRule


# ============================================================================
# FACTURAS DE SERVICIOS (luz, gas, agua, internet, alquiler)
# ============================================================================

SERVICE_DECISIONS = [
    DecisionRule(
        code="A50_ALERT_COST_SPIKE",
        type="A", priority=2, impact="alto",
        category="costos_fijos",
        name="Alerta de suba de costo fijo",
        condition=lambda ctx: ctx.get("service_cost_spike", False),
        generate=lambda ctx: {
            "rule": f"Factura de {ctx.get('service_type', 'servicio')} subió {ctx.get('spike_pct', '?')}%",
            "diagnosis": f"Tu factura de {ctx.get('service_type', 'servicio')} está fuera de rango histórico",
            "risk_if_no_action": "Costo fijo erosiona margen sin que lo notes",
            "expected_benefit": "Detectar y actuar antes de que acumule",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="B50_REDUCE_SERVICE_COST",
        type="B", priority=3, impact="normal",
        category="costos_fijos",
        name="Reducir costo de servicio fijo",
        condition=lambda ctx: ctx.get("service_amount", 0) > 5000,
        generate=lambda ctx: {
            "rule": f"Factura {ctx.get('service_type', 'servicio')}: ${ctx.get('service_amount', 0):,.0f}",
            "diagnosis": f"El servicio de {ctx.get('service_type', 'servicio')} se puede optimizar",
            "risk_if_no_action": "Seguir pagando sin revisar",
            "expected_benefit": "Ahorro 10-20%",
            "option_1": {"title": "Negociar tarifa", "action": "Contactar proveedor", "output": "Posible baja"},
            "option_2": {"title": "Mantener", "action": "No cambiar", "output": "Mismo costo"},
        },
    ),
    DecisionRule(
        code="B51_ADJUST_OPENING_HOURS",
        type="B", priority=3, impact="normal",
        category="costos_fijos",
        name="Ajustar horario de apertura por costo de luz",
        condition=lambda ctx: ctx.get("service_type") == "luz" and ctx.get("service_amount", 0) > 15000,
        generate=lambda ctx: {
            "rule": f"Luz alta: ${ctx.get('service_amount', 0):,.0f}",
            "diagnosis": "La factura de luz es alta. Revisar horarios de operación.",
            "risk_if_no_action": "Costos fijos altos",
            "expected_benefit": "Ahorro 10-15% en luz",
            "option_1": {"title": "Ajustar horario", "action": "Abrir 1h tarde / cerrar 1h antes", "output": "Ahorro 10-15%"},
            "option_2": {"title": "Optimizar equipos", "action": "Apagar no esenciales", "output": "Ahorro 5-10%"},
        },
    ),
    DecisionRule(
        code="B52_RENEGOTIATE_PROVIDER",
        type="B", priority=3, impact="normal",
        category="costos_fijos",
        name="Renegociar con proveedor de servicio",
        condition=lambda ctx: ctx.get("service_cost_trend") == "increasing",
        generate=lambda ctx: {
            "rule": "Tendencia alcista en servicio fijo",
            "diagnosis": f"Tu servicio de {ctx.get('service_type', 'servicio')} viene subiendo. Momento de negociar.",
            "risk_if_no_action": "Cada mes pagás más sin revisar",
            "expected_benefit": "Posible baja o plan más conveniente",
            "option_1": {"title": "Contactar proveedor", "action": "Llamar y pedir mejor plan", "output": "Posible ahorro"},
            "option_2": {"title": "Buscar alternativa", "action": "Cotizar con otro proveedor", "output": "Comparar opciones"},
        },
    ),
]


# ============================================================================
# FACTURAS DE PROVEEDORES / COMPRAS
# ============================================================================

SUPPLIER_DECISIONS = [
    DecisionRule(
        code="B53_ADJUST_PRICE_AFTER_COST",
        type="B", priority=2, impact="alto",
        category="compras",
        name="Ajustar precio tras suba de costo",
        condition=lambda ctx: ctx.get("cost_increase_pct", 0) > 10,
        generate=lambda ctx: {
            "rule": f"Costo subió {ctx.get('cost_increase_pct', '?')}%",
            "diagnosis": "Proveedor aumentó. ¿Trasladás a precio de venta?",
            "risk_if_no_action": "Margen se reduce",
            "expected_benefit": "Mantener margen sano",
            "option_1": {"title": "Trasladar aumento", "action": "Subir precio de venta", "output": "Margen protegido"},
            "option_2": {"title": "Absorber", "action": "No subir precio", "output": "Margen baja"},
        },
    ),
    DecisionRule(
        code="B54_CHANGE_SUPPLIER",
        type="B", priority=3, impact="normal",
        category="compras",
        name="Cambiar proveedor por costo",
        condition=lambda ctx: ctx.get("cheaper_alternative", False),
        generate=lambda ctx: {
            "rule": "Proveedor alternativo más barato disponible",
            "diagnosis": f"Hay proveedor {ctx.get('alt_savings_pct', '?')}% más barato",
            "risk_if_no_action": "Seguir pagando de más",
            "expected_benefit": f"Ahorro ~{ctx.get('alt_savings_pct', '?')}%",
            "option_1": {"title": "Probar proveedor nuevo", "action": "Hacer pedido de prueba", "output": "Posible ahorro"},
            "option_2": {"title": "Quedarse", "action": "Mantener proveedor actual", "output": "Misma confianza"},
        },
    ),
    DecisionRule(
        code="A51_DETECT_MARGIN_EROSION",
        type="A", priority=2, impact="alto",
        category="compras",
        name="Detectar erosión de margen",
        condition=lambda ctx: ctx.get("margin_below_20", False),
        generate=lambda ctx: {
            "rule": "Productos con margen <20%",
            "diagnosis": f"{ctx.get('low_margin_count', '?')} productos con margen peligrosamente bajo",
            "risk_if_no_action": "Vendés pero no ganás",
            "expected_benefit": "Identificar y corregir márgenes",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="B55_REDUCE_PURCHASE_VOLUME",
        type="B", priority=3, impact="normal",
        category="compras",
        name="Reducir volumen de compra",
        condition=lambda ctx: ctx.get("slow_repurchase", False),
        generate=lambda ctx: {
            "rule": "Comprás de más en productos lentos",
            "diagnosis": "Hay productos que comprás en exceso vs su rotación",
            "risk_if_no_action": "Capital inmovilizado",
            "expected_benefit": "Liberar capital",
            "option_1": {"title": "Reducir pedido 30%", "action": "Ajustar próximo pedido", "output": "Menos sobre-stock"},
            "option_2": {"title": "Mantener", "action": "Seguir igual", "output": "Mismo stock"},
        },
    ),
    DecisionRule(
        code="A60_DETECT_SHIPPING_ABSORPTION",
        type="A", priority=3, impact="normal",
        category="compras",
        name="Detectar absorción de envío",
        condition=lambda ctx: ctx.get("shipping_not_priced", False),
        generate=lambda ctx: {
            "rule": f"Envío de ${ctx.get('shipping_cost', 0):,.0f} no trasladado",
            "diagnosis": "El costo de envío no está reflejado en el precio del producto",
            "risk_if_no_action": "Margen real menor al calculado",
            "expected_benefit": "Costeo preciso",
            "option_1": None, "option_2": None,
        },
    ),
]


# ============================================================================
# FINANZAS / CASH FLOW
# ============================================================================

FINANCE_DECISIONS = [
    DecisionRule(
        code="A52_CALC_REAL_CASH_MIN",
        type="A", priority=1, impact="alto",
        category="caja",
        name="Calcular caja mínima real",
        condition=lambda ctx: ctx.get("daily_cost", 0) > 0,
        generate=lambda ctx: {
            "rule": f"Caja mínima real: ${ctx.get('daily_cost', 0) * 7:,.0f}",
            "diagnosis": f"Costo diario ${ctx.get('daily_cost', 0):,.0f} → necesitás ${ctx.get('daily_cost', 0) * 7:,.0f} de reserva",
            "risk_if_no_action": "Operar bajo caja mínima sin saberlo",
            "expected_benefit": "Saber cuánto necesitás siempre",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="B56_LIMIT_WITHDRAWALS",
        type="B", priority=1, impact="alto",
        category="caja",
        name="Limitar retiros del dueño",
        condition=lambda ctx: ctx.get("margin_pct", 100) < 15,
        generate=lambda ctx: {
            "rule": f"Margen {ctx.get('margin_pct', 0)}% — retiros en riesgo",
            "diagnosis": "Margen muy bajo para sostener retiros",
            "risk_if_no_action": "Quedarse sin capital de trabajo",
            "expected_benefit": "Preservar caja operativa",
            "option_1": {"title": "Limitar al 50%", "action": "Máx 50% de ganancia", "output": "Caja se estabiliza"},
            "option_2": {"title": "No retirar", "action": "Reinvertir todo", "output": "Recuperación rápida"},
        },
    ),
    DecisionRule(
        code="B57_FREEZE_NON_ESSENTIAL",
        type="B", priority=1, impact="alto",
        category="caja",
        name="Congelar gastos no esenciales",
        condition=lambda ctx: ctx.get("cash_critical", False),
        generate=lambda ctx: {
            "rule": "Caja en nivel crítico",
            "diagnosis": "Tu caja está por debajo del mínimo seguro",
            "risk_if_no_action": "Quiebre de caja inminente",
            "expected_benefit": "Frenar sangría y ganar tiempo",
            "option_1": {"title": "Congelar gastos", "action": "Solo pagar lo esencial", "output": "Reducir egresos 20%+"},
            "option_2": {"title": "Buscar financiamiento", "action": "Crédito puente o adelanto", "output": "Liquidez temporal"},
        },
    ),
    DecisionRule(
        code="B58_ACTIVATE_DEFENSIVE_MODE",
        type="B", priority=1, impact="alto",
        category="caja",
        name="Activar modo defensivo",
        condition=lambda ctx: ctx.get("negative_cashflow", False),
        generate=lambda ctx: {
            "rule": "Flujo de caja negativo",
            "diagnosis": "Egresos superan ingresos",
            "risk_if_no_action": "Vas a quedar sin caja",
            "expected_benefit": "Frenar la pérdida",
            "option_1": {"title": "Modo defensivo", "action": "Congelar gastos no esenciales", "output": "Reducir egresos 15-25%"},
            "option_2": {"title": "Buscar ingreso extra", "action": "Liquidar stock lento, promos", "output": "Ingreso adicional rápido"},
        },
    ),
    DecisionRule(
        code="A58_DETECT_DUPLICATE_EXPENSE",
        type="A", priority=2, impact="normal",
        category="caja",
        name="Detectar gasto duplicado",
        condition=lambda ctx: ctx.get("duplicate_expense", False),
        generate=lambda ctx: {
            "rule": "Gasto potencialmente duplicado",
            "diagnosis": f"Se detectó un gasto similar repetido: {ctx.get('expense_desc', '')}",
            "risk_if_no_action": "Pagar de más sin darte cuenta",
            "expected_benefit": "Evitar pago duplicado",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="A59_PREDICT_CASH_SHORTAGE",
        type="A", priority=1, impact="alto",
        category="caja",
        name="Predicción de quiebre de caja",
        condition=lambda ctx: ctx.get("cash_shortage_days", 999) < 14,
        generate=lambda ctx: {
            "rule": f"Caja se agota en ~{ctx.get('cash_shortage_days', '?')} días",
            "diagnosis": f"Al ritmo actual, te quedás sin caja en {ctx.get('cash_shortage_days', '?')} días",
            "risk_if_no_action": "Quiebre de caja",
            "expected_benefit": "Tiempo para reaccionar",
            "option_1": None, "option_2": None,
        },
    ),
]


# ============================================================================
# POS / STOCK / VENTAS
# ============================================================================

POS_DECISIONS = [
    DecisionRule(
        code="A53_DETECT_SLOW_PRODUCTS",
        type="A", priority=3, impact="normal",
        category="stock",
        name="Detectar productos lentos/muertos",
        condition=lambda ctx: ctx.get("dead_products_count", 0) > 0,
        generate=lambda ctx: {
            "rule": f"{ctx.get('dead_products_count', 0)} productos sin movimiento",
            "diagnosis": "Hay productos con stock que no se venden",
            "risk_if_no_action": "Capital inmovilizado",
            "expected_benefit": "Liberar capital y espacio",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="B59_INCREASE_STOCK_FAST",
        type="B", priority=3, impact="normal",
        category="stock",
        name="Aumentar stock de productos rápidos",
        condition=lambda ctx: ctx.get("top_product_low_stock", False),
        generate=lambda ctx: {
            "rule": f"Producto top con stock bajo",
            "diagnosis": f"{ctx.get('top_product_name', 'Producto')} se vende rápido y puede quedarse sin stock",
            "risk_if_no_action": "Quiebre de stock del más vendido",
            "expected_benefit": "Maximizar ventas",
            "option_1": {"title": "Aumentar stock", "action": "Comprar 20% más", "output": "Sin quiebrestock"},
            "option_2": {"title": "Mantener", "action": "Mismo pedido", "output": "Riesgo faltante"},
        },
    ),
    DecisionRule(
        code="B60_REMOVE_UNPROFITABLE",
        type="B", priority=4, impact="normal",
        category="stock",
        name="Sacar productos no rentables",
        condition=lambda ctx: ctx.get("dead_products_count", 0) > 3,
        generate=lambda ctx: {
            "rule": f"{ctx.get('dead_products_count', 0)} productos muertos",
            "diagnosis": "Productos que ocupan espacio sin generar ventas",
            "risk_if_no_action": "Capital inmovilizado",
            "expected_benefit": "Liberar capital",
            "option_1": {"title": "Liquidar", "action": "Oferta 30-50%", "output": "Recuperar capital"},
            "option_2": {"title": "No reponer", "action": "Vender stock restante", "output": "Salida gradual"},
        },
    ),
    DecisionRule(
        code="B68_BUNDLE_SLOW_WITH_FAST",
        type="B", priority=4, impact="normal",
        category="stock",
        name="Combo producto lento + rápido",
        condition=lambda ctx: ctx.get("dead_products_count", 0) > 0 and ctx.get("top_products_count", 0) > 0,
        generate=lambda ctx: {
            "rule": "Combinar producto lento con rápido",
            "diagnosis": "Podés armar combos con productos lentos + top sellers para mover stock",
            "risk_if_no_action": "Stock estancado indefinidamente",
            "expected_benefit": "Mover stock sin perder margen total",
            "option_1": {"title": "Crear combo", "action": "Armar oferta combo", "output": "Mueve stock lento"},
            "option_2": {"title": "No", "action": "Vender por separado", "output": "Mismo resultado"},
        },
    ),
    DecisionRule(
        code="B69_SEASONAL_PRICE_ADJUST",
        type="B", priority=4, impact="normal",
        category="ventas",
        name="Ajuste estacional de precios",
        condition=lambda ctx: ctx.get("seasonal_pattern", False),
        generate=lambda ctx: {
            "rule": "Patrón estacional detectado",
            "diagnosis": f"Según histórico, este período suele ser {ctx.get('season_trend', 'variable')}",
            "risk_if_no_action": "No aprovechar temporada alta, o no defenderse en baja",
            "expected_benefit": "Precio óptimo para la temporada",
            "option_1": {"title": "Ajustar precios", "action": "Subir/bajar según temporada", "output": "Mejor margen"},
            "option_2": {"title": "Mantener", "action": "Precios constantes", "output": "Estabilidad"},
        },
    ),
]


# ============================================================================  
# WHATSAPP / COMUNICACIÓN
# ============================================================================

WHATSAPP_DECISIONS = [
    DecisionRule(
        code="B61_FIX_RECURRING_COMPLAINT",
        type="B", priority=2, impact="alto",
        category="operacion",
        name="Resolver reclamo recurrente",
        condition=lambda ctx: ctx.get("recurring_complaint", False),
        generate=lambda ctx: {
            "rule": "Reclamo recurrente detectado",
            "diagnosis": f"Se repite: {ctx.get('complaint_topic', 'problema operativo')}",
            "risk_if_no_action": "Pérdida de clientes",
            "expected_benefit": "Resolver la causa raíz",
            "option_1": {"title": "Resolver y documentar", "action": "Solucionar y crear protocolo", "output": "No se repite"},
            "option_2": {"title": "Atender caso puntual", "action": "Resolver solo este caso", "output": "Puede repetirse"},
        },
    ),
    DecisionRule(
        code="A54_ALERT_OPERATIONAL_RISK",
        type="A", priority=2, impact="alto",
        category="operacion",
        name="Alerta de riesgo operativo",
        condition=lambda ctx: ctx.get("operational_risk", False),
        generate=lambda ctx: {
            "rule": "Riesgo operativo detectado por WhatsApp",
            "diagnosis": f"Señal crítica: {ctx.get('risk_signal', 'problema detectado')}",
            "risk_if_no_action": "Puede escalar",
            "expected_benefit": "Atender antes de que empeore",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="B62_IMPROVE_ATTENTION_FLOW",
        type="B", priority=3, impact="normal",
        category="ventas",
        name="Mejorar flujo de atención",
        condition=lambda ctx: ctx.get("lost_sale_risk", False),
        generate=lambda ctx: {
            "rule": "Posibles ventas perdidas por atención",
            "diagnosis": "Clientes consultan y no se convierte en venta",
            "risk_if_no_action": "Seguir perdiendo ventas",
            "expected_benefit": "Mejorar tasa de conversión",
            "option_1": {"title": "Respuestas rápidas", "action": "Crear templates", "output": "Respuesta <5min"},
            "option_2": {"title": "Revisar precios", "action": "Verificar competitividad", "output": "Menos 'está caro'"},
        },
    ),
]


# ============================================================================
# AUDIO / VOZ
# ============================================================================

AUDIO_DECISIONS = [
    DecisionRule(
        code="A55_CREATE_PROCEDURE_FROM_AUDIO",
        type="A", priority=3, impact="normal",
        category="operacion",
        name="Crear procedimiento desde audio",
        condition=lambda ctx: ctx.get("tasks_in_audio", 0) > 0,
        generate=lambda ctx: {
            "rule": f"{ctx.get('tasks_in_audio', 0)} tareas detectadas en audio",
            "diagnosis": "Se detectaron tareas en la nota de voz. Se pueden convertir en checklist.",
            "risk_if_no_action": "Tareas se olvidan o no se documentan",
            "expected_benefit": "Checklist automatizado",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="B63_SIMPLIFY_OPERATION",
        type="B", priority=3, impact="normal",
        category="operacion",
        name="Simplificar operación",
        condition=lambda ctx: ctx.get("stress_level") in ["medium", "high"],
        generate=lambda ctx: {
            "rule": f"Estrés {ctx.get('stress_level', 'detectado')} en nota de voz",
            "diagnosis": "Se detectó sobrecarga operativa",
            "risk_if_no_action": "Errores por sobrecarga",
            "expected_benefit": "Operación más ordenada",
            "option_1": {"title": "Crear checklist", "action": "Priorizar tareas del audio", "output": "Más orden"},
            "option_2": {"title": "Delegar", "action": "Identificar qué delegar", "output": "Menos carga"},
        },
    ),
]


# ============================================================================
# IMÁGENES / OCR
# ============================================================================

IMAGE_DECISIONS = [
    DecisionRule(
        code="B64_CORRECT_PRICE_MISMATCH",
        type="B", priority=2, impact="alto",
        category="ventas",
        name="Corregir discrepancia de precios",
        condition=lambda ctx: ctx.get("price_mismatches", 0) > 0,
        generate=lambda ctx: {
            "rule": f"{ctx.get('price_mismatches', 0)} productos con precio incorrecto",
            "diagnosis": "Precio exhibido no coincide con el del sistema",
            "risk_if_no_action": "Cobrar mal = pérdida o reclamo",
            "expected_benefit": "Precios consistentes",
            "option_1": {"title": "Actualizar exhibido", "action": "Corregir pizarra", "output": "Consistencia"},
            "option_2": {"title": "Actualizar sistema", "action": "Si exhibido es correcto", "output": "Sistema al día"},
        },
    ),
    DecisionRule(
        code="B65_IMPROVE_VISUAL_ORDER",
        type="B", priority=4, impact="normal",
        category="operacion",
        name="Mejorar orden visual",
        condition=lambda ctx: ctx.get("visual_disorder", False),
        generate=lambda ctx: {
            "rule": "Pizarra/menú desactualizado detectado",
            "diagnosis": "La exhibición de precios puede estar desactualizada o ilegible",
            "risk_if_no_action": "Confusión de clientes",
            "expected_benefit": "Mejor experiencia",
            "option_1": {"title": "Revisar y actualizar", "action": "Verificar precios y legibilidad", "output": "Exhibición actualizada"},
            "option_2": {"title": "Dejar", "action": "No cambiar", "output": "Posible confusión"},
        },
    ),
]


# ============================================================================
# EMAIL
# ============================================================================

EMAIL_DECISIONS = [
    DecisionRule(
        code="A56_ALERT_PENDING_PAYMENT",
        type="A", priority=1, impact="alto",
        category="caja",
        name="Alerta de pago pendiente",
        condition=lambda ctx: ctx.get("pending_payment", False),
        generate=lambda ctx: {
            "rule": f"Pago pendiente detectado en email",
            "diagnosis": f"Hay un pago pendiente o vencimiento próximo",
            "risk_if_no_action": "Mora, intereses, corte de servicio",
            "expected_benefit": "Pagar a tiempo",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="B66_RESPOND_PROVIDER",
        type="B", priority=2, impact="normal",
        category="compras",
        name="Responder a proveedor",
        condition=lambda ctx: ctx.get("provider_needs_response", False),
        generate=lambda ctx: {
            "rule": "Proveedor esperando respuesta",
            "diagnosis": "Un proveedor envió cotización/confirmación pendiente",
            "risk_if_no_action": "Perder condiciones o demorar compra",
            "expected_benefit": "Mantener relación comercial",
            "option_1": {"title": "Responder ahora", "action": "Revisar y responder", "output": "Relación mantenida"},
            "option_2": {"title": "Mañana", "action": "Postergar", "output": "Posible demora"},
        },
    ),
]


# ============================================================================
# WEB / SCRAPING
# ============================================================================

WEB_DECISIONS = [
    DecisionRule(
        code="B67_SWITCH_TO_CHEAPER_PROVIDER",
        type="B", priority=3, impact="normal",
        category="compras",
        name="Cambiar a proveedor más barato",
        condition=lambda ctx: ctx.get("cheaper_online", False),
        generate=lambda ctx: {
            "rule": f"Proveedor online más barato detectado",
            "diagnosis": f"Hay un proveedor con {ctx.get('savings_pct', '?')}% menos",
            "risk_if_no_action": "Seguir pagando de más",
            "expected_benefit": f"Ahorro ~{ctx.get('savings_pct', '?')}%",
            "option_1": {"title": "Probar", "action": "Hacer pedido de prueba", "output": "Posible ahorro"},
            "option_2": {"title": "Mantener", "action": "Quedarse con actual", "output": "Confianza conocida"},
        },
    ),
    DecisionRule(
        code="A57_PRICE_ALERT",
        type="A", priority=2, impact="alto",
        category="compras",
        name="Alerta de cambio de precios",
        condition=lambda ctx: ctx.get("price_changes_detected", False),
        generate=lambda ctx: {
            "rule": f"Cambios de precio en proveedor web",
            "diagnosis": f"{ctx.get('price_changes_count', '?')} productos cambiaron de precio",
            "risk_if_no_action": "No adaptarse a cambios del mercado",
            "expected_benefit": "Información para decidir",
            "option_1": None, "option_2": None,
        },
    ),
    DecisionRule(
        code="B70_CREATE_EMERGENCY_PROTOCOL",
        type="B", priority=2, impact="alto",
        category="operacion",
        name="Crear protocolo de emergencia",
        condition=lambda ctx: ctx.get("critical_event", False),
        generate=lambda ctx: {
            "rule": "Evento crítico detectado",
            "diagnosis": "Se detectó una situación que requiere protocolo de emergencia",
            "risk_if_no_action": "No saber cómo reaccionar ante emergencias",
            "expected_benefit": "Respuesta rápida y ordenada",
            "option_1": {"title": "Crear protocolo", "action": "Documentar pasos de emergencia", "output": "Preparado"},
            "option_2": {"title": "No ahora", "action": "Postergar", "output": "Riesgo latente"},
        },
    ),
]


# ============================================================================
# EXPORT: Consolidado
# ============================================================================

ALL_AUTOMATION_DECISIONS = (
    SERVICE_DECISIONS
    + SUPPLIER_DECISIONS
    + FINANCE_DECISIONS
    + POS_DECISIONS
    + WHATSAPP_DECISIONS
    + AUDIO_DECISIONS
    + IMAGE_DECISIONS
    + EMAIL_DECISIONS
    + WEB_DECISIONS
)
