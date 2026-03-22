from datetime import datetime

from pydantic import BaseModel, Field

from service_common.models.task import Priority, Title


class TaskCreate(BaseModel):
    title: Title
    description: str | None = None
    priority: Priority = 1


class TaskUpdate(BaseModel):
    completed: bool


class TaskResponse(BaseModel):
    id: str = Field(validation_alias="public_id")
    title: Title
    description: str | None
    priority: Priority
    completed: bool
    created_at: datetime | None = None
