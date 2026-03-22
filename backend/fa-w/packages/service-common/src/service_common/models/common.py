from datetime import datetime, timezone
from typing import Annotated

from pydantic import Field

CreatedAt = Annotated[datetime, Field(default_factory=lambda: datetime.now(timezone.utc))]
