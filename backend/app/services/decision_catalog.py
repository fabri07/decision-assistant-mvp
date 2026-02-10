"""
Catálogo completo de decisiones operativas para pequeños negocios.

Clasificación:
- Tipo A: Automáticas (solo informan/calculan)
- Tipo B: Requieren autorización (máximo 2 opciones)
- Tipo C: Derivación a profesional

Prioridades:
1. Caja / supervivencia
2. Continuidad operativa
3. Orden / desorden
4. Mejora / optimización
"""

from datetime import date, timedelta
from typing import Dict, List, Callable, Optional


class DecisionRule:
    """Regla de decisión con condición y generador."""
    
    def __init__(
        self,
        code: str,
        type: str,  # A, B, C
        priority: int,  # 1-4
        impact: str,  # alto, normal
        category: str,
        name: str,
        condition: Callable[[Dict], bool],
        generate: Callable[[Dict], Dict]
    ):
        self.code = code
        self.type = type
        self.priority = priority
        self.impact = impact
        self.category = category
        self.name = name
        self.condition = condition
        self.generate = generate
    
    def evaluate(self, context: Dict) -> bool:
        """Evalúa si la regla aplica al contexto actual."""
        try:
            return self.condition(context)
        except Exception:
            return False
    
    def create_decision(self, context: Dict) -> Dict:
        """Genera la decisión completa."""
        base = self.generate(context)
        return {
            "decision_code": self.code,
            "decision_type": self.type,
            "priority_level": self.priority,
            "impact_level": self.impact,
            **base
        }


# ============================================================================
# CATEGORÍA 1: CAJA (Prioridad 1 - Supervivencia)
# ============================================================================

