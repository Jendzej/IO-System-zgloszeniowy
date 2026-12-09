from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import (
    CLOSE_REASON_LABELS,
    OPEN_STATUSES,
    Comment,
    Priority,
    Ticket,
    TicketEvent,
    TicketObserver,
    User,
)
from ..permissions import get_visible_ticket, inactivity_info, relation, ticket_permissions, visible_tickets_filter
from ..schemas import (
    AssignIn,
    CategoryIn,
    CommentIn,
    ObserverIn,
    OptionalCommentIn,
    PriorityIn,
    ReopenIn,
    ResolveIn,
    StatusIn,
    TicketCreateIn,
)
from ..security import get_current_user, utcnow
from ..services import workflow
from ..services.mailer import Email, send_emails, ticket_number
from .common import category_out, user_brief

router = APIRouter(prefix="/api/tickets", tags=["Zgłoszenia"])
settings = get_settings()


def _sla_deadline(ticket: Ticket, priorities: dict[str, Priority]):
    p = priorities.get(ticket.priority_code)
    return ticket.created_at + timedelta(hours=p.resolution_time_hours) if p else None


def ticket_list_item(t: Ticket, user: User, priorities: dict[str, Priority]) -> dict:
    deadline = _sla_deadline(t, priorities)
    return {
        "id": t.id,
        "number": ticket_number(t.id),
        "title": t.title,
        "status_code": t.status_code,
        "priority_code": t.priority_code,
        "category": category_out(t.category),
        "reporter": user_brief(t.reporter),
        "assignee": user_brief(t.assignee),
        "source": t.source,
        "relation": relation(user, t),
        "close_requested": t.close_requested_at is not None,
        "created_at": t.created_at,
        "updated_at": t.updated_at,
        "sla_deadline": deadline,
        "sla_overdue": bool(deadline and t.status_code in OPEN_STATUSES and utcnow() > deadline),
    }


def _commit_and_send(db: Session, bg: BackgroundTasks, emails: list[Email]):
    db.commit()
    bg.add_task(send_emails, emails)


def _priorities(db: Session) -> dict[str, Priority]:
    return {p.code: p for p in db.query(Priority).all()}


# ---------------------------------------------------------------------------
# Lista i szczegóły
# ---------------------------------------------------------------------------

@router.get("")
def list_tickets(
    scope: str = Query("all", description="all | reported | observed | assigned | unassigned"),
    status: str | None = None,
    priority: str | None = None,
    assignee_id: int | None = None,
    category_id: int | None = None,
    q: str | None = None,
    open_only: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Ticket)
    cond = visible_tickets_filter(user)
    if cond is not None:
        query = query.filter(cond)

    if scope == "reported":
        query = query.filter(Ticket.reporter_id == user.id)
    elif scope == "observed":
        query = query.filter(exists(select(TicketObserver.ticket_id).where(
            TicketObserver.ticket_id == Ticket.id, TicketObserver.user_id == user.id)))
    elif scope == "assigned":
        query = query.filter(Ticket.assignee_id == user.id)
    elif scope == "unassigned":
        query = query.filter(Ticket.assignee_id.is_(None))

    if status:
        query = query.filter(Ticket.status_code.in_(status.split(",")))
    if open_only:
        query = query.filter(Ticket.status_code.in_(OPEN_STATUSES | {"resolved"}))
    if priority:
        query = query.filter(Ticket.priority_code.in_(priority.split(",")))
    if assignee_id:
        query = query.filter(Ticket.assignee_id == assignee_id)
    if category_id:
        from ..models import Category

        sub = select(Category.id).where(or_(Category.id == category_id, Category.parent_id == category_id))
        query = query.filter(Ticket.category_id.in_(sub))
    if q:
        like = f"%{q.strip()}%"
        digits = q.strip().upper().removeprefix("ZG-")
        conds = [Ticket.title.ilike(like), Ticket.description.ilike(like)]
        if digits.isdigit():
            conds.append(Ticket.id == int(digits))
        query = query.filter(or_(*conds))

    tickets = query.order_by(Ticket.updated_at.desc()).limit(500).all()
    prios = _priorities(db)
    return [ticket_list_item(t, user, prios) for t in tickets]


