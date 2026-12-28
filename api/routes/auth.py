from fastapi import APIRouter, HTTPException, Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from api.models.schemas import AuthRequest, Token, UserCredentialsUpdate, UserSettingsUpdate
from api.services.auth_service import create_access_token, decode_access_token
from api.services.storage_service import load_credentials, save_credentials, get_user_settings, save_user_settings
from api.services.security import is_allowed, is_admin, mask_credentials, merge_credentials
from google.oauth2 import id_token
from google.auth.transport import requests

router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer()

GOOGLE_CLIENT_ID = "666086971776-7o105jsjrdjcnc3j4scgl37s6q67o3l8.apps.googleusercontent.com"

async def get_current_user(auth: HTTPAuthorizationCredentials = Security(security)):
    payload = decode_access_token(auth.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user_id = payload.get("sub")
    # Re-check the allowlist on every request so removing an email from
    # ALLOWED_EMAILS revokes access immediately, token expiry aside.
    if not is_allowed(user_id):
        raise HTTPException(status_code=403, detail="Account is not allowed")
    return user_id

async def require_admin(current_user: str = Depends(get_current_user)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

@router.post("/login", response_model=Token)
async def login(request: AuthRequest):
    try:
        # Verify Google Token
        idinfo = id_token.verify_oauth2_token(
            request.credential, requests.Request(), GOOGLE_CLIENT_ID
        )
        user_id = idinfo.get('email')
        if not user_id:
            raise ValueError("Token missing email field")
        if not idinfo.get('email_verified'):
            raise ValueError("Google email is not verified")
    except ValueError as e:
        raise HTTPException(status_code=401, detail=f"Google token verification failed: {e}")

    if not is_allowed(user_id):
        raise HTTPException(status_code=403, detail="Account is not allowed")

    # Initialize or load credentials
    stored_creds = load_credentials(user_id)
    if stored_creds is None or stored_creds == {}:
        save_credentials(user_id, {})

    access_token = create_access_token(data={"sub": user_id})
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me")
async def get_me(user_id: str = Depends(get_current_user)):
    creds = load_credentials(user_id)
    # Never send stored secrets to the browser; the settings page only
    # needs to know they are set (masked last-4), and merge_credentials
    # keeps the real values when the masked form is saved back.
    return {"user_id": user_id, "creds": mask_credentials(creds)}

@router.get("/settings")
async def get_settings(user_id: str = Depends(get_current_user)):
    return get_user_settings(user_id)

@router.post("/settings")
async def update_settings(update: UserSettingsUpdate, user_id: str = Depends(get_current_user)):
    save_user_settings(user_id, update.settings.dict())
    return {"status": "success"}

@router.post("/credentials")
async def update_credentials(update: UserCredentialsUpdate, user_id: str = Depends(get_current_user)):
    existing = load_credentials(user_id)
    save_credentials(user_id, merge_credentials(existing, update.creds))
    try:
        from api.services.shioaji_service import ShioajiService
        ShioajiService.invalidate_client(user_id)
    except Exception:
        pass
    return {"status": "success", "message": "Credentials updated"}
