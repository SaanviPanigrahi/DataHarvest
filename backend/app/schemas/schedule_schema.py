
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class ScheduleCreate(BaseModel):
    """Schema used to create a recurring crawling schedule."""

    source_id: int = Field(
        ...,
        gt=0,
        description="ID of the registered website source",
    )

    interval_minutes: int = Field(
        ...,
        gt=0,
        description="Time interval between crawling runs",
    )

    mode: Literal["static", "dynamic"] = Field(
        default="static",
        description="Website crawling mode",
    )


class ScheduleUpdate(BaseModel):
    """Schema used to update an existing crawling schedule."""

    interval_minutes: Optional[int] = Field(
        default=None,
        gt=0,
        description="New crawling interval in minutes",
    )

    mode: Optional[Literal["static", "dynamic"]] = Field(
        default=None,
        description="New crawling mode",
    )

    @model_validator(mode="after")
    def validate_at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided for updating."
            )

        return self


class ScheduleResponse(BaseModel):
    """Schema used when returning crawling schedule information."""

    id: int
    source_id: int
    interval_minutes: int
    mode: str
    is_active: bool
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
    created_at: datetime

    model_config = {
        "from_attributes": True
    }
