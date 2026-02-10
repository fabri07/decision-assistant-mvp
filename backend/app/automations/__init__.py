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
