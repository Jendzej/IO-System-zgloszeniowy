"""Słowniki, konfiguracja reguł, katalog użytkowników i statystyki koordynatora."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import (
    CLOSE_REASON_LABELS,
    OPEN_STATUSES,
    ROLE_AGENT,
    ROLE_REPORTER,
    Category,
    Priority,
    Ticket,
    TicketStatus,
    User,
)
from ..security import get_current_user, require_coordinator, require_it, utcnow
from .common import ROLE_LABELS, user_brief

router = APIRouter(prefix="/api", tags=["Słowniki i statystyki"])
settings = get_settings()


@router.get("/meta")
def meta(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    statuses = db.query(TicketStatus).order_by(TicketStatus.sort_order).all()
    priorities = db.query(Priority).order_by(Priority.sort_order).all()
    cats = db.query(Category).filter(Category.is_active.is_(True)).order_by(Category.sort_order, Category.name).all()
    tree = []
    for c in (c for c in cats if c.parent_id is None):
        tree.append({
            "id": c.id, "name": c.name, "description": c.description,
            "children": [
                {"id": s.id, "name": s.name, "description": s.description}
                for s in cats if s.parent_id == c.id
            ],
        })
    return {
        "statuses": [{"code": s.code, "label": s.label, "description": s.description, "is_final": s.is_final,
                      "color": s.color} for s in statuses],
        "priorities": [{"code": p.code, "label": p.label, "color": p.color,
                        "response_time_hours": p.response_time_hours,
                        "resolution_time_hours": p.resolution_time_hours} for p in priorities],
        "categories": tree,
        "roles": ROLE_LABELS,
        "close_reasons": CLOSE_REASON_LABELS,
        "config": {
            "inactivity_days": settings.inactivity_days,
            "auto_resume_on_reporter_reply": settings.auto_resume_on_reporter_reply,
            "agents_see_all_tickets": settings.agents_see_all_tickets,
            "helpdesk_email": settings.helpdesk_email,
        },
    }


@router.get("/users/agents")
def agents(_: User = Depends(require_it), db: Session = Depends(get_db)):
    rows = (
        db.query(User, func.count(Ticket.id))
        .outerjoin(Ticket, (Ticket.assignee_id == User.id) & Ticket.status_code.in_(OPEN_STATUSES))
        .filter(User.role_code == ROLE_AGENT, User.is_active.is_(True))
        .group_by(User.id)
        .order_by(User.full_name)
        .all()
    )
    return [{**user_brief(u), "open_tickets": n} for u, n in rows]


@router.get("/users/directory")
def directory(q: str = "", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Wyszukiwarka pracowników – do wyboru obserwatora (tylko rola zgłaszający)."""
    query = db.query(User).filter(User.role_code == ROLE_REPORTER, User.is_active.is_(True), User.id != user.id)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(or_(User.full_name.ilike(like), User.email.ilike(like), User.department.ilike(like)))
    return [{**user_brief(u), "email": u.email, "job_title": u.job_title}
            for u in query.order_by(User.full_name).limit(20)]


@router.get("/stats")
def stats(_: User = Depends(require_coordinator), db: Session = Depends(get_db)):
    by_status = dict(db.query(Ticket.status_code, func.count()).group_by(Ticket.status_code).all())
    open_by_priority = dict(
        db.query(Ticket.priority_code, func.count())
        .filter(Ticket.status_code.in_(OPEN_STATUSES)).group_by(Ticket.priority_code).all()
    )
    unassigned = db.query(func.count(Ticket.id)).filter(
        Ticket.assignee_id.is_(None), Ticket.status_code.in_(OPEN_STATUSES)).scalar()
    close_requests = db.query(func.count(Ticket.id)).filter(
        Ticket.close_requested_at.isnot(None), Ticket.status_code != "closed").scalar()

    # przekroczony docelowy czas rozwiązania (wg priorytetu)
    prios = {p.code: p for p in db.query(Priority).all()}
    now = utcnow()
    overdue = 0
    for t in db.query(Ticket).filter(Ticket.status_code.in_(OPEN_STATUSES)):
        p = prios[t.priority_code]
        if (now - t.created_at).total_seconds() > p.resolution_time_hours * 3600:
            overdue += 1

    per_agent = []
    for agent in db.query(User).filter(User.role_code == ROLE_AGENT, User.is_active.is_(True)).order_by(User.full_name):
        counts = dict(
            db.query(Ticket.status_code, func.count()).filter(Ticket.assignee_id == agent.id)
            .group_by(Ticket.status_code).all()
        )
        per_agent.append({"agent": user_brief(agent), "by_status": counts,
                          "open": sum(v for k, v in counts.items() if k in OPEN_STATUSES)})
    return {
        "by_status": by_status,
        "open_by_priority": open_by_priority,
        "unassigned": unassigned,
        "close_requests": close_requests,
        "overdue": overdue,
        "per_agent": per_agent,
        "total": sum(by_status.values()),
    }
