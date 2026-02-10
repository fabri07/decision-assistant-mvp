"""
Catálogo de decisiones operativas - Parte 2
Categorías: Operación Diaria, Ventas, Información, Costos Hundidos
"""

from datetime import date
from typing import List
from app.services.decision_catalog import DecisionRule


# ============================================================================
# CATEGORÍA 4: OPERACIÓN DIARIA (Prioridad 3 - Orden)
# ============================================================================

OPERACION_DECISIONS = [
    # A12 - Crear checklist de apertura
    DecisionRule(
        code="A12_CREATE_OPENING_CHECKLIST",
        type="A",
        priority=3,
        impact="normal",
        category="operacion",
        name="Crear checklist de apertura",
        condition=lambda ctx: True,  # Siempre útil
        generate=lambda ctx: {
            "rule": "Checklist de apertura evita olvidos",
            "diagnosis": "Podés armar una lista de tareas para abrir",
            "risk_if_no_action": "Olvidarte de cosas importantes",
            "expected_benefit": "Abrir más rápido y sin errores",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A13 - Crear checklist de cierre
    DecisionRule(
        code="A13_CREATE_CLOSING_CHECKLIST",
        type="A",
        priority=3,
        impact="normal",
        category="operacion",
        name="Crear checklist de cierre",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Checklist de cierre asegura orden",
            "diagnosis": "Una lista para cerrar te ahorra problemas",
            "risk_if_no_action": "Dejar cosas sin hacer",
            "expected_benefit": "Cerrar tranquilo y completo",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A14 - Detectar tareas repetidas sin procedimiento
    DecisionRule(
        code="A14_DETECT_REPEATED_TASKS",
        type="A",
        priority=3,
        impact="normal",
        category="operacion",
        name="Detectar tareas repetidas sin procedimiento",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Tareas que se repiten necesitan procedimiento",
            "diagnosis": "Hay tareas que hacés siempre sin un método claro",
            "risk_if_no_action": "Hacer las cosas distinto cada vez",
            "expected_benefit": "Menos errores y más velocidad",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A15 - Medir tiempo de tareas clave
    DecisionRule(
        code="A15_MEASURE_KEY_TASK_TIME",
        type="A",
        priority=3,
        impact="normal",
        category="operacion",
        name="Medir tiempo estimado de tareas clave",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Saber cuánto tarda cada tarea ayuda a planificar",
            "diagnosis": "Podés medir cuánto te lleva cada cosa",
            "risk_if_no_action": "No saber si estás siendo eficiente",
            "expected_benefit": "Mejor planificación del día",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # B24 - Reordenar tareas por turno
    DecisionRule(
        code="B24_REORDER_TASKS_BY_SHIFT",
        type="B",
        priority=3,
        impact="normal",
        category="operacion",
        name="Reordenar tareas por turno",
        condition=lambda ctx: ctx.get("employees", 1) > 1,
        generate=lambda ctx: {
            "rule": "Tareas en el turno correcto mejoran eficiencia",
            "diagnosis": "Podés organizar mejor quién hace qué y cuándo",
            "risk_if_no_action": "Desorden y tareas mal hechas",
            "expected_benefit": "Operación más fluida",
            "option_1": {
                "title": "Reordenar tareas",
                "action": "Asignar tareas por turno",
                "output": "Mejor organización"
            },
            "option_2": {
                "title": "Mantener orden",
                "action": "Seguir como está",
                "output": "Mismo desorden"
            }
        }
    ),
    
    # B25 - Asignar responsable por tarea
    DecisionRule(
        code="B25_ASSIGN_TASK_OWNER",
        type="B",
        priority=3,
        impact="normal",
        category="operacion",
        name="Asignar responsable por tarea",
        condition=lambda ctx: ctx.get("employees", 1) > 1,
        generate=lambda ctx: {
            "rule": "Cada tarea necesita un responsable claro",
            "diagnosis": "Cuando nadie es responsable, nada se hace bien",
            "risk_if_no_action": "Tareas sin hacer o mal hechas",
            "expected_benefit": "Más responsabilidad y menos errores",
            "option_1": {
                "title": "Asignar responsables",
                "action": "Definir quién hace qué",
                "output": "Tareas claras"
            },
            "option_2": {
                "title": "Dejar flexible",
                "action": "Que cada uno haga lo que puede",
                "output": "Menos claridad"
            }
        }
    ),
    
    # B26 - Simplificar proceso operativo
    DecisionRule(
        code="B26_SIMPLIFY_PROCESS",
        type="B",
        priority=3,
        impact="normal",
        category="operacion",
        name="Simplificar proceso operativo",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Procesos complejos generan errores",
            "diagnosis": "Hay procesos que podés hacer más simples",
            "risk_if_no_action": "Perder tiempo en pasos innecesarios",
            "expected_benefit": "Más velocidad y menos errores",
            "option_1": {
                "title": "Simplificar",
                "action": "Eliminar pasos que no agregan valor",
                "output": "Proceso más ágil"
            },
            "option_2": {
                "title": "Mantener proceso",
                "action": "Seguir como está",
                "output": "Mismo tiempo"
            }
        }
    ),
    
    # B27 - Cambiar horario operativo puntual
    DecisionRule(
        code="B27_CHANGE_SCHEDULE",
        type="B",
        priority=3,
        impact="normal",
        category="operacion",
        name="Cambiar horario operativo puntual",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Horarios pueden ajustarse según demanda",
            "diagnosis": "Podés cambiar el horario para atender mejor",
            "risk_if_no_action": "Perder ventas en horas pico",
            "expected_benefit": "Más ventas sin más costos",
            "option_1": {
                "title": "Ajustar horario",
                "action": "Cambiar apertura/cierre",
                "output": "Mejor cobertura"
            },
            "option_2": {
                "title": "Mantener horario",
                "action": "Seguir igual",
                "output": "Mismas ventas"
            }
        }
    ),
    
    # B28 - Eliminar tarea que no agrega valor
    DecisionRule(
        code="B28_ELIMINATE_VALUELESS_TASK",
        type="B",
        priority=3,
        impact="normal",
        category="operacion",
        name="Eliminar tarea que no agrega valor",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Tareas sin valor solo quitan tiempo",
            "diagnosis": "Hay cosas que hacés por costumbre pero no sirven",
            "risk_if_no_action": "Perder tiempo en lo que no importa",
            "expected_benefit": "Más tiempo para lo importante",
            "option_1": {
                "title": "Eliminar tarea",
                "action": "Dejar de hacer lo que no suma",
                "output": "Más eficiencia"
            },
            "option_2": {
                "title": "Mantener tarea",
                "action": "Seguir haciéndola",
                "output": "Mismo tiempo perdido"
            }
        }
    ),
    
    # B29 - Priorizar tareas críticas del día
    DecisionRule(
        code="B29_PRIORITIZE_CRITICAL_TASKS",
        type="B",
        priority=3,
        impact="normal",
        category="operacion",
        name="Priorizar tareas críticas del día",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Hacer primero lo más importante",
            "diagnosis": "Podés ordenar el día por prioridad",
            "risk_if_no_action": "Hacer primero lo urgente, no lo importante",
            "expected_benefit": "Día más productivo",
            "option_1": {
                "title": "Priorizar tareas",
                "action": "Hacer primero lo crítico",
                "output": "Mejor uso del tiempo"
            },
            "option_2": {
                "title": "Hacer en orden",
                "action": "Seguir el orden habitual",
                "output": "Menos eficiencia"
            }
        }
    ),
    
    # C7 - Cambios laborales
    DecisionRule(
        code="C7_LABOR_CHANGES",
        type="C",
        priority=3,
        impact="alto",
        category="operacion",
        name="Cambios laborales / despidos",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Temas laborales → derivar a abogado laboral",
            "diagnosis": "Para cambios laborales necesitás asesoramiento legal",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
]


# ============================================================================
# CATEGORÍA 5: VENTAS Y CLIENTES (Prioridad 4 - Mejora)
# ============================================================================

VENTAS_DECISIONS = [
    # A16 - Detectar caída de ventas sostenida
    DecisionRule(
        code="A16_DETECT_SALES_DROP",
        type="A",
        priority=4,
        impact="normal",
        category="ventas",
        name="Detectar caída de ventas sostenida",
        condition=lambda ctx: (
            len(ctx.get("weekly_metrics", [])) >= 4
            and all(
                ctx["weekly_metrics"][i].get("sales_total", 0) < 
                ctx["weekly_metrics"][i-1].get("sales_total", 1)
                for i in range(-3, 0)
            )
        ),
        generate=lambda ctx: {
            "rule": "Si ventas bajan 3 semanas seguidas → alertar",
            "diagnosis": "Las ventas vienen bajando hace 3 semanas",
            "risk_if_no_action": "Seguir perdiendo ventas",
            "expected_benefit": "Reaccionar antes de que empeore",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A17 - Identificar productos más vendidos
    DecisionRule(
        code="A17_IDENTIFY_TOP_PRODUCTS",
        type="A",
        priority=4,
        impact="normal",
        category="ventas",
        name="Identificar productos más vendidos",
        condition=lambda ctx: len(ctx.get("products", [])) > 3,
        generate=lambda ctx: {
            "rule": "20% de productos generan 80% de ventas",
            "diagnosis": "Algunos productos venden mucho más que otros",
            "risk_if_no_action": "No saber qué priorizar",
            "expected_benefit": "Enfocarte en lo que más vende",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A18 - Detectar horarios pico
    DecisionRule(
        code="A18_DETECT_PEAK_HOURS",
        type="A",
        priority=4,
        impact="normal",
        category="ventas",
        name="Detectar horarios pico",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Identificar cuándo vendés más",
            "diagnosis": "Hay horarios donde vendés mucho más",
            "risk_if_no_action": "No aprovechar los picos",
            "expected_benefit": "Mejor atención en horas clave",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # B30 - Activar promo simple
    DecisionRule(
        code="B30_ACTIVATE_SIMPLE_PROMO_SALES",
        type="B",
        priority=4,
        impact="normal",
        category="ventas",
        name="Activar promo simple (cartel/combo)",
        condition=lambda ctx: (
            len(ctx.get("weekly_metrics", [])) >= 2
            and ctx["weekly_metrics"][-1].get("sales_total", 0) < 
            ctx["weekly_metrics"][-2].get("sales_total", 1) * 0.9
        ),
        generate=lambda ctx: {
            "rule": "Si ventas bajan >10% → promo simple",
            "diagnosis": "Una promo puede ayudar a levantar ventas",
            "risk_if_no_action": "Seguir vendiendo menos",
            "expected_benefit": "Recuperar ventas",
            "option_1": {
                "title": "Hacer promo",
                "action": "2x1 o combo simple",
                "output": "Más ventas"
            },
            "option_2": {
                "title": "No hacer promo",
                "action": "Esperar que mejore solo",
                "output": "Mismas ventas"
            }
        }
    ),
    
    # B31 - Priorizar atención en horas pico
    DecisionRule(
        code="B31_PRIORITIZE_PEAK_ATTENTION",
        type="B",
        priority=4,
        impact="normal",
        category="ventas",
        name="Priorizar atención en horas pico",
        condition=lambda ctx: ctx.get("employees", 1) > 1,
        generate=lambda ctx: {
            "rule": "Más gente atendiendo en horas pico",
            "diagnosis": "Podés cubrir mejor las horas donde más vendés",
            "risk_if_no_action": "Perder ventas por mala atención",
            "expected_benefit": "Más ventas sin más costos",
            "option_1": {
                "title": "Priorizar picos",
                "action": "Más personal en horas clave",
                "output": "Mejor atención"
            },
            "option_2": {
                "title": "Mantener cobertura",
                "action": "Seguir igual todo el día",
                "output": "Misma atención"
            }
        }
    ),
    
    # B32 - Recomendar producto complementario
    DecisionRule(
        code="B32_RECOMMEND_COMPLEMENTARY",
        type="B",
        priority=4,
        impact="normal",
        category="ventas",
        name="Recomendar producto complementario",
        condition=lambda ctx: len(ctx.get("products", [])) > 5,
        generate=lambda ctx: {
            "rule": "Productos complementarios aumentan ticket",
            "diagnosis": "Podés sugerir productos que van juntos",
            "risk_if_no_action": "Perder ventas adicionales",
            "expected_benefit": "Ticket promedio más alto",
            "option_1": {
                "title": "Recomendar complementos",
                "action": "Sugerir productos que van juntos",
                "output": "Más venta por cliente"
            },
            "option_2": {
                "title": "No recomendar",
                "action": "Vender solo lo que piden",
                "output": "Mismo ticket"
            }
        }
    ),
    
    # B33 - Ajustar surtido visible
    DecisionRule(
        code="B33_ADJUST_VISIBLE_ASSORTMENT",
        type="B",
        priority=4,
        impact="normal",
        category="ventas",
        name="Ajustar surtido visible",
        condition=lambda ctx: len(ctx.get("products", [])) > 10,
        generate=lambda ctx: {
            "rule": "Productos visibles venden más",
            "diagnosis": "Podés mejorar qué productos se ven primero",
            "risk_if_no_action": "Vender menos de lo que podés",
            "expected_benefit": "Más ventas de productos rentables",
            "option_1": {
                "title": "Ajustar surtido",
                "action": "Poner adelante lo que más vende",
                "output": "Más ventas"
            },
            "option_2": {
                "title": "Mantener orden",
                "action": "Dejar como está",
                "output": "Mismas ventas"
            }
        }
    ),
    
    # B34 - Mejorar orden visual del local
    DecisionRule(
        code="B34_IMPROVE_VISUAL_ORDER",
        type="B",
        priority=4,
        impact="normal",
        category="ventas",
        name="Mejorar orden visual del local",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Local ordenado vende más",
            "diagnosis": "Un local prolijo genera más confianza",
            "risk_if_no_action": "Perder clientes por desorden",
            "expected_benefit": "Mejor imagen y más ventas",
            "option_1": {
                "title": "Mejorar orden",
                "action": "Ordenar y limpiar mejor",
                "output": "Mejor imagen"
            },
            "option_2": {
                "title": "Mantener orden",
                "action": "Seguir como está",
                "output": "Misma imagen"
            }
        }
    ),
    
    # C8 - Campañas publicitarias pagas
    DecisionRule(
        code="C8_PAID_CAMPAIGNS",
        type="C",
        priority=4,
        impact="normal",
        category="ventas",
        name="Campañas publicitarias pagas",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Publicidad paga → derivar a especialista",
            "diagnosis": "Para campañas pagas necesitás un especialista en marketing",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
    
    # C9 - Estrategia comercial avanzada
    DecisionRule(
        code="C9_ADVANCED_COMMERCIAL_STRATEGY",
        type="C",
        priority=4,
        impact="normal",
        category="ventas",
        name="Estrategia comercial avanzada",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Estrategia comercial → derivar a consultor",
            "diagnosis": "Para estrategias comerciales complejas necesitás un consultor",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
]


# ============================================================================
# CATEGORÍA 6: INFORMACIÓN Y CONTEXTO (Prioridad 4 - Referencia)
# ============================================================================

INFORMACION_DECISIONS = [
    # A19 - Mostrar inflación mensual
    DecisionRule(
        code="A19_SHOW_MONTHLY_INFLATION",
        type="A",
        priority=4,
        impact="normal",
        category="informacion",
        name="Mostrar inflación mensual INDEC",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Inflación oficial como referencia",
            "diagnosis": "La inflación mensual es del X% según INDEC",
            "risk_if_no_action": "No tener referencia para ajustar precios",
            "expected_benefit": "Saber cuánto ajustar",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A20 - Mostrar inflación esperada
    DecisionRule(
        code="A20_SHOW_EXPECTED_INFLATION",
        type="A",
        priority=4,
        impact="normal",
        category="informacion",
        name="Mostrar inflación esperada REM",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Inflación esperada para planificar",
            "diagnosis": "Se espera X% de inflación para el próximo mes",
            "risk_if_no_action": "No anticipar aumentos",
            "expected_benefit": "Planificar mejor",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A21 - Mostrar tipo de cambio
    DecisionRule(
        code="A21_SHOW_EXCHANGE_RATE",
        type="A",
        priority=4,
        impact="normal",
        category="informacion",
        name="Mostrar tipo de cambio de referencia",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Dólar oficial/blue como referencia",
            "diagnosis": "El dólar está a $X (oficial) / $Y (blue)",
            "risk_if_no_action": "No tener referencia para productos importados",
            "expected_benefit": "Saber si ajustar precios",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A22 - Mostrar tasa de interés
    DecisionRule(
        code="A22_SHOW_INTEREST_RATE",
        type="A",
        priority=4,
        impact="normal",
        category="informacion",
        name="Mostrar tasa de interés de referencia",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Tasa de referencia para evaluar financiamiento",
            "diagnosis": "La tasa de interés de referencia es X%",
            "risk_if_no_action": "No saber si conviene financiarse",
            "expected_benefit": "Mejor decisión sobre créditos",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # B35 - Usar inflación como referencia
    DecisionRule(
        code="B35_USE_INFLATION_REFERENCE",
        type="B",
        priority=4,
        impact="normal",
        category="informacion",
        name="Usar inflación como referencia para precios",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Ajustar precios según inflación oficial",
            "diagnosis": "Podés usar la inflación como piso para ajustar",
            "risk_if_no_action": "Perder margen por inflación",
            "expected_benefit": "Mantener poder de compra",
            "option_1": {
                "title": "Usar inflación",
                "action": "Ajustar según inflación oficial",
                "output": "Margen protegido"
            },
            "option_2": {
                "title": "No usar referencia",
                "action": "Ajustar a ojo",
                "output": "Riesgo de perder margen"
            }
        }
    ),
    
    # B36 - Ajustar por variación cambiaria
    DecisionRule(
        code="B36_ADJUST_BY_EXCHANGE_RATE",
        type="B",
        priority=4,
        impact="normal",
        category="informacion",
        name="Ajustar precios por variación cambiaria",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Si dólar sube >10% → ajustar productos importados",
            "diagnosis": "El dólar subió, podés ajustar productos que dependen de él",
            "risk_if_no_action": "Perder margen en importados",
            "expected_benefit": "Mantener rentabilidad",
            "option_1": {
                "title": "Ajustar por dólar",
                "action": "Subir productos importados",
                "output": "Margen protegido"
            },
            "option_2": {
                "title": "No ajustar",
                "action": "Mantener precios",
                "output": "Margen erosionado"
            }
        }
    ),
    
    # C10 - Análisis financiero profundo
    DecisionRule(
        code="C10_DEEP_FINANCIAL_ANALYSIS",
        type="C",
        priority=4,
        impact="normal",
        category="informacion",
        name="Análisis financiero profundo",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Análisis financiero complejo → derivar a contador",
            "diagnosis": "Para análisis financiero profundo necesitás un contador",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
    
    # C11 - Optimización tributaria
    DecisionRule(
        code="C11_TAX_OPTIMIZATION",
        type="C",
        priority=4,
        impact="normal",
        category="informacion",
        name="Optimización tributaria",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Temas impositivos → derivar a contador",
            "diagnosis": "Para optimización tributaria necesitás un contador",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
]


# ============================================================================
# CATEGORÍA 7: COSTOS HUNDIDOS & SERVICIOS (Prioridad 2-3)
# ============================================================================

COSTOS_DECISIONS = [
    # A23 - Detectar gasto fijo elevado
    DecisionRule(
        code="A23_DETECT_HIGH_FIXED_COST",
        type="A",
        priority=2,
        impact="normal",
        category="costos",
        name="Detectar gasto fijo elevado",
        condition=lambda ctx: (
            ctx.get("rent_month", 0) + ctx.get("utilities_month", 0) > 
            ctx.get("sales_daily_avg", 1) * 30 * 0.3
        ),
        generate=lambda ctx: {
            "rule": "Si gastos fijos >30% de ventas → alertar",
            "diagnosis": "Los gastos fijos te están comiendo mucha ganancia",
            "risk_if_no_action": "Trabajar para pagar gastos",
            "expected_benefit": "Saber que tenés que reducir costos",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A24 - Comparar consumo vs histórico
    DecisionRule(
        code="A24_COMPARE_CONSUMPTION",
        type="A",
        priority=2,
        impact="normal",
        category="costos",
        name="Comparar consumo vs histórico",
        condition=lambda ctx: ctx.get("utilities_month") is not None,
        generate=lambda ctx: {
            "rule": "Si consumo sube >20% vs promedio → alertar",
            "diagnosis": "Los servicios subieron mucho este mes",
            "risk_if_no_action": "No detectar fugas o problemas",
            "expected_benefit": "Identificar anomalías",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A25 - Identificar gastos hundidos inactivos
    DecisionRule(
        code="A25_IDENTIFY_INACTIVE_SUNK_COSTS",
        type="A",
        priority=2,
        impact="normal",
        category="costos",
        name="Identificar gastos hundidos inactivos",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Pagos recurrentes sin uso → listar",
            "diagnosis": "Hay gastos que pagás pero no usás",
            "risk_if_no_action": "Tirar plata todos los meses",
            "expected_benefit": "Identificar qué cancelar",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A26 - Calcular costo operativo por día
    DecisionRule(
        code="A26_CALC_DAILY_OPERATING_COST",
        type="A",
        priority=2,
        impact="normal",
        category="costos",
        name="Calcular costo operativo por día abierto",
        condition=lambda ctx: (
            ctx.get("rent_month") is not None 
            and ctx.get("utilities_month") is not None
        ),
        generate=lambda ctx: {
            "rule": "Costo diario = (alquiler + servicios) / días abiertos",
            "diagnosis": f"Te cuesta ${(ctx.get('rent_month', 0) + ctx.get('utilities_month', 0)) / 26:,.0f} por día abrir",
            "risk_if_no_action": "No saber cuánto necesitás vender mínimo",
            "expected_benefit": "Saber el piso de ventas diario",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # B37 - Reducir horario no rentable
    DecisionRule(
        code="B37_REDUCE_UNPROFITABLE_HOURS",
        type="B",
        priority=3,
        impact="normal",
        category="costos",
        name="Reducir horario operativo no rentable",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Si franja horaria vende < costo → reducir",
            "diagnosis": "Hay horarios donde perdés plata por estar abierto",
            "risk_if_no_action": "Pagar costos sin vender",
            "expected_benefit": "Ahorrar en costos operativos",
            "option_1": {
                "title": "Reducir horario",
                "action": "Cerrar en horarios no rentables",
                "output": "Menos costos"
            },
            "option_2": {
                "title": "Mantener horario",
                "action": "Seguir abierto todo el día",
                "output": "Mismos costos"
            }
        }
    ),
    
    # B38 - Eliminar gasto hundido
    DecisionRule(
        code="B38_ELIMINATE_SUNK_COST",
        type="B",
        priority=2,
        impact="normal",
        category="costos",
        name="Eliminar gasto hundido sin retorno",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Servicio sin uso → cancelar",
            "diagnosis": "Hay servicios que pagás pero no usás",
            "risk_if_no_action": "Seguir tirando plata",
            "expected_benefit": "Ahorrar $X por mes",
            "option_1": {
                "title": "Cancelar servicio",
                "action": "Dar de baja lo que no usás",
                "output": "Ahorro mensual"
            },
            "option_2": {
                "title": "Mantener servicio",
                "action": "Seguir pagando",
                "output": "Mismo gasto"
            }
        }
    ),
    
    # B39 - Optimizar consumo eléctrico
    DecisionRule(
        code="B39_OPTIMIZE_ELECTRIC_CONSUMPTION",
        type="B",
        priority=3,
        impact="normal",
        category="costos",
        name="Optimizar consumo eléctrico básico",
        condition=lambda ctx: ctx.get("utilities_month") is not None,
        generate=lambda ctx: {
            "rule": "Cambios de hábitos reducen consumo 10-20%",
            "diagnosis": "Podés bajar la luz con cambios simples",
            "risk_if_no_action": "Pagar de más todos los meses",
            "expected_benefit": "Ahorrar 10-20% en luz",
            "option_1": {
                "title": "Optimizar consumo",
                "action": "Cambiar hábitos y horarios",
                "output": "Menos gasto en luz"
            },
            "option_2": {
                "title": "Mantener consumo",
                "action": "Seguir igual",
                "output": "Mismo gasto"
            }
        }
    ),
    
    # B40 - Revisar contrato de servicios
    DecisionRule(
        code="B40_REVIEW_SERVICE_CONTRACT",
        type="B",
        priority=3,
        impact="normal",
        category="costos",
        name="Revisar contrato de servicios",
        condition=lambda ctx: ctx.get("utilities_month") is not None,
        generate=lambda ctx: {
            "rule": "Plan sobredimensionado → bajar plan",
            "diagnosis": "Podés tener un plan más barato que te alcance",
            "risk_if_no_action": "Pagar de más por servicio que no usás",
            "expected_benefit": "Ahorrar 20-30% en servicios",
            "option_1": {
                "title": "Bajar plan",
                "action": "Cambiar a plan más económico",
                "output": "Ahorro mensual"
            },
            "option_2": {
                "title": "Mantener plan",
                "action": "Seguir con el actual",
                "output": "Mismo gasto"
            }
        }
    ),
    
    # B41 - Consolidar servicios duplicados
    DecisionRule(
        code="B41_CONSOLIDATE_DUPLICATE_SERVICES",
        type="B",
        priority=3,
        impact="normal",
        category="costos",
        name="Consolidar servicios duplicados",
        condition=lambda ctx: True,
        generate=lambda ctx: {
            "rule": "Dos servicios similares → unificar",
            "diagnosis": "Tenés servicios duplicados que podés unificar",
            "risk_if_no_action": "Pagar doble por lo mismo",
            "expected_benefit": "Ahorrar 30-50% en ese servicio",
            "option_1": {
                "title": "Unificar servicios",
                "action": "Cancelar uno y usar solo uno",
                "output": "Ahorro significativo"
            },
            "option_2": {
                "title": "Mantener ambos",
                "action": "Seguir con los dos",
                "output": "Mismo gasto"
            }
        }
    ),
    
    # B42 - Ajustar días de apertura
    DecisionRule(
        code="B42_ADJUST_OPENING_DAYS",
        type="B",
        priority=2,
        impact="alto",
        category="costos",
        name="Ajustar días de apertura por costos",
        condition=lambda ctx: (
            ctx.get("rent_month", 0) + ctx.get("utilities_month", 0) > 
            ctx.get("sales_daily_avg", 1) * 30 * 0.35
        ),
        generate=lambda ctx: {
            "rule": "Si día vende < costos variables → cerrar",
            "diagnosis": "Hay días donde perdés plata por abrir",
            "risk_if_no_action": "Perder plata en días malos",
            "expected_benefit": "Ahorrar en días no rentables",
            "option_1": {
                "title": "Cerrar día malo",
                "action": "No abrir en día no rentable",
                "output": "Menos pérdidas"
            },
            "option_2": {
                "title": "Mantener días",
                "action": "Seguir abriendo todos los días",
                "output": "Mismas pérdidas"
            }
        }
    ),
]


# Exportar todas las decisiones de la parte 2
ALL_DECISIONS_PART2: List[DecisionRule] = (
    OPERACION_DECISIONS +
    VENTAS_DECISIONS +
    INFORMACION_DECISIONS +
    COSTOS_DECISIONS
)
