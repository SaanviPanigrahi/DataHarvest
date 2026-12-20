
import pytest

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.models.source import Source
from app.models.backfill_job import BackfillJob

from app.services.backfill_service import (
    create_backfill_job,
    execute_backfill_job,
)


@pytest.fixture
def db():
    """Create a temporary SQLite database for each test."""

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    TestingSession = sessionmaker(bind=engine)

    session = TestingSession()

    yield session

    session.close()
    engine.dispose()


@pytest.fixture
def source(db):
    """Create a temporary active website source."""

    website = Source(
        name="Test Website",
        base_url="https://example.com",
        description="Website used for testing",
        extraction_rules={},
        is_active=True,
    )

    db.add(website)
    db.commit()
    db.refresh(website)

    return website


@pytest.fixture
def pending_job(db, source):
    """Create a pending backfill job for testing."""

    job = create_backfill_job(
        db=db,
        source_id=source.id,
        start_date=datetime.now(timezone.utc) - timedelta(days=10),
        end_date=datetime.now(timezone.utc) - timedelta(days=5),
    )

    return job


def test_create_backfill_job(db, source):
    job = create_backfill_job(
        db=db,
        source_id=source.id,
        start_date=datetime.now(timezone.utc) - timedelta(days=10),
        end_date=datetime.now(timezone.utc) - timedelta(days=5),
    )

    assert job.id is not None
    assert job.source_id == source.id
    assert job.status == "pending"
    assert job.total_runs == 0
    assert job.completed_runs == 0


def test_invalid_source_id(db):
    with pytest.raises(ValueError):
        create_backfill_job(
            db=db,
            source_id=0,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc),
        )


def test_invalid_date_range(db, source):
    with pytest.raises(ValueError):
        create_backfill_job(
            db=db,
            source_id=source.id,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc) - timedelta(days=1),
        )


def test_source_not_found(db):
    with pytest.raises(ValueError, match="Website source not found"):
        create_backfill_job(
            db=db,
            source_id=999,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc),
        )


def test_inactive_source(db, source):
    source.is_active = False
    db.commit()

    with pytest.raises(ValueError, match="inactive"):
        create_backfill_job(
            db=db,
            source_id=source.id,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc),
        )


def test_execute_backfill_job_success(db, pending_job):
    fake_data = {
        "title": "Example Website",
        "url": "https://example.com",
        "headings": [],
        "links": [],
    }

    with (
        patch(
            "app.services.backfill_service.crawl_page",
            return_value=fake_data,
        ) as mock_crawl,
        patch(
            "app.services.backfill_service.enrich_extracted_data",
            return_value=fake_data,
        ),
        patch(
            "app.services.backfill_service.remove_duplicate_records",
            return_value={
                "unique_records": [],
                "total_records": 0,
                "unique_count": 0,
                "duplicate_count": 0,
            },
        ),
        patch(
            "app.services.backfill_service.validate_data",
            return_value={"valid": True},
        ),
        patch(
            "app.services.backfill_service.save_snapshot",
            return_value={"snapshot_id": 100},
        ) as mock_snapshot,
    ):
        result = execute_backfill_job(
            db=db,
            job_id=pending_job.id,
        )

    mock_crawl.assert_called_once_with(
        "https://example.com",
        {},
        mode="static",
    )

    mock_snapshot.assert_called_once()

    assert result.status == "completed"
    assert result.total_runs == 1
    assert result.completed_runs == 1
    assert result.started_at is not None
    assert result.finished_at is not None
    assert result.error_message is None


def test_execute_nonexistent_backfill_job(db):
    with pytest.raises(ValueError, match="Backfill job not found"):
        execute_backfill_job(
            db=db,
            job_id=999,
        )


def test_execute_already_completed_job(db, pending_job):
    pending_job.status = "completed"
    db.commit()

    with pytest.raises(ValueError, match="Only pending"):
        execute_backfill_job(
            db=db,
            job_id=pending_job.id,
        )


def test_execute_backfill_job_failure(db, pending_job):
    with patch(
        "app.services.backfill_service.crawl_page",
        side_effect=RuntimeError("Test crawling failure"),
    ):
        result = execute_backfill_job(
            db=db,
            job_id=pending_job.id,
        )

    assert result.status == "failed"
    assert result.total_runs == 1
    assert result.completed_runs == 0
    assert result.finished_at is not None
    assert "Test crawling failure" in result.error_message
