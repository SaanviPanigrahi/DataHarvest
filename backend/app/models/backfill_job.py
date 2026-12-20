
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)

from app.db.database import Base


class BackfillJob(Base):
    __tablename__ = "backfill_jobs"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="check_valid_backfill_status",
        ),
        CheckConstraint(
            "end_date >= start_date",
            name="check_valid_backfill_date_range",
        ),
        CheckConstraint(
            "total_runs >= 0",
            name="check_non_negative_total_runs",
        ),
        CheckConstraint(
            "completed_runs >= 0",
            name="check_non_negative_completed_runs",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    source_id = Column(
        Integer,
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    start_date = Column(
        DateTime(timezone=True),
        nullable=False,
    )

    end_date = Column(
        DateTime(timezone=True),
        nullable=False,
    )

    status = Column(
        String(20),
        nullable=False,
        default="pending",
        index=True,
    )

    total_runs = Column(
        Integer,
        nullable=False,
        default=0,
    )

    completed_runs = Column(
        Integer,
        nullable=False,
        default=0,
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    started_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    finished_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    error_message = Column(
        Text,
        nullable=True,
    )
