from uuid import uuid4

from pydantic import BaseModel, Field
from typing import Annotated

from .common import CreatedAt

Title = Annotated[str, Field(min_length=1, max_length=100)]
Priority = Annotated[int, Field(ge=1, le=5)]

class TaskPublic(BaseModel):
    public_id: str = Field(default_factory=lambda: str(uuid4()))
    title: Title
    description: Annotated[str, Field(max_length=2000)] | None = None
    priority: Priority = 1
    completed: bool = False
    assigned_to: str | None = None
    created_at: CreatedAt


TASK_PROJECTION = {k: 1 for k in TaskPublic.model_fields} | {"_id": 0}

