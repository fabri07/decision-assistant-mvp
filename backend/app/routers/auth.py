"""
Router de autenticación segura.
Endpoints: registro, verificación, login, refresh, logout.
"""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, VerificationCode, RefreshToken, AuthLog, Business
from app.services.password_service import PasswordService
from app.services.jwt_service import JWTService
from app.services.notification_service import get_sms_service, get_email_service
from app.utils.validators import (
    validar_email,
    validar_password,
    validar_telefono_argentina,
    generar_codigo_verificacion,
)
from app.core.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/auth", tags=["auth"])


# =============================================================================
# SCHEMAS
# =============================================================================

class RegistroRequest(BaseModel):
    email: EmailStr
    password: str
    nombre: str
    telefono: str = ""  # Requerido sólo si metodo_verificacion es "phone" o "both"
    metodo_verificacion: str = "email"  # "email", "phone", o "both"


class RegistroResponse(BaseModel):
    user_id: str
    email: str
    mensaje: str
    requiere_verificacion_email: bool
    requiere_verificacion_telefono: bool


class VerificacionRequest(BaseModel):
    user_id: str
    type: str  # 'email' o 'phone'
    codigo: str


class ReenvioCodigoRequest(BaseModel):
    user_id: str
    type: str  # 'email' o 'phone'


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    otp_channel: Optional[str] = "email"  # email o phone


class LoginStep1Response(BaseModel):
    user_id: str
    email: str
    mensaje: str
    requiere_codigo: bool = True


class LoginVerifyRequest(BaseModel):
    user_id: str
    codigo: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: dict


class RefreshRequest(BaseModel):
    refresh_token: str


class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UXEventRequest(BaseModel):
    event_name: str
    user_id: Optional[str] = None
    screen: Optional[str] = None
    step: Optional[str] = None
    metadata: Optional[dict] = None


# =============================================================================
# HELPERS
# =============================================================================

def log_auth_event(
    db: Session,
    user_id: Optional[str],
    event_type: str,
    success: bool,
    request: Request,
    details: Optional[dict] = None
):
    """Registra evento de autenticación."""
    log = AuthLog(
        user_id=user_id,
        event_type=event_type,
        success=success,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        details=details,
    )
    db.add(log)
    db.commit()


def get_client_ip(request: Request) -> str:
    """Obtiene IP del cliente."""
    # Considerar X-Forwarded-For para proxies
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


# =============================================================================
# ENDPOINTS
# =============================================================================


def too_many_verification_attempts(db: Session, user_id: str, event_type: str) -> bool:
    """Aplica rate limit a intentos fallidos de verificación OTP por ventana de tiempo."""
    ventana = datetime.utcnow() - timedelta(minutes=settings.verification_attempt_window_minutes)
    intentos = db.query(AuthLog).filter(
        AuthLog.user_id == user_id,
        AuthLog.event_type == event_type,
        AuthLog.success == False,
        AuthLog.created_at >= ventana,
    ).count()
    return intentos >= settings.verification_max_attempts


def elegir_canal_login_otp(user: User, canal_solicitado: Optional[str]) -> str:
    """Determina el mejor canal OTP disponible para login."""
    canal = (canal_solicitado or "email").lower()
    if canal not in ("email", "phone"):
        canal = "email"

    if canal == "phone" and user.phone_verified and user.phone:
        return "phone"

    if user.email_verified:
        return "email"

    if user.phone_verified and user.phone:
        return "phone"

    raise HTTPException(status_code=403, detail="Tu cuenta no tiene un canal de verificación activo")

