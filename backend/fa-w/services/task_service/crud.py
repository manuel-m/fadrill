from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from service_common.dto import paginate
from service_common.models.task import TASK_PROJECTION, TaskPublic
from service_common.models.user import USER_PROJECTION, User

from .dto import TaskCreate, TaskUpdate, UserCreate, UserUpdate


def ensure_indexes(db: Database) -> None:
    # tasks
    db.tasks.create_index("public_id", unique=True, name="uq_public_id")

    # users
    db.users.create_index("public_id", unique=True, name="uq_user_public_id")
    db.users.create_index("username", unique=True, name="uq_user_username")
    db.users.create_index("email", unique=True, name="uq_user_email")



def task_add(db: Database, task_in: TaskCreate) -> dict:
    task = TaskPublic(**task_in.model_dump())
    data = task.model_dump()
    db.tasks.insert_one(data)
    data.pop("_id", None)
    return data


def task_get(db: Database, public_id: str) -> dict | None:
    return db.tasks.find_one({"public_id": public_id}, projection=TASK_PROJECTION)


def task_update(db: Database, public_id: str, task_in: TaskUpdate) -> dict | None:
    return db.tasks.find_one_and_update(
        {"public_id": public_id},
        {"$set": task_in.model_dump()},
        projection=TASK_PROJECTION,
        return_document=ReturnDocument.AFTER,
    )


def task_delete(db: Database, public_id: str) -> bool:
    result = db.tasks.delete_one({"public_id": public_id})
    return result.deleted_count > 0


def user_add(db: Database, user_in: UserCreate) -> dict | None:
    """Insert user only if username and email are not already taken.

    Returns the created user dict, or None if a conflicting user already exists.
    """
    user = User(**user_in.model_dump())
    data = user.model_dump()
    try:
        result = db.users.update_one(
            {"$or": [{"username": user.username}, {"email": user.email}]},
            {"$setOnInsert": data},
            upsert=True,
        )
    except DuplicateKeyError:
        return None
    if result.upserted_id is None:
        return None
    data.pop("_id", None)
    return data


def tasks_get(db: Database, page: int = 1, page_size: int = 10) -> dict:
    return paginate(
        db.tasks,
        page=page,
        page_size=page_size,
        projection=TASK_PROJECTION,
        sort=[("_id", -1)],
    )


def users_get(db: Database, page: int = 1, page_size: int = 10) -> dict:
    return paginate(
        db.users,
        page=page,
        page_size=page_size,
        projection=USER_PROJECTION,
        sort=[("_id", -1)],
    )


def user_get(db: Database, public_id: str) -> dict | None:
    return db.users.find_one({"public_id": public_id}, projection=USER_PROJECTION)


class DuplicateFieldError(Exception):
    """Raised when a unique field conflict is detected during update."""


def user_update(db: Database, public_id: str, user_in: UserUpdate) -> dict | None:
    """Update a user. Returns None if not found, raises DuplicateFieldError on conflict."""
    updates: dict = {}
    data = user_in.model_dump(exclude_unset=True)
    profile_data = data.pop("profile", None)
    for key, value in data.items():
        updates[key] = value
    if profile_data is not None:
        for key, value in profile_data.items():
            updates[f"profile.{key}"] = value
    if not updates:
        return db.users.find_one({"public_id": public_id}, projection=USER_PROJECTION)
    try:
        return db.users.find_one_and_update(
            {"public_id": public_id},
            {"$set": updates},
            projection=USER_PROJECTION,
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError:
        raise DuplicateFieldError("Username or email already taken")


def user_delete(db: Database, public_id: str) -> bool:
    result = db.users.delete_one({"public_id": public_id})
    return result.deleted_count > 0
