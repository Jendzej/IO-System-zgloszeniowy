"""Logowanie bez haseł: jednorazowy kod + link wysyłane e-mailem, sesja jako JWT."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .models import IT_ROLES, ROLE_COORDINATOR, User

settings = get_settings()
bearer = HTTPBearer(auto_error=False)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_secret(value: str) -> str:
    return hmac.new(settings.jwt_secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def generate_link_token() -> str:
    return secrets.token_urlsafe(32)


def create_access_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "role": user.role_code,
        "exp": utcnow() + timedelta(hours=settings.jwt_expire_hours),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wymagane zalogowanie.")
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesja wygasła lub jest nieprawidłowa. Zaloguj się ponownie.")
    user = db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Konto nieaktywne.")
    return user


def require_it(user: User = Depends(get_current_user)) -> User:
    if user.role_code not in IT_ROLES:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Dostęp tylko dla działu IT.")
    return user


def require_coordinator(user: User = Depends(get_current_user)) -> User:
    if user.role_code != ROLE_COORDINATOR:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Dostęp tylko dla koordynatora wsparcia.")
    return user
