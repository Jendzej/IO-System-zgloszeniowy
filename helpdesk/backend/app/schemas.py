from pydantic import BaseModel, EmailStr, Field


class RequestCodeIn(BaseModel):
    email: EmailStr


class VerifyCodeIn(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6)


class VerifyLinkIn(BaseModel):
    token: str = Field(min_length=10)


class TicketCreateIn(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=10000)
    category_id: int


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=10000)
    is_internal: bool = False


class AssignIn(BaseModel):
    assignee_id: int


class PriorityIn(BaseModel):
    priority_code: str


class CategoryIn(BaseModel):
    category_id: int


class StatusIn(BaseModel):
    status_code: str
    comment: str | None = Field(default=None, max_length=10000)


class ResolveIn(BaseModel):
    resolution: str = Field(min_length=5, max_length=10000)


class OptionalCommentIn(BaseModel):
    comment: str | None = Field(default=None, max_length=10000)


class ReopenIn(BaseModel):
    comment: str = Field(min_length=3, max_length=10000)


class ObserverIn(BaseModel):
    email: EmailStr
