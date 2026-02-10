# app/services/decision_catalog_part3.py
# Catálogo PART 3: +100 decisiones (A/B/C) para DecisionRule
# Categorías: Costos, Operación Avanzada, POS/ERP, WhatsApp, Gmail/Docs, ML/Ecommerce, Marketing

from __future__ import annotations
from typing import Any, Dict, List, Optional
from app.services.decision_catalog import DecisionRule


# ===== Helpers =====
def num(ctx: Dict[str, Any], key: str, default: float = 0.0) -> float:
    v = ctx.get(key)
    try:
        return float(v) if v is not None else float(default)
    except Exception:
        return float(default)


def pct(part: float, total: float) -> float:
    return (part / total) * 100.0 if total > 0 else 0.0


def weekly_sales(ctx: Dict[str, Any]) -> float:
    w = ctx.get("weekly") or ctx.get("weekly_metrics") or {}
    return float(w.get("sales_total") or 0.0)


def utilities_month(ctx: Dict[str, Any]) -> float:
    return num(ctx, "utilities_month", 0.0)


def rent_month(ctx: Dict[str, Any]) -> float:
    return num(ctx, "rent_month", 0.0)


def cash_now(ctx: Dict[str, Any]) -> float:
    return num(ctx, "cash_now", 0.0)


def cash_min_safe(ctx: Dict[str, Any]) -> float:
    return num(ctx, "cash_min_safe", 0.0)


# Parámetros
TH_CASH_CRITICAL_RATIO = 0.85
DEFAULT_DAYS_OPEN_MONTH = 26
DEFAULT_HOURS_OPEN_DAY = 10


# ===== Plantillas =====
def gen_A(code: str, rule: str, diagnosis: str, expected: str) -> Dict[str, Any]:
    return {
        "decision_code": code,
        "rule": rule,
        "diagnosis": diagnosis,
        "risk_if_no_action": None,
        "expected_benefit": expected,
        "option_1": None,
        "option_2": None,
        "do_not_do": None,
    }


def gen_B(code: str, rule: str, diagnosis: str, risk: str, benefit: str,
          opt1_title: str, opt1_action: str, opt1_output: str,
          opt2_title: str, opt2_action: str, opt2_output: str) -> Dict[str, Any]:
    return {
        "decision_code": code,
        "rule": rule,
        "diagnosis": diagnosis,
        "risk_if_no_action": risk,
        "expected_benefit": benefit,
        "option_1": {"title": opt1_title, "action": opt1_action, "output": opt1_output},
        "option_2": {"title": opt2_title, "action": opt2_action, "output": opt2_output},
        "do_not_do": None,
    }


def gen_C(code: str, diagnosis: str, to_whom: str) -> Dict[str, Any]:
    return {
        "decision_code": code,
        "rule": "Derivación obligatoria a profesional.",
        "diagnosis": diagnosis,
        "risk_if_no_action": "Decisión con consecuencias legales o económicas grandes.",
        "expected_benefit": "Decisión con respaldo profesional.",
        "option_1": None,
        "option_2": None,
        "do_not_do": None,
        "derivation": {"to": to_whom, "message": f"Esto lo tiene que ver {to_whom}."},
    }


DECISIONS_PART3: List[DecisionRule] = []

