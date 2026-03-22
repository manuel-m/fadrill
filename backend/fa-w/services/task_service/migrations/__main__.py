"""CLI entry-point: ``python -m services.task_service.migrations [--target N]``."""

import argparse
from pathlib import Path

from service_common.config import get_settings
from service_common.database import get_db
from service_common.migrate import get_current_version, run_migrations

MIGRATIONS_DIR = Path(__file__).parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Run database migrations")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--target",
        type=int,
        default=None,
        help="Target schema version (default: latest)",
    )
    group.add_argument(
        "--up",
        action="store_true",
        help="Upgrade one version",
    )
    group.add_argument(
        "--down",
        action="store_true",
        help="Downgrade one version",
    )
    args = parser.parse_args()

    db = get_db(get_settings())
    before = get_current_version(db)

    if args.up:
        target = before + 1
    elif args.down:
        if before == 0:
            print("Already at version 000, nothing to do.")
            return
        target = before - 1
    else:
        target = args.target

    after = run_migrations(db, MIGRATIONS_DIR, target_version=target)

    if before == after:
        print(f"Already at version {after:03d}, nothing to do.")
    else:
        print(f"Migrated from version {before:03d} to {after:03d}.")


main()
