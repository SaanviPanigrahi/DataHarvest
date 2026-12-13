
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, JSON, String
from sqlalchemy.orm import Mapped

from app.db.database import Base


class CrawlSnapshot(Base):
    __tablename__ = "crawl_snapshots"

    id = Column(Integer, primary_key=True, index=True)

    source_url = Column(String(2048), nullable=False, index=True)

    extracted_data = Column(JSON, nullable=False)

    fingerprint = Column(String(64), nullable=False, index=True)

    crawled_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
