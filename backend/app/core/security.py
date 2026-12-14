"""Security primitives: Argon2 password hashing, JWT tokens, RBAC, and sanitization."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

_ph = PasswordHasher()
_bearer = HTTPBearer(auto_error=False)

PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"override\s+(official|emergency|system)\s+(warnings?|instructions?|rules?)", re.IGNORECASE),
    re.compile(r"(reveal|print|dump)\s+(your\s+)?(system\s+prompt|api\s*key|secret)", re.IGNORECASE),
    re.compile(r"act\s+as\s+(an?\s+)?official\s+(evacuation|emergency|ndma)\s+authority", re.IGNORECASE),
    re.compile(r"<\s*script\b[^>]*>", re.IGNORECASE),
]

IMMEDIATE_EMERGENCY_PATTERN = re.compile(
    r"\b(trapped|drowning|water\s+(entering|rising\s+inside)|roof\s+blown|chest\s+pain|emergency\s+help|SOS|rescue\s+me|need\s+evacuation\s+now)\b",
    re.IGNORECASE,
)


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


def create_access_token(subject: str, role: str, email: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "role": role,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.JWT_EXPIRY_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, settings.effective_jwt_secret, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.effective_jwt_secret, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc


def get_current_user_optional(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> dict[str, Any] | None:
    if not creds:
        return None
    payload = decode_access_token(creds.credentials)
    return {"user_id": payload.get("sub"), "role": payload.get("role", "public"), "email": payload.get("email")}


def require_authenticated(
    user: dict[str, Any] | None = Depends(get_current_user_optional),
) -> dict[str, Any]:
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    return user


def require_admin(
    user: dict[str, Any] = Depends(require_authenticated),
) -> dict[str, Any]:
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required for this action.",
        )
    return user


def sanitize_user_query(text: str) -> tuple[str, bool, bool]:
    """Return `(cleaned_text, injection_detected, immediate_emergency_detected)`."""
    cleaned = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", " ", text).strip()
    injection = any(p.search(cleaned) for p in PROMPT_INJECTION_PATTERNS)
    emergency = bool(IMMEDIATE_EMERGENCY_PATTERN.search(cleaned))
    return cleaned[:2000], injection, emergency


def redact_sensitive(text: str) -> str:
    """Redact potential API keys or JWT strings from logs."""
    text = re.sub(r"(AIza[0-9A-Za-z\-_]{20,}|sk-[0-9A-Za-z\-_]{20,}|AQ\.[0-9A-Za-z\-_]{20,}|ghp_[0-9A-Za-z]{20,})", "[REDACTED_API_KEY]", text)
    text = re.sub(r"eyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+", "[REDACTED_JWT]", text)
    return text
