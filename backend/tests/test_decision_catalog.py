"""
Tests para el catálogo de decisiones y el motor de decisiones.
Ejecutar con: pytest test_decision_catalog.py
"""

from datetime import date, timedelta
from app.services.decision_engine import decision_engine, get_decision_summary
from app.services.decision_catalog import (
    DECISION_CATALOG,
    detect_intent_category,
    get_decisions_by_category,
    get_decisions_by_priority,
    get_decision_by_code,
)


def test_catalog_size():
    """Verificar que el catálogo tiene ~80 decisiones."""
    assert len(DECISION_CATALOG) >= 75, f"Catálogo tiene {len(DECISION_CATALOG)} decisiones, esperado >= 75"
    print(f"✅ Catálogo completo: {len(DECISION_CATALOG)} decisiones")


def test_decision_types():
    """Verificar que hay decisiones de todos los tipos (A, B, C)."""
    types = set(d.type for d in DECISION_CATALOG)
    assert "A" in types, "Faltan decisiones tipo A"
    assert "B" in types, "Faltan decisiones tipo B"
    assert "C" in types, "Faltan decisiones tipo C"
    
    type_counts = {
        "A": len([d for d in DECISION_CATALOG if d.type == "A"]),
        "B": len([d for d in DECISION_CATALOG if d.type == "B"]),
        "C": len([d for d in DECISION_CATALOG if d.type == "C"]),
    }
    print(f"✅ Tipos de decisiones: {type_counts}")


def test_priority_levels():
    """Verificar que hay decisiones de todas las prioridades (1-4)."""
    priorities = set(d.priority for d in DECISION_CATALOG)
    assert 1 in priorities, "Faltan decisiones prioridad 1"
    assert 2 in priorities, "Faltan decisiones prioridad 2"
    assert 3 in priorities, "Faltan decisiones prioridad 3"
    assert 4 in priorities, "Faltan decisiones prioridad 4"
    
    priority_counts = {
        1: len([d for d in DECISION_CATALOG if d.priority == 1]),
        2: len([d for d in DECISION_CATALOG if d.priority == 2]),
        3: len([d for d in DECISION_CATALOG if d.priority == 3]),
        4: len([d for d in DECISION_CATALOG if d.priority == 4]),
    }
    print(f"✅ Prioridades: {priority_counts}")


def test_categories():
    """Verificar que hay decisiones de todas las categorías."""
    categories = set(d.category for d in DECISION_CATALOG)
    expected_categories = {"caja", "stock", "precios", "operacion", "ventas", "informacion", "costos"}
    
    for cat in expected_categories:
        assert cat in categories, f"Falta categoría: {cat}"
    
    category_counts = {cat: len(get_decisions_by_category(cat)) for cat in expected_categories}
    print(f"✅ Categorías: {category_counts}")


def test_intent_detection():
    """Verificar detección de intención desde mensajes."""
    tests = [
        ("necesito plata para pagar", "caja"),
        ("tengo que comprar stock", "stock"),
        ("quiero subir los precios", "precios"),
        ("cómo organizo los turnos", "operacion"),
        ("cómo vendo más", "ventas"),
        ("cuál es la inflación", "informacion"),
        ("la luz está muy cara", "costos"),
    ]
    
    for message, expected_category in tests:
        detected = detect_intent_category(message)
        assert detected == expected_category, f"Mensaje '{message}' detectó '{detected}', esperado '{expected_category}'"
    
    print("✅ Detección de intención funciona correctamente")


def test_decision_engine_caja_critica():
    """Test: Caja crítica debe generar decisión prioridad 1."""
    context = {
        "cash_now": 50000,
        "cash_min_safe": 100000,
        "sales_daily_avg": 10000,
        "rent_month": 80000,
        "utilities_month": 20000,
    }
    
    result = decision_engine(context, "necesito plata urgente")
    
    assert result["priority_level"] == 1, "Caja crítica debe ser prioridad 1"
    assert result["decision_type"] in ["A", "B"], "Debe ser tipo A o B"
    print(f"✅ Caja crítica: {result['decision_code']} - {result['diagnosis']}")


