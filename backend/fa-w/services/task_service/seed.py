from service_common.config import get_settings
from service_common.database import get_db

from . import crud
from .dto import TaskCreate, UserCreate
from .dto.user import UserProfileCreate

from service_common.models.user import Role


def seed_database():
    db = get_db(get_settings())
    _seed_tasks(db)
    _seed_users(db)


def _seed_tasks(db):
    crud.task_add(db, TaskCreate(title="Couscous", priority=1))
    crud.task_add(db, TaskCreate(title="Paella", priority=1))


def _seed_users(db):
    users = [
        UserCreate(
            username="dev_user",
            email="dev@example.com",
            role=Role.ADMIN,
            profile=UserProfileCreate(full_name="Dev User"),
        ),
        UserCreate(
            username="alice",
            email="alice@example.com",
            role=Role.SUPERVISOR,
            profile=UserProfileCreate(
                full_name="Alice Smith",
                avatar_url="https://example.com/avatars/alice.png",
            ),
        ),
        UserCreate(
            username="bob",
            email="bob@example.com",
            role=Role.OPERATOR,
            profile=UserProfileCreate(full_name="Bob Jones"),
        ),
    ]
    for user in users:
        crud.user_add(db, user)


if __name__ == "__main__":
    seed_database()
