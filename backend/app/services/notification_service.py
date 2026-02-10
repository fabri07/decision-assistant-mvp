"""
Servicios de notificación (SMS y Email).
Implementación mock para desarrollo (logs en consola).
Para producción: reemplazar con Twilio y Resend.
"""
import logging
from typing import Optional

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class SMSService:
    """
    Servicio de SMS.
    Mock: imprime en consola.
    Producción: usar Twilio.
    """
    
    def __init__(self):
        self.is_mock = settings.twilio_account_sid is None
        
        if not self.is_mock:
            try:
                from twilio.rest import Client
                self.client = Client(
                    settings.twilio_account_sid,
                    settings.twilio_auth_token
                )
            except ImportError:
                logger.warning("Twilio no instalado, usando mock")
                self.is_mock = True
    
    def enviar_codigo_verificacion(self, telefono: str, codigo: str) -> bool:
        """
        Envía código de verificación por SMS.
        
        Args:
            telefono: Número de teléfono normalizado (+549...)
            codigo: Código de verificación
            
        Returns:
            True si se envió exitosamente
        """
        mensaje = f"Tu código de verificación es: {codigo}\n\nNo compartas este código con nadie."
        
        if self.is_mock:
            print("\n" + "="*50)
            print("📱 SMS MOCK - Código de verificación")
            print("="*50)
            print(f"📞 Para: {telefono}")
            print(f"📝 Mensaje: {mensaje}")
            print(f"🔑 CÓDIGO: {codigo}")
            print("="*50 + "\n")
            logger.info(f"[SMS MOCK] Código {codigo} enviado a {telefono}")
            return True
        
        try:
            message = self.client.messages.create(
                body=mensaje,
                from_=settings.twilio_phone_number,
                to=telefono
            )
            return message.sid is not None
        except Exception as e:
            logger.error(f"Error enviando SMS: {e}")
            return False
    
    def enviar_alerta_seguridad(self, telefono: str, evento: str) -> bool:
        """
        Envía alerta de seguridad por SMS.
        """
        mensaje = f"🚨 Alerta de seguridad: {evento}\n\nSi no fuiste vos, cambiá tu contraseña."
        
        if self.is_mock:
            print(f"\n🚨 [SMS MOCK] Alerta a {telefono}: {evento}\n")
            return True
        
        try:
            message = self.client.messages.create(
                body=mensaje,
                from_=settings.twilio_phone_number,
                to=telefono
            )
            return message.sid is not None
        except Exception as e:
            logger.error(f"Error enviando alerta SMS: {e}")
            return False


class EmailService:
    """
    Servicio de Email.
    Mock: imprime en consola.
    Producción: usar Resend.
    """
    
    def __init__(self):
        self.is_mock = settings.resend_api_key is None
        
        if not self.is_mock:
            try:
                import resend
                resend.api_key = settings.resend_api_key
                self.resend = resend
            except ImportError:
                logger.warning("Resend no instalado, usando mock")
                self.is_mock = True
    
    def enviar_codigo_verificacion(
        self,
        email: str,
        codigo: str,
        nombre: Optional[str] = None
    ) -> bool:
        """
        Envía código de verificación por email.
        
        Args:
            email: Dirección de email
            codigo: Código de verificación
            nombre: Nombre del usuario (opcional)
            
        Returns:
            True si se envió exitosamente
        """
        saludo = f"Hola {nombre}" if nombre else "Hola"
        
        if self.is_mock:
            print("\n" + "="*50)
            print("📧 EMAIL MOCK - Código de verificación")
            print("="*50)
            print(f"📬 Para: {email}")
            print(f"👤 {saludo}")
            print(f"🔑 CÓDIGO: {codigo}")
            print("(Expira en 10 minutos)")
            print("="*50 + "\n")
            logger.info(f"[EMAIL MOCK] Código {codigo} enviado a {email}")
            return True
        
        try:
            params = {
                "from": "noreply@tudominio.com",
                "to": [email],
                "subject": "Verificá tu email",
                "html": f"""
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h2>{saludo},</h2>
                    <p>Tu código de verificación es:</p>
                    <div style="background: #f5f5f5; padding: 20px; text-align: center; font-size: 32px; font-weight: bold; letter-spacing: 5px; margin: 20px 0;">
                        {codigo}
                    </div>
                    <p>Este código expira en 10 minutos.</p>
                    <p style="color: #666; font-size: 14px;">
                        Si no solicitaste este código, ignorá este email.
                    </p>
                </div>
                """
            }
            
            response = self.resend.Emails.send(params)
            return response.get('id') is not None
        except Exception as e:
            logger.error(f"Error enviando email: {e}")
            return False
    
    def enviar_bienvenida(self, email: str, nombre: str) -> bool:
        """
        Email de bienvenida post-registro.
        """
        if self.is_mock:
            print(f"\n🎉 [EMAIL MOCK] Bienvenida enviada a {email} ({nombre})\n")
            return True
        
        try:
            params = {
                "from": "noreply@tudominio.com",
                "to": [email],
                "subject": f"¡Bienvenido/a {nombre}!",
                "html": f"""
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h2>¡Bienvenido/a {nombre}!</h2>
                    <p>Tu cuenta fue creada exitosamente.</p>
                </div>
                """
            }
            self.resend.Emails.send(params)
            return True
        except Exception as e:
            logger.error(f"Error enviando bienvenida: {e}")
            return False


# Instancias globales (singleton)
_sms_service: Optional[SMSService] = None
_email_service: Optional[EmailService] = None


def get_sms_service() -> SMSService:
    """Obtiene instancia singleton del servicio SMS."""
    global _sms_service
    if _sms_service is None:
        _sms_service = SMSService()
    return _sms_service


def get_email_service() -> EmailService:
    """Obtiene instancia singleton del servicio Email."""
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