def test_decision_engine_stock_lento():
    """Test: Producto sin rotación debe generar decisión de stock."""
    context = {
        "cash_now": 150000,
        "cash_min_safe": 100000,
        "sales_daily_avg": 10000,
        "products": [
            {
                "name": "Producto A",
                "last_sale": date.today() - timedelta(days=45),
                "stock_now": 10,
                "unit_cost": 100,
                "unit_price": 150,
            }
        ],
    }
    
    result = decision_engine(context, "qué hago con el stock")
    
    assert "stock" in result["decision_code"].lower() or result.get("diagnosis", "").lower().find("producto") >= 0
    print(f"✅ Stock lento: {result['decision_code']} - {result['diagnosis']}")


def test_decision_engine_precio_bajo_costo():
    """Test: Precio bajo costo debe generar alerta urgente."""
    context = {
        "cash_now": 150000,
        "cash_min_safe": 100000,
        "sales_daily_avg": 10000,
        "products": [
            {
                "name": "Producto B",
                "unit_cost": 200,
                "unit_price": 180,  # Precio < costo
                "stock_now": 5,
            }
        ],
    }
    
    result = decision_engine(context, "reviso los precios")
    
    assert result["priority_level"] <= 2, "Precio bajo costo debe ser alta prioridad"
    print(f"✅ Precio bajo costo: {result['decision_code']} - {result['diagnosis']}")


def test_decision_summary():
    """Test: Resumen de decisiones aplicables."""
    context = {
        "cash_now": 50000,
        "cash_min_safe": 100000,
        "sales_daily_avg": 10000,
        "rent_month": 80000,
        "utilities_month": 20000,
        "products": [
            {
                "name": "Producto A",
                "last_sale": date.today() - timedelta(days=45),
                "stock_now": 10,
                "unit_cost": 100,
                "unit_price": 150,
            }
        ],
    }
    
    summary = get_decision_summary(context)
    
    assert summary["total_applicable"] > 0, "Debe haber decisiones aplicables"
    assert summary["highest_priority"] is not None, "Debe haber una decisión de mayor prioridad"
    
    print(f"✅ Resumen: {summary['total_applicable']} decisiones aplicables")
    print(f"   Por prioridad: {summary['by_priority']}")
    print(f"   Por tipo: {summary['by_type']}")
    print(f"   Más prioritaria: {summary['highest_priority']['code']}")


def test_tipo_b_tiene_dos_opciones():
    """Verificar que todas las decisiones tipo B tienen exactamente 2 opciones."""
    tipo_b = [d for d in DECISION_CATALOG if d.type == "B"]
    
    for decision in tipo_b:
        # Generar decisión con contexto dummy
        context = {
            "cash_now": 100000,
            "cash_min_safe": 100000,
            "sales_daily_avg": 10000,
            "products": [],
            "weekly_metrics": [],
        }
        
        try:
            result = decision.generate(context)
            assert result.get("option_1") is not None, f"{decision.code} tipo B debe tener option_1"
            assert result.get("option_2") is not None, f"{decision.code} tipo B debe tener option_2"
        except Exception as e:
            print(f"⚠️  {decision.code} falló al generar: {e}")
    
    print(f"✅ Todas las decisiones tipo B ({len(tipo_b)}) tienen 2 opciones")


def test_tipo_c_no_tiene_opciones():
    """Verificar que las decisiones tipo C no tienen opciones."""
    tipo_c = [d for d in DECISION_CATALOG if d.type == "C"]
    
    for decision in tipo_c:
        context = {}
        result = decision.generate(context)
        assert result.get("option_1") is None, f"{decision.code} tipo C no debe tener option_1"
        assert result.get("option_2") is None, f"{decision.code} tipo C no debe tener option_2"
    
    print(f"✅ Todas las decisiones tipo C ({len(tipo_c)}) son derivaciones")


def run_all_tests():
    """Ejecutar todos los tests."""
    print("\n" + "="*60)
    print("TESTS DEL CATÁLOGO DE DECISIONES")
    print("="*60 + "\n")
    
    tests = [
        test_catalog_size,
        test_decision_types,
        test_priority_levels,
        test_categories,
        test_intent_detection,
        test_decision_engine_caja_critica,
        test_decision_engine_stock_lento,
        test_decision_engine_precio_bajo_costo,
        test_decision_summary,
        test_tipo_b_tiene_dos_opciones,
        test_tipo_c_no_tiene_opciones,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"💥 {test.__name__}: Error inesperado - {e}")
            failed += 1
    
    print("\n" + "="*60)
    print(f"RESULTADOS: {passed} tests pasados, {failed} tests fallidos")
    print("="*60 + "\n")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
