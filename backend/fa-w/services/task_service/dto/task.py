from datetime import datetime

from pydantic import BaseModel, Field

from service_common.models.task import Priority, Title


class TaskCreate(BaseModel):
    title: Title
    description: str | None = None
    priority: Priority = 1
    assigned_to: str | None = None


class TaskUpdate(BaseModel):
    completed: bool


class TaskResponse(BaseModel):
    id: str = Field(validation_alias="public_id")
    title: Title
    description: str | None
    priority: Priority
    completed: bool
    assigned_to: str | None = None
    created_at: datetime | None = None
