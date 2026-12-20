
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class BackfillCreate(BaseModel):
    """Schema used to create a backfill job."""

    source_id: int = Field(
        ...,
        gt=0,
        description="ID of the registered website source",
    )

    start_date: datetime = Field(
        ...,
        description="Starting date and time for the backfill request",
    )

    end_date: datetime = Field(
        ...,
        description="Ending date and time for the backfill request",
    )

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.end_date < self.start_date:
            raise ValueError(
                "End date must be greater than or equal to start date."
            )

        return self


class BackfillResponse(BaseModel):
    """Schema used when returning backfill job information."""

    id: int
    source_id: int
    start_date: datetime
    end_date: datetime
    status: Literal["pending", "running", "completed", "failed"]
    total_runs: int
    completed_runs: int
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error_message: str | None = None

    model_config = {
        "from_attributes": True
    }
