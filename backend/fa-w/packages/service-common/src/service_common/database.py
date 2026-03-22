from functools import lru_cache

from fastapi import Depends
from pymongo import MongoClient
from pymongo.database import Database

from .config import Settings, get_settings


@lru_cache
def _get_client(mongodb_url: str) -> MongoClient:
    return MongoClient(mongodb_url)


def get_db(settings: Settings = Depends(get_settings)) -> Database:
    return _get_client(settings.mongodb_url)[settings.database_name]


def close_db(settings: Settings) -> None:
    client = _get_client(settings.mongodb_url)
    _get_client.cache_clear()
    client.close()