@router.post("/registro", response_model=RegistroResponse)
def registrar_usuario(
    data: RegistroRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Registro de nuevo usuario.
    Valida datos, crea usuario, envía códigos de verificación.
    """
    
    # 1. Validar email
    email_valido, email_error = validar_email(data.email)
    if not email_valido:
        raise HTTPException(status_code=400, detail=email_error)
    
    # 2. Validar contraseña
    password_valido, password_error = validar_password(data.password)
    if not password_valido:
        raise HTTPException(status_code=400, detail=password_error)
    
    # 3. Validar método de verificación
    if data.metodo_verificacion not in ("email", "phone", "both"):
        raise HTTPException(status_code=400, detail="Método de verificación inválido")

    # 4. Validar teléfono (solo si se va a usar para verificación)
    telefono_normalizado = None
    if data.metodo_verificacion in ("phone", "both"):
        telefono_valido, telefono_error, telefono_normalizado = validar_telefono_argentina(data.telefono)
        if not telefono_valido:
            raise HTTPException(status_code=400, detail=telefono_error)
    elif data.telefono:  # Si envió teléfono pero no lo usa para verificación, validarlo igual
        telefono_valido, telefono_error, telefono_normalizado = validar_telefono_argentina(data.telefono)
        if not telefono_valido:
            raise HTTPException(status_code=400, detail=telefono_error)
    
    # 5. Verificar que email no exista
    existing_email = db.query(User).filter(
        User.email == data.email.lower(),
        User.deleted_at.is_(None)
    ).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="Este email ya está registrado")

    # 6. Verificar que teléfono no exista (solo si se proporciona)
    if telefono_normalizado:
        existing_phone = db.query(User).filter(
            User.phone == telefono_normalizado,
            User.deleted_at.is_(None)
        ).first()
        if existing_phone:
            raise HTTPException(status_code=400, detail="Este teléfono ya está registrado")

    # 7. Hashear contraseña
    password_hash = PasswordService.hash_password(data.password)

    # 8. Crear usuario con verificaciones según método elegido
    user = User(
        email=data.email.lower(),
        phone=telefono_normalizado,
        password_hash=password_hash,
        name=data.nombre,
        email_verified=(data.metodo_verificacion == "phone"),
        phone_verified=(data.metodo_verificacion == "email"),
    )
    db.add(user)
    db.flush()  # Assign user.id without committing

    # 9. Generar códigos de verificación en la misma transacción
    expires_at = datetime.utcnow() + timedelta(minutes=settings.verification_code_expire_minutes)
    requiere_email = data.metodo_verificacion in ("email", "both")
    requiere_phone = data.metodo_verificacion in ("phone", "both")

    codigo_email = None
    codigo_sms = None

    if requiere_email:
        codigo_email = generar_codigo_verificacion(6)
        db.add(VerificationCode(
            user_id=user.id,
            type="email",
            code=codigo_email,
            expires_at=expires_at,
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        ))

    if requiere_phone:
        codigo_sms = generar_codigo_verificacion(6)
        db.add(VerificationCode(
            user_id=user.id,
            type="phone",
            code=codigo_sms,
            expires_at=expires_at,
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        ))

    # 10. Log de registro (dentro de la misma transacción)
    log = AuthLog(
        user_id=user.id,
        event_type="registro",
        success=True,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.add(log)

    # Single commit: user + verification codes + log
    db.commit()
    db.refresh(user)

    # 11. Enviar notificaciones DESPUÉS del commit (best-effort, no rompe registro)
    if codigo_email:
        try:
            email_service = get_email_service()
            email_service.enviar_codigo_verificacion(data.email, codigo_email, data.nombre)
        except Exception:
            pass  # El código ya está persistido; el usuario puede pedir reenvío

    if codigo_sms:
        try:
            sms_service = get_sms_service()
            sms_service.enviar_codigo_verificacion(telefono_normalizado, codigo_sms)
        except Exception:
            pass  # Ídem: reenvío disponible

    # Mensaje personalizado según método
    if data.metodo_verificacion == "email":
        mensaje = "Registro exitoso. Verificá tu email."
    elif data.metodo_verificacion == "phone":
        mensaje = "Registro exitoso. Verificá tu teléfono."
    else:
        mensaje = "Registro exitoso. Verificá tu email y teléfono."

    return RegistroResponse(
        user_id=user.id,
        email=data.email,
        mensaje=mensaje,
        requiere_verificacion_email=requiere_email,
        requiere_verificacion_telefono=requiere_phone,
    )


@router.post("/verificar")
def verificar_codigo(
    data: VerificacionRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Verifica código de email o teléfono.
    """
    
    if data.type not in ("email", "phone"):
        raise HTTPException(status_code=400, detail="Tipo inválido. Usar 'email' o 'phone'")

    if too_many_verification_attempts(db, data.user_id, f"verify_{data.type}"):
        raise HTTPException(status_code=429, detail="Demasiados intentos de verificación. Esperá unos minutos.")

    # Buscar código
    codigo = db.query(VerificationCode).filter(
        VerificationCode.user_id == data.user_id,
        VerificationCode.type == data.type,
        VerificationCode.code == data.codigo,
        VerificationCode.used == False,
    ).order_by(VerificationCode.created_at.desc()).first()
    
    if not codigo:
        log_auth_event(db, data.user_id, f"verify_{data.type}", False, request, {"razon": "codigo_invalido"})
        raise HTTPException(status_code=400, detail="Código inválido o ya usado")
    
    # Verificar expiración
    if datetime.utcnow() > codigo.expires_at:
        log_auth_event(db, data.user_id, f"verify_{data.type}", False, request, {"razon": "codigo_expirado"})
        raise HTTPException(status_code=400, detail="Código expirado. Solicitá uno nuevo.")
    
    # Marcar código como usado
    codigo.used = True
    
    # Actualizar usuario
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    if data.type == "email":
        user.email_verified = True
    else:
        user.phone_verified = True
    
    log_auth_event(db, data.user_id, f"verify_{data.type}", True, request)
    db.commit()

    # Verificar si completó ambas verificaciones
    ambas_verificadas = user.email_verified and user.phone_verified
    
    # Si completó ambas, enviar email de bienvenida
    if ambas_verificadas:
        email_service = get_email_service()
        email_service.enviar_bienvenida(user.email, user.name or "")
    
    return {
        "success": True,
        "mensaje": f"{'Email' if data.type == 'email' else 'Teléfono'} verificado exitosamente",
        "registro_completo": ambas_verificadas,
    }


@router.post("/reenviar-codigo")
def reenviar_codigo(
    data: ReenvioCodigoRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Reenvía código de verificación.
    Rate limit: máximo 3 por hora.
    """
    
    if data.type not in ("email", "phone"):
        raise HTTPException(status_code=400, detail="Tipo inválido")
    
    # Obtener usuario
    user = db.query(User).filter(
        User.id == data.user_id,
        User.deleted_at.is_(None)
    ).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    # Verificar si ya está verificado
    if data.type == "email" and user.email_verified:
        raise HTTPException(status_code=400, detail="Email ya verificado")
    if data.type == "phone" and user.phone_verified:
        raise HTTPException(status_code=400, detail="Teléfono ya verificado")
    
    # Rate limit: máximo 3 por hora
    hora_atras = datetime.utcnow() - timedelta(hours=1)
    count = db.query(VerificationCode).filter(
        VerificationCode.user_id == data.user_id,
        VerificationCode.type == data.type,
        VerificationCode.created_at > hora_atras,
    ).count()
    
    if count >= 3:
        raise HTTPException(
            status_code=429,
            detail="Demasiados intentos. Intentá de nuevo en 1 hora."
        )
    
    # Invalidar códigos previos no usados para evitar acumulación de OTP válidos
    db.query(VerificationCode).filter(
        VerificationCode.user_id == data.user_id,
        VerificationCode.type == data.type,
        VerificationCode.used == False,
        VerificationCode.expires_at > datetime.utcnow(),
    ).update({"used": True}, synchronize_session=False)

    # Generar nuevo código
    nuevo_codigo = generar_codigo_verificacion(6)
    expires_at = datetime.utcnow() + timedelta(minutes=settings.verification_code_expire_minutes)
    
    code = VerificationCode(
        user_id=data.user_id,
        type=data.type,
        code=nuevo_codigo,
        expires_at=expires_at,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.add(code)
    db.commit()
    
    # Enviar código
    if data.type == "email":
        email_service = get_email_service()
        email_service.enviar_codigo_verificacion(user.email, nuevo_codigo, user.name)
    else:
        sms_service = get_sms_service()
        sms_service.enviar_codigo_verificacion(user.phone, nuevo_codigo)
    
    return {
        "success": True,
        "mensaje": f"Código enviado a tu {'email' if data.type == 'email' else 'teléfono'}",
    }


@router.post("/login", response_model=LoginStep1Response)
def login(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Login paso 1: valida email + contraseña, envía código de verificación por email.
    """

    # Buscar usuario
    user = db.query(User).filter(
        User.email == data.email.lower(),
        User.deleted_at.is_(None)
    ).first()

    if not user:
        log_auth_event(db, None, "login", False, request, {"email": data.email, "razon": "usuario_no_existe"})
        raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")

    # Verificar si cuenta está bloqueada
    if user.locked_until and datetime.utcnow() < user.locked_until:
        tiempo_restante = int((user.locked_until - datetime.utcnow()).total_seconds() / 60)
        raise HTTPException(
            status_code=403,
            detail=f"Cuenta bloqueada por seguridad. Intentá de nuevo en {tiempo_restante} minutos."
        )

    # Verificar contraseña
    if not PasswordService.verify_password(data.password, user.password_hash):
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        intentos = user.failed_login_attempts

        if intentos >= settings.max_login_attempts:
            user.locked_until = datetime.utcnow() + timedelta(minutes=settings.lockout_minutes)
            log_auth_event(db, user.id, "account_locked", True, request)

            if user.phone_verified and user.phone:
                try:
                    sms_service = get_sms_service()
                    sms_service.enviar_alerta_seguridad(
                        user.phone,
                        "Cuenta bloqueada por múltiples intentos de login fallidos"
                    )
                except Exception:
                    pass

        db.commit()

        log_auth_event(db, user.id, "login", False, request, {"razon": "password_incorrecta", "intentos": intentos})

        restantes = settings.max_login_attempts - intentos
        raise HTTPException(
            status_code=401,
            detail=f"Email o contraseña incorrectos. Intentos restantes: {restantes}"
        )

    # Verificar que exista al menos un canal de verificación activo
    canal_login = elegir_canal_login_otp(user, data.otp_channel)

    # Credenciales válidas — generar y enviar código de login
    codigo = generar_codigo_verificacion(6)
    expires_at = datetime.utcnow() + timedelta(minutes=settings.verification_code_expire_minutes)

    db.query(VerificationCode).filter(
        VerificationCode.user_id == user.id,
        VerificationCode.type == "login",
        VerificationCode.used == False,
        VerificationCode.expires_at > datetime.utcnow(),
    ).update({"used": True}, synchronize_session=False)

    db.add(VerificationCode(
        user_id=user.id,
        type="login",
        code=codigo,
        expires_at=expires_at,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    ))

    # Resetear intentos fallidos (password era correcta)
    user.failed_login_attempts = 0
    user.locked_until = None

    log_auth_event(db, user.id, "login_code_sent", True, request)
    db.commit()

    # Enviar código por canal elegido
    try:
        if canal_login == "phone":
            sms_service = get_sms_service()
            sms_service.enviar_codigo_verificacion(user.phone, codigo)
            mensaje = "Te enviamos un código de verificación a tu teléfono."
        else:
            email_service = get_email_service()
            email_service.enviar_codigo_verificacion(user.email, codigo, user.name or "")
            mensaje = "Te enviamos un código de verificación a tu email."
    except Exception:
        mensaje = "Generamos tu código de verificación. Si no lo recibís, pedí reenvío."

    return LoginStep1Response(
        user_id=user.id,
        email=user.email,
        mensaje=mensaje,
    )


@router.post("/login-verify", response_model=LoginResponse)
def login_verify(
    data: LoginVerifyRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Login paso 2: verifica código y devuelve tokens.
    """

    if too_many_verification_attempts(db, data.user_id, "login_verify"):
        raise HTTPException(status_code=429, detail="Demasiados intentos de verificación. Iniciá sesión de nuevo en unos minutos.")

    # Buscar código de tipo "login"
    codigo = db.query(VerificationCode).filter(
        VerificationCode.user_id == data.user_id,
        VerificationCode.type == "login",
        VerificationCode.code == data.codigo,
        VerificationCode.used == False,
    ).order_by(VerificationCode.created_at.desc()).first()

    if not codigo:
        log_auth_event(db, data.user_id, "login_verify", False, request, {"razon": "codigo_invalido"})
        raise HTTPException(status_code=400, detail="Código inválido o ya usado")

    if datetime.utcnow() > codigo.expires_at:
        log_auth_event(db, data.user_id, "login_verify", False, request, {"razon": "codigo_expirado"})
        raise HTTPException(status_code=400, detail="Código expirado. Iniciá sesión de nuevo.")

    # Marcar código como usado
    codigo.used = True

    # Obtener usuario
    user = db.query(User).filter(
        User.id == data.user_id,
        User.deleted_at.is_(None)
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # Login completo
    user.last_login = datetime.utcnow()

    # Crear tokens
    access_token = JWTService.create_access_token(user.id)
    refresh_token = JWTService.create_refresh_token()
    refresh_token_hash = JWTService.hash_refresh_token(refresh_token)

    token = RefreshToken(
        user_id=user.id,
        token_hash=refresh_token_hash,
        expires_at=datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days),
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.add(token)

    log_auth_event(db, user.id, "login", True, request)
    db.commit()

    # Obtener o crear business
    business = db.query(Business).filter(Business.owner_user_id == user.id).first()
    if not business:
        business = Business(owner_user_id=user.id, archetype="kiosco")
        db.add(business)
        db.commit()
        db.refresh(business)

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "phone": user.phone,
            "business_id": business.id,
        }
    )


@router.post("/login-reenviar")
def login_reenviar_codigo(
    data: ReenvioCodigoRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Reenvía código de verificación para login.
    Rate limit: máximo 3 por hora.
    """
    user = db.query(User).filter(
        User.id == data.user_id,
        User.deleted_at.is_(None)
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # Rate limit: máximo 3 por hora
    hora_atras = datetime.utcnow() - timedelta(hours=1)
    count = db.query(VerificationCode).filter(
        VerificationCode.user_id == data.user_id,
        VerificationCode.type == "login",
        VerificationCode.created_at > hora_atras,
    ).count()

    if count >= 3:
        raise HTTPException(
            status_code=429,
            detail="Demasiados intentos. Intentá de nuevo en 1 hora."
        )

    codigo = generar_codigo_verificacion(6)
    expires_at = datetime.utcnow() + timedelta(minutes=settings.verification_code_expire_minutes)

    db.query(VerificationCode).filter(
        VerificationCode.user_id == user.id,
        VerificationCode.type == "login",
        VerificationCode.used == False,
        VerificationCode.expires_at > datetime.utcnow(),
    ).update({"used": True}, synchronize_session=False)

    db.add(VerificationCode(
        user_id=user.id,
        type="login",
        code=codigo,
        expires_at=expires_at,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    ))
    db.commit()

    try:
        email_service = get_email_service()
        email_service.enviar_codigo_verificacion(user.email, codigo, user.name or "")
    except Exception:
        pass

    return {"success": True, "mensaje": "Código reenviado a tu email"}


@router.post("/refresh", response_model=RefreshResponse)
def refresh_token(
    data: RefreshRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Renueva access token usando refresh token.
    """
    
    # Hashear token para buscar
    token_hash = JWTService.hash_refresh_token(data.refresh_token)
    
    # Buscar token
    token = db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash,
        RefreshToken.revoked == False,
    ).first()
    
    if not token:
        raise HTTPException(status_code=401, detail="Refresh token inválido")
    
    # Verificar expiración
    if datetime.utcnow() > token.expires_at:
        token.revoked = True
        db.commit()
        raise HTTPException(status_code=401, detail="Refresh token expirado")
    
    # Verificar que usuario exista
    user = db.query(User).filter(
        User.id == token.user_id,
        User.deleted_at.is_(None)
    ).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    
    # Actualizar último uso
    token.last_used = datetime.utcnow()
    
    # Crear nuevo access token
    access_token = JWTService.create_access_token(user.id)
    
    db.commit()
    
    return RefreshResponse(access_token=access_token)


@router.post("/logout")
def logout(
    data: RefreshRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Cierra sesión revocando el refresh token.
    """
    
    # Hashear token para buscar
    token_hash = JWTService.hash_refresh_token(data.refresh_token)
    
    # Buscar y revocar token
    token = db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash,
    ).first()
    
    if token:
        token.revoked = True
        log_auth_event(db, token.user_id, "logout", True, request)
        db.commit()
    
    return {"success": True, "mensaje": "Sesión cerrada"}


@router.post("/ux-event")
def ux_event(
    data: UXEventRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Registra eventos UX del flujo de autenticacion/OTP.
    """
    log_auth_event(
        db,
        data.user_id,
        f"ux_{data.event_name}",
        True,
        request,
        details={
            "screen": data.screen,
            "step": data.step,
            "metadata": data.metadata or {},
        },
    )
    return {"success": True}