# === A) COSTOS / SERVICIOS (14 decisiones) ===
DECISIONS_PART3 += [
    DecisionRule(
        code="A81_COSTS_UTIL_SHARE", type="A", priority=2, impact="normal", category="costos",
        name="Calcular % servicios sobre ventas",
        condition=lambda ctx: utilities_month(ctx) > 0 and weekly_sales(ctx) > 0,
        generate=lambda ctx: gen_A("A81_COSTS_UTIL_SHARE",
            "Si los servicios ocupan mucho de las ventas → revisar consumo.",
            f"Servicios en ~{pct(utilities_month(ctx), weekly_sales(ctx)*4):.1f}% de ventas mensuales.",
            "Ves rápido si los servicios te comen margen.")),
    DecisionRule(
        code="A82_COSTS_RENT_SHARE", type="A", priority=2, impact="normal", category="costos",
        name="Calcular % alquiler sobre ventas",
        condition=lambda ctx: rent_month(ctx) > 0 and weekly_sales(ctx) > 0,
        generate=lambda ctx: gen_A("A82_COSTS_RENT_SHARE",
            "Si el alquiler se lleva demasiado → ajustar operación.",
            f"Alquiler en ~{pct(rent_month(ctx), weekly_sales(ctx)*4):.1f}% de ventas mensuales.",
            "Medís si el local está pesado vs ventas.")),
    DecisionRule(
        code="A83_COSTS_FIXED_BURDEN_DAY", type="A", priority=2, impact="normal", category="costos",
        name="Costo fijo por día abierto",
        condition=lambda ctx: (rent_month(ctx) + utilities_month(ctx)) > 0,
        generate=lambda ctx: gen_A("A83_COSTS_FIXED_BURDEN_DAY",
            "Si abrís, tenés un costo fijo mínimo por día.",
            f"Costo fijo diario aprox ${(rent_month(ctx)+utilities_month(ctx))/DEFAULT_DAYS_OPEN_MONTH:,.0f}.",
            "Referencia simple de cuánto cuesta abrir cada día.")),
    DecisionRule(
        code="A84_COSTS_FIXED_BURDEN_HOUR", type="A", priority=2, impact="normal", category="costos",
        name="Costo fijo por hora de apertura",
        condition=lambda ctx: (rent_month(ctx) + utilities_month(ctx)) > 0,
        generate=lambda ctx: gen_A("A84_COSTS_FIXED_BURDEN_HOUR",
            "Cada hora abierto tiene un costo fijo mínimo.",
            f"Costo fijo por hora aprox ${((rent_month(ctx)+utilities_month(ctx))/DEFAULT_DAYS_OPEN_MONTH)/DEFAULT_HOURS_OPEN_DAY:,.0f}.",
            "Ayuda a decidir si una franja horaria vale.")),
    DecisionRule(
        code="B81_COSTS_REDUCE_HOURS", type="B", priority=1, impact="alto", category="costos",
        name="Reducir horas no rentables",
        condition=lambda ctx: cash_now(ctx) < cash_min_safe(ctx) * TH_CASH_CRITICAL_RATIO,
        generate=lambda ctx: gen_B("B81_COSTS_REDUCE_HOURS",
            "Si la caja está crítica → recortar costos operativos.",
            "Tu caja está ajustada y cada hora cuesta plata.",
            "Si no recortás, podés quedarte sin caja.",
            "Bajás costo sin tocar el negocio completo.",
            "Reducir", "Reducí 1-2 horas en la franja floja por 7 días.", "Menos costo fijo",
            "Mantener", "Mantené horarios pero frená otros gastos.", "Caja protegida")),
    DecisionRule(
        code="B82_COSTS_REDUCE_DAYS", type="B", priority=2, impact="alto", category="costos",
        name="Reducir día de apertura flojo",
        condition=lambda ctx: (rent_month(ctx)+utilities_month(ctx) > 0),
        generate=lambda ctx: gen_B("B82_COSTS_REDUCE_DAYS",
            "Si un día vende poco y cuesta mucho → evaluar recorte.",
            "Puede haber un día que te cuesta más de lo que deja.",
            "Si sostenés días flojos, acumulás pérdida silenciosa.",
            "Reducís costo fijo y ganás aire.",
            "Reducir", "Probá cerrar 1 día flojo por 2 semanas.", "Menos costo",
            "Mantener", "Mantené pero recortá 1 gasto fijo chico.", "Caja protegida")),
    DecisionRule(
        code="B83_COSTS_CANCEL_SUBSCRIPTION", type="B", priority=2, impact="normal", category="costos",
        name="Cancelar suscripción sin uso",
        condition=lambda ctx: bool(ctx.get("suscriptions_inactive")),
        generate=lambda ctx: gen_B("B83_COSTS_CANCEL_SUBSCRIPTION",
            "Si hay gastos recurrentes sin uso → cortar.",
            "Tenés gastos recurrentes que no se usan.",
            "Si no los cortás, te drenan caja todos los meses.",
            "Liberás caja sin afectar ventas.",
            "Cancelar", "Cancelá 1 suscripción sin uso hoy.", "Menos gasto fijo",
            "Mantener", "Mantenela 30 días y marcala para revisión.", "Revisión pendiente")),
    DecisionRule(
        code="B84_COSTS_DOWNGRADE_PLAN", type="B", priority=2, impact="normal", category="costos",
        name="Bajar plan sobredimensionado",
        condition=lambda ctx: bool(ctx.get("plan_overkill")),
        generate=lambda ctx: gen_B("B84_COSTS_DOWNGRADE_PLAN",
            "Si pagás un plan más grande de lo que usás → bajarlo.",
            "Tu plan (internet/teléfono) parece sobredimensionado.",
            "Si no lo ajustás, seguís pagando de más.",
            "Bajás costo fijo sin romper operación.",
            "Reducir", "Bajá un nivel de plan este mes.", "Menos gasto",
            "Mantener", "Mantené pero definí límite de gasto.", "Control de gasto")),
    DecisionRule(
        code="B85_COSTS_CONSOLIDATE", type="B", priority=2, impact="normal", category="costos",
        name="Unificar servicios duplicados",
        condition=lambda ctx: bool(ctx.get("duplicate_services")),
        generate=lambda ctx: gen_B("B85_COSTS_CONSOLIDATE",
            "Si hay servicios duplicados → unificarlos.",
            "Tenés servicios que se pisan.",
            "Si no los unificás, pagás doble.",
            "Reducís costos fijos sin tocar ventas.",
            "Unificar", "Dejá 1 solo servicio y da de baja el duplicado.", "Menos gasto",
            "Mantener", "Mantenelos 30 días y revisamos consumo.", "Revisión pendiente")),
    DecisionRule(
        code="B86_COSTS_HABITS", type="B", priority=2, impact="normal", category="costos",
        name="Cambiar hábitos de consumo",
        condition=lambda ctx: utilities_month(ctx) > 0,
        generate=lambda ctx: gen_B("B86_COSTS_HABITS",
            "Si los servicios pesan → ajustar hábitos simples.",
            "Los servicios están pesando en tu operación.",
            "Si no cambiás hábitos, el costo se hace permanente.",
            "Bajás consumo sin inversión grande.",
            "Cambiar", "Definí 2 hábitos: apagar luces + revisar freezers.", "Menos consumo",
            "Mantener", "No cambies hábitos; recortá otro gasto chico.", "Priorizar otro gasto")),
    DecisionRule(
        code="B87_COSTS_MAINTENANCE", type="B", priority=2, impact="normal", category="costos",
        name="Mantenimiento preventivo",
        condition=lambda ctx: bool(ctx.get("equipment_risky")),
        generate=lambda ctx: gen_B("B87_COSTS_MAINTENANCE",
            "Si un equipo clave está fallando → prevenir.",
            "Hay señales de que un equipo clave está inestable.",
            "Si se rompe, te frena ventas y mete gasto grande.",
            "Evitás gasto fuerte y cortes.",
            "Hacer", "Hacé revisión básica esta semana.", "Prevención",
            "No hacer", "No lo toques ahora pero armá plan en 7 días.", "Plan de revisión")),
    DecisionRule(
        code="B88_COSTS_RENEGOTIATE", type="B", priority=2, impact="alto", category="costos",
        name="Renegociar alquiler",
        condition=lambda ctx: rent_month(ctx) > 0 and weekly_sales(ctx) > 0,
        generate=lambda ctx: gen_B("B88_COSTS_RENEGOTIATE",
            "Si el alquiler pesa demasiado → intentar renegociar.",
            "El alquiler parece pesado respecto a ventas.",
            "Si no lo ajustás, te limita crecimiento.",
            "Podés bajar presión mensual.",
            "Intentar", "Pedí charla para ajustar condiciones.", "Posible ahorro",
            "No intentar", "No lo toques; prioricemos caja por 30 días.", "Foco en caja")),
    DecisionRule(
        code="C81_COSTS_CONTRACT", type="C", priority=2, impact="alto", category="costos",
        name="Conflicto contractual",
        condition=lambda ctx: bool(ctx.get("contract_dispute")),
        generate=lambda ctx: gen_C("C81_COSTS_CONTRACT",
            "Esto es un conflicto contractual (alquiler/servicios).",
            "un abogado")),
]

