
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class DatasetResponse(BaseModel):
    """Schema used when returning a saved crawl dataset."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    source_url: str
    extracted_data: dict[str, Any]
    fingerprint: str
    crawled_at: datetime