@router.post("", status_code=201)
def create_ticket(data: TicketCreateIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    ticket, emails = workflow.create_ticket(db, user, data.title, data.description, data.category_id)
    _commit_and_send(db, bg, emails)
    return {"id": ticket.id, "number": ticket_number(ticket.id)}


@router.get("/{ticket_id}")
def get_ticket(ticket_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ticket, rel = get_visible_ticket(db, user, ticket_id)
    perms = ticket_permissions(user, ticket, rel)
    show_internal = perms["can_view_internal"]

    comments_q = db.query(Comment).filter(Comment.ticket_id == ticket.id)
    events_q = db.query(TicketEvent).filter(TicketEvent.ticket_id == ticket.id)
    if not show_internal:
        comments_q = comments_q.filter(Comment.is_internal.is_(False))
        events_q = events_q.filter(TicketEvent.is_internal.is_(False))

    timeline = [
        {"kind": "comment", "id": f"c{c.id}", "created_at": c.created_at, "author": user_brief(c.author),
         "body": c.body, "is_internal": c.is_internal, "source": c.source}
        for c in comments_q.all()
    ] + [
        {"kind": "event", "id": f"e{e.id}", "created_at": e.created_at, "author": user_brief(e.actor),
         "event_type": e.event_type, "old_value": e.old_value, "new_value": e.new_value, "note": e.note}
        for e in events_q.all()
    ]
    # sortowanie chronologiczne; przy równym czasie – kolejność zapisu (numer id)
    timeline.sort(key=lambda x: (x["created_at"], x["kind"] == "comment", int(x["id"][1:])))

    prios = _priorities(db)
    data = ticket_list_item(ticket, user, prios)
    data.update({
        "description": ticket.description,
        "resolution": ticket.resolution,
        "resolved_at": ticket.resolved_at,
        "close_requested_at": ticket.close_requested_at,
        "closed_at": ticket.closed_at,
        "closed_by": user_brief(ticket.closed_by),
        "close_reason": ticket.close_reason,
        "close_reason_label": CLOSE_REASON_LABELS.get(ticket.close_reason) if ticket.close_reason else None,
        "last_reporter_activity_at": ticket.last_reporter_activity_at,
        "observers": [{"user": user_brief(o.user), "added_at": o.added_at} for o in ticket.observers],
        "inactivity": inactivity_info(ticket),
        "timeline": timeline,
        "permissions": perms,
    })
    return data


# ---------------------------------------------------------------------------
# Operacje
# ---------------------------------------------------------------------------

def _action(fn):
    """Wspólny szkielet: pobierz widoczne zgłoszenie, wykonaj operację, zatwierdź, wyślij e-maile."""
    def run(ticket_id: int, bg: BackgroundTasks, user: User, db: Session, *args):
        ticket, _ = get_visible_ticket(db, user, ticket_id)
        emails = fn(db, ticket, user, *args)
        _commit_and_send(db, bg, emails)
        return get_ticket(ticket_id, user, db)
    return run


@router.post("/{ticket_id}/comments")
def add_comment(ticket_id: int, data: CommentIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    return _action(workflow.add_comment)(ticket_id, bg, user, db, data.body, data.is_internal)


@router.post("/{ticket_id}/assign")
def assign(ticket_id: int, data: AssignIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    return _action(workflow.assign)(ticket_id, bg, user, db, data.assignee_id)


@router.post("/{ticket_id}/priority")
def set_priority(ticket_id: int, data: PriorityIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return _action(workflow.set_priority)(ticket_id, bg, user, db, data.priority_code)


@router.post("/{ticket_id}/category")
def set_category(ticket_id: int, data: CategoryIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return _action(workflow.set_category)(ticket_id, bg, user, db, data.category_id)


@router.post("/{ticket_id}/status")
def change_status(ticket_id: int, data: StatusIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return _action(workflow.change_status)(ticket_id, bg, user, db, data.status_code, data.comment)


@router.post("/{ticket_id}/resolve")
def resolve(ticket_id: int, data: ResolveIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
            db: Session = Depends(get_db)):
    return _action(workflow.resolve)(ticket_id, bg, user, db, data.resolution)


@router.post("/{ticket_id}/close")
def close(ticket_id: int, data: OptionalCommentIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
          db: Session = Depends(get_db)):
    return _action(workflow.close)(ticket_id, bg, user, db, data.comment)


@router.post("/{ticket_id}/request-close")
def request_close(ticket_id: int, data: OptionalCommentIn, bg: BackgroundTasks,
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _action(workflow.request_close)(ticket_id, bg, user, db, data.comment)


@router.post("/{ticket_id}/reopen")
def reopen(ticket_id: int, data: ReopenIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    return _action(workflow.reopen)(ticket_id, bg, user, db, data.comment)


@router.post("/{ticket_id}/observers")
def add_observer(ticket_id: int, data: ObserverIn, bg: BackgroundTasks, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return _action(workflow.add_observer)(ticket_id, bg, user, db, data.email)


@router.delete("/{ticket_id}/observers/{user_id}")
def remove_observer(ticket_id: int, user_id: int, bg: BackgroundTasks, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    return _action(workflow.remove_observer)(ticket_id, bg, user, db, user_id)

