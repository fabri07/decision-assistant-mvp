"""
Automation Processors Package.
Mapea event_type → processor.
"""
from typing import Optional


def get_processor(event_type: str) -> Optional["AutomationProcessor"]:
    """Obtiene el procesador para un tipo de evento."""
    
    processors = {
        "file_received": _get_file_processor,
        "whatsapp_message": _get_whatsapp_processor,
        "sheet_updated": _get_sheet_processor,
        "email_received": _get_email_processor,
        "price_alert": _get_price_processor,
        "mercadolibre_event": _get_mercadolibre_processor,
        "bank_notification": _get_bank_processor,
        "afip_alert": _get_afip_processor,
        "social_message": _get_social_processor,
        "telegram_message": _get_telegram_processor,
        "delivery_order": _get_delivery_processor,
        "expiry_check": _get_expiry_processor,
        "competitor_prices": _get_competition_processor,
        "demand_prediction": _get_demand_processor,
    }
    
    factory = processors.get(event_type)
    return factory() if factory else None


def _get_file_processor():
    from app.automations.file_dispatcher import FileDispatcher
    return FileDispatcher()

def _get_whatsapp_processor():
    from app.automations.whatsapp_text import WhatsAppProcessor
    return WhatsAppProcessor()

def _get_sheet_processor():
    from app.automations.finance_sheet import FinanceSheetProcessor
    return FinanceSheetProcessor()

def _get_email_processor():
    from app.automations.email_processor import EmailProcessor
    return EmailProcessor()

def _get_price_processor():
    from app.automations.web_scraper import WebScraperProcessor
    return WebScraperProcessor()

def _get_mercadolibre_processor():
    from app.automations.mercadolibre_processor import MercadoLibreProcessor
    return MercadoLibreProcessor()

def _get_bank_processor():
    from app.automations.bank_processor import BankProcessor
    return BankProcessor()

def _get_afip_processor():
    from app.automations.afip_processor import AfipProcessor
    return AfipProcessor()

def _get_social_processor():
    from app.automations.social_media_processor import SocialMediaProcessor
    return SocialMediaProcessor()

def _get_telegram_processor():
    from app.automations.telegram_processor import TelegramProcessor
    return TelegramProcessor()

def _get_delivery_processor():
    from app.automations.delivery_processor import DeliveryProcessor
    return DeliveryProcessor()

def _get_expiry_processor():
    from app.automations.expiry_tracker import ExpiryTrackerProcessor
    return ExpiryTrackerProcessor()

def _get_competition_processor():
    from app.automations.competition_analyzer import CompetitionAnalyzerProcessor
    return CompetitionAnalyzerProcessor()

def _get_demand_processor():
    from app.automations.demand_predictor import DemandPredictorProcessor
    return DemandPredictorProcessor()
