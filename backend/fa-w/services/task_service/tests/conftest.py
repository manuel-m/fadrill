from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient
from pymongo.database import Database

from service_common.auth import TokenPayload, get_current_user
from service_common.config import get_settings
from service_common.database import get_db
from services.task_service import crud
from services.task_service.main import app

TEST_DB_NAME = "test_task_service"

FAKE_USER = TokenPayload(
    sub="test-user-id",
    preferred_username="testuser",
    email="test@example.com",
    realm_roles=["admin"],
)


@pytest.fixture(scope="session")
def mongo_client() -> Generator[MongoClient]:
    settings = get_settings()
    client = MongoClient(settings.mongodb_url)
    yield client
    client.close()


@pytest.fixture(scope="session")
def test_db(mongo_client: MongoClient) -> Database:
    db = mongo_client[TEST_DB_NAME]
    crud.ensure_indexes(db)
    return db


@pytest.fixture(autouse=True)
def clean_collections(test_db: Database):
    """Drop the tasks and users collections before and after each test."""
    test_db.tasks.delete_many({})
    test_db.users.delete_many({})
    yield
    test_db.tasks.delete_many({})
    test_db.users.delete_many({})


@pytest.fixture()
def client(test_db: Database) -> Generator[TestClient]:
    """TestClient that uses the dedicated test database via dependency override."""

    def _override_get_db():
        return test_db

    def _override_get_current_user():
        return FAKE_USER

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = _override_get_current_user
    yield TestClient(app)
    app.dependency_overrides.clear()