# === B) OPERACIÓN AVANZADA (12 decisiones) ===
DECISIONS_PART3 += [
    DecisionRule(
        code="A89_OP_QUEUE_PEAKS", type="A", priority=2, impact="normal", category="operacion",
        name="Detectar horas pico",
        condition=lambda ctx: bool(ctx.get("sales_by_hour")),
        generate=lambda ctx: gen_A("A89_OP_QUEUE_PEAKS",
            "Si hay horas pico → ordenar roles en ese momento.",
            "Detecté horas pico en tus ventas.",
            "Mejorás atención sin sumar gente.")),
    DecisionRule(
        code="B92_OP_PEAK_PROTOCOL", type="B", priority=2, impact="normal", category="operacion",
        name="Protocolo hora pico",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B92_OP_PEAK_PROTOCOL",
            "Si hay horas pico → protocolo simple de roles.",
            "En horas pico, el desorden te hace perder ventas.",
            "Si no lo ordenás, perdés ventas por espera.",
            "Más ventas con el mismo equipo.",
            "Hacer", "Definí 2 roles fijos en hora pico.", "Más orden",
            "No hacer", "Dejalo igual y solo medí dónde se traba.", "Diagnóstico")),
    DecisionRule(
        code="B93_OP_CHECKLIST", type="B", priority=3, impact="normal", category="operacion",
        name="Checklist anti-errores",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B93_OP_CHECKLIST",
            "Si hay errores repetidos → checklist corto.",
            "Los errores diarios te comen tiempo y plata.",
            "Si no los atacás, el desorden se vuelve normal.",
            "Menos errores y menos discusiones.",
            "Hacer", "Armemos checklist de 5 puntos para caja/cierre.", "Menos errores",
            "No hacer", "No checklist; solo anotá 3 errores típicos.", "Diagnóstico")),
    DecisionRule(
        code="B94_OP_CASH_CONTROL", type="B", priority=1, impact="alto", category="operacion",
        name="Doble control en caja",
        condition=lambda ctx: bool(ctx.get("cash_leaks")) or cash_now(ctx) < cash_min_safe(ctx) * TH_CASH_CRITICAL_RATIO,
        generate=lambda ctx: gen_B("B94_OP_CASH_CONTROL",
            "Si hay pérdidas/errores de caja → control básico.",
            "La caja es sensible y puede haber pérdidas.",
            "Si no lo controlás, la caja se escapa sin ver.",
            "Reducís fugas y errores sin costo.",
            "Cambiar", "Cierre de caja con doble firma.", "Más control",
            "Mantener", "Mantené igual pero registrá cierres 7 días.", "Diagnóstico")),
    DecisionRule(
        code="B95_OP_STOCKTAKE", type="B", priority=3, impact="normal", category="operacion",
        name="Conteo cíclico semanal",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B95_OP_STOCKTAKE",
            "Conteo corto semanal evita sorpresas grandes.",
            "Sin conteos, te enterás tarde de faltantes.",
            "Si no contás nunca, se te va plata en stock.",
            "Más control con poco tiempo.",
            "Hacer", "Contá top 20 productos 1 vez por semana.", "Más control",
            "No hacer", "No cuentes; al menos marcá quiebres.", "Diagnóstico mínimo")),
    DecisionRule(
        code="B96_OP_LAYOUT", type="B", priority=3, impact="normal", category="operacion",
        name="Reordenar layout por rotación",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B96_OP_LAYOUT",
            "Si productos top están mal ubicados → ordenarlos.",
            "El layout puede estar frenando ventas.",
            "Si no lo cambiás, perdés tiempo y ventas chicas.",
            "Más velocidad y más ventas.",
            "Cambiar", "Mové top 10 productos a zona visible.", "Más ventas",
            "Mantener", "No cambies; solo señalizá top 5.", "Visibilidad mínima")),
    DecisionRule(
        code="B97_OP_LABELS", type="B", priority=3, impact="normal", category="operacion",
        name="Sistema de etiquetas",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B97_OP_LABELS",
            "Etiquetar evita merma y reclamos.",
            "Sin etiquetas, se vencen productos sin ver.",
            "Si no lo hacés, sube la merma.",
            "Baja merma con regla simple.",
            "Hacer", "Etiquetá 1 vez por semana: vencimiento y fecha ingreso.", "Menos merma",
            "No hacer", "No etiquetes; al menos separá por fecha.", "Orden mínimo")),
    DecisionRule(
        code="B98_OP_WASTE", type="B", priority=2, impact="normal", category="operacion",
        name="Control de merma",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B98_OP_WASTE",
            "Si hay merma, hay plata perdida.",
            "La merma suele esconder plata perdida.",
            "Si no la controlás, crece.",
            "Recuperás margen sin vender más.",
            "Reducir", "Hacé promo para productos cerca de vencer.", "Menos merma",
            "Mantener", "No promo; separá y revisá stock 2 veces/semana.", "Diagnóstico")),
    DecisionRule(
        code="B102_OP_EQUIPMENT", type="B", priority=2, impact="alto", category="operacion",
        name="Reparar o pausar equipo",
        condition=lambda ctx: bool(ctx.get("equipment_failure")),
        generate=lambda ctx: gen_B("B102_OP_EQUIPMENT",
            "Si un equipo clave falla → decidir rápido.",
            "Un equipo clave está fallando.",
            "Si seguís así, podés tener parada total.",
            "Evitás cortes y gastos más grandes.",
            "Reparar", "Pedí reparación esta semana.", "Equipo funcionando",
            "Pausar", "Pausá uso y reemplazá con alternativa.", "Operación continúa")),
    DecisionRule(
        code="B103_OP_SOP", type="B", priority=3, impact="normal", category="procesos",
        name="Crear procedimiento desde chat",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B103_OP_SOP",
            "Si una tarea se repite → procedimiento.",
            "Podemos convertir esto en procedimiento simple.",
            "Si no lo documentás, el error vuelve.",
            "Gana orden y delegás más fácil.",
            "Crear", "Armemos procedimiento en 5-7 pasos.", "Procedimiento listo",
            "No crear", "No lo hagamos; anotá pasos en audio.", "Para después")),
    DecisionRule(
        code="B104_OP_FOCUS", type="B", priority=3, impact="normal", category="foco",
        name="Definir foco semanal",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B104_OP_FOCUS",
            "Foco semanal: 2 cosas y nada más.",
            "Si intentás hacer todo, no cambia nada.",
            "Sin foco, el desorden gana.",
            "Mejoras visibles en 7 días.",
            "Hacer", "Elegí 2 prioridades para esta semana.", "Foco claro",
            "No hacer", "No foco; solo resolvamos lo urgente hoy.", "Modo reactivo")),
    DecisionRule(
        code="C82_OP_HEALTH", type="C", priority=2, impact="alto", category="operacion",
        name="Bromatología/habilitación",
        condition=lambda ctx: bool(ctx.get("health_safety_issue")),
        generate=lambda ctx: gen_C("C82_OP_HEALTH",
            "Este tema toca habilitación/bromatología/salud.",
            "un profesional habilitado o gestor")),
]

