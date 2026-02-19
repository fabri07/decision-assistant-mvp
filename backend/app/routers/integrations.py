"""
Router de Integraciones - CRUD de conexiones, OAuth flow, credenciales.
"""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Integration, ServiceCredential, WebProfile
from app.schemas import (
    ConnectProviderRequest,
    IntegrationStatusOut,
    WebProfileCreate,
    WebProfileOut,
)
from app.services.credential_vault import CredentialVault

router = APIRouter(prefix="/integrations", tags=["integrations"])

# Catálogo de proveedores soportados
PROVIDERS = {
    "gmail": {"name": "Gmail", "icon": "📧", "type": "google"},
    "google_calendar": {"name": "Google Calendar", "icon": "📅", "type": "google"},
    "google_docs": {"name": "Google Docs", "icon": "📄", "type": "google"},
    "google_photos": {"name": "Google Photos", "icon": "📸", "type": "google"},
    "google_sheets": {"name": "Google Sheets", "icon": "📊", "type": "google"},
    "google_drive": {"name": "Google Drive", "icon": "📁", "type": "google"},
    "whatsapp": {"name": "WhatsApp Business", "icon": "💬", "type": "api"},
    "pos": {"name": "Sistema POS", "icon": "🛒", "type": "api"},
}


@router.get("/", response_model=List[IntegrationStatusOut])
def list_integrations(business_id: str, db: Session = Depends(get_db)):
    """Lista todos los servicios disponibles con su estado de conexión."""
    existing = db.query(Integration).filter(
        Integration.business_id == business_id,
    ).all()
    existing_map = {i.provider: i for i in existing}

    result = []
    for provider_key, info in PROVIDERS.items():
        integration = existing_map.get(provider_key)
        status = "disconnected"
        integration_id = None
        connected_at = None
        scopes = None

        if integration:
            integration_id = integration.id
            connected_at = integration.authorized_at
            scopes = integration.scopes
            if integration.revoked_at:
                status = "revoked"
            elif integration.status == "active":
                has_creds = db.query(ServiceCredential).filter(
                    ServiceCredential.integration_id == integration.id,
                ).first()
                if has_creds and has_creds.expires_at and has_creds.expires_at < datetime.utcnow():
                    status = "expired"
                else:
                    status = "connected"
            else:
                status = integration.status

        result.append(IntegrationStatusOut(
            provider=provider_key,
            name=info["name"],
            icon=info["icon"],
            status=status,
            integration_id=integration_id,
            connected_at=connected_at,
            scopes=scopes,
        ))

    return result


@router.post("/{provider}/connect")
def connect_provider(
    provider: str,
    body: ConnectProviderRequest,
    business_id: str,
    user_id: str,
    db: Session = Depends(get_db),
):
    """Conectar un proveedor. Para Google devuelve OAuth URL, para otros guarda API key."""
    if provider not in PROVIDERS:
        raise HTTPException(status_code=404, detail=f"Provider '{provider}' not supported")

    provider_info = PROVIDERS[provider]

    # Para Google: devolver URL de OAuth
    if provider_info["type"] == "google":
        from app.connectors.google_oauth import GoogleOAuthHelper
        oauth = GoogleOAuthHelper()
        scopes = _get_google_scopes(provider)
        auth_url = oauth.get_authorize_url(scopes, state=f"{business_id}:{provider}:{user_id}")
        return {"action": "redirect", "url": auth_url}

    # Para otros: guardar credenciales directamente
    if not body.credentials:
        raise HTTPException(status_code=400, detail="Credentials required for this provider")

    integration = db.query(Integration).filter(
        Integration.business_id == business_id,
        Integration.provider == provider,
    ).first()

    if not integration:
        integration = Integration(
            business_id=business_id,
            provider=provider,
            status="active",
            scopes=body.scopes or {},
            authorized_by=user_id,
            authorized_at=datetime.utcnow(),
        )
        db.add(integration)
        db.flush()

    vault = CredentialVault()
    vault.store_credential(
        db=db,
        business_id=business_id,
        integration_id=integration.id,
        credential_type="api_key",
        credential_data=body.credentials,
    )

    integration.status = "active"
    integration.authorized_at = datetime.utcnow()
    db.commit()

    return {"status": "connected", "integration_id": integration.id}


