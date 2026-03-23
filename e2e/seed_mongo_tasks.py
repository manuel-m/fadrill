"""Seed the E2E test database with 100 users and 10,000 tasks.

Run:  python3 e2e/seed_mongo_tasks.py

Requires: pymongo  (pip install pymongo, or run via uv from backend workspace)
Connects to MongoDB at localhost:27017 and uses the 'training_test' database.
"""

import os
import random
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from pymongo import MongoClient

MONGODB_URL = os.environ.get(
    "APP_MONGODB_URL", "mongodb://admin:secret@localhost:27017/?authSource=admin"
)
DATABASE_NAME = os.environ.get("APP_DATABASE_NAME", "training_test")

PASSWORD = "Test1234!"

# Same distribution as generate_realm.py
USER_SPECS = (
    [{"username": f"test_admin_{i:03d}", "role": "admin"} for i in range(1, 11)]
    + [{"username": f"test_operator_{i:03d}", "role": "operator"} for i in range(1, 46)]
    + [{"username": f"test_supervisor_{i:03d}", "role": "supervisor"} for i in range(1, 46)]
)

TASK_COUNT = 10_000
BATCH_SIZE = 1_000

SAMPLE_TITLES = [
    "Review documentation",
    "Fix login bug",
    "Update dependencies",
    "Write unit tests",
    "Deploy to staging",
    "Refactor API layer",
    "Add error handling",
    "Create dashboard widget",
    "Optimize database queries",
    "Setup monitoring alerts",
    "Update user permissions",
    "Fix CSS layout issue",
    "Add pagination support",
    "Write API documentation",
    "Configure CI pipeline",
    "Implement search feature",
    "Add export functionality",
    "Review pull request",
    "Update environment config",
    "Performance testing",
]


def seed_users(db) -> list[dict]:
    """Seed 100 users and return the list with public_ids."""
    db.users.drop()

    users = []
    for spec in USER_SPECS:
        user = {
            "public_id": str(uuid4()),
            "username": spec["username"],
            "email": f"{spec['username']}@test.fadrill.local",
            "role": spec["role"],
            "profile": {
                "full_name": spec["username"].replace("_", " ").title(),
                "avatar_url": None,
            },
            "created_at": datetime.now(timezone.utc),
        }
        users.append(user)

    db.users.insert_many(users)
    print(f"  Seeded {len(users)} users")
    return users


def seed_tasks(db, users: list[dict]):
    """Seed 10,000 tasks distributed round-robin among users."""
    db.tasks.drop()

    now = datetime.now(timezone.utc)
    batch = []

    for i in range(TASK_COUNT):
        user = users[i % len(users)]
        task = {
            "public_id": str(uuid4()),
            "title": f"{random.choice(SAMPLE_TITLES)} #{i + 1}",
            "description": f"Auto-generated test task {i + 1} assigned to {user['username']}",
            "priority": random.randint(1, 5),
            "completed": random.choice([True, False]),
            "assigned_to": user["public_id"],
            "created_at": now - timedelta(days=random.randint(0, 365)),
        }
        batch.append(task)

        if len(batch) >= BATCH_SIZE:
            db.tasks.insert_many(batch)
            batch = []

    if batch:
        db.tasks.insert_many(batch)

    print(f"  Seeded {TASK_COUNT} tasks")


def ensure_indexes(db):
    """Create the same indexes as the task_service."""
    db.tasks.create_index("public_id", unique=True, name="uq_public_id")
    db.users.create_index("public_id", unique=True, name="uq_user_public_id")
    db.users.create_index("username", unique=True, name="uq_user_username")
    db.users.create_index("email", unique=True, name="uq_user_email")
    print("  Indexes created")


def main():
    print(f"Connecting to {MONGODB_URL}, database: {DATABASE_NAME}")
    client = MongoClient(MONGODB_URL)
    db = client[DATABASE_NAME]

    users = seed_users(db)
    seed_tasks(db, users)
    ensure_indexes(db)

    print("Done!")
    client.close()


if __name__ == "__main__":
    main()