# === C) WHATSAPP / ATENCIÓN (12 decisiones) ===
DECISIONS_PART3 += [
    DecisionRule(
        code="B113_WA_CONNECT", type="B", priority=2, impact="normal", category="integraciones",
        name="Conectar WhatsApp Business",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B113_WA_CONNECT",
            "Integración solo con permiso explícito.",
            "WhatsApp te puede ahorrar tiempo en atención.",
            "Si no lo conectás, el agente no puede ayudarte ahí.",
            "Más velocidad y menos desgaste.",
            "Conectar", "Conectá WhatsApp (solo lectura primero).", "Integrado",
            "No conectar", "No lo conectes; seguimos solo web.", "Manual")),
    DecisionRule(
        code="B114_WA_AUTOREPLY", type="B", priority=2, impact="normal", category="atencion",
        name="Auto-respuesta básica",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B114_WA_AUTOREPLY",
            "Auto-respuesta reduce ansiedad del cliente.",
            "Te conviene confirmar recepción del mensaje.",
            "Sin respuesta, perdés clientes por demora.",
            "Mejor experiencia sin más trabajo.",
            "Activar", "Activá: 'Recibido, te respondo en X minutos'.", "Respuesta automática",
            "Desactivar", "No lo actives; pero poné horario visible.", "Horario visible")),
    DecisionRule(
        code="B115_WA_HOURS", type="B", priority=2, impact="normal", category="atencion",
        name="Horario de atención",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B115_WA_HOURS",
            "Horario claro baja reclamos.",
            "Sin horario, el cliente exige respuesta instantánea.",
            "Si no definís horario, te quema energía.",
            "Más orden y menos estrés.",
            "Cambiar", "Definí horario de respuesta (ej: 9 a 18).", "Horario definido",
            "Mantener", "No lo definas; pero usá auto-respuesta.", "Auto-respuesta")),
    DecisionRule(
        code="B116_WA_PRIORITY", type="B", priority=2, impact="normal", category="atencion",
        name="Cola por prioridad",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B116_WA_PRIORITY",
            "Priorizar mensajes evita perder pedidos.",
            "No todos los mensajes valen lo mismo.",
            "Si no priorizás, perdés pedidos por mezclar todo.",
            "Más ventas sin responder más.",
            "Activar", "Priorizá: pedidos > reclamos > consultas.", "Cola priorizada",
            "No activar", "No priorices; respondé por orden.", "Por orden")),
    DecisionRule(
        code="B117_WA_TEMPLATES", type="B", priority=3, impact="normal", category="atencion",
        name="Plantillas de mensajes",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B117_WA_TEMPLATES",
            "Plantillas ahorran tiempo todos los días.",
            "Podemos armar respuestas listas para copiar/pegar.",
            "Sin plantillas, perdés tiempo repitiendo.",
            "Atendés más rápido sin esfuerzo.",
            "Crear", "Creemos 5 plantillas: horarios, envío, pago, stock.", "Plantillas listas",
            "No crear", "No plantillas; solo auto-respuesta.", "Mínimo")),
    DecisionRule(
        code="B118_WA_ESCALATE", type="B", priority=2, impact="normal", category="atencion",
        name="Escalar al dueño",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B118_WA_ESCALATE",
            "Cuando algo es crítico, se escala.",
            "Hay mensajes que no pueden esperar.",
            "Si no escalás, perdés clientes grandes.",
            "Menos riesgo de perder ventas importantes.",
            "Escalar", "Escalá al dueño: reclamo fuerte o pedido grande.", "Escalado",
            "No escalar", "No escales; respondé con plantilla.", "Plantilla")),
    DecisionRule(
        code="B119_WA_ORDER", type="B", priority=2, impact="normal", category="ventas",
        name="Captura de pedidos estructurada",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B119_WA_ORDER",
            "Pedidos claros = menos errores.",
            "Si el pedido llega desordenado, lo pagás con errores.",
            "Si no lo estructurás, se escapan items.",
            "Menos errores y más velocidad.",
            "Hacer", "Usá formato: producto + cantidad + dirección + horario.", "Formato fijo",
            "No hacer", "No formato; confirmá por mensaje antes de preparar.", "Confirmación manual")),
    DecisionRule(
        code="B120_WA_FAQ", type="B", priority=3, impact="normal", category="atencion",
        name="Crear FAQ operativa",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B120_WA_FAQ",
            "FAQ baja repetición.",
            "Podemos armar FAQ para consultas repetidas.",
            "Sin FAQ, repetís lo mismo todo el día.",
            "Menos tiempo en chat.",
            "Crear", "Armemos FAQ de 10 respuestas.", "FAQ lista",
            "No crear", "No FAQ; solo plantillas.", "Plantillas")),
    DecisionRule(
        code="B121_WA_CONFIRM", type="B", priority=2, impact="normal", category="atencion",
        name="Confirmación de pedido",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B121_WA_CONFIRM",
            "Confirmar reduce cancelaciones.",
            "Un pedido sin confirmación se cae fácil.",
            "Si no confirmás, perdés pedidos por duda.",
            "Más cierres y menos reclamos.",
            "Enviar", "Enviá confirmación con resumen y hora.", "Confirmado",
            "No enviar", "No confirmes; respondé 'recibido' rápido.", "Recibido")),
    DecisionRule(
        code="B122_WA_PAYMENT", type="B", priority=2, impact="normal", category="atencion",
        name="Enviar info de pago",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B122_WA_PAYMENT",
            "Pago claro acelera cobro.",
            "Si el cliente no entiende cómo pagar, se enfría.",
            "Si no lo aclarás, perdés ventas por fricción.",
            "Cobrás más rápido.",
            "Enviar", "Enviá métodos de pago disponibles.", "Info enviada",
            "No enviar", "No lo envíes; pedí que pase por el local.", "Presencial")),
    DecisionRule(
        code="B123_WA_POSTVENTA", type="B", priority=3, impact="normal", category="atencion",
        name="Cierre post-venta",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B123_WA_POSTVENTA",
            "Cerrar el loop baja reclamos y sube repetición.",
            "Un mensaje post-venta mejora el servicio.",
            "Si no lo hacés, perdés feedback real.",
            "Mejor servicio con poco esfuerzo.",
            "Preguntar", "Mandá: '¿Llegó bien? ¿Todo ok?'", "Feedback recibido",
            "No preguntar", "No lo mandes; al menos registrá reclamos.", "Registro reclamos")),
    DecisionRule(
        code="C83_WA_LEGAL", type="C", priority=2, impact="alto", category="atencion",
        name="Reclamo legal/amenaza",
        condition=lambda ctx: bool(ctx.get("legal_threat")),
        generate=lambda ctx: gen_C("C83_WA_LEGAL",
            "Esto parece un reclamo legal o amenaza formal.",
            "un abogado")),
]

