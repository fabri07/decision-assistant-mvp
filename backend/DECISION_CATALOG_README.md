# Catálogo de Decisiones Operativas

## Resumen

Este catálogo contiene **79 decisiones operativas** para pequeños negocios en Argentina, organizadas por tipo, prioridad y categoría.

## Estadísticas

- **Total**: 79 decisiones
- **Tipos**: 26 Automáticas (A), 42 Con Autorización (B), 11 Derivaciones (C)
- **Prioridades**: 15 P1 (Caja), 21 P2 (Operativa), 11 P3 (Orden), 10 P4 (Mejora)
- **Categorías**: Caja, Stock, Precios, Operación, Ventas, Información, Costos

## Estructura de Archivos

```
app/services/
├── decision_catalog.py          # Catálogo principal (Caja, Stock, Precios)
├── decision_catalog_part2.py    # Extensión (Operación, Ventas, Info, Costos)
└── decision_engine.py           # Motor de decisiones refactorizado

app/routers/
└── catalog.py                   # Endpoints API del catálogo

tests/
└── test_decision_catalog.py     # Suite de tests
```

## Uso Rápido

### 1. Desde el Chat

```python
# El usuario envía un mensaje
message = "necesito plata urgente"

# El sistema construye el contexto
context = {
    "cash_now": 50000,
    "cash_min_safe": 100000,
    "sales_daily_avg": 10000,
    ...
}

# El motor evalúa y retorna la decisión más prioritaria
from app.services.decision_engine import decision_engine
decision = decision_engine(context, message)

# Resultado: Decisión de caja (P1) con 2 opciones
print(decision["decision_code"])  # B1_LIMIT_WITHDRAWALS
print(decision["diagnosis"])      # "La caja está ajustada..."
```

### 2. Desde la API

```bash
# Estadísticas del catálogo
curl http://localhost:8000/catalog/stats

# Lista de todas las decisiones
curl http://localhost:8000/catalog/decisions

# Decisiones de una categoría
curl http://localhost:8000/catalog/category/caja

# Detalle de una decisión
curl http://localhost:8000/catalog/decisions/B1_LIMIT_WITHDRAWALS
```

## Clasificación de Decisiones

### Tipo A - Automáticas (26)
- Solo informan o calculan
- No requieren autorización del usuario
- Ejemplos: Calcular caja mínima, detectar productos sin rotación

### Tipo B - Requieren Autorización (42)
- Presentan exactamente 2 opciones
- Usuario debe elegir y autorizar
- Formato binario: hacer/no hacer, reducir/aumentar, mantener/cambiar
- Ejemplos: Limitar retiros, reducir compras, ajustar precios

### Tipo C - Derivación (11)
- Derivan a profesional especializado
- No generan recomendaciones directas
- Ejemplos: Préstamos, inversiones, temas legales/fiscales

## Prioridades

### Prioridad 1: Caja / Supervivencia (15)
- **Bloquea todas las demás prioridades**
- Ejemplos: Limitar retiros, congelar compras, priorizar pagos

### Prioridad 2: Continuidad Operativa (21)
- Stock, compras, costos hundidos
- Ejemplos: Reducir stock lento, eliminar gastos inactivos

### Prioridad 3: Orden / Desorden (11)
- Operación diaria, procesos, tareas
- Ejemplos: Crear checklists, asignar responsables

### Prioridad 4: Mejora / Optimización (10)
- Ventas, clientes, información
- Ejemplos: Activar promos, mejorar atención

## Categorías

### 1. Caja (15 decisiones)
Supervivencia del negocio, protección de efectivo.

**Decisiones clave**:
- `A1_CALC_CASH_MIN_SAFE`: Calcular caja mínima segura
- `B1_LIMIT_WITHDRAWALS`: Limitar retiros personales
- `B5_ACTIVATE_DEFENSIVE_MODE`: Modo caja defensiva

### 2. Stock (13 decisiones)
Compras, rotación, inventario.

**Decisiones clave**:
- `A6_DETECT_NO_ROTATION`: Productos sin rotación >30 días
- `B9_REDUCE_SLOW_PRODUCT`: Reducir compra de producto lento
- `B16_FREEZE_UNTIL_SELL_OLD`: Frenar compras hasta vender viejo

### 3. Precios (11 decisiones)
Defensa de margen, ajustes por inflación.

**Decisiones clave**:
- `A10_CALC_MARGIN_BY_PRODUCT`: Calcular margen por producto
- `B17_ADJUST_PRICE_INFLATION`: Ajustar por inflación
- `B19_CORRECT_BELOW_COST`: Corregir precio bajo costo

### 4. Operación (11 decisiones)
Orden, eficiencia, procesos.

**Decisiones clave**:
- `A12_CREATE_OPENING_CHECKLIST`: Checklist de apertura
- `B24_REORDER_TASKS_BY_SHIFT`: Reordenar tareas por turno
- `B29_PRIORITIZE_CRITICAL_TASKS`: Priorizar tareas críticas

### 5. Ventas (10 decisiones)
Mejora gradual, atención al cliente.

**Decisiones clave**:
- `A16_DETECT_SALES_DROP`: Detectar caída de ventas
- `B30_ACTIVATE_SIMPLE_PROMO_SALES`: Activar promo simple
- `B34_IMPROVE_VISUAL_ORDER`: Mejorar orden visual

