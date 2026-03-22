"""Add ``role`` field to all users that don't have one.

Defaults to "operator" for existing records.
"""

from pymongo.database import Database


def upgrade(db: Database) -> None:
    db.users.update_many(
        {"role": {"$exists": False}},
        {"$set": {"role": "operator"}},
    )


def downgrade(db: Database) -> None:
    db.users.update_many(
        {},
        {"$unset": {"role": ""}},
    )