# === D) INTEGRACIONES (10 decisiones) ===
DECISIONS_PART3 += [
    DecisionRule(
        code="B106_POS_CONNECT", type="B", priority=2, impact="normal", category="integraciones",
        name="Conectar POS/ERP",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B106_POS_CONNECT",
            "Integración solo con permiso explícito.",
            "Conectar POS/ERP baja la carga manual.",
            "Si no integrás, vas a seguir cargando a mano.",
            "Más precisión con menos esfuerzo.",
            "Conectar", "Conectá POS/ERP en modo lectura.", "Integrado",
            "No conectar", "No lo conectes; seguimos con carga semanal.", "Manual")),
    DecisionRule(
        code="B124_GMAIL_CONNECT", type="B", priority=2, impact="normal", category="integraciones",
        name="Conectar Gmail",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B124_GMAIL_CONNECT",
            "Integración con permiso explícito.",
            "Gmail sirve para proveedores y pagos.",
            "Si no lo conectás, el agente no puede ayudarte ahí.",
            "Más orden y menos mails perdidos.",
            "Conectar", "Conectá Gmail en modo lectura.", "Integrado",
            "No conectar", "No lo conectes; copiá/pegá mails importantes.", "Manual")),
    DecisionRule(
        code="B127_SHEET_CASH", type="B", priority=2, impact="normal", category="integraciones",
        name="Hoja de caja simple",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B127_SHEET_CASH",
            "Hoja de caja baja fricción.",
            "Podemos crear una hoja simple de caja.",
            "Sin tracker, la caja se desordena fácil.",
            "Más control diario.",
            "Crear", "Crear Sheet con caja y gastos fijos.", "Sheet creado",
            "No crear", "No Sheet; cargá caja 1 vez por semana.", "Carga semanal")),
    DecisionRule(
        code="B128_SHEET_PRICES", type="B", priority=2, impact="normal", category="integraciones",
        name="Actualizar precios en Sheet",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B128_SHEET_PRICES",
            "Si manejás precios en Sheet, se puede actualizar más fácil.",
            "Podemos actualizar tu lista de precios en la hoja.",
            "Si no lo actualizás, perdés margen.",
            "Precios más ordenados.",
            "Actualizar", "Actualizar precios en Sheet.", "Precios actualizados",
            "No actualizar", "No tocar precios; priorizar caja.", "Foco caja")),
    DecisionRule(
        code="B132_ML_CONNECT", type="B", priority=2, impact="normal", category="integraciones",
        name="Conectar Mercado Libre",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B132_ML_CONNECT",
            "Integración solo con permiso explícito.",
            "Conectar ML te da ventas, stock y reclamos en un lugar.",
            "Si no conectás, el agente no puede ayudarte con ML.",
            "Mejor control del canal.",
            "Conectar", "Conectar Mercado Libre (solo lectura).", "Integrado",
            "No conectar", "No conectar; pegá resumen semanal de ML.", "Manual")),
    DecisionRule(
        code="B133_ML_PRICES", type="B", priority=2, impact="normal", category="precios",
        name="Actualizar precios en ML",
        condition=lambda ctx: bool(ctx.get("ml_connected")),
        generate=lambda ctx: gen_B("B133_ML_PRICES",
            "Si el costo cambió, ML también tiene que cambiar.",
            "ML puede quedar desactualizado respecto al local.",
            "Si no ajustás, perdés margen.",
            "Precios alineados.",
            "Actualizar", "Actualizar precios ML con regla simple.", "Precios actualizados",
            "Mantener", "Mantener 7 días y revisamos margen.", "Revisión pendiente")),
    DecisionRule(
        code="B134_ML_STOCK", type="B", priority=2, impact="alto", category="stock",
        name="Sincronizar stock con ML",
        condition=lambda ctx: bool(ctx.get("ml_connected")),
        generate=lambda ctx: gen_B("B134_ML_STOCK",
            "Sincronizar stock evita ventas que no podés cumplir.",
            "Si ML vende sin stock real, te mete reclamos.",
            "Si no sincronizás, suben cancelaciones.",
            "Menos reclamos y más orden.",
            "Sincronizar", "Sincronizar stock (modo seguro).", "Stock sincronizado",
            "No sincronizar", "No sincronizar; actualizar manual 2 veces/semana.", "Manual")),
    DecisionRule(
        code="B136_DELIVERY_ZONES", type="B", priority=2, impact="normal", category="logistica",
        name="Ajustar zonas de entrega",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B136_DELIVERY_ZONES",
            "Si perdés tiempo en envíos, hay que ordenar zonas.",
            "Sin zonas, el envío se vuelve caos.",
            "Si no ordenás, suben demoras y reclamos.",
            "Entregas más rápidas.",
            "Cambiar", "Definí 2-3 zonas y días fijos por zona.", "Zonas definidas",
            "Mantener", "No zonas; al menos poné horario de corte.", "Horario de corte")),
    DecisionRule(
        code="B137_DELIVERY_CUTOFF", type="B", priority=2, impact="normal", category="logistica",
        name="Horario de corte para pedidos",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B137_DELIVERY_CUTOFF",
            "Corte evita prometer lo que no podés cumplir.",
            "Sin corte, entran pedidos tarde y se atrasan todos.",
            "Si no lo definís, suben reclamos.",
            "Más cumplimiento y menos estrés.",
            "Cambiar", "Definí corte (ej: 18:00) para entrega mismo día.", "Corte definido",
            "Mantener", "No corte; pero avisá tiempos reales.", "Tiempos reales")),
    DecisionRule(
        code="B138_SHIPPING_SOP", type="B", priority=3, impact="normal", category="procesos",
        name="SOP de empaquetado",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B138_SHIPPING_SOP",
            "Empaquetado ordenado baja roturas y reclamos.",
            "Sin SOP, cada uno empaqueta distinto.",
            "Si no lo ordenás, suben errores.",
            "Menos reclamos y más velocidad.",
            "Crear", "Crear SOP de empaquetado en 6 pasos.", "SOP listo",
            "No crear", "No SOP; al menos checklist de 3 puntos.", "Checklist mínimo")),
]

