"""Sequential schema migration manager for MongoDB.

Tracks the current schema version in a ``schema_version`` collection and
applies migration scripts in order.  Each migration is a Python module that
exposes ``upgrade(db)`` and ``downgrade(db)`` functions.

Usage (as a CLI entry-point)::

    python -m <service>.migrations --target 2

Or programmatically::

    from service_common.migrate import run_migrations
    run_migrations(db, migrations_dir, target_version=2)
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path

from pymongo.database import Database

SCHEMA_VERSION_COLLECTION = "schema_version"
_MIGRATION_RE = re.compile(r"^(\d{3})_.+\.py$")


def get_current_version(db: Database) -> int:
    """Return the current schema version (0 if never migrated)."""
    doc = db[SCHEMA_VERSION_COLLECTION].find_one({"_id": "current"})
    if doc is None:
        return 0
    return int(doc["version"])


def _set_version(db: Database, version: int) -> None:
    db[SCHEMA_VERSION_COLLECTION].update_one(
        {"_id": "current"},
        {"$set": {"version": version}},
        upsert=True,
    )


def discover_migrations(migrations_dir: Path) -> dict[int, Path]:
    """Scan *migrations_dir* and return ``{version: path}`` for every file
    matching the ``NNN_<name>.py`` naming convention."""
    result: dict[int, Path] = {}
    for p in sorted(migrations_dir.iterdir()):
        m = _MIGRATION_RE.match(p.name)
        if m:
            result[int(m.group(1))] = p
    return result


def _import_migration(path: Path):
    """Import a migration module from its file path."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load migration {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_migrations(
    db: Database,
    migrations_dir: Path,
    *,
    target_version: int | None = None,
) -> int:
    """Apply migrations to reach *target_version* (up or down).

    If *target_version* is ``None``, migrate to the latest available version.
    Returns the version the database is at after running.
    """
    available = discover_migrations(migrations_dir)
    if not available:
        raise FileNotFoundError(f"No migration files found in {migrations_dir}")

    latest = max(available)
    if target_version is None:
        target_version = latest

    if target_version < 0:
        raise ValueError("Target version cannot be negative")

    current = get_current_version(db)

    if target_version > latest:
        if current == latest:
            return current
        raise ValueError(
            f"Target version {target_version} exceeds latest available migration ({latest})"
        )

    if current == target_version:
        return current

    if target_version > current:
        _upgrade(db, available, current, target_version)
    else:
        _downgrade(db, available, current, target_version)

    return target_version


def _upgrade(
    db: Database,
    available: dict[int, Path],
    current: int,
    target: int,
) -> None:
    for version in range(current + 1, target + 1):
        if version not in available:
            raise FileNotFoundError(f"Migration {version:03d} not found")
        mod = _import_migration(available[version])
        if not hasattr(mod, "upgrade"):
            raise AttributeError(
                f"Migration {available[version].name} is missing an upgrade(db) function"
            )
        mod.upgrade(db)
        _set_version(db, version)


def _downgrade(
    db: Database,
    available: dict[int, Path],
    current: int,
    target: int,
) -> None:
    for version in range(current, target, -1):
        if version not in available:
            raise FileNotFoundError(f"Migration {version:03d} not found")
        mod = _import_migration(available[version])
        if not hasattr(mod, "downgrade"):
            raise AttributeError(
                f"Migration {available[version].name} is missing a downgrade(db) function"
            )
        mod.downgrade(db)
        _set_version(db, version - 1)
