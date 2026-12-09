"""Wysyłka wiadomości z adresu helpdesk@firma.pl przez SMTP Mailpit."""
import html
import logging
import smtplib
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Priority, Ticket, TicketStatus, User

log = logging.getLogger("helpdesk.mailer")
settings = get_settings()


@dataclass
class Email:
    to: str
    to_name: str
    subject: str
    body: str
    reply_to_helpdesk: bool = True
    extra_headers: dict = field(default_factory=dict)


def ticket_number(ticket_id: int) -> str:
    return f"ZG-{ticket_id}"


def ticket_url(ticket_id: int) -> str:
    return f"{settings.frontend_url}/zgloszenia/{ticket_id}"


def _to_html(text: str) -> str:
    escaped = html.escape(text)
    # zamiana adresów URL na linki
    import re

    escaped = re.sub(r"(https?://[^\s<]+)", r'<a href="\1">\1</a>', escaped)
    return (
        '<div style="font-family:Segoe UI,Arial,sans-serif;font-size:14px;line-height:1.5;color:#1e293b">'
        + escaped.replace("\n", "<br>")
        + "</div>"
    )


def send_emails(emails: list[Email]) -> None:
    """Wysyła wiadomości. Błędy są logowane, nie przerywają obsługi żądania."""
    if not emails:
        return
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            for e in emails:
                msg = EmailMessage()
                msg["From"] = formataddr((settings.helpdesk_name, settings.helpdesk_email))
                msg["To"] = formataddr((e.to_name, e.to))
                msg["Subject"] = e.subject
                msg["Message-ID"] = make_msgid(domain=settings.helpdesk_email.split("@")[-1])
                if e.reply_to_helpdesk:
                    msg["Reply-To"] = settings.helpdesk_email
                for k, v in e.extra_headers.items():
                    msg[k] = v
                msg.set_content(e.body)
                msg.add_alternative(_to_html(e.body), subtype="html")
                smtp.send_message(msg)
    except Exception:  # noqa: BLE001
        log.exception("Nie udało się wysłać wiadomości e-mail")


# ---------------------------------------------------------------------------
# Szablony powiadomień
# ---------------------------------------------------------------------------

FOOTER_PARTICIPANT = (
    "Aby dodać komentarz e-mailem, wyślij wiadomość na adres {helpdesk} "
    "pozostawiając w temacie znacznik [{number}]."
)
FOOTER_OBSERVER = (
    "Otrzymujesz tę wiadomość jako obserwator zgłoszenia – masz wyłącznie prawo podglądu "
    "(bez możliwości komentowania i zmian)."
)


def build_ticket_email(
    db: Session,
    ticket: Ticket,
    recipient: User,
    headline: str,
    message: str,
    *,
    observer: bool = False,
) -> Email:
    status_label = db.get(TicketStatus, ticket.status_code).label
    priority_label = db.get(Priority, ticket.priority_code).label
    number = ticket_number(ticket.id)
    footer = FOOTER_OBSERVER if observer else FOOTER_PARTICIPANT.format(helpdesk=settings.helpdesk_email, number=number)
    body = (
        f"Dzień dobry {recipient.full_name},\n\n"
        f"{message.strip()}\n\n"
        f"------------------------------------------------------------\n"
        f"Zgłoszenie: {number} – {ticket.title}\n"
        f"Status: {status_label}\n"
        f"Priorytet: {priority_label}\n"
        f"Zgłaszający: {ticket.reporter.full_name}\n"
        f"Przydzielone do: {ticket.assignee.full_name if ticket.assignee else 'nieprzydzielone'}\n"
        f"Szczegóły: {ticket_url(ticket.id)}\n"
        f"------------------------------------------------------------\n\n"
        f"{footer}\n\n"
        f"Pozdrawiamy,\n{settings.helpdesk_name}\n"
    )
    return Email(
        to=recipient.email,
        to_name=recipient.full_name,
        subject=f"[{number}] {headline}: {ticket.title}",
        body=body,
        reply_to_helpdesk=not observer,
    )


def notify(
    db: Session,
    ticket: Ticket,
    headline: str,
    message: str,
    *,
    actor: User | None,
    reporter: bool = True,
    assignee: bool = True,
    observers: bool = True,
    coordinators: bool = False,
    extra: list[User] | None = None,
) -> list[Email]:
    """Buduje powiadomienia dla wskazanych grup uczestników (bez autora zmiany)."""
    from ..models import ROLE_COORDINATOR

    seen: set[int] = set()
    out: list[Email] = []

    def add(user: User | None, is_observer: bool = False):
        if user is None or not user.is_active or user.id in seen:
            return
        if actor is not None and user.id == actor.id:
            return
        seen.add(user.id)
        out.append(build_ticket_email(db, ticket, user, headline, message, observer=is_observer))

    if reporter:
        add(ticket.reporter)
    if assignee:
        add(ticket.assignee)
    if coordinators:
        for c in db.query(User).filter(User.role_code == ROLE_COORDINATOR, User.is_active.is_(True)):
            add(c)
    for u in extra or []:
        add(u)
    if observers:
        for o in ticket.observers:
            add(o.user, is_observer=True)
    return out


def login_email(user: User, code: str, link: str, ttl_minutes: int) -> Email:
    body = (
        f"Dzień dobry {user.full_name},\n\n"
        f"Twój jednorazowy kod logowania do Systemu zgłoszeń IT:\n\n"
        f"        {code}\n\n"
        f"Możesz też zalogować się, klikając w link:\n{link}\n\n"
        f"Kod i link są ważne przez {ttl_minutes} minut i można ich użyć tylko raz.\n"
        f"Jeżeli to nie Ty próbujesz się zalogować, zignoruj tę wiadomość.\n\n"
        f"Pozdrawiamy,\n{settings.helpdesk_name}\n"
    )
    return Email(
        to=user.email,
        to_name=user.full_name,
        subject=f"Kod logowania: {code} – System zgłoszeń IT",
        body=body,
        reply_to_helpdesk=False,
    )


def plain_email(to: str, to_name: str, subject: str, text: str) -> Email:
    body = f"Dzień dobry,\n\n{text.strip()}\n\nPozdrawiamy,\n{settings.helpdesk_name}\n"
    return Email(to=to, to_name=to_name, subject=subject, body=body)
