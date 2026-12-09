"""Odbiór wiadomości wysłanych na helpdesk@firma.pl.

Mailpit przechwytuje całą pocztę SMTP. Backend cyklicznie odpytuje API Mailpit
o wiadomości zaadresowane do helpdesku i:
  * gdy temat zawiera znacznik [ZG-<nr>] – dodaje komentarz do zgłoszenia
    (o ile nadawca ma prawo komentować),
  * w przeciwnym razie – tworzy nowe zgłoszenie (nadawca musi być pracownikiem
    zarejestrowanym w systemie).
Każda wiadomość jest przetwarzana dokładnie raz (tabela inbound_emails).
"""
import asyncio
import logging
import re

import httpx
from sqlalchemy.exc import IntegrityError

from ..config import get_settings
from ..db import SessionLocal
from ..models import (
    ROLE_REPORTER,
    ST_CLOSED,
    Category,
    InboundEmail,
    Ticket,
    User,
)
from ..permissions import relation
from .mailer import Email, plain_email, send_emails, ticket_number
from . import workflow

log = logging.getLogger("helpdesk.inbound")
settings = get_settings()
TAG_RE = re.compile(r"\[\s*(?:ZG-|#)(\d+)\s*\]", re.IGNORECASE)
QUOTE_MARKERS = re.compile(
    r"^(>|-{2,}\s*(Original Message|Wiadomość oryginalna)|W dniu .* napisał|On .* wrote:)", re.IGNORECASE
)


def clean_body(text: str) -> str:
    lines = []
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        if QUOTE_MARKERS.match(line.strip()):
            break
        lines.append(line)
    return "\n".join(lines).strip()


def _default_category(db) -> Category:
    cat = (
        db.query(Category)
        .filter(Category.parent_id.isnot(None), Category.name == settings.inbound_default_category,
                Category.is_active.is_(True))
        .first()
    )
    return cat or db.query(Category).filter(Category.is_active.is_(True)).order_by(Category.id.desc()).first()


def process_message(db, summary: dict, full: dict) -> tuple[str, int | None, list[Email]]:
    sender = (summary.get("From") or {}).get("Address", "").strip().lower()
    sender_name = (summary.get("From") or {}).get("Name") or sender
    subject = (summary.get("Subject") or "").strip()
    body = clean_body(full.get("Text") or "")

    user = db.query(User).filter(User.email == sender).one_or_none()
    if user is None or not user.is_active:
        return "nieznany_nadawca", None, [plain_email(
            sender, sender_name, f"Re: {subject}",
            "Twoja wiadomość nie została przyjęta: adres nadawcy nie należy do zarejestrowanego "
            "pracownika firmy. Skontaktuj się z działem IT telefonicznie.")]

    match = TAG_RE.search(subject)
    if match:
        ticket = db.get(Ticket, int(match.group(1)))
        rel = relation(user, ticket) if ticket else None
        if ticket is None or rel is None:
            return "brak_dostepu", None, [plain_email(
                user.email, user.full_name, f"Re: {subject}",
                "Nie znaleziono zgłoszenia wskazanego w temacie wiadomości lub nie masz do niego dostępu.")]
        number = ticket_number(ticket.id)
        if rel == "obserwator":
            return "odrzucono_obserwator", ticket.id, [plain_email(
                user.email, user.full_name, f"Re: {subject}",
                f"Jesteś obserwatorem zgłoszenia {number} i masz wyłącznie prawo odczytu – "
                f"Twoja wiadomość nie została dodana do zgłoszenia.")]
        if ticket.status_code == ST_CLOSED:
            return "zgloszenie_zamkniete", ticket.id, [plain_email(
                user.email, user.full_name, f"Re: {subject}",
                f"Zgłoszenie {number} jest zamknięte. Jeśli problem powrócił, utwórz nowe zgłoszenie "
                f"(wyślij wiadomość bez znacznika [{number}] w temacie).")]
        if rel not in ("zglaszajacy", "przydzielony", "koordynator"):
            return "brak_dostepu", ticket.id, []
        if not body:
            return "pusta_tresc", ticket.id, []
        emails = workflow.add_comment(db, ticket, user, body, source="email")
        return "komentarz", ticket.id, emails

    if user.role_code != ROLE_REPORTER:
        return "odrzucono_rola", None, [plain_email(
            user.email, user.full_name, f"Re: {subject}",
            "Nowe zgłoszenia e-mailem mogą tworzyć pracownicy firmy (rola: zgłaszający). "
            "Aby skomentować istniejące zgłoszenie, umieść w temacie znacznik [ZG-numer].")]

    title = subject or "(bez tematu)"
    ticket, emails = workflow.create_ticket(
        db, user, title, body or "(brak treści)", _default_category(db).id, source="email"
    )
    return "nowe_zgloszenie", ticket.id, emails


def poll_once() -> int:
    """Pobiera i przetwarza nowe wiadomości. Zwraca liczbę przetworzonych."""
    api = settings.mailpit_api_url.rstrip("/")
    processed = 0
    with httpx.Client(timeout=10) as client:
        resp = client.get(f"{api}/api/v1/search", params={"query": f"to:{settings.helpdesk_email}", "limit": 200})
        resp.raise_for_status()
        messages = resp.json().get("messages") or []
        if not messages:
            return 0
        db = SessionLocal()
        try:
            known = {
                r[0] for r in db.query(InboundEmail.mailpit_id)
                .filter(InboundEmail.mailpit_id.in_([m["ID"] for m in messages]))
            }
            new = [m for m in messages if m["ID"] not in known]
            # najstarsze najpierw
            new.sort(key=lambda m: m.get("Created", ""))
            done_ids = []
            for summary in new:
                sender = ((summary.get("From") or {}).get("Address") or "").lower()
                if sender == settings.helpdesk_email.lower():
                    result, ticket_id, emails = "pominieto_wlasna", None, []
                else:
                    full = client.get(f"{api}/api/v1/message/{summary['ID']}").json()
                    try:
                        result, ticket_id, emails = process_message(db, summary, full)
                    except Exception as exc:  # noqa: BLE001
                        db.rollback()
                        log.warning("Błąd przetwarzania wiadomości %s: %s", summary["ID"], exc)
                        result, ticket_id, emails = "blad", None, []
                db.add(InboundEmail(
                    mailpit_id=summary["ID"], message_id=summary.get("MessageID"), from_email=sender,
                    subject=(summary.get("Subject") or "")[:500], ticket_id=ticket_id, result=result,
                ))
                try:
                    db.commit()
                except IntegrityError:
                    db.rollback()
                    continue
                send_emails(emails)
                done_ids.append(summary["ID"])
                processed += 1
                log.info("Wiadomość od %s (%s) → %s, zgłoszenie %s", sender, summary.get("Subject"), result, ticket_id)
            if done_ids:
                try:
                    client.put(f"{api}/api/v1/messages", json={"IDs": done_ids, "Read": True})
                except httpx.HTTPError:
                    pass
        finally:
            db.close()
    return processed


async def inbound_loop() -> None:
    log.info("Odbiór poczty helpdesku włączony (co %s s)", settings.inbound_poll_seconds)
    while True:
        try:
            await asyncio.to_thread(poll_once)
        except Exception as exc:  # noqa: BLE001
            log.warning("Odbiór poczty nie powiódł się: %s", exc)
        await asyncio.sleep(settings.inbound_poll_seconds)
