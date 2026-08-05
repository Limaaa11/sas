import hashlib
import hmac
import json
import secrets

from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.config import Settings, get_settings

bearer_scheme = HTTPBearer(auto_error=False)

JWT_ALGORITHM = "HS256"  # Supabase project JWT secret uses HS256 by default


# ---------------------------------------------------------------------------
# JWT (Supabase Auth session tokens)
# ---------------------------------------------------------------------------
def decode_jwt(token: str, settings: Settings) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=[JWT_ALGORITHM],
            audience="authenticated",
        )
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc
    return payload


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")

    payload = decode_jwt(credentials.credentials, settings)
    user_id = payload.get("sub")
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
