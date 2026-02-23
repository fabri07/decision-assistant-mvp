"""
Servicios de notificación (SMS y Email).
Prioridades de envío:
  Email: SMTP (gratis con Gmail) → Resend (API key) → Mock (consola)
  SMS:   Twilio (pago)           → Mock (consola)
"""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


# =============================================================================
# EMAIL SERVICE
# =============================================================================

class EmailService:
    """
    Envía emails de verificación y bienvenida.
    Prioridad: SMTP > Resend > Mock (consola).
    """

    def __init__(self):
        self.use_smtp = bool(settings.smtp_host and settings.smtp_user and settings.smtp_password)
        self.use_resend = False

        if not self.use_smtp and settings.resend_api_key:
            try:
                import resend
                resend.api_key = settings.resend_api_key
                self.resend = resend
                self.use_resend = True
            except ImportError:
                logger.warning("Resend no instalado. Instalá con: pip install resend")

        self.is_mock = not self.use_smtp and not self.use_resend

        if self.use_smtp:
            logger.info(f"Email configurado: SMTP ({settings.smtp_host}:{settings.smtp_port})")
        elif self.use_resend:
            logger.info("Email configurado: Resend API")
        else:
            logger.warning(
                "Email en modo MOCK (sólo consola). "
                "Configurá SMTP_HOST/SMTP_USER/SMTP_PASSWORD en .env para enviar emails reales."
            )

    def _send_smtp(self, to: str, subject: str, html: str) -> bool:
        """Envía un email via SMTP (compatible con Gmail, Brevo, Mailtrap, etc.)."""
        from_addr = settings.smtp_from or settings.smtp_user
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = from_addr
            msg["To"] = to
            msg.attach(MIMEText(html, "html", "utf-8"))

            if settings.smtp_tls:
                server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
                server.ehlo()
                server.starttls()
                server.ehlo()
            else:
                server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15)

            server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(from_addr, [to], msg.as_string())
            server.quit()
            logger.info(f"Email enviado via SMTP a {to}")
            return True
        except Exception as e:
            logger.error(f"Error SMTP al enviar a {to}: {e}")
            return False

    def enviar_codigo_verificacion(
        self,
        email: str,
        codigo: str,
        nombre: Optional[str] = None,
    ) -> bool:
        saludo = f"Hola {nombre}" if nombre else "Hola"
        subject = "Tu código de verificación"
        html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h2 style="color: #1e293b;">{saludo},</h2>
            <p style="color: #334155;">Tu código de verificación es:</p>
            <div style="background: #f1f5f9; padding: 24px; text-align: center;
                        font-size: 36px; font-weight: bold; letter-spacing: 8px;
                        margin: 24px 0; border-radius: 8px; color: #0f172a;">
                {codigo}
            </div>
            <p style="color: #475569;">Este código expira en 10 minutos.</p>
            <p style="color: #94a3b8; font-size: 13px;">
                Si no solicitaste este código, ignorá este email.
            </p>
        </div>
        """

        if self.is_mock:
            print("\n" + "=" * 50)
            print("📧 EMAIL MOCK — Código de verificación")
            print("=" * 50)
            print(f"📬 Para:  {email}")
            print(f"👤 {saludo}")
            print(f"🔑 CÓDIGO: {codigo}")
            print("⏱  Expira en 10 minutos")
            print("=" * 50 + "\n")
            logger.info(f"[EMAIL MOCK] Código {codigo} para {email}")
            return True

        if self.use_smtp:
            return self._send_smtp(email, subject, html)

        if self.use_resend:
            try:
                from_addr = settings.smtp_from or "noreply@tudominio.com"
                params = {"from": from_addr, "to": [email], "subject": subject, "html": html}
                response = self.resend.Emails.send(params)
                return response.get("id") is not None
            except Exception as e:
                logger.error(f"Error Resend: {e}")
                return False

        return False

    def enviar_bienvenida(self, email: str, nombre: str) -> bool:
        subject = f"¡Bienvenido/a {nombre}!"
        html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h2 style="color: #1e293b;">¡Bienvenido/a {nombre}!</h2>
            <p style="color: #334155;">Tu cuenta fue creada y verificada exitosamente.</p>
            <p style="color: #475569;">Ya podés iniciar sesión y usar la plataforma.</p>
        </div>
        """

        if self.is_mock:
            print(f"\n🎉 [EMAIL MOCK] Bienvenida enviada a {email} ({nombre})\n")
            return True

        if self.use_smtp:
            return self._send_smtp(email, subject, html)

        if self.use_resend:
            try:
                from_addr = settings.smtp_from or "noreply@tudominio.com"
                params = {"from": from_addr, "to": [email], "subject": subject, "html": html}
                self.resend.Emails.send(params)
                return True
            except Exception as e:
                logger.error(f"Error Resend bienvenida: {e}")
                return False

        return False


# =============================================================================
# SMS SERVICE
# =============================================================================

class SMSService:
    """
    Envía SMS de verificación y alertas.
    Producción: Twilio (requiere pago).
    Desarrollo: Mock (imprime en consola).
    """

    def __init__(self):
        self.is_mock = not bool(settings.twilio_account_sid)

        if not self.is_mock:
            try:
                from twilio.rest import Client
                self.client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
                logger.info("SMS configurado: Twilio")
            except ImportError:
                logger.warning("Twilio no instalado. Instalá con: pip install twilio")
                self.is_mock = True

        if self.is_mock:
            logger.warning(
                "SMS en modo MOCK (sólo consola). "
                "Configurá TWILIO_ACCOUNT_SID/TWILIO_AUTH_TOKEN/TWILIO_PHONE_NUMBER en .env "
                "para enviar SMS reales (requiere cuenta Twilio de pago)."
            )

    def enviar_codigo_verificacion(self, telefono: str, codigo: str) -> bool:
        mensaje = f"Tu código de verificación es: {codigo}\n\nNo compartas este código con nadie."

        if self.is_mock:
            print("\n" + "=" * 50)
            print("📱 SMS MOCK — Código de verificación")
            print("=" * 50)
            print(f"📞 Para:  {telefono}")
            print(f"🔑 CÓDIGO: {codigo}")
            print("=" * 50 + "\n")
            logger.info(f"[SMS MOCK] Código {codigo} para {telefono}")
            return True

        try:
            message = self.client.messages.create(
                body=mensaje,
                from_=settings.twilio_phone_number,
                to=telefono,
            )
            return message.sid is not None
        except Exception as e:
            logger.error(f"Error Twilio SMS: {e}")
            return False

    def enviar_alerta_seguridad(self, telefono: str, evento: str) -> bool:
        mensaje = f"Alerta de seguridad: {evento}. Si no fuiste vos, cambiá tu contraseña."

        if self.is_mock:
            print(f"\n🚨 [SMS MOCK] Alerta a {telefono}: {evento}\n")
            return True

        try:
            message = self.client.messages.create(
                body=mensaje,
                from_=settings.twilio_phone_number,
                to=telefono,
            )
            return message.sid is not None
        except Exception as e:
            logger.error(f"Error Twilio alerta: {e}")
            return False


# =============================================================================
# SINGLETONS
# =============================================================================

_sms_service: Optional[SMSService] = None
_email_service: Optional[EmailService] = None


def get_sms_service() -> SMSService:
    global _sms_service
    if _sms_service is None:
        _sms_service = SMSService()
    return _sms_service


def get_email_service() -> EmailService:
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
