
"""
Schedule manager for DataHarvest.

Responsibilities:
- Submit immediate crawling jobs to Celery.
- Create, update, pause, resume, and delete recurring schedules.
- Find schedules that are due for crawling.
- Submit due crawling jobs and update their next run time.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.source import Source
from app.models.crawl_schedule import CrawlSchedule
from app.scheduler.tasks import crawl_source_task


def enqueue_crawl(
    source_id: int,
    mode: str = "static",
) -> dict:
    """Submit an immediate crawling job to Celery."""

    if source_id <= 0:
        raise ValueError("Source ID must be a positive integer.")

    if mode not in ("static", "dynamic"):
        raise ValueError(
            "Invalid crawling mode. Choose 'static' or 'dynamic'."
        )

    task = crawl_source_task.delay(source_id, mode)

    return {
        "message": "Crawling job submitted successfully.",
        "source_id": source_id,
        "crawling_mode": mode,
        "task_id": task.id,
        "status": "queued",
    }


def create_schedule(
    db: Session,
    source_id: int,
    interval_minutes: int,
    mode: str = "static",
) -> CrawlSchedule:
    """Create a recurring crawl schedule for a website."""

    if source_id <= 0:
        raise ValueError("Source ID must be a positive integer.")

    if interval_minutes <= 0:
        raise ValueError("Interval must be greater than zero.")

    if mode not in ("static", "dynamic"):
        raise ValueError(
            "Invalid crawling mode. Choose 'static' or 'dynamic'."
        )

    source = db.query(Source).filter(
        Source.id == source_id
    ).first()

    if source is None:
        raise ValueError("Website source not found.")

    if not source.is_active:
        raise ValueError(
            "Cannot schedule an inactive website source."
        )

    existing_schedule = (
        db.query(CrawlSchedule)
        .filter(CrawlSchedule.source_id == source_id)
        .first()
    )

    if existing_schedule is not None:
        raise ValueError(
            "A schedule already exists for this website."
        )

    now = datetime.now(timezone.utc)

    schedule = CrawlSchedule(
        source_id=source_id,
        interval_minutes=interval_minutes,
        mode=mode,
        is_active=True,
        next_run_at=now + timedelta(minutes=interval_minutes),
    )

    try:
        db.add(schedule)
        db.commit()
        db.refresh(schedule)
        return schedule
    except Exception:
        db.rollback()
        raise


def update_schedule(
    db: Session,
    schedule_id: int,
    interval_minutes: int = None,
    mode: str = None,
) -> CrawlSchedule:
    """Update an existing recurring schedule."""

    schedule = (
        db.query(CrawlSchedule)
        .filter(CrawlSchedule.id == schedule_id)
        .first()
    )

    if schedule is None:
        raise ValueError("Schedule not found.")

    if interval_minutes is not None:
        if interval_minutes <= 0:
            raise ValueError(
                "Interval must be greater than zero."
            )

        schedule.interval_minutes = interval_minutes
        schedule.next_run_at = (
            datetime.now(timezone.utc)
            + timedelta(minutes=interval_minutes)
        )

    if mode is not None:
        if mode not in ("static", "dynamic"):
            raise ValueError(
                "Invalid crawling mode. Choose 'static' or 'dynamic'."
            )

        schedule.mode = mode

    db.commit()
    db.refresh(schedule)

    return schedule


def pause_schedule(
    db: Session,
    schedule_id: int,
) -> CrawlSchedule:
    """Pause a recurring schedule."""

    schedule = (
        db.query(CrawlSchedule)
        .filter(CrawlSchedule.id == schedule_id)
        .first()
    )

    if schedule is None:
        raise ValueError("Schedule not found.")

    schedule.is_active = False

    db.commit()
    db.refresh(schedule)

    return schedule


def resume_schedule(
    db: Session,
    schedule_id: int,
) -> CrawlSchedule:
    """Resume a paused schedule."""

    schedule = (
        db.query(CrawlSchedule)
        .filter(CrawlSchedule.id == schedule_id)
        .first()
    )

    if schedule is None:
        raise ValueError("Schedule not found.")

    source = (
        db.query(Source)
        .filter(Source.id == schedule.source_id)
        .first()
    )

    if source is None or not source.is_active:
        raise ValueError(
            "Cannot resume: website source is missing or inactive."
        )

    schedule.is_active = True
    schedule.next_run_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=schedule.interval_minutes)
    )

    db.commit()
    db.refresh(schedule)

    return schedule


def delete_schedule(
    db: Session,
    schedule_id: int,
) -> dict:
    """Delete a recurring schedule."""

    schedule = (
        db.query(CrawlSchedule)
        .filter(CrawlSchedule.id == schedule_id)
        .first()
    )

    if schedule is None:
        raise ValueError("Schedule not found.")

    db.delete(schedule)
    db.commit()

    return {
        "message": "Schedule deleted successfully.",
        "schedule_id": schedule_id,
    }


def get_due_schedules(
    db: Session,
    current_time: datetime = None,
) -> list:
    """Find active schedules whose next run time has arrived."""

    if current_time is None:
        current_time = datetime.now(timezone.utc)

    return (
        db.query(CrawlSchedule)
        .join(Source, CrawlSchedule.source_id == Source.id)
        .filter(
            CrawlSchedule.is_active.is_(True),
            Source.is_active.is_(True),
            CrawlSchedule.next_run_at.isnot(None),
            CrawlSchedule.next_run_at <= current_time,
        )
        .order_by(CrawlSchedule.next_run_at.asc())
        .all()
    )


def process_due_schedules(
    db: Session,
    current_time: datetime = None,
) -> list:
    """Submit due schedules to Celery."""

    if current_time is None:
        current_time = datetime.now(timezone.utc)

    due_schedules = get_due_schedules(db, current_time)

    submitted_jobs = []

    for schedule in due_schedules:
        try:
            task = crawl_source_task.delay(
                schedule.source_id,
                schedule.mode,
            )

            schedule.last_run_at = current_time
            schedule.next_run_at = (
                current_time
                + timedelta(minutes=schedule.interval_minutes)
            )

            submitted_jobs.append({
                "schedule_id": schedule.id,
                "source_id": schedule.source_id,
                "task_id": task.id,
                "status": "queued",
            })

        except Exception:
            db.rollback()
            raise

    if submitted_jobs:
        db.commit()

    return submitted_jobs


def check_due_schedules() -> list:
    """Open a database session and process due schedules."""

    db = SessionLocal()

    try:
        return process_due_schedules(db)
    finally:
        db.close()