CAJA_DECISIONS = [
    # A1 - Calcular caja mínima segura
    DecisionRule(
        code="A1_CALC_CASH_MIN_SAFE",
        type="A",
        priority=1,
        impact="alto",
        category="caja",
        name="Calcular caja mínima segura mensual",
        condition=lambda ctx: ctx.get("sales_daily_avg") is not None,
        generate=lambda ctx: {
            "rule": "Caja mínima = 15 días de ventas promedio",
            "diagnosis": f"Tu caja mínima segura es ${ctx.get('sales_daily_avg', 0) * 15:,.0f}",
            "risk_if_no_action": "No sabés cuánta plata necesitás para operar tranquilo",
            "expected_benefit": "Tener un piso claro de caja para no entrar en pánico",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A2 - Proyectar caja a 15 días
    DecisionRule(
        code="A2_PROJECT_CASH_15D",
        type="A",
        priority=1,
        impact="alto",
        category="caja",
        name="Proyectar caja a 15 días",
        condition=lambda ctx: (
            ctx.get("cash_now") is not None 
            and ctx.get("sales_daily_avg") is not None
        ),
        generate=lambda ctx: {
            "rule": "Proyección = caja actual + (ventas - gastos) * 15 días",
            "diagnosis": f"En 15 días vas a tener aprox ${ctx.get('cash_now', 0) + (ctx.get('sales_daily_avg', 0) * 15 * 0.3):,.0f}",
            "risk_if_no_action": "Operar sin saber si te va a alcanzar la plata",
            "expected_benefit": "Ver si viene apretado y actuar antes",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A3 - Proyectar caja a 30 días
    DecisionRule(
        code="A3_PROJECT_CASH_30D",
        type="A",
        priority=1,
        impact="normal",
        category="caja",
        name="Proyectar caja a 30 días",
        condition=lambda ctx: (
            ctx.get("cash_now") is not None 
            and ctx.get("sales_daily_avg") is not None
        ),
        generate=lambda ctx: {
            "rule": "Proyección = caja actual + (ventas - gastos) * 30 días",
            "diagnosis": f"En 30 días estimás tener ${ctx.get('cash_now', 0) + (ctx.get('sales_daily_avg', 0) * 30 * 0.3):,.0f}",
            "risk_if_no_action": "No planificar gastos grandes",
            "expected_benefit": "Saber si podés hacer una compra grande o no",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A4 - Detectar semanas con caja negativa histórica
    DecisionRule(
        code="A4_DETECT_NEGATIVE_WEEKS",
        type="A",
        priority=1,
        impact="alto",
        category="caja",
        name="Detectar semanas con caja negativa histórica",
        condition=lambda ctx: len(ctx.get("weekly_metrics", [])) > 0,
        generate=lambda ctx: {
            "rule": "Si ventas < compras + gastos → semana negativa",
            "diagnosis": "Hay semanas donde gastaste más de lo que vendiste",
            "risk_if_no_action": "Repetir el patrón sin darte cuenta",
            "expected_benefit": "Identificar cuándo apretás la caja",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A5 - Alertar caída abrupta de ingresos
    DecisionRule(
        code="A5_ALERT_INCOME_DROP",
        type="A",
        priority=1,
        impact="alto",
        category="caja",
        name="Alertar caída abrupta de ingresos >20%",
        condition=lambda ctx: (
            len(ctx.get("weekly_metrics", [])) >= 2
            and ctx["weekly_metrics"][-1].get("sales_total", 0) < 
            ctx["weekly_metrics"][-2].get("sales_total", 1) * 0.8
        ),
        generate=lambda ctx: {
            "rule": "Si ventas esta semana < 80% semana anterior",
            "diagnosis": "Las ventas cayeron más del 20% esta semana",
            "risk_if_no_action": "Quedarte sin caja si la caída sigue",
            "expected_benefit": "Reaccionar rápido y proteger caja",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # B1 - Limitar retiros personales
    DecisionRule(
        code="B1_LIMIT_WITHDRAWALS",
        type="B",
        priority=1,
        impact="alto",
        category="caja",
        name="Limitar retiros personales esta semana",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < ctx.get("cash_min_safe", 0) * 1.2
        ),
        generate=lambda ctx: {
            "rule": "Si caja < 120% del mínimo seguro → limitar retiros",
            "diagnosis": "La caja está ajustada, hay que cuidarla",
            "risk_if_no_action": "Quedarte sin plata para operar",
            "expected_benefit": "Proteger la caja operativa",
            "option_1": {
                "title": "Limitar retiros",
                "action": "Sacar solo lo mínimo esta semana",
                "output": "Caja protegida"
            },
            "option_2": {
                "title": "Mantener retiros",
                "action": "Seguir sacando lo habitual",
                "output": "Riesgo de caja negativa"
            }
        }
    ),
    
    # B2 - Congelar compras no esenciales
    DecisionRule(
        code="B2_FREEZE_PURCHASES",
        type="B",
        priority=1,
        impact="alto",
        category="caja",
        name="Congelar compras no esenciales",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < ctx.get("cash_min_safe", 0) * 1.5
        ),
        generate=lambda ctx: {
            "rule": "Si caja < 150% del mínimo → congelar compras",
            "diagnosis": "Tenés que estirar la caja esta semana",
            "risk_if_no_action": "Gastar plata que no tenés",
            "expected_benefit": "Llegar a fin de mes sin apuros",
            "option_1": {
                "title": "Congelar compras",
                "action": "Solo comprar lo crítico por 7 días",
                "output": "Caja estirada"
            },
            "option_2": {
                "title": "Comprar normal",
                "action": "Seguir comprando como siempre",
                "output": "Riesgo de quedarte corto"
            }
        }
    ),
    
    # B3 - Priorizar pagos críticos
    DecisionRule(
        code="B3_PRIORITIZE_CRITICAL_PAYMENTS",
        type="B",
        priority=1,
        impact="alto",
        category="caja",
        name="Priorizar pagos críticos (alquiler/servicios)",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < 
            (ctx.get("rent_month", 0) + ctx.get("utilities_month", 0)) * 1.1
        ),
        generate=lambda ctx: {
            "rule": "Si caja < 110% de gastos fijos → priorizar",
            "diagnosis": "La plata no alcanza para todo, hay que elegir",
            "risk_if_no_action": "Quedarte sin local o sin luz",
            "expected_benefit": "Asegurar lo esencial primero",
            "option_1": {
                "title": "Pagar críticos primero",
                "action": "Alquiler y servicios antes que nada",
                "output": "Local asegurado"
            },
            "option_2": {
                "title": "Pagar todo junto",
                "action": "Intentar pagar todo",
                "output": "Riesgo de no llegar"
            }
        }
    ),
    
    # B4 - Reprogramar pagos secundarios
    DecisionRule(
        code="B4_RESCHEDULE_PAYMENTS",
        type="B",
        priority=1,
        impact="normal",
        category="caja",
        name="Reprogramar pagos secundarios",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < ctx.get("cash_min_safe", 0) * 1.3
        ),
        generate=lambda ctx: {
            "rule": "Si caja ajustada → pedir plazo en pagos no críticos",
            "diagnosis": "Podés estirar algunos pagos para respirar",
            "risk_if_no_action": "Apretar la caja sin necesidad",
            "expected_benefit": "Ganar 7-15 días de margen",
            "option_1": {
                "title": "Pedir plazo",
                "action": "Llamar y pedir 7-15 días más",
                "output": "Caja más holgada"
            },
            "option_2": {
                "title": "Pagar ahora",
                "action": "Pagar todo en fecha",
                "output": "Caja más apretada"
            }
        }
    ),
    
    # B5 - Activar modo caja defensiva
    DecisionRule(
        code="B5_ACTIVATE_DEFENSIVE_MODE",
        type="B",
        priority=1,
        impact="alto",
        category="caja",
        name="Activar modo caja defensiva (7 días)",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < ctx.get("cash_min_safe", 0)
        ),
        generate=lambda ctx: {
            "rule": "Si caja < mínimo seguro → modo defensivo",
            "diagnosis": "Estás por debajo del mínimo, hay que cuidar cada peso",
            "risk_if_no_action": "Quedarte sin caja operativa",
            "expected_benefit": "Recuperar el colchón de seguridad",
            "option_1": {
                "title": "Activar modo defensivo",
                "action": "Solo gastos esenciales por 7 días",
                "output": "Caja recuperada"
            },
            "option_2": {
                "title": "Seguir normal",
                "action": "Operar como siempre",
                "output": "Riesgo alto de caja negativa"
            }
        }
    ),
    
    # B6 - Reducir gastos variables temporales
    DecisionRule(
        code="B6_REDUCE_VARIABLE_EXPENSES",
        type="B",
        priority=1,
        impact="normal",
        category="caja",
        name="Reducir gastos variables temporales",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < ctx.get("cash_min_safe", 0) * 1.4
        ),
        generate=lambda ctx: {
            "rule": "Si caja ajustada → recortar gastos no fijos",
            "diagnosis": "Podés ahorrar en gastos que no son obligatorios",
            "risk_if_no_action": "Gastar plata que vas a necesitar",
            "expected_benefit": "Sumar $5.000-$10.000 a la caja",
            "option_1": {
                "title": "Reducir gastos",
                "action": "Recortar 20-30% en variables",
                "output": "Más plata disponible"
            },
            "option_2": {
                "title": "Mantener gastos",
                "action": "Seguir gastando igual",
                "output": "Caja más ajustada"
            }
        }
    ),
    
    # B7 - Acumular efectivo mínimo
    DecisionRule(
        code="B7_ACCUMULATE_CASH",
        type="B",
        priority=1,
        impact="normal",
        category="caja",
        name="Acumular efectivo mínimo",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < ctx.get("cash_min_safe", 0) * 0.8
        ),
        generate=lambda ctx: {
            "rule": "Si caja < 80% del mínimo → acumular urgente",
            "diagnosis": "Necesitás juntar plata rápido",
            "risk_if_no_action": "Operar sin colchón de seguridad",
            "expected_benefit": "Tener un mínimo para imprevistos",
            "option_1": {
                "title": "Acumular efectivo",
                "action": "Guardar 100% de la ganancia por 7 días",
                "output": "Colchón de seguridad"
            },
            "option_2": {
                "title": "Usar ganancia",
                "action": "Seguir usando la ganancia",
                "output": "Sin colchón"
            }
        }
    ),
    
    # B8 - Ajustar frecuencia de compras
    DecisionRule(
        code="B8_ADJUST_PURCHASE_FREQUENCY",
        type="B",
        priority=1,
        impact="normal",
        category="caja",
        name="Ajustar frecuencia de compras por caja ajustada",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < ctx.get("cash_min_safe", 0) * 1.5
        ),
        generate=lambda ctx: {
            "rule": "Si caja ajustada → comprar más seguido, menos cantidad",
            "diagnosis": "Comprar de a poco te ayuda a no inmovilizar plata",
            "risk_if_no_action": "Quedarte sin caja por comprar mucho de una",
            "expected_benefit": "Caja más líquida",
            "option_1": {
                "title": "Comprar más seguido",
                "action": "Comprar 2-3 veces por semana, menos cantidad",
                "output": "Caja más flexible"
            },
            "option_2": {
                "title": "Mantener frecuencia",
                "action": "Seguir comprando como siempre",
                "output": "Más plata atada"
            }
        }
    ),
    
    # C1 - Consulta sobre préstamos
    DecisionRule(
        code="C1_LOANS_CONSULTATION",
        type="C",
        priority=1,
        impact="alto",
        category="caja",
        name="Consulta sobre préstamos/créditos",
        condition=lambda ctx: False,  # Solo por mensaje explícito
        generate=lambda ctx: {
            "rule": "Consultas financieras → derivar a profesional",
            "diagnosis": "Para préstamos o créditos necesitás asesoramiento profesional",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
    
    # C2 - Consulta sobre inversiones
    DecisionRule(
        code="C2_INVESTMENTS_CONSULTATION",
        type="C",
        priority=1,
        impact="normal",
        category="caja",
        name="Consulta sobre inversiones financieras",
        condition=lambda ctx: False,  # Solo por mensaje explícito
        generate=lambda ctx: {
            "rule": "Inversiones → derivar a asesor financiero",
            "diagnosis": "Para invertir necesitás hablar con un asesor financiero",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
]


# ============================================================================
# CATEGORÍA 2: COMPRAS Y STOCK (Prioridad 2 - Continuidad Operativa)
# ============================================================================

STOCK_DECISIONS = [
    # A6 - Detectar productos sin rotación
    DecisionRule(
        code="A6_DETECT_NO_ROTATION",
        type="A",
        priority=2,
        impact="normal",
        category="stock",
        name="Detectar productos sin rotación >30 días",
        condition=lambda ctx: any(
            p.get("last_sale") and (date.today() - p["last_sale"]).days > 30
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Si producto sin venta >30 días → alertar",
            "diagnosis": "Tenés productos que no se venden hace más de un mes",
            "risk_if_no_action": "Plata atada en stock muerto",
            "expected_benefit": "Identificar qué no rota",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A7 - Calcular stock mínimo
    DecisionRule(
        code="A7_CALC_MIN_STOCK",
        type="A",
        priority=2,
        impact="normal",
        category="stock",
        name="Calcular stock mínimo por producto",
        condition=lambda ctx: len(ctx.get("products", [])) > 0,
        generate=lambda ctx: {
            "rule": "Stock mínimo = ventas semanales * 1.5",
            "diagnosis": "Cada producto necesita un mínimo para no quedarte sin",
            "risk_if_no_action": "Quiebres de stock frecuentes",
            "expected_benefit": "Saber cuánto tener siempre",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A8 - Identificar quiebres frecuentes
    DecisionRule(
        code="A8_IDENTIFY_STOCKOUTS",
        type="A",
        priority=2,
        impact="normal",
        category="stock",
        name="Identificar quiebres frecuentes",
        condition=lambda ctx: any(
            p.get("stock_now", 0) == 0
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Si stock = 0 → marcar quiebre",
            "diagnosis": "Te estás quedando sin productos clave",
            "risk_if_no_action": "Perder ventas por no tener stock",
            "expected_benefit": "Comprar antes de quedarte sin",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # B9 - Reducir compra de producto lento
    DecisionRule(
        code="B9_REDUCE_SLOW_PRODUCT",
        type="B",
        priority=2,
        impact="normal",
        category="stock",
        name="Reducir compra de producto lento",
        condition=lambda ctx: any(
            p.get("last_sale") and (date.today() - p["last_sale"]).days > 30
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Si producto sin venta >30 días → reducir compra",
            "diagnosis": "Estás comprando productos que no se venden",
            "risk_if_no_action": "Seguir atando plata en stock muerto",
            "expected_benefit": "Liberar caja para lo que sí vende",
            "option_1": {
                "title": "Reducir compra",
                "action": "Comprar 50% menos del producto lento",
                "output": "Menos plata atada"
            },
            "option_2": {
                "title": "Mantener compra",
                "action": "Seguir comprando igual",
                "output": "Más stock muerto"
            }
        }
    ),
    
    # B10 - Eliminar producto con margen negativo
    DecisionRule(
        code="B10_ELIMINATE_NEGATIVE_MARGIN",
        type="B",
        priority=2,
        impact="alto",
        category="stock",
        name="Eliminar producto con margen negativo",
        condition=lambda ctx: any(
            p.get("unit_price", 0) < p.get("unit_cost", 0)
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Si precio < costo → eliminar producto",
            "diagnosis": "Tenés productos que te hacen perder plata",
            "risk_if_no_action": "Perder plata con cada venta",
            "expected_benefit": "Dejar de perder en cada operación",
            "option_1": {
                "title": "Eliminar producto",
                "action": "Dejar de comprar este producto",
                "output": "No más pérdidas"
            },
            "option_2": {
                "title": "Mantener producto",
                "action": "Seguir vendiéndolo",
                "output": "Seguir perdiendo"
            }
        }
    ),
    
    # B11 - Aumentar stock de producto crítico
    DecisionRule(
        code="B11_INCREASE_CRITICAL_STOCK",
        type="B",
        priority=2,
        impact="normal",
        category="stock",
        name="Aumentar stock de producto crítico",
        condition=lambda ctx: any(
            p.get("stock_now", 0) < p.get("stock_min", 1)
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Si stock < mínimo → comprar más",
            "diagnosis": "Te estás quedando corto en productos clave",
            "risk_if_no_action": "Perder ventas por falta de stock",
            "expected_benefit": "No quedarte sin lo que más vendés",
            "option_1": {
                "title": "Aumentar stock",
                "action": "Comprar hasta llegar al mínimo",
                "output": "Stock asegurado"
            },
            "option_2": {
                "title": "Mantener stock",
                "action": "Esperar a quedarte sin",
                "output": "Riesgo de quiebre"
            }
        }
    ),
    
    # B12 - Cambiar proveedor por precio alto
    DecisionRule(
        code="B12_CHANGE_SUPPLIER",
        type="B",
        priority=2,
        impact="normal",
        category="stock",
        name="Cambiar proveedor por precio recurrente alto",
        condition=lambda ctx: False,  # Requiere análisis manual
        generate=lambda ctx: {
            "rule": "Si proveedor sube >15% vs mercado → buscar alternativa",
            "diagnosis": "Hay proveedores que te están cobrando caro",
            "risk_if_no_action": "Pagar de más todos los meses",
            "expected_benefit": "Ahorrar 10-20% en compras",
            "option_1": {
                "title": "Buscar proveedor",
                "action": "Cotizar con 2-3 proveedores nuevos",
                "output": "Mejor precio"
            },
            "option_2": {
                "title": "Mantener proveedor",
                "action": "Seguir con el actual",
                "output": "Seguir pagando caro"
            }
        }
    ),
    
    # B13 - Comprar menos unidades por pedido
    DecisionRule(
        code="B13_BUY_LESS_UNITS",
        type="B",
        priority=2,
        impact="normal",
        category="stock",
        name="Comprar menos unidades por pedido",
        condition=lambda ctx: (
            ctx.get("cash_now", 0) < ctx.get("cash_min_safe", 0) * 1.5
        ),
        generate=lambda ctx: {
            "rule": "Si caja ajustada → comprar menos cantidad",
            "diagnosis": "Podés comprar menos de una para no atar plata",
            "risk_if_no_action": "Inmovilizar caja en stock",
            "expected_benefit": "Caja más líquida",
            "option_1": {
                "title": "Comprar menos",
                "action": "Reducir 30-40% la cantidad por pedido",
                "output": "Más caja disponible"
            },
            "option_2": {
                "title": "Comprar normal",
                "action": "Mantener cantidad habitual",
                "output": "Más plata atada"
            }
        }
    ),
    
    # B14 - Reordenar productos por rotación
    DecisionRule(
        code="B14_REORDER_BY_ROTATION",
        type="B",
        priority=2,
        impact="normal",
        category="stock",
        name="Reordenar productos por rotación",
        condition=lambda ctx: len(ctx.get("products", [])) > 5,
        generate=lambda ctx: {
            "rule": "Priorizar compra de productos que más rotan",
            "diagnosis": "Podés optimizar qué comprás primero",
            "risk_if_no_action": "Comprar parejo sin criterio",
            "expected_benefit": "Mejor uso de la caja",
            "option_1": {
                "title": "Reordenar compras",
                "action": "Comprar primero lo que más vende",
                "output": "Plata mejor invertida"
            },
            "option_2": {
                "title": "Comprar parejo",
                "action": "Seguir comprando de todo",
                "output": "Menos eficiencia"
            }
        }
    ),
    
    # B15 - Activar promo simple para liberar stock
    DecisionRule(
        code="B15_ACTIVATE_SIMPLE_PROMO",
        type="B",
        priority=2,
        impact="normal",
        category="stock",
        name="Activar promo simple para liberar stock",
        condition=lambda ctx: any(
            p.get("last_sale") and (date.today() - p["last_sale"]).days > 45
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Si producto >45 días sin venta → promo",
            "diagnosis": "Tenés stock viejo que podés mover con promo",
            "risk_if_no_action": "Stock muerto ocupando espacio y plata",
            "expected_benefit": "Recuperar algo de plata",
            "option_1": {
                "title": "Hacer promo",
                "action": "2x1 o 20% off en producto lento",
                "output": "Stock liberado"
            },
            "option_2": {
                "title": "No hacer promo",
                "action": "Esperar a que se venda solo",
                "output": "Stock sigue muerto"
            }
        }
    ),
    
    # B16 - Frenar compras hasta vender stock viejo
    DecisionRule(
        code="B16_FREEZE_UNTIL_SELL_OLD",
        type="B",
        priority=2,
        impact="alto",
        category="stock",
        name="Frenar compras hasta vender stock viejo",
        condition=lambda ctx: (
            len([p for p in ctx.get("products", []) 
                 if p.get("last_sale") and (date.today() - p["last_sale"]).days > 60]) > 3
        ),
        generate=lambda ctx: {
            "rule": "Si >3 productos con >60 días sin venta → frenar compras",
            "diagnosis": "Tenés demasiado stock viejo, hay que venderlo primero",
            "risk_if_no_action": "Seguir sumando stock muerto",
            "expected_benefit": "Liberar espacio y plata",
            "option_1": {
                "title": "Frenar compras",
                "action": "No comprar hasta vender el viejo",
                "output": "Stock saneado"
            },
            "option_2": {
                "title": "Seguir comprando",
                "action": "Comprar igual",
                "output": "Más stock muerto"
            }
        }
    ),
    
    # C3 - Negociación contractual con proveedor
    DecisionRule(
        code="C3_SUPPLIER_NEGOTIATION",
        type="C",
        priority=2,
        impact="normal",
        category="stock",
        name="Negociación contractual con proveedor",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Contratos complejos → derivar a asesor",
            "diagnosis": "Para negociar contratos necesitás asesoramiento",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
    
    # C4 - Compra mayorista de alto volumen
    DecisionRule(
        code="C4_WHOLESALE_PURCHASE",
        type="C",
        priority=2,
        impact="alto",
        category="stock",
        name="Compra mayorista de alto volumen",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Compras grandes → analizar con profesional",
            "diagnosis": "Para compras mayoristas necesitás análisis financiero",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
]


# ============================================================================
# CATEGORÍA 3: PRECIOS (Prioridad 2-3 - Defensa de Margen)
# ============================================================================

PRECIOS_DECISIONS = [
    # A9 - Detectar precios desactualizados
    DecisionRule(
        code="A9_DETECT_OUTDATED_PRICES",
        type="A",
        priority=3,
        impact="normal",
        category="precios",
        name="Detectar precios desactualizados",
        condition=lambda ctx: len(ctx.get("products", [])) > 0,
        generate=lambda ctx: {
            "rule": "Si precio no se actualizó en >30 días → alertar",
            "diagnosis": "Hay productos con precios viejos",
            "risk_if_no_action": "Perder margen por inflación",
            "expected_benefit": "Mantener rentabilidad",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A10 - Calcular margen por producto
    DecisionRule(
        code="A10_CALC_MARGIN_BY_PRODUCT",
        type="A",
        priority=3,
        impact="normal",
        category="precios",
        name="Calcular margen por producto",
        condition=lambda ctx: any(
            p.get("unit_price") and p.get("unit_cost")
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Margen = (precio - costo) / precio * 100",
            "diagnosis": "Cada producto tiene un margen diferente",
            "risk_if_no_action": "No saber qué te deja más ganancia",
            "expected_benefit": "Priorizar productos rentables",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # A11 - Identificar productos clave de margen
    DecisionRule(
        code="A11_IDENTIFY_KEY_MARGIN_PRODUCTS",
        type="A",
        priority=3,
        impact="normal",
        category="precios",
        name="Identificar productos clave de margen",
        condition=lambda ctx: len(ctx.get("products", [])) > 3,
        generate=lambda ctx: {
            "rule": "Productos con margen >40% son clave",
            "diagnosis": "Algunos productos te dejan mucha más ganancia",
            "risk_if_no_action": "No saber dónde está tu ganancia",
            "expected_benefit": "Enfocarte en lo rentable",
            "option_1": None,
            "option_2": None
        }
    ),
    
    # B17 - Ajustar precio por inflación
    DecisionRule(
        code="B17_ADJUST_PRICE_INFLATION",
        type="B",
        priority=3,
        impact="normal",
        category="precios",
        name="Ajustar precio por inflación acumulada",
        condition=lambda ctx: False,  # Requiere dato de inflación
        generate=lambda ctx: {
            "rule": "Si inflación >5% mensual → ajustar precios",
            "diagnosis": "La inflación te está comiendo el margen",
            "risk_if_no_action": "Perder rentabilidad mes a mes",
            "expected_benefit": "Mantener poder de compra",
            "option_1": {
                "title": "Ajustar precios",
                "action": "Subir precios según inflación",
                "output": "Margen protegido"
            },
            "option_2": {
                "title": "Mantener precios",
                "action": "No tocar precios",
                "output": "Margen erosionado"
            }
        }
    ),
    
    # B18 - Subir precio de producto no sensible
    DecisionRule(
        code="B18_RAISE_NON_SENSITIVE_PRICE",
        type="B",
        priority=3,
        impact="normal",
        category="precios",
        name="Subir precio de producto no sensible",
        condition=lambda ctx: len(ctx.get("products", [])) > 0,
        generate=lambda ctx: {
            "rule": "Productos complementarios toleran +10-15%",
            "diagnosis": "Hay productos donde podés subir sin perder clientes",
            "risk_if_no_action": "Dejar plata en la mesa",
            "expected_benefit": "Más margen sin perder ventas",
            "option_1": {
                "title": "Subir precio",
                "action": "Aumentar 10-15% en productos secundarios",
                "output": "Más ganancia"
            },
            "option_2": {
                "title": "Mantener precio",
                "action": "No tocar precios",
                "output": "Mismo margen"
            }
        }
    ),
    
    # B19 - Corregir precio bajo costo
    DecisionRule(
        code="B19_CORRECT_BELOW_COST",
        type="B",
        priority=2,
        impact="alto",
        category="precios",
        name="Corregir precio bajo costo real",
        condition=lambda ctx: any(
            p.get("unit_price", 0) < p.get("unit_cost", 0)
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Si precio < costo → corregir urgente",
            "diagnosis": "Estás vendiendo por debajo del costo",
            "risk_if_no_action": "Perder plata con cada venta",
            "expected_benefit": "Dejar de perder",
            "option_1": {
                "title": "Corregir precio",
                "action": "Subir precio por encima del costo",
                "output": "No más pérdidas"
            },
            "option_2": {
                "title": "Mantener precio",
                "action": "Seguir vendiendo así",
                "output": "Seguir perdiendo"
            }
        }
    ),
    
    # B20 - Mantener precio de producto ancla
    DecisionRule(
        code="B20_MAINTAIN_ANCHOR_PRICE",
        type="B",
        priority=3,
        impact="normal",
        category="precios",
        name="Mantener precio de producto ancla",
        condition=lambda ctx: len(ctx.get("products", [])) > 0,
        generate=lambda ctx: {
            "rule": "Productos de referencia no se tocan",
            "diagnosis": "Hay productos que tus clientes usan de referencia",
            "risk_if_no_action": "Perder clientes por subir lo visible",
            "expected_benefit": "Mantener confianza del cliente",
            "option_1": {
                "title": "Mantener precio",
                "action": "No tocar productos ancla",
                "output": "Clientes contentos"
            },
            "option_2": {
                "title": "Subir precio",
                "action": "Aumentar todo parejo",
                "output": "Riesgo de perder clientes"
            }
        }
    ),
    
    # B21 - Redondear precios
    DecisionRule(
        code="B21_ROUND_PRICES",
        type="B",
        priority=3,
        impact="normal",
        category="precios",
        name="Redondear precios para simplificar cobro",
        condition=lambda ctx: len(ctx.get("products", [])) > 0,
        generate=lambda ctx: {
            "rule": "Precios redondos facilitan el cobro",
            "diagnosis": "Podés redondear para que sea más fácil cobrar",
            "risk_if_no_action": "Perder tiempo con vuelto",
            "expected_benefit": "Cobro más rápido",
            "option_1": {
                "title": "Redondear precios",
                "action": "Llevar a números redondos",
                "output": "Menos vuelto"
            },
            "option_2": {
                "title": "Mantener precios",
                "action": "Dejar como están",
                "output": "Más vuelto"
            }
        }
    ),
    
    # B22 - Diferenciar precios por presentación
    DecisionRule(
        code="B22_DIFFERENTIATE_BY_PRESENTATION",
        type="B",
        priority=3,
        impact="normal",
        category="precios",
        name="Diferenciar precios por presentación",
        condition=lambda ctx: len(ctx.get("products", [])) > 0,
        generate=lambda ctx: {
            "rule": "Presentaciones más chicas pueden tener mejor margen",
            "diagnosis": "Podés ganar más vendiendo en porciones",
            "risk_if_no_action": "Perder oportunidad de margen",
            "expected_benefit": "Más ganancia por unidad",
            "option_1": {
                "title": "Diferenciar precios",
                "action": "Cobrar más por presentación chica",
                "output": "Mejor margen"
            },
            "option_2": {
                "title": "Precio parejo",
                "action": "Mantener proporción",
                "output": "Mismo margen"
            }
        }
    ),
    
    # B23 - Eliminar producto inviable por precio
    DecisionRule(
        code="B23_ELIMINATE_UNVIABLE_PRODUCT",
        type="B",
        priority=2,
        impact="alto",
        category="precios",
        name="Eliminar producto inviable por precio",
        condition=lambda ctx: any(
            p.get("unit_price", 0) < p.get("unit_cost", 0) * 1.1
            for p in ctx.get("products", [])
        ),
        generate=lambda ctx: {
            "rule": "Si margen <10% y no es ancla → eliminar",
            "diagnosis": "Hay productos que no te dejan nada",
            "risk_if_no_action": "Trabajar al pedo",
            "expected_benefit": "Enfocarte en lo rentable",
            "option_1": {
                "title": "Eliminar producto",
                "action": "Dejar de vender este producto",
                "output": "Más foco en rentables"
            },
            "option_2": {
                "title": "Mantener producto",
                "action": "Seguir vendiéndolo",
                "output": "Seguir sin ganar"
            }
        }
    ),
    
    # C5 - Estrategia de precios fiscales
    DecisionRule(
        code="C5_TAX_PRICING_STRATEGY",
        type="C",
        priority=3,
        impact="normal",
        category="precios",
        name="Estrategia de precios fiscales",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Temas fiscales → derivar a contador",
            "diagnosis": "Para estrategias fiscales necesitás un contador",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
    
    # C6 - Precios regulados
    DecisionRule(
        code="C6_REGULATED_PRICES",
        type="C",
        priority=3,
        impact="normal",
        category="precios",
        name="Precios regulados / contratos especiales",
        condition=lambda ctx: False,
        generate=lambda ctx: {
            "rule": "Precios regulados → consultar con asesor",
            "diagnosis": "Para precios regulados necesitás asesoramiento legal",
            "risk_if_no_action": None,
            "expected_benefit": None,
            "option_1": None,
            "option_2": None
        }
    ),
]


# Continúa en el siguiente archivo...
# (Por límite de caracteres, las categorías restantes se agregarán en decision_catalog_part2.py)

# Importar decisiones de la parte 2 y 3
from app.services.decision_catalog_part2 import ALL_DECISIONS_PART2
from app.services.decision_catalog_part3 import ALL_DECISIONS_PART3

# Catálogo completo combinado (135+ decisiones)
DECISION_CATALOG: List[DecisionRule] = (
    CAJA_DECISIONS + 
    STOCK_DECISIONS + 
    PRECIOS_DECISIONS +
    ALL_DECISIONS_PART2 +
    ALL_DECISIONS_PART3
)

# Mapeo de palabras clave a categorías para detección de intención
# Las categorías más específicas van primero para tener prioridad
INTENT_KEYWORDS = {
    # Categorías específicas primero (mayor prioridad)
    "atencion": ["atencion al cliente", "atención al cliente", "mejorar atencion", "mejorar atención", 
                 "responder mensaje", "auto-respuesta", "autorespuesta", "plantilla", "faq", 
                 "respuesta rapida", "respuesta rápida", "cliente chat"],
    "integraciones": ["whatsapp", "mercadolibre", "ml", "pos", "erp", "gmail", "sheet", 
                      "conectar", "integrar", "google drive", "google photos", "proveedor web"],
    "marketing": ["cartel", "promo", "publicidad", "redes", "instagram", "reseña", "combo", "oferta"],
    "logistica": ["envío", "envio", "entrega", "delivery", "zona", "ruta", "empaquetado"],
    "procesos": ["procedimiento", "sop", "paso a paso", "checklist"],
    "informacion": ["inflación actual", "inflacion actual", "dólar hoy", "dolar hoy", "tasa actual", "dato económico"],
    # Categorías que requieren datos (menor prioridad en matching pero igual de importantes)
    "caja": ["caja", "plata", "efectivo", "pago", "deuda", "retiro", "préstamo", "prestamo", "crédito", "credito", "faltante"],
    "stock": ["stock", "producto", "compra", "proveedor", "inventario", "mercadería", "mercaderia", "quiebre", "vencimiento"],
    "precios": ["precio", "margen", "subir precio", "bajar precio", "actualizar precio"],
    "operacion": ["turno", "horario", "tarea", "equipo", "personal", "abrir", "cerrar", "hora pico"],
    "ventas": ["venta", "ticket promedio", "facturación", "facturacion", "vender más", "vender mas"],
    "costos": ["servicio", "luz", "agua", "internet", "alquiler", "gasto", "costo fijo"],
}


def detect_intent_category(message: str) -> Optional[str]:
    """
    Detecta la categoría de intención desde el mensaje del usuario.
    
    Flujo:
    1. Intentar con clasificador NLP (spaCy)
    2. Si confianza < 0.5, usar matching de keywords como fallback
    
    Returns:
        Categoría detectada o None
    """
    # 1. Intentar con NLP primero
    try:
        from app.services.nlp_processor import classify_intent
        nlp_result = classify_intent(message)
        
        if nlp_result and nlp_result.get("confidence", 0) > 0.5:
            return nlp_result["category"]
    except Exception:
        # Si falla NLP, continuar con keywords
        pass
    
    # 2. Fallback a matching de keywords
    msg_lower = message.lower()
    category_scores = {}
    
    for category, keywords in INTENT_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            if keyword in msg_lower:
                # Dar más peso a matches más largos (frases vs palabras)
                score += len(keyword.split())
        if score > 0:
            category_scores[category] = score
    
    if not category_scores:
        return None
    
    # Retornar categoría con más puntuación
    return max(category_scores.items(), key=lambda x: x[1])[0]


def get_decisions_by_category(category: str) -> List[DecisionRule]:
    """Retorna todas las decisiones de una categoría específica."""
    return [d for d in DECISION_CATALOG if d.category == category]


def get_decisions_by_priority(priority: int) -> List[DecisionRule]:
    """Retorna todas las decisiones de una prioridad específica."""
    return [d for d in DECISION_CATALOG if d.priority == priority]


def get_decision_by_code(code: str) -> Optional[DecisionRule]:
    """Busca una decisión por su código."""
    for decision in DECISION_CATALOG:
        if decision.code == code:
            return decision
    return None

