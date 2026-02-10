"""
Tests para el procesador NLP.
Ejecutar con: pytest tests/test_nlp_processor.py -v
"""

import pytest


class TestNormalization:
    """Tests de normalización de argentinismos."""
    
    def test_normalize_guita(self):
        from app.services.nlp_processor import normalize_text
        result = normalize_text("No tengo guita")
        assert "dinero" in result
    
    def test_normalize_laburo(self):
        from app.services.nlp_processor import normalize_text
        result = normalize_text("Mucho laburo hoy")
        assert "trabajo" in result
    
    def test_normalize_abbreviations(self):
        from app.services.nlp_processor import normalize_text
        result = normalize_text("xq no tengo plata")
        assert "porque" in result


class TestMoneyExtraction:
    """Tests de extracción de montos."""
    
    def test_extract_peso_symbol(self):
        from app.services.nlp_processor import extract_money
        amounts = extract_money("Tengo $50000 en caja")
        assert 50000 in amounts
    
    def test_extract_peso_with_dots(self):
        from app.services.nlp_processor import extract_money
        amounts = extract_money("Tengo $50.000 en caja")
        assert 50000 in amounts
    
    def test_extract_k_multiplier(self):
        from app.services.nlp_processor import extract_money
        amounts = extract_money("Vendo 15k por día")
        assert 15000 in amounts
    
    def test_extract_mil_multiplier(self):
        from app.services.nlp_processor import extract_money
        amounts = extract_money("Tengo 50mil pesos")
        assert 50000 in amounts
    
    def test_extract_lucas(self):
        from app.services.nlp_processor import extract_money
        amounts = extract_money("Me quedan 30 lucas")
        assert 30000 in amounts
    
    def test_extract_multiple_amounts(self):
        from app.services.nlp_processor import extract_money
        amounts = extract_money("Tengo $50000 y vendo $15000 por día")
        assert 50000 in amounts
        assert 15000 in amounts


class TestDailyAmountExtraction:
    """Tests de extracción de montos diarios."""
    
    def test_extract_daily_with_por_dia(self):
        from app.services.nlp_processor import extract_daily_amount
        amount = extract_daily_amount("vendo 15000 por día")
        assert amount == 15000
    
    def test_extract_daily_with_diario(self):
        from app.services.nlp_processor import extract_daily_amount
        amount = extract_daily_amount("promedio diario de 20000")
        assert amount == 20000


class TestPercentageExtraction:
    """Tests de extracción de porcentajes."""
    
    def test_extract_percentage_symbol(self):
        from app.services.nlp_processor import extract_percentages
        percentages = extract_percentages("subió 20%")
        assert 20 in percentages
    
    def test_extract_percentage_text(self):
        from app.services.nlp_processor import extract_percentages
        percentages = extract_percentages("subió 15 por ciento")
        assert 15 in percentages


class TestEntityExtraction:
    """Tests de extracción completa de entidades."""
    
    def test_extract_entities_complete(self):
        from app.services.nlp_processor import extract_entities
        result = extract_entities("Tengo $50000 en caja y vendo $15000 por día")
        
        assert 50000 in result["money"]
        assert 15000 in result["money"]
        assert result["daily_amount"] == 15000
    
    def test_extract_entities_with_argentinism(self):
        from app.services.nlp_processor import extract_entities
        result = extract_entities("Tengo 30 lucas de guita")
        
        assert 30000 in result["money"]
        assert "dinero" in result["normalized_text"]


class TestIntentClassification:
    """Tests de clasificación de intención."""
    
    def test_classify_caja_intent(self):
        from app.services.nlp_processor import classify_intent
        result = classify_intent("no tengo plata para pagar")
        
        assert result is not None
        # La clasificación por similitud debería detectar "caja"
        assert result["category"] in ["caja", "costos"]
    
    def test_classify_stock_intent(self):
        from app.services.nlp_processor import classify_intent
        result = classify_intent("me queda poca mercadería")
        
        assert result is not None
        assert result["category"] in ["stock", "ventas"]
    
    def test_classify_returns_confidence(self):
        from app.services.nlp_processor import classify_intent
        result = classify_intent("necesito ayuda con la caja")
        
        assert result is not None
        assert "confidence" in result
        assert 0 <= result["confidence"] <= 1


class TestFullProcessing:
    """Tests del procesamiento completo de mensajes."""
    
    def test_process_message_complete(self):
        from app.services.nlp_processor import process_message
        result = process_message("Tengo $50000 y vendo 15k por día")
        
        assert "entities" in result
        assert "intent" in result
        assert "normalized" in result
        
        assert 50000 in result["entities"]["money"]
        assert 15000 in result["entities"]["money"]


def run_tests():
    """Ejecutar todos los tests manualmente."""
    import sys
    
    print("\\n" + "=" * 60)
    print("TESTS DEL PROCESADOR NLP")
    print("=" * 60 + "\\n")
    
    test_classes = [
        TestNormalization,
        TestMoneyExtraction,
        TestDailyAmountExtraction,
        TestPercentageExtraction,
        TestEntityExtraction,
        TestIntentClassification,
        TestFullProcessing,
    ]
    
    passed = 0
    failed = 0
    
    for test_class in test_classes:
        instance = test_class()
        for method_name in dir(instance):
            if method_name.startswith("test_"):
                try:
                    getattr(instance, method_name)()
                    print(f"✅ {test_class.__name__}.{method_name}")
                    passed += 1
                except Exception as e:
                    print(f"❌ {test_class.__name__}.{method_name}: {e}")
                    failed += 1
    
    print("\\n" + "=" * 60)
    print(f"RESULTADOS: {passed} tests pasados, {failed} tests fallidos")
    print("=" * 60 + "\\n")
    
    return failed == 0


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