@router.get("/{provider}/callback")
def oauth_callback(
    provider: str,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Callback de OAuth2. Intercambia code por tokens y los almacena."""
    if error:
        raise HTTPException(status_code=400, detail=f"OAuth error: {error}")
    
    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing code or state parameters")

    parts = state.split(":")
    if len(parts) != 3:
        raise HTTPException(status_code=400, detail="Invalid state parameter")

    business_id, expected_provider, user_id = parts
    
    # Permitir que 'google' actúe como callback genérico para servicios de Google
    is_google_service = False
    if expected_provider in PROVIDERS and PROVIDERS[expected_provider].get("type") == "google":
        is_google_service = True

    if provider == "google" and is_google_service:
        # Mismatch aceptable: la URL es /google/callback pero el servicio real es gmail/etc
        pass
    elif expected_provider != provider:
        raise HTTPException(status_code=400, detail=f"Provider mismatch: expected {expected_provider}, got {provider}")

    # Continuamos usando expected_provider para buscar la integración
    target_provider = expected_provider

    from app.connectors.google_oauth import GoogleOAuthHelper
    oauth = GoogleOAuthHelper()
    tokens = oauth.exchange_code(code)

    integration = db.query(Integration).filter(
        Integration.business_id == business_id,
        Integration.provider == target_provider,
    ).first()

    if not integration:
        integration = Integration(
            business_id=business_id,
            provider=target_provider,
            status="active",
            scopes=_get_google_scopes(target_provider),
            authorized_by=user_id,
            authorized_at=datetime.utcnow(),
        )
        db.add(integration)
        db.flush()

    vault = CredentialVault()
    expires_at = None
    if tokens.get("expires_in"):
        from datetime import timedelta
        expires_at = datetime.utcnow() + timedelta(seconds=tokens["expires_in"])

    vault.store_credential(
        db=db,
        business_id=business_id,
        integration_id=integration.id,
        credential_type="oauth_token",
        credential_data=tokens,
        expires_at=expires_at,
    )

    integration.status = "active"
    integration.authorized_at = datetime.utcnow()
    integration.revoked_at = None
    db.commit()

    return {"status": "connected", "provider": target_provider}


@router.delete("/{provider}/disconnect")
def disconnect_provider(
    provider: str,
    business_id: str,
    db: Session = Depends(get_db),
):
    """Desconectar un proveedor y revocar credenciales."""
    integration = db.query(Integration).filter(
        Integration.business_id == business_id,
        Integration.provider == provider,
    ).first()

    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    vault = CredentialVault()
    vault.delete_credential(db, business_id, integration.id)

    integration.status = "revoked"
    integration.revoked_at = datetime.utcnow()
    db.commit()

    return {"status": "disconnected"}


@router.get("/{provider}/status")
def provider_status(
    provider: str,
    business_id: str,
    db: Session = Depends(get_db),
):
    """Estado detallado de una integración."""
    integration = db.query(Integration).filter(
        Integration.business_id == business_id,
        Integration.provider == provider,
    ).first()

    if not integration:
        return {"provider": provider, "status": "disconnected", "has_credentials": False}

    cred = db.query(ServiceCredential).filter(
        ServiceCredential.integration_id == integration.id,
    ).first()

    expired = False
    if cred and cred.expires_at:
        expired = cred.expires_at < datetime.utcnow()

    return {
        "provider": provider,
        "status": "expired" if expired else integration.status,
        "has_credentials": cred is not None,
        "connected_at": integration.authorized_at,
        "credential_type": cred.credential_type if cred else None,
        "expires_at": cred.expires_at if cred else None,
        "last_used": cred.last_used if cred else None,
    }


# =============================================================================
# WEB PROFILES (sitios web genéricos)
# =============================================================================

@router.get("/web-profiles/", response_model=List[WebProfileOut])
def list_web_profiles(business_id: str, db: Session = Depends(get_db)):
    """Lista los perfiles web del negocio."""
    profiles = db.query(WebProfile).filter(
        WebProfile.business_id == business_id,
        WebProfile.active == True,
    ).all()

    result = []
    for p in profiles:
        out = WebProfileOut(
            id=p.id,
            business_id=p.business_id,
            site_name=p.site_name,
            site_url=p.site_url,
            login_method=p.login_method,
            active=p.active,
            last_login_at=p.last_login_at,
            has_credentials=p.credential_id is not None,
            notes=p.notes,
            created_at=p.created_at,
        )
        result.append(out)
    return result


@router.post("/web-profiles/", response_model=WebProfileOut)
def create_web_profile(
    body: WebProfileCreate,
    business_id: str,
    user_id: str,
    db: Session = Depends(get_db),
):
    """Crear un perfil web para un sitio externo."""
    # Crear integración genérica
    integration = Integration(
        business_id=business_id,
        provider=f"web:{body.site_name.lower().replace(' ', '_')}",
        status="active",
        scopes={"type": "web_profile"},
        authorized_by=user_id,
        authorized_at=datetime.utcnow(),
    )
    db.add(integration)
    db.flush()

    # Guardar credenciales si se proporcionaron
    credential_id = None
    cred_data = {}
    if body.username:
        cred_data["username"] = body.username
    if body.password:
        cred_data["password"] = body.password
    if body.api_key:
        cred_data["api_key"] = body.api_key

    if cred_data:
        vault = CredentialVault()
        credential_id = vault.store_credential(
            db=db,
            business_id=business_id,
            integration_id=integration.id,
            credential_type=body.login_method,
            credential_data=cred_data,
        )

    profile = WebProfile(
        business_id=business_id,
        site_name=body.site_name,
        site_url=body.site_url,
        credential_id=credential_id,
        login_method=body.login_method,
        selectors=body.selectors,
        notes=body.notes,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)

    return WebProfileOut(
        id=profile.id,
        business_id=profile.business_id,
        site_name=profile.site_name,
        site_url=profile.site_url,
        login_method=profile.login_method,
        active=profile.active,
        last_login_at=profile.last_login_at,
        has_credentials=credential_id is not None,
        notes=profile.notes,
        created_at=profile.created_at,
    )


@router.delete("/web-profiles/{profile_id}")
def delete_web_profile(
    profile_id: str,
    business_id: str,
    db: Session = Depends(get_db),
):
    """Eliminar un perfil web."""
    profile = db.query(WebProfile).filter(
        WebProfile.id == profile_id,
        WebProfile.business_id == business_id,
    ).first()

    if not profile:
        raise HTTPException(status_code=404, detail="Web profile not found")

    profile.active = False
    db.commit()
    return {"status": "deleted"}


def _get_google_scopes(provider: str) -> dict:
    """Retorna los scopes de Google necesarios para cada proveedor."""
    scope_map = {
        "gmail": {"scopes": ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/gmail.send"]},
        "google_calendar": {"scopes": ["https://www.googleapis.com/auth/calendar.readonly", "https://www.googleapis.com/auth/calendar.events"]},
        "google_docs": {"scopes": ["https://www.googleapis.com/auth/documents.readonly", "https://www.googleapis.com/auth/documents"]},
        "google_photos": {"scopes": ["https://www.googleapis.com/auth/photoslibrary.readonly"]},
        "google_sheets": {"scopes": ["https://www.googleapis.com/auth/spreadsheets"]},
        "google_drive": {"scopes": ["https://www.googleapis.com/auth/drive.readonly"]},
    }
    return scope_map.get(provider, {"scopes": []})
