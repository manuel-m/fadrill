from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.database import Database

from service_common.auth import CurrentUser, RequireRoles, TokenPayload
from service_common.database import get_db

from ..dto import PaginatedResponse, TaskCreate, TaskResponse, TaskUpdate
from .. import crud

router = APIRouter(prefix="/api", tags=["Tasks"])


@router.get("/tasks", response_model=PaginatedResponse[TaskResponse])
def read_tasks(
    _user: CurrentUser,
    page: int = Query(default=1, ge=1, le=10000),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Database = Depends(get_db),
):
    return crud.tasks_get(db, page=page, page_size=page_size)


@router.get("/tasks/{public_id}", response_model=TaskResponse)
def read_task(public_id: str, _user: CurrentUser, db: Database = Depends(get_db)):
    task = crud.task_get(db, public_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post(
    "/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def task_post(
    task_in: TaskCreate,
    _user: CurrentUser,
    db: Database = Depends(get_db),
):
    if task_in.assigned_to is None:
        task_in = task_in.model_copy(update={"assigned_to": _user.sub})
    return crud.task_add(db, task_in=task_in)


@router.patch("/tasks/{public_id}", response_model=TaskResponse)
def task_patch(
    public_id: str,
    task_in: TaskUpdate,
    _user: CurrentUser,
    db: Database = Depends(get_db),
):
    task = crud.task_update(db, public_id, task_in)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.delete("/tasks/{public_id}", status_code=status.HTTP_204_NO_CONTENT)
def task_delete(
    public_id: str,
    _user: TokenPayload = RequireRoles("admin"),
    db: Database = Depends(get_db),
):
    if not crud.task_delete(db, public_id):
        raise HTTPException(status_code=404, detail="Task not found")
