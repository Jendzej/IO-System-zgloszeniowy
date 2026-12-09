"""Logowanie bez hasła: kod jednorazowy i link wysyłane e-mailem (odczyt w Mailpit)."""
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import LoginToken, User
from ..schemas import RequestCodeIn, VerifyCodeIn, VerifyLinkIn
from ..security import (
    create_access_token,
    generate_code,
    generate_link_token,
    get_current_user,
    hash_secret,
    utcnow,
)
from ..services.mailer import login_email, send_emails
from .common import user_out

router = APIRouter(prefix="/api/auth", tags=["Logowanie"])
settings = get_settings()

GENERIC_MSG = (
    "Jeżeli adres należy do zarejestrowanego użytkownika, wysłaliśmy na niego kod logowania. "
    "Sprawdź skrzynkę (w środowisku testowym: Mailpit)."
)


def _session(user: User, db: Session) -> dict:
    user.last_login_at = utcnow()
    db.commit()
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": user_out(user)}


@router.post("/request-code")
def request_code(data: RequestCodeIn, bg: BackgroundTasks, db: Session = Depends(get_db)):
    email = data.email.lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).one_or_none()
    if user:
        # unieważnij poprzednie kody
        db.query(LoginToken).filter(LoginToken.user_id == user.id, LoginToken.used_at.is_(None)).update(
            {LoginToken.used_at: utcnow()}
        )
        code, link_token = generate_code(), generate_link_token()
        db.add(LoginToken(
            user_id=user.id, code_hash=hash_secret(code), link_token_hash=hash_secret(link_token),
            expires_at=utcnow() + timedelta(minutes=settings.login_code_ttl_minutes),
        ))
        db.commit()
        link = f"{settings.frontend_url}/logowanie/link?token={link_token}"
        bg.add_task(send_emails, [login_email(user, code, link, settings.login_code_ttl_minutes)])
    return {"message": GENERIC_MSG}


@router.post("/verify-code")
def verify_code(data: VerifyCodeIn, db: Session = Depends(get_db)):
    invalid = HTTPException(status.HTTP_400_BAD_REQUEST, "Nieprawidłowy lub wygasły kod. Poproś o nowy kod.")
    user = db.query(User).filter(User.email == data.email.lower(), User.is_active.is_(True)).one_or_none()
    if user is None:
        raise invalid
    token = (
        db.query(LoginToken)
        .filter(LoginToken.user_id == user.id, LoginToken.used_at.is_(None), LoginToken.expires_at > utcnow())
        .order_by(LoginToken.id.desc())
        .first()
    )
    if token is None:
        raise invalid
    token.attempts += 1
    if token.attempts > settings.login_code_max_attempts:
        token.used_at = utcnow()
        db.commit()
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Przekroczono liczbę prób. Poproś o nowy kod.")
    if token.code_hash != hash_secret(data.code.strip()):
        db.commit()
        raise invalid
    token.used_at = utcnow()
    return _session(user, db)


@router.post("/verify-link")
def verify_link(data: VerifyLinkIn, db: Session = Depends(get_db)):
    token = (
        db.query(LoginToken)
        .filter(LoginToken.link_token_hash == hash_secret(data.token), LoginToken.used_at.is_(None),
                LoginToken.expires_at > utcnow())
        .one_or_none()
    )
    if token is None or not token.user.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Link logowania jest nieprawidłowy, wygasł lub został już użyty.")
    token.used_at = utcnow()
    return _session(token.user, db)


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user)
