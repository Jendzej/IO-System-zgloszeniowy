"""Logika procesu obsługi zgłoszeń: zmiany stanu, historia, powiadomienia.

Każda operacja:
  1. sprawdza uprawnienia (permissions.py),
  2. modyfikuje zgłoszenie i zapisuje zdarzenie w historii,
  3. zwraca listę powiadomień e-mail do wysłania PO zatwierdzeniu transakcji.
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import (
    CLOSE_REASON_LABELS,
    ROLE_AGENT,
    ROLE_COORDINATOR,
    ROLE_REPORTER,
    ST_ASSIGNED,
    ST_CLOSED,
    ST_IN_PROGRESS,
    ST_NEW,
    ST_RESOLVED,
    ST_WAITING,
    Category,
    Comment,
    Priority,
    Ticket,
    TicketEvent,
    TicketObserver,
    TicketStatus,
    User,
)
from ..permissions import AGENT_TRANSITIONS, RESOLVABLE_FROM, close_check, ensure, relation
from ..security import utcnow
from .mailer import Email, notify

settings = get_settings()


def _bad(msg: str):
    raise HTTPException(status.HTTP_400_BAD_REQUEST, msg)


def _status_label(db: Session, code: str) -> str:
    return db.get(TicketStatus, code).label


def _event(db: Session, ticket: Ticket, actor: User | None, etype: str, old=None, new=None, note=None, internal=False):
    db.add(
        TicketEvent(
            ticket_id=ticket.id, actor_id=actor.id if actor else None, event_type=etype,
            old_value=old, new_value=new, note=note, is_internal=internal,
        )
    )
    ticket.updated_at = utcnow()


def _set_status(db: Session, ticket: Ticket, actor: User | None, new_status: str, note: str | None = None):
    old = ticket.status_code
    if old == new_status:
        return
    ticket.status_code = new_status
    _event(db, ticket, actor, "status", old, new_status, note)


def _touch_reporter(ticket: Ticket, actor: User | None):
    if actor is not None and actor.id == ticket.reporter_id:
        ticket.last_reporter_activity_at = utcnow()


# ---------------------------------------------------------------------------
# Tworzenie i uzupełnianie
# ---------------------------------------------------------------------------

def create_ticket(
    db: Session, reporter: User, title: str, description: str, category_id: int, source: str = "web"
) -> tuple[Ticket, list[Email]]:
    ensure(reporter.role_code == ROLE_REPORTER, "Zgłoszenia tworzą pracownicy firmy (rola: zgłaszający).")
    category = db.get(Category, category_id)
    if category is None or not category.is_active:
        _bad("Wybrana kategoria nie istnieje.")
    priority = category.default_priority_code or (category.parent.default_priority_code if category.parent else None)
    ticket = Ticket(
        title=title.strip()[:200],
        description=description.strip(),
        reporter_id=reporter.id,
        category_id=category.id,
        priority_code=priority or "normal",
        status_code=ST_NEW,
        source=source,
        last_reporter_activity_at=utcnow(),
    )
    db.add(ticket)
    db.flush()
    db.refresh(ticket)
    _event(db, ticket, reporter, "created", None, ST_NEW, "Utworzone z wiadomości e-mail" if source == "email" else None)

    emails = notify(
        db, ticket, "Przyjęto zgłoszenie",
        "Twoje zgłoszenie zostało zarejestrowane. Koordynator wsparcia wkrótce przydzieli je "
        "pracownikowi działu IT. O kolejnych zmianach poinformujemy Cię e-mailem.",
        actor=None, assignee=False, observers=False,
    )
    emails += notify(
        db, ticket, "Nowe zgłoszenie do przydzielenia",
        f"Wpłynęło nowe zgłoszenie od {reporter.full_name} ({reporter.department or 'brak działu'}).\n\n"
        f"Opis:\n{ticket.description}",
        actor=reporter, reporter=False, assignee=False, observers=False, coordinators=True,
    )
    return ticket, emails


def add_comment(
    db: Session, ticket: Ticket, actor: User, body: str, is_internal: bool = False, source: str = "web"
) -> list[Email]:
    rel = relation(actor, ticket)
    ensure(ticket.status_code != ST_CLOSED, "Zgłoszenie jest zamknięte – nie można dodawać komentarzy.")
    ensure(rel in ("zglaszajacy", "przydzielony", "koordynator"),
           "Obserwator ma wyłącznie prawo odczytu – nie może dodawać komentarzy." if rel == "obserwator"
           else "Nie możesz komentować tego zgłoszenia.")
    if is_internal:
        ensure(rel in ("przydzielony", "koordynator"), "Notatki wewnętrzne dodaje tylko dział IT.")
    body = body.strip()
    if not body:
        _bad("Treść komentarza nie może być pusta.")

    db.add(Comment(ticket_id=ticket.id, author_id=actor.id, body=body, is_internal=is_internal, source=source))
    ticket.updated_at = utcnow()
    _touch_reporter(ticket, actor)
    emails: list[Email] = []

    if is_internal:
        return notify(db, ticket, "Notatka wewnętrzna", f"{actor.full_name} dodał(a) notatkę wewnętrzną:\n\n{body}",
                      actor=actor, reporter=False, observers=False, coordinators=True)

    # Zgłaszający uzupełnił informacje – wracamy do realizacji
    if rel == "zglaszajacy" and ticket.status_code == ST_WAITING and settings.auto_resume_on_reporter_reply:
        _set_status(db, ticket, actor, ST_IN_PROGRESS, "Zgłaszający uzupełnił informacje")

    who = "Zgłaszający" if rel == "zglaszajacy" else "Dział IT"
    emails += notify(db, ticket, "Nowa odpowiedź", f"{who} – {actor.full_name} napisał(a):\n\n{body}", actor=actor,
                     coordinators=False)
    return emails


# ---------------------------------------------------------------------------
# Koordynator
# ---------------------------------------------------------------------------

def assign(db: Session, ticket: Ticket, actor: User, assignee_id: int) -> list[Email]:
    ensure(actor.role_code == ROLE_COORDINATOR, "Zgłoszenia przydziela koordynator wsparcia.")
    ensure(ticket.status_code != ST_CLOSED, "Nie można przydzielić zamkniętego zgłoszenia.")
    agent = db.get(User, assignee_id)
    if agent is None or agent.role_code != ROLE_AGENT or not agent.is_active:
        _bad("Zgłoszenie można przydzielić tylko aktywnemu pracownikowi wsparcia.")
    if ticket.assignee_id == agent.id:
        return []
    previous = ticket.assignee
    ticket.assignee_id = agent.id
    ticket.assignee = agent
    _event(db, ticket, actor, "assigned", previous.full_name if previous else None, agent.full_name)
    if ticket.status_code == ST_NEW:
        _set_status(db, ticket, actor, ST_ASSIGNED)

    emails = notify(db, ticket, "Przydzielono Ci zgłoszenie",
                    f"Koordynator {actor.full_name} przydzielił(a) Ci zgłoszenie.\n\nOpis:\n{ticket.description}",
                    actor=actor, reporter=False, observers=False)
    emails += notify(db, ticket, "Zgłoszenie przydzielone",
                     f"Zgłoszenie zostało przydzielone pracownikowi wsparcia: {agent.full_name}.",
                     actor=actor, assignee=False)
    if previous and previous.id != agent.id:
        emails += notify(db, ticket, "Zgłoszenie przekazane innej osobie",
                         f"Zgłoszenie zostało przekazane do: {agent.full_name}.",
                         actor=actor, reporter=False, assignee=False, observers=False, extra=[previous])
    return emails


def set_priority(db: Session, ticket: Ticket, actor: User, priority_code: str) -> list[Email]:
    ensure(actor.role_code == ROLE_COORDINATOR, "Priorytet ustala koordynator wsparcia.")
    ensure(ticket.status_code != ST_CLOSED, "Zgłoszenie jest zamknięte.")
    prio = db.get(Priority, priority_code)
    if prio is None:
        _bad("Nieznany priorytet.")
    if ticket.priority_code == prio.code:
        return []
    old = ticket.priority_code
    ticket.priority_code = prio.code
    _event(db, ticket, actor, "priority", old, prio.code)
    return notify(db, ticket, "Zmiana priorytetu", f"Koordynator ustalił priorytet zgłoszenia: {prio.label}.",
                  actor=actor, observers=False)


def set_category(db: Session, ticket: Ticket, actor: User, category_id: int) -> list[Email]:
    ensure(actor.role_code == ROLE_COORDINATOR, "Kategorię zmienia koordynator wsparcia.")
    ensure(ticket.status_code != ST_CLOSED, "Zgłoszenie jest zamknięte.")
    cat = db.get(Category, category_id)
    if cat is None or not cat.is_active:
        _bad("Nieznana kategoria.")
    if ticket.category_id == cat.id:
        return []
    old = ticket.category
    ticket.category_id = cat.id
    ticket.category = cat

    def path(c: Category) -> str:
        return f"{c.parent.name} › {c.name}" if c.parent else c.name

    _event(db, ticket, actor, "category", path(old), path(cat))
    return []


# ---------------------------------------------------------------------------
# Pracownik wsparcia
# ---------------------------------------------------------------------------

def change_status(db: Session, ticket: Ticket, actor: User, new_status: str, comment: str | None) -> list[Email]:
    ensure(ticket.assignee_id == actor.id and actor.role_code == ROLE_AGENT,
           "Status zmienia pracownik wsparcia przydzielony do zgłoszenia.")
    allowed = AGENT_TRANSITIONS.get(ticket.status_code, [])
    if new_status not in allowed:
        _bad(f"Niedozwolona zmiana statusu: {_status_label(db, ticket.status_code)} → "
             f"{_status_label(db, new_status) if db.get(TicketStatus, new_status) else new_status}.")
    if new_status == ST_WAITING and not (comment or "").strip():
        _bad("Prosząc zgłaszającego o informacje, wpisz, czego potrzebujesz.")

    old_status = ticket.status_code
    if old_status == ST_RESOLVED:
        ticket.resolved_at = None
    emails: list[Email] = []
    if comment and comment.strip():
        db.add(Comment(ticket_id=ticket.id, author_id=actor.id, body=comment.strip()))
    _set_status(db, ticket, actor, new_status)

    label = _status_label(db, new_status)
    if new_status == ST_WAITING:
        msg = (f"Pracownik wsparcia {actor.full_name} prosi o uzupełnienie informacji:\n\n{comment.strip()}\n\n"
               f"Odpowiedz w systemie lub e-mailem – po Twojej odpowiedzi zgłoszenie wróci do realizacji.")
        emails += notify(db, ticket, "Prośba o uzupełnienie informacji", msg, actor=actor, observers=False)
        emails += notify(db, ticket, f"Zmiana statusu – {label}",
                         f"Pracownik wsparcia {actor.full_name} poprosił zgłaszającego o uzupełnienie informacji:"
                         f"\n\n{comment.strip()}", actor=actor, reporter=False)
    else:
        msg = f"Status zgłoszenia zmieniono na: {label}."
        if comment and comment.strip():
            msg += f"\n\nKomentarz ({actor.full_name}):\n{comment.strip()}"
        emails += notify(db, ticket, f"Zmiana statusu – {label}", msg, actor=actor)
    return emails


def resolve(db: Session, ticket: Ticket, actor: User, resolution: str) -> list[Email]:
    ensure(ticket.assignee_id == actor.id and actor.role_code == ROLE_AGENT,
           "Rozwiązanie zapisuje pracownik wsparcia przydzielony do zgłoszenia.")
    if ticket.status_code not in RESOLVABLE_FROM:
        _bad("Zgłoszenia w tym statusie nie można oznaczyć jako rozwiązane.")
    resolution = (resolution or "").strip()
    if len(resolution) < 5:
        _bad("Opisz rozwiązanie problemu (min. 5 znaków).")
    ticket.resolution = resolution
    ticket.resolved_at = utcnow()
    _set_status(db, ticket, actor, ST_RESOLVED)
    _event(db, ticket, actor, "resolution", None, resolution)

    if ticket.close_requested_at:
        tail = "Wcześniej poprosiłeś(-aś) o zamknięcie zgłoszenia – pracownik wsparcia może je teraz zamknąć."
    else:
        tail = (f"Jeżeli problem został rozwiązany, zamknij zgłoszenie lub poproś o jego zamknięcie. "
                f"Jeśli problem nadal występuje – zgłoś to (przycisk „Problem nadal występuje”).\n"
                f"W przypadku braku Twojej aktywności przez {settings.inactivity_days} dni pracownik wsparcia "
                f"może zamknąć zgłoszenie bez Twojego potwierdzenia.")
    emails = notify(db, ticket, "Zgłoszenie rozwiązane", f"Rozwiązanie:\n{resolution}\n\n{tail}", actor=actor,
                    assignee=False, observers=False)
    emails += notify(db, ticket, "Zgłoszenie rozwiązane",
                     f"Pracownik wsparcia {actor.full_name} zapisał rozwiązanie zgłoszenia:\n{resolution}",
                     actor=actor, reporter=False)
    return emails


# ---------------------------------------------------------------------------
# Zamykanie
# ---------------------------------------------------------------------------

def close(db: Session, ticket: Ticket, actor: User, comment: str | None) -> list[Email]:
    can, reason, block = close_check(actor, ticket)
    ensure(can, block or "Nie możesz zamknąć tego zgłoszenia.")
    if comment and comment.strip():
        db.add(Comment(ticket_id=ticket.id, author_id=actor.id, body=comment.strip()))
    ticket.closed_at = utcnow()
    ticket.closed_by_id = actor.id
    ticket.closed_by = actor
    ticket.close_reason = reason
    _touch_reporter(ticket, actor)
    _set_status(db, ticket, actor, ST_CLOSED, CLOSE_REASON_LABELS[reason])
    return notify(db, ticket, "Zgłoszenie zamknięte", f"{CLOSE_REASON_LABELS[reason]} ({actor.full_name}).",
                  actor=actor)


def request_close(db: Session, ticket: Ticket, actor: User, comment: str | None) -> list[Email]:
    ensure(ticket.reporter_id == actor.id, "O zamknięcie zgłoszenia może poprosić tylko zgłaszający.")
    ensure(ticket.status_code != ST_CLOSED, "Zgłoszenie jest już zamknięte.")
    if ticket.close_requested_at is not None:
        _bad("Prośba o zamknięcie została już wysłana.")
    ticket.close_requested_at = utcnow()
    _touch_reporter(ticket, actor)
    if comment and comment.strip():
        db.add(Comment(ticket_id=ticket.id, author_id=actor.id, body=comment.strip()))
    _event(db, ticket, actor, "close_requested", None, None, (comment or "").strip() or None)

    extra = "" if ticket.status_code == ST_RESOLVED else (
        "\nZgłoszenie nie ma jeszcze zapisanego rozwiązania – zapisz je przed zamknięciem.")
    msg = f"Zgłaszający {actor.full_name} prosi o zamknięcie zgłoszenia.{extra}"
    if comment and comment.strip():
        msg += f"\n\nKomentarz:\n{comment.strip()}"
    # Jeśli brak przydziału – informujemy koordynatora
    return notify(db, ticket, "Prośba o zamknięcie zgłoszenia", msg, actor=actor, observers=False,
                  coordinators=ticket.assignee_id is None)


def reopen(db: Session, ticket: Ticket, actor: User, comment: str) -> list[Email]:
    ensure(ticket.reporter_id == actor.id, "Ponownie otworzyć zgłoszenie może zgłaszający.")
    if ticket.status_code != ST_RESOLVED:
        _bad("Ponownie otworzyć można tylko zgłoszenie rozwiązane.")
    comment = (comment or "").strip()
    if not comment:
        _bad("Opisz, co nadal nie działa.")
    db.add(Comment(ticket_id=ticket.id, author_id=actor.id, body=comment))
    ticket.resolved_at = None
    ticket.close_requested_at = None
    _touch_reporter(ticket, actor)
    target = ST_IN_PROGRESS if ticket.assignee_id else ST_NEW
    _set_status(db, ticket, actor, target, "Zgłaszający: problem nadal występuje")
    return notify(db, ticket, "Problem nadal występuje",
                  f"Zgłaszający {actor.full_name} zgłosił, że problem nadal występuje:\n\n{comment}",
                  actor=actor, coordinators=ticket.assignee_id is None)


# ---------------------------------------------------------------------------
# Obserwatorzy
# ---------------------------------------------------------------------------

def add_observer(db: Session, ticket: Ticket, actor: User, email: str) -> list[Email]:
    ensure(ticket.reporter_id == actor.id, "Obserwatora może dodać tylko zgłaszający.")
    ensure(ticket.status_code != ST_CLOSED, "Zgłoszenie jest zamknięte.")
    user = db.query(User).filter(User.email == email.strip().lower()).one_or_none()
    if user is None or not user.is_active:
        _bad("Nie znaleziono aktywnego użytkownika o tym adresie e-mail.")
    if user.id == actor.id:
        _bad("Nie możesz dodać siebie jako obserwatora.")
    if user.role_code != ROLE_REPORTER:
        _bad("Pracownicy działu IT mają dostęp do zgłoszeń z racji pełnionej roli – nie dodaje się ich jako obserwatorów.")
    if any(o.user_id == user.id for o in ticket.observers):
        _bad("Ten użytkownik już obserwuje zgłoszenie.")
    ticket.observers.append(TicketObserver(user_id=user.id, added_by_id=actor.id, user=user))
    _touch_reporter(ticket, actor)
    _event(db, ticket, actor, "observer_added", None, user.full_name)
    return [_observer_welcome(db, ticket, actor, user)]


def _observer_welcome(db: Session, ticket: Ticket, actor: User, user: User) -> Email:
    from .mailer import build_ticket_email

    return build_ticket_email(
        db, ticket, user, "Udostępniono Ci zgłoszenie",
        f"{actor.full_name} dodał(a) Cię jako obserwatora zgłoszenia. Możesz śledzić jego treść, "
        f"odpowiedzi i zmiany statusu w systemie.\n\nOpis:\n{ticket.description}",
        observer=True,
    )


def remove_observer(db: Session, ticket: Ticket, actor: User, user_id: int) -> list[Email]:
    ensure(ticket.reporter_id == actor.id, "Obserwatora może usunąć tylko zgłaszający.")
    obs = next((o for o in ticket.observers if o.user_id == user_id), None)
    if obs is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ten użytkownik nie obserwuje zgłoszenia.")
    name = obs.user.full_name
    ticket.observers.remove(obs)
    _touch_reporter(ticket, actor)
    _event(db, ticket, actor, "observer_removed", name, None)
    return []