# === E) MARKETING BÁSICO (8 decisiones) ===
DECISIONS_PART3 += [
    DecisionRule(
        code="B139_MARKETING_OFFER", type="B", priority=4, impact="normal", category="marketing",
        name="Oferta simple semanal",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B139_MARKETING_OFFER",
            "Promos simples mejor que promos complicadas.",
            "Una promo simple mueve stock sin desorden.",
            "Si no hacés nada, seguís igual.",
            "Más ventas sin inversión grande.",
            "Hacer", "Hacé 1 oferta simple por 7 días (top 1 producto).", "Oferta activa",
            "No hacer", "No oferta; solo mejorá cartelera.", "Visibilidad")),
    DecisionRule(
        code="B140_MARKETING_COMBO", type="B", priority=4, impact="normal", category="marketing",
        name="Combo simple",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B140_MARKETING_COMBO",
            "Combos suben ticket sin complicar.",
            "Un combo puede mover 2 productos juntos.",
            "Si no lo probás, perdés oportunidad simple.",
            "Sube venta promedio.",
            "Hacer", "Armá combo A+B con precio redondo.", "Combo activo",
            "No hacer", "No combo; solo oferta de 1 producto.", "Oferta simple")),
    DecisionRule(
        code="B141_MARKETING_SIGNAGE", type="B", priority=4, impact="normal", category="marketing",
        name="Cartel top 3",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B141_MARKETING_SIGNAGE",
            "Cartelería clara vende más sin hablar.",
            "Si no se ve, no se vende.",
            "Sin señalización, perdés ventas chicas.",
            "Más ventas con cero costo.",
            "Hacer", "Poné cartel con top 3 + precios grandes.", "Cartel visible",
            "No hacer", "No cartel; reubicá top 3 a zona visible.", "Reubicación")),
    DecisionRule(
        code="B142_MARKETING_REPEAT", type="B", priority=4, impact="normal", category="marketing",
        name="Recordatorio a clientes",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B142_MARKETING_REPEAT",
            "Repetición vale más que buscar nuevos.",
            "Un recordatorio simple trae clientes de vuelta.",
            "Si no lo hacés, depende del paso por el local.",
            "Más repetición sin publicidad paga.",
            "Hacer", "Mandar 1 mensaje semanal a lista.", "Mensaje enviado",
            "No hacer", "No mensajes; mejor cartel y combo.", "Cartel y combo")),
    DecisionRule(
        code="B143_MARKETING_STOP", type="B", priority=4, impact="normal", category="marketing",
        name="Detener promo que no funciona",
        condition=lambda ctx: bool(ctx.get("promo_running")),
        generate=lambda ctx: gen_B("B143_MARKETING_STOP",
            "Si una promo no mueve nada, se corta.",
            "Una promo sin resultados te roba margen.",
            "Si no la cortás, perdés plata sin ver.",
            "Mejorás margen.",
            "Detener", "Cortá la promo y probá otra simple.", "Promo cortada",
            "Mantener", "Mantenela 7 días más y medimos.", "Medición")),
    DecisionRule(
        code="B144_MARKETING_CALENDAR", type="B", priority=4, impact="normal", category="marketing",
        name="Calendario de publicaciones",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B144_MARKETING_CALENDAR",
            "Constancia simple > creatividad extrema.",
            "Un calendario básico te ordena.",
            "Si no lo hacés, posteás cuando te acordás.",
            "Más visibilidad con poco esfuerzo.",
            "Hacer", "Publicá 2 veces por semana.", "Calendario activo",
            "No hacer", "No publiques; enfocá en local y WhatsApp.", "Foco local")),
    DecisionRule(
        code="B145_MARKETING_REVIEWS", type="B", priority=4, impact="normal", category="marketing",
        name="Pedir reseñas",
        condition=lambda ctx: True,
        generate=lambda ctx: gen_B("B145_MARKETING_REVIEWS",
            "Reseñas ayudan a vender sin publicidad.",
            "Pedir reseñas sube confianza.",
            "Si no lo pedís, te quedás sin prueba social.",
            "Más confianza y más ventas.",
            "Pedir", "Pedí reseña a 5 clientes esta semana.", "Reseñas pedidas",
            "No pedir", "No pidas; primero ordenemos atención.", "Foco atención")),
    DecisionRule(
        code="C84_MARKETING_ADS", type="C", priority=4, impact="normal", category="marketing",
        name="Publicidad paga avanzada",
        condition=lambda ctx: bool(ctx.get("paid_ads_question")),
        generate=lambda ctx: gen_C("C84_MARKETING_ADS",
            "Publicidad paga y segmentación avanzada conviene verla con un especialista.",
            "un especialista en marketing")),
]

