import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Cookie, Depends, HTTPException, Request, status

from app.config import Settings, get_settings

SESSION_COOKIE_NAME = "gitpulse_session"


class TokenCipher:
    """Symmetric authenticated encryption (Fernet) for GitHub tokens at rest."""

    def __init__(self, key: str):
        self._fernet = Fernet(key.encode("utf-8"))

    def encrypt(self, plaintext: Optional[str]) -> Optional[str]:
        if not plaintext:
            return None
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def decrypt(self, ciphertext: Optional[str]) -> Optional[str]:
        if not ciphertext:
            return None
        try:
            return self._fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken:
            return None


def get_cipher(settings: Settings = Depends(get_settings)) -> TokenCipher:
    return TokenCipher(settings.get_encryption_key())


def create_session_token(user_id: str, github_username: str, settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "username": github_username,
        "type": "session",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=settings.session_ttl_seconds)).timestamp()),
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(payload, settings.get_session_secret(), algorithm="HS256")


def verify_session_token(token: str, settings: Settings) -> Dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.get_session_secret(),
            algorithms=["HS256"],
        )
        if payload.get("type") != "session" or not payload.get("sub"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")


def create_oauth_state(settings: Settings, extra: Optional[Dict[str, Any]] = None) -> str:
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "type": "oauth_state",
        "nonce": secrets.token_urlsafe(24),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=15)).timestamp()),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.get_session_secret(), algorithm="HS256")


def verify_oauth_state(state: str, settings: Settings) -> Dict[str, Any]:
    try:
        payload = jwt.decode(state, settings.get_session_secret(), algorithms=["HS256"])
        if payload.get("type") != "oauth_state":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth state")
        return payload
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Expired or invalid OAuth state")


def verify_github_webhook_signature(
    payload_body: bytes,
    signature_header: Optional[str],
    webhook_secret: str,
) -> bool:
    """Verify X-Hub-Signature-256 using constant-time comparison."""
    if not webhook_secret or not signature_header:
        return False
    if not signature_header.startswith("sha256="):
        return False
    expected_sig = "sha256=" + hmac.new(
        webhook_secret.encode("utf-8"),
        msg=payload_body,
        digestmod=hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected_sig, signature_header)


def get_current_user_id(
    request: Request,
    gitpulse_session: Optional[str] = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    settings: Settings = Depends(get_settings),
) -> str:
    if not gitpulse_session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = verify_session_token(gitpulse_session, settings)
    return str(payload["sub"])
