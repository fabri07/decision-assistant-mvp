"""
Tests para Guardia Regulatoria (Capa 0).
"""
import pytest
from app.services.regulatory_guard import (
    regulatory_guard,
    detect_regulatory_topic,
    check_minimum_data,
    calculate_data_quality_score,
)


class TestRegulatoryTopicDetection:
    """Tests para detección de temas regulatorios."""
    
    def test_detecta_afip(self):
        """Debe detectar temas de AFIP/impuestos."""
        messages = [
            "¿Cómo facturo en AFIP?",
            "Tengo problemas con el monotributo",
            "Quiero pasar a responsable inscripto",
            "Necesito hacer una declaración jurada",
            "¿Cómo saco la clave fiscal?",
            "Debo ingresos brutos",
        ]
        for msg in messages:
            result = detect_regulatory_topic(msg)
            assert result is not None, f"No detectó AFIP en: {msg}"
            assert result[0] == "afip", f"Categoría incorrecta para: {msg}"
            assert result[1] == "contador"
    
    def test_detecta_legal(self):
        """Debe detectar temas legales."""
        messages = [
            "Me llegó una demanda",
            "Quiero hacer un contrato",
            "¿Necesito habilitación de bromatología?",
            "Me clausuraron el local",
            "Tengo que despedir a un empleado",
        ]
        for msg in messages:
            result = detect_regulatory_topic(msg)
            assert result is not None, f"No detectó legal en: {msg}"
            assert result[1] == "abogado"
    
    def test_detecta_inversiones(self):
        """Debe detectar temas de inversiones."""
        messages = [
            "¿Conviene invertir en acciones?",
            "Quiero comprar cedear",
            "¿Dónde pongo un plazo fijo?",
            "¿Conviene dólar MEP?",
            "Quiero invertir en bitcoin",
        ]
        for msg in messages:
            result = detect_regulatory_topic(msg)
            assert result is not None, f"No detectó inversiones en: {msg}"
            assert result[1] == "asesor_financiero"
    
    def test_detecta_creditos(self):
        """Debe detectar temas de créditos bancarios."""
        messages = [
            "Necesito un crédito bancario",
            "Quiero sacar una hipoteca",
            "¿Cómo consigo una línea de crédito?",
            "Tengo deuda bancaria",
        ]
        for msg in messages:
            result = detect_regulatory_topic(msg)
            assert result is not None, f"No detectó créditos en: {msg}"
            assert result[1] == "banco"
    
    def test_no_detecta_temas_operativos(self):
        """NO debe bloquear temas operativos normales."""
        messages = [
            "¿Cuánto stock tengo?",
            "Necesito comprar mercadería",
            "¿Cómo está mi caja?",
            "Quiero subir precios",
            "¿Qué producto más vendo?",
            "Tengo que pagar el alquiler",
        ]
        for msg in messages:
            result = detect_regulatory_topic(msg)
            assert result is None, f"Bloqueó incorrectamente: {msg}"


class TestMinimumDataCheck:
    """Tests para validación de datos mínimos."""
    
    def test_caja_requiere_cash_now(self):
        """Categoría caja requiere cash_now."""
        has_data, missing = check_minimum_data({}, "caja")
        assert not has_data
        assert "caja disponible" in missing
    
    def test_caja_ok_con_datos(self):
        """Categoría caja OK si tiene cash_now."""
        has_data, missing = check_minimum_data({"cash_now": 50000}, "caja")
        assert has_data
        assert len(missing) == 0
    
    def test_categoria_sin_requisitos(self):
        """Categorías como informacion no requieren datos."""
        has_data, missing = check_minimum_data({}, "informacion")
        assert has_data


class TestDataQualityScore:
    """Tests para cálculo de calidad de datos."""
    
    def test_contexto_vacio_score_cero(self):
        """Contexto vacío = score 0."""
        score = calculate_data_quality_score({})
        assert score == 0.0
    
    def test_contexto_completo_score_alto(self):
        """Contexto completo = score alto."""
        context = {
            "cash_now": 50000,
            "sales_daily_avg": 10000,
            "rent_month": 30000,
            "utilities_month": 5000,
            "employees": 2,
            "archetype": "kiosco",
            "cash_min_safe": 20000,
            "owner_withdrawals_month": 15000,
        }
        score = calculate_data_quality_score(context)
        assert score >= 0.8
    
    def test_contexto_parcial_score_medio(self):
        """Contexto parcial = score medio."""
        context = {
            "cash_now": 50000,
            "sales_daily_avg": 10000,
        }
        score = calculate_data_quality_score(context)
        assert 0.2 <= score <= 0.6


class TestRegulatoryGuard:
    """Tests para la función principal de guardia."""
    
    def test_bloquea_afip(self):
        """Debe bloquear y derivar temas de AFIP."""
        result = regulatory_guard("¿Cómo hago la factura electrónica en AFIP?", {})
        assert result.blocked is True
        assert result.derivation_type == "contador"
        assert result.agent_message is not None
    
    def test_permite_operativo(self):
        """Debe permitir temas operativos."""
        result = regulatory_guard("¿Cuánto tengo en caja?", {"cash_now": 50000})
        assert result.blocked is False
    
    def test_bloquea_sin_datos_minimos(self):
        """Bloquea si faltan datos mínimos para la categoría."""
        result = regulatory_guard("¿Cómo está mi caja?", {}, "caja")
        assert result.blocked is True
        assert result.missing_data is True
        assert "caja disponible" in result.missing_fields
