from typing import Any, Generic, TypeVar

from pydantic import BaseModel
from pymongo.collection import Collection

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


def paginate(
    collection: Collection,
    page: int = 1,
    page_size: int = 10,
    query: dict[str, Any] | None = None,
    projection: dict[str, Any] | None = None,
    sort: list[tuple[str, int]] | None = None,
) -> dict[str, Any]:
    query = query or {}
    total = collection.count_documents(query)
    skip = (page - 1) * page_size
    cursor = collection.find(query, projection)
    if sort:
        cursor = cursor.sort(sort)
    items = list(cursor.skip(skip).limit(page_size))
    return {"items": items, "total": total, "page": page, "page_size": page_size}
