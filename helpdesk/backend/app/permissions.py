"""Centralne reguły uprawnień – jedyne źródło prawdy dla API i interfejsu.

Role systemowe: zgłaszający, pracownik wsparcia, koordynator.
Obserwator jest rolą kontekstową: użytkownik dopisany do konkretnego
zgłoszenia przez zgłaszającego. Ma wyłącznie prawo odczytu tego zgłoszenia.
"""
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from .config import get_settings
from .models import (
    IT_ROLES,
    ROLE_AGENT,
    ROLE_COORDINATOR,
    ST_ASSIGNED,
    ST_CLOSED,
    ST_IN_PROGRESS,
    ST_NEW,
    ST_RESOLVED,
    ST_WAITING,
    Ticket,
    TicketObserver,
    User,
)
from .security import utcnow

settings = get_settings()

# Przejścia statusów wykonywane przez przydzielonego pracownika wsparcia
# (rozwiązanie i zamknięcie mają osobne operacje z dodatkowymi regułami).
AGENT_TRANSITIONS: dict[str, list[str]] = {
    ST_ASSIGNED: [ST_IN_PROGRESS, ST_WAITING],
    ST_IN_PROGRESS: [ST_WAITING],
    ST_WAITING: [ST_IN_PROGRESS],
    ST_RESOLVED: [ST_IN_PROGRESS],
}
RESOLVABLE_FROM = {ST_ASSIGNED, ST_IN_PROGRESS, ST_WAITING}


def relation(user: User, ticket: Ticket) -> str | None:
    """Relacja użytkownika do zgłoszenia (najsilniejsza)."""
    if user.role_code == ROLE_COORDINATOR:
        return "koordynator"
    if ticket.assignee_id == user.id:
        return "przydzielony"
    if ticket.reporter_id == user.id:
        return "zglaszajacy"
    if any(o.user_id == user.id for o in ticket.observers):
        return "obserwator"
    if user.role_code == ROLE_AGENT and settings.agents_see_all_tickets:
        return "podglad_it"
    return None


def visible_tickets_filter(user: User):
    """Warunek SQL ograniczający listę zgłoszeń do tych, które użytkownik może widzieć."""
    if user.role_code == ROLE_COORDINATOR:
        return None
    if user.role_code == ROLE_AGENT:
        if settings.agents_see_all_tickets:
            return None
        return Ticket.assignee_id == user.id
    observed = exists(
        select(TicketObserver.ticket_id).where(
            TicketObserver.ticket_id == Ticket.id, TicketObserver.user_id == user.id
        )
    )
    return or_(Ticket.reporter_id == user.id, observed)


def get_visible_ticket(db: Session, user: User, ticket_id: int) -> tuple[Ticket, str]:
    ticket = db.get(Ticket, ticket_id)
    rel = relation(user, ticket) if ticket else None
    if ticket is None or rel is None:
        # 404 zamiast 403, aby nie ujawniać istnienia cudzych zgłoszeń
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Zgłoszenie nie istnieje lub nie masz do niego dostępu.")
    return ticket, rel


def inactivity_info(ticket: Ticket, now: datetime | None = None) -> dict | None:
    """Informacja o braku aktywności zgłaszającego od rozwiązania zgłoszenia."""
    if ticket.status_code != ST_RESOLVED or ticket.resolved_at is None:
        return None
    now = now or utcnow()
    since = max(ticket.resolved_at, ticket.last_reporter_activity_at)
    eligible_at = since + timedelta(days=settings.inactivity_days)
    return {
        "days_required": settings.inactivity_days,
        "inactive_since": since,
        "eligible_at": eligible_at,
        "eligible": now >= eligible_at,
    }


def close_check(user: User, ticket: Ticket) -> tuple[bool, str | None, str | None]:
    """Czy użytkownik może zamknąć zgłoszenie. Zwraca (może, powód_zamknięcia, komunikat_blokady)."""
    from .models import CLOSE_BY_REPORTER, CLOSE_INACTIVITY, CLOSE_ON_REQUEST

    if ticket.status_code == ST_CLOSED:
        return False, None, "Zgłoszenie jest już zamknięte."
    is_reporter = ticket.reporter_id == user.id
    is_assignee = ticket.assignee_id == user.id and user.role_code == ROLE_AGENT
    if not (is_reporter or is_assignee):
        return False, None, "Zgłoszenie może zamknąć tylko zgłaszający lub przydzielony pracownik wsparcia."
    if ticket.status_code != ST_RESOLVED or not (ticket.resolution or "").strip():
        return False, None, "Zamknąć można tylko zgłoszenie rozwiązane (z zapisanym rozwiązaniem)."
    if is_reporter:
        return True, CLOSE_BY_REPORTER, None
    if ticket.close_requested_at is not None:
        return True, CLOSE_ON_REQUEST, None
    info = inactivity_info(ticket)
    if info and info["eligible"]:
        return True, CLOSE_INACTIVITY, None
    when = info["eligible_at"].astimezone().strftime("%d.%m.%Y %H:%M") if info else "-"
    return (
        False,
        None,
        f"Bez prośby zgłaszającego zamknięcie jest możliwe po {settings.inactivity_days} dniach "
        f"braku jego aktywności od rozwiązania (od {when}).",
    )


def ticket_permissions(user: User, ticket: Ticket, rel: str) -> dict:
    closed = ticket.status_code == ST_CLOSED
    is_reporter = rel == "zglaszajacy"
    is_assignee = rel == "przydzielony"
    is_coord = rel == "koordynator"

    can_close, close_reason, close_block = close_check(user, ticket)
    transitions = AGENT_TRANSITIONS.get(ticket.status_code, []) if is_assignee and not closed else []

    return {
        "relation": rel,
        "read_only": rel in ("obserwator", "podglad_it"),
        "can_comment": (is_reporter or is_assignee or is_coord) and not closed,
        "can_add_internal_note": (is_assignee or is_coord) and not closed,
        "can_view_internal": user.role_code in IT_ROLES,
        "can_assign": is_coord and not closed,
        "can_set_priority": is_coord and not closed,
        "can_set_category": is_coord and not closed,
        "status_transitions": transitions,
        "can_resolve": is_assignee and ticket.status_code in RESOLVABLE_FROM,
        "can_close": can_close,
        "close_reason": close_reason,
        "close_block_reason": close_block if (is_reporter or is_assignee) and not closed else None,
        "can_request_close": is_reporter and not closed and ticket.close_requested_at is None,
        "can_reopen": is_reporter and ticket.status_code == ST_RESOLVED,
        "can_manage_observers": is_reporter and not closed,
    }


def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise HTTPException(status.HTTP_403_FORBIDDEN, message)


__all__ = [
    "AGENT_TRANSITIONS",
    "RESOLVABLE_FROM",
    "relation",
    "visible_tickets_filter",
    "get_visible_ticket",
    "inactivity_info",
    "close_check",
    "ticket_permissions",
    "ensure",
    "ST_NEW",
]
