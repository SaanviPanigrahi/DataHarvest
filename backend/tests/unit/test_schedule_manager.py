
import pytest

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.models.source import Source
from app.models.crawl_schedule import CrawlSchedule

from app.scheduler.schedule_manager import (
    create_schedule,
    update_schedule,
    pause_schedule,
    resume_schedule,
    delete_schedule,
    get_due_schedules,
    process_due_schedules,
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
    """Create a temporary website source."""

    website = Source(
        name="Test Website",
        base_url="https://example.com",
        extraction_rules={},
        is_active=True,
    )

    db.add(website)
    db.commit()
    db.refresh(website)

    return website


def test_create_schedule(db, source):
    schedule = create_schedule(
        db,
        source.id,
        30,
        "static",
    )

    assert schedule.id is not None
    assert schedule.interval_minutes == 30
    assert schedule.mode == "static"
    assert schedule.is_active is True
    assert schedule.next_run_at is not None


def test_invalid_interval(db, source):
    with pytest.raises(ValueError):
        create_schedule(db, source.id, 0, "static")


def test_duplicate_schedule(db, source):
    create_schedule(db, source.id, 30, "static")

    with pytest.raises(ValueError):
        create_schedule(db, source.id, 60, "dynamic")


def test_update_schedule(db, source):
    schedule = create_schedule(
        db,
        source.id,
        30,
        "static",
    )

    updated = update_schedule(
        db,
        schedule.id,
        interval_minutes=60,
        mode="dynamic",
    )

    assert updated.interval_minutes == 60
    assert updated.mode == "dynamic"


def test_pause_schedule(db, source):
    schedule = create_schedule(
        db,
        source.id,
        30,
        "static",
    )

    paused = pause_schedule(db, schedule.id)

    assert paused.is_active is False


def test_resume_schedule(db, source):
    schedule = create_schedule(
        db,
        source.id,
        30,
        "static",
    )

    pause_schedule(db, schedule.id)

    resumed = resume_schedule(db, schedule.id)

    assert resumed.is_active is True
    assert resumed.next_run_at is not None


def test_delete_schedule(db, source):
    schedule = create_schedule(
        db,
        source.id,
        30,
        "static",
    )

    delete_schedule(db, schedule.id)

    remaining = (
        db.query(CrawlSchedule)
        .filter(CrawlSchedule.id == schedule.id)
        .first()
    )

    assert remaining is None


def test_get_due_schedules(db, source):
    schedule = create_schedule(
        db,
        source.id,
        30,
        "static",
    )

    future_time = (
        datetime.now(timezone.utc)
        + timedelta(minutes=31)
    )

    due_schedules = get_due_schedules(
        db,
        current_time=future_time,
    )

    assert len(due_schedules) == 1
    assert due_schedules[0].id == schedule.id


def test_process_due_schedules(db, source):
    schedule = create_schedule(
        db,
        source.id,
        30,
        "static",
    )

    schedule.next_run_at = (
        datetime.now(timezone.utc)
        - timedelta(minutes=1)
    )

    db.commit()

    mock_task = SimpleNamespace(
        id="test-task-123"
    )

    with patch(
        "app.scheduler.schedule_manager.crawl_source_task.delay",
        return_value=mock_task,
    ) as mock_delay:

        result = process_due_schedules(db)

    mock_delay.assert_called_once_with(
        source.id,
        "static",
    )

    assert len(result) == 1
    assert result[0]["task_id"] == "test-task-123"
    assert result[0]["status"] == "queued"

    db.refresh(schedule)

    assert schedule.last_run_at is not None
    assert schedule.next_run_at is not None
    assert schedule.next_run_at > schedule.last_run_at
