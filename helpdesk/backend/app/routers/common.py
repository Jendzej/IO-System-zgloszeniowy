from ..models import ROLE_AGENT, ROLE_COORDINATOR, ROLE_REPORTER, Category, User

ROLE_LABELS = {
    ROLE_REPORTER: "Zgłaszający",
    ROLE_AGENT: "Pracownik wsparcia",
    ROLE_COORDINATOR: "Koordynator wsparcia",
}


def user_out(u: User | None) -> dict | None:
    if u is None:
        return None
    return {
        "id": u.id,
        "email": u.email,
        "full_name": u.full_name,
        "department": u.department,
        "job_title": u.job_title,
        "role_code": u.role_code,
        "role_label": ROLE_LABELS.get(u.role_code, u.role_code),
    }


def user_brief(u: User | None) -> dict | None:
    if u is None:
        return None
    return {"id": u.id, "full_name": u.full_name, "department": u.department, "role_code": u.role_code}


def category_out(c: Category) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "parent_id": c.parent_id,
        "parent_name": c.parent.name if c.parent else None,
        "path": f"{c.parent.name} › {c.name}" if c.parent else c.name,
    }
