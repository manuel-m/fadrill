from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.database import Database

from service_common.auth import RequireRoles, TokenPayload
from service_common.database import get_db

from ..dto import PaginatedResponse, UserCreate, UserResponse, UserUpdate
from .. import crud
from ..crud import DuplicateFieldError

router = APIRouter(prefix="/api", tags=["Users"])


@router.get("/users", response_model=PaginatedResponse[UserResponse])
def read_users(
    _user: TokenPayload = RequireRoles("admin"),
    page: int = Query(default=1, ge=1, le=10000),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Database = Depends(get_db),
):
    return crud.users_get(db, page=page, page_size=page_size)


@router.get("/users/{public_id}", response_model=UserResponse)
def read_user(
    public_id: str,
    _user: TokenPayload = RequireRoles("admin"),
    db: Database = Depends(get_db),
):
    user = crud.user_get(db, public_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def user_post(
    user_in: UserCreate,
    _user: TokenPayload = RequireRoles("admin"),
    db: Database = Depends(get_db),
):
    user = crud.user_add(db, user_in=user_in)
    if user is None:
        raise HTTPException(status_code=409, detail="Username or email already taken")
    return user


@router.patch("/users/{public_id}", response_model=UserResponse)
def user_patch(
    public_id: str,
    user_in: UserUpdate,
    _user: TokenPayload = RequireRoles("admin"),
    db: Database = Depends(get_db),
):
    try:
        user = crud.user_update(db, public_id, user_in)
    except DuplicateFieldError:
        raise HTTPException(status_code=409, detail="Username or email already taken")
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.delete("/users/{public_id}", status_code=status.HTTP_204_NO_CONTENT)
def user_delete(
    public_id: str,
    _user: TokenPayload = RequireRoles("admin"),
    db: Database = Depends(get_db),
):
    if not crud.user_delete(db, public_id):
        raise HTTPException(status_code=404, detail="User not found")