# === F) INTEGRACIONES AVANZADAS (Google, Proveedores) ===
DECISIONS_PART3 += [
    DecisionRule(
        code="B150_GOOGLE_DOCS_CONNECT",
        type="B",
        priority=3,
        impact="normal",
        category="integraciones",
        name="Conectar Google Drive/Docs (solo lectura)",
        condition=lambda ctx: (ctx.get("integration_request") in ["docs", "drive", "google_docs", "google_drive"]),
        generate=lambda ctx: gen_B(
            "B150_GOOGLE_DOCS_CONNECT",
            "Integraciones externas solo con autorización explícita y alcance limitado.",
            "Puedo conectar Google Drive/Docs en modo solo lectura para leer documentos que vos elijas (precios, listas, procedimientos).",
            "Si no lo conectás, voy a depender de lo que pegues o me mandes por chat, y puedo perder contexto o detalle.",
            "Ganás memoria y contexto operativo sin cargar todo a mano.",
            "Conectar", "Autorizar Google Drive/Docs SOLO LECTURA + elegir carpeta/archivos permitidos.", "Integración creada (pendiente de selección)",
            "No conectar", "No autorizar. Pegá el texto o mandá el documento por el chat.", "Seguimos sin integración"
        )
    ),
    DecisionRule(
        code="B151_GOOGLE_PHOTOS_CONNECT",
        type="B",
        priority=3,
        impact="normal",
        category="integraciones",
        name="Conectar Google Photos (recibos/mercadería)",
        condition=lambda ctx: (ctx.get("integration_request") in ["photos", "google_photos", "fotos"]),
        generate=lambda ctx: gen_B(
            "B151_GOOGLE_PHOTOS_CONNECT",
            "Integraciones externas solo con autorización explícita y alcance limitado.",
            "Puedo conectar Google Photos para leer fotos que vos elijas (ej: recibos, facturas, productos, pizarras de precios).",
            "Si no lo conectás, vas a tener que reenviarme fotos cada vez y se pierde historial.",
            "Mejorás trazabilidad: menos fricción para registrar compras/gastos y ver cambios de precios.",
            "Conectar", "Autorizar Google Photos SOLO LECTURA + elegir álbum/es permitidos (ej: 'Recibos').", "Integración creada (pendiente de álbum)",
            "No conectar", "No autorizar. Mandame fotos por el chat cuando quieras registrar algo.", "Seguimos manual"
        )
    ),
    DecisionRule(
        code="B152_SUPPLIER_WEB_CONNECT",
        type="B",
        priority=2,
        impact="normal",
        category="integraciones",
        name="Agregar website de proveedor (monitoreo precios)",
        condition=lambda ctx: (ctx.get("integration_request") in ["supplier_web", "proveedor_web", "proveedores_web"]),
        generate=lambda ctx: gen_B(
            "B152_SUPPLIER_WEB_CONNECT",
            "Websites de proveedores: solo con autorización explícita, sin exceder operación, y sin guardar credenciales sensibles.",
            "Puedo registrar el/los websites de tus proveedores para ayudarte a monitorear listas de precios y cambios.",
            "Si no lo configurás, los precios se actualizan tarde y podés quedar vendiendo con margen viejo.",
            "Más control de costos: detectás subas y ajustás más rápido sin correr atrás.",
            "Configurar", "Autorizar: cargar URL(s) del proveedor + definir qué mirar (precios/stock). Si requiere login, usar método seguro.", "Proveedor registrado para monitoreo",
            "No configurar", "No autorizar. Enviame la lista de precios cuando la recibas (PDF/Excel/foto).", "Seguimos manual"
        )
    ),
]

# Export
ALL_DECISIONS_PART3 = DECISIONS_PART3