### 6. Información (8 decisiones)
Contexto, referencias económicas.

**Decisiones clave**:
- `A19_SHOW_MONTHLY_INFLATION`: Inflación mensual INDEC
- `A21_SHOW_EXCHANGE_RATE`: Tipo de cambio
- `B35_USE_INFLATION_REFERENCE`: Usar inflación para precios

### 7. Costos (10 decisiones)
Gastos hundidos, servicios, optimización.

**Decisiones clave**:
- `A23_DETECT_HIGH_FIXED_COST`: Gasto fijo elevado
- `B38_ELIMINATE_SUNK_COST`: Eliminar gasto sin retorno
- `B42_ADJUST_OPENING_DAYS`: Ajustar días de apertura

## Detección de Intención

El sistema detecta automáticamente la categoría desde el mensaje del usuario:

| Mensaje | Categoría Detectada |
|---------|---------------------|
| "necesito plata urgente" | caja |
| "tengo que comprar stock" | stock |
| "quiero subir los precios" | precios |
| "cómo organizo los turnos" | operacion |
| "cómo vendo más" | ventas |
| "cuál es la inflación" | informacion |
| "la luz está muy cara" | costos |

## Reglas de Priorización

### Bloqueo por Prioridad 1
```
SI existe decisión aplicable de Prioridad 1
ENTONCES bloquear todas las decisiones de Prioridad 2-4
RETORNAR solo la decisión P1 más crítica
```

**Ejemplo**: Si la caja está crítica, el sistema solo mostrará decisiones de caja, ignorando recomendaciones de ventas o precios.

### Orden de Evaluación
1. Evaluar todas las condiciones del catálogo
2. Filtrar decisiones aplicables al contexto
3. Detectar intención desde mensaje (opcional)
4. Ordenar por prioridad (1 > 2 > 3 > 4)
5. Aplicar bloqueo si hay P1
6. Retornar decisión más prioritaria

## Agregar Nuevas Decisiones

### 1. Crear la Decisión

```python
from app.services.decision_catalog import DecisionRule

nueva_decision = DecisionRule(
    code="B99_EJEMPLO",
    type="B",  # A, B, o C
    priority=2,  # 1-4
    impact="normal",  # alto o normal
    category="stock",  # caja, stock, precios, etc.
    name="Descripción corta de la decisión",
    
    # Condición: cuándo aplica esta decisión
    condition=lambda ctx: (
        ctx.get("cash_now", 0) < 100000
    ),
    
    # Generador: qué recomendar
    generate=lambda ctx: {
        "rule": "Si condición → acción",
        "diagnosis": "Diagnóstico en lenguaje simple",
        "risk_if_no_action": "Consecuencia concreta",
        "expected_benefit": "Beneficio medible",
        "option_1": {
            "title": "Opción 1",
            "action": "Qué hacer",
            "output": "Resultado esperado"
        },
        "option_2": {
            "title": "Opción 2",
            "action": "Alternativa",
            "output": "Resultado alternativo"
        }
    }
)
```

### 2. Agregar al Catálogo

```python
# En decision_catalog.py o decision_catalog_part2.py
CATEGORIA_DECISIONS.append(nueva_decision)
```

### 3. Verificar

```python
# Ejecutar tests
python tests/test_decision_catalog.py

# Verificar en API
curl http://localhost:8000/catalog/stats
```

## Testing

```bash
# Ejecutar todos los tests
cd backend
python tests/test_decision_catalog.py

# Tests incluidos:
# - Tamaño del catálogo (79 decisiones)
# - Distribución por tipo (A/B/C)
# - Distribución por prioridad (1-4)
# - Distribución por categoría
# - Detección de intención
# - Decisiones de caja crítica
# - Decisiones de stock lento
# - Decisiones de precio bajo costo
# - Tipo B tiene 2 opciones
# - Tipo C no tiene opciones
```

## Lenguaje

### Español Argentino
- "plata" en lugar de "dinero"
- "caja" en lugar de "efectivo"
- "gastos" en lugar de "egresos"
- Sin tecnicismos financieros

### Formato Binario (Tipo B)
- hacer / no hacer
- reducir / aumentar
- mantener / cambiar

### Mensajes Claros
- Diagnóstico simple
- Riesgo concreto
- Beneficio medible

## Restricciones

### Inputs Permitidos (MVP)
✅ cash_now, cash_min_safe, sales_daily_avg  
✅ rent_month, utilities_month, owner_withdrawals_month  
✅ archetype, employees, pain_point  
✅ weekly_metrics (sales, purchases, expenses)  
✅ products (stock, price, cost, last_sale)  

### No Permitido
❌ Datos fiscales/impositivos  
❌ Cálculos financieros complejos  
❌ APIs externas (por ahora)  
❌ Recomendaciones legales/laborales directas  

## Soporte

Para preguntas o problemas:
1. Revisar `decision_catalog_walkthrough.md`
2. Consultar tests en `test_decision_catalog.py`
3. Verificar endpoints en `/catalog/*`

## Versión

**v1.0** - 79 decisiones operativas  
Última actualización: 2026-02-05
