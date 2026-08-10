import hashlib
import hmac
import json
import secrets

import httpx
from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings

bearer_scheme = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# Supabase Auth session tokens
#
# Verified against Supabase's own /auth/v1/user endpoint rather than locally
# with the project's shared JWT secret. Supabase's docs now actively
# recommend against local shared-secret verification (a leaked secret lets
# anyone impersonate any user, and there's no way to detect it happened) --
# see https://supabase.com/docs/guides/auth/jwts#verifying-a-jwt-from-supabase.
# This also works unchanged whether the project signs with the legacy HS256
# secret or newer asymmetric signing keys.
# ---------------------------------------------------------------------------
async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")

    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            response = await client.get(
                f"{settings.supabase_url}/auth/v1/user",
                headers={
                    "apikey": settings.supabase_anon_key,
                    "Authorization": f"Bearer {credentials.credentials}",
                },
            )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not verify token") from exc

    if response.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user_id = response.json().get("id")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing subject claim")
    return user_id


# ---------------------------------------------------------------------------
# API keys (SDK / ingest authentication)
# ---------------------------------------------------------------------------
def generate_api_key() -> tuple[str, str, str]:
    """Returns (full_key, key_prefix, key_hash). full_key shown to the user once."""
    random_part = secrets.token_urlsafe(32)
    full_key = f"pk_live_{random_part}"
    key_prefix = full_key[:18]
    key_hash = hash_api_key(full_key)
    return full_key, key_prefix, key_hash


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode()).hexdigest()


# ---------------------------------------------------------------------------
# HMAC request signing (SDK -> /v1/ingest)
# ---------------------------------------------------------------------------
def sign_payload(payload: dict, secret: str) -> str:
    message = json.dumps(payload, sort_keys=True, default=str)
    return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()


def verify_signature(payload: dict, signature: str, secret: str) -> bool:
    expected = sign_payload(payload, secret)
    return hmac.compare_digest(signature, expected)


# ---------------------------------------------------------------------------
# Encryption at rest (webhook URLs, key secrets)
# ---------------------------------------------------------------------------
def get_cipher(settings: Settings) -> Fernet:
    return Fernet(settings.encryption_key.encode())


def encrypt_value(value: str, settings: Settings) -> bytes:
    return get_cipher(settings).encrypt(value.encode())


def decrypt_value(token: bytes, settings: Settings) -> str:
    return get_cipher(settings).decrypt(token).decode()
