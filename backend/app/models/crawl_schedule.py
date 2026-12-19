
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)

from app.db.database import Base


class CrawlSchedule(Base):
    __tablename__ = "crawl_schedules"

    __table_args__ = (
        CheckConstraint(
            "interval_minutes > 0",
            name="check_positive_interval",
        ),
        CheckConstraint(
            "mode IN ('static', 'dynamic')",
            name="check_valid_crawling_mode",
        ),
        UniqueConstraint(
            "source_id",
            name="uq_crawl_schedule_source",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    source_id = Column(
        Integer,
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    mode = Column(
        String(20),
        nullable=False,
        default="static",
    )

    interval_minutes = Column(
        Integer,
        nullable=False,
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    last_run_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    next_run_at = Column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
