
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.source import Source
from app.models.backfill_job import BackfillJob
from app.crawler.crawler_service import crawl_page
from app.processing.snapshot_service import save_snapshot
from app.processing.data_quality import validate_data
from app.processing.data_enrichment import enrich_extracted_data
from app.processing.deduplication import remove_duplicate_records


def create_backfill_job(
    db: Session,
    source_id: int,
    start_date: datetime,
    end_date: datetime,
) -> BackfillJob:
    """Create a new backfill job for a registered website."""

    if source_id <= 0:
        raise ValueError("Source ID must be a positive integer.")

    if end_date < start_date:
        raise ValueError(
            "End date must be greater than or equal to start date."
        )

    source = (
        db.query(Source)
        .filter(Source.id == source_id)
        .first()
    )

    if source is None:
        raise ValueError("Website source not found.")

    if not source.is_active:
        raise ValueError(
            "Cannot create a backfill job for an inactive website source."
        )

    job = BackfillJob(
        source_id=source_id,
        start_date=start_date,
        end_date=end_date,
        status="pending",
        total_runs=0,
        completed_runs=0,
        created_at=datetime.now(timezone.utc),
    )

    try:
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    except Exception:
        db.rollback()
        raise


def execute_backfill_job(
    db: Session,
    job_id: int,
) -> BackfillJob:
    """Execute one current re-crawl for a pending backfill job."""

    job = (
        db.query(BackfillJob)
        .filter(BackfillJob.id == job_id)
        .first()
    )

    if job is None:
        raise ValueError("Backfill job not found.")

    if job.status != "pending":
        raise ValueError(
            "Only pending backfill jobs can be executed."
        )

    source = (
        db.query(Source)
        .filter(Source.id == job.source_id)
        .first()
    )

    if source is None or not source.is_active:
        raise ValueError(
            "Website source is missing or inactive."
        )

    # Mark the job as running.
    job.status = "running"
    job.started_at = datetime.now(timezone.utc)
    job.error_message = None
    job.total_runs = 1
    job.completed_runs = 0

    db.commit()

    try:
        # Step 1: Crawl the website's current content.
        extracted_data = crawl_page(
            source.base_url,
            source.extraction_rules,
            mode="static",
        )

        # Step 2: Enrich the extracted information.
        enriched_data = enrich_extracted_data(extracted_data)

        # Step 3: Remove duplicate links.
        link_deduplication = remove_duplicate_records(
            enriched_data.get("links", []),
            unique_fields=["url"],
        )

        enriched_data["links"] = (
            link_deduplication["unique_records"]
        )

        # Step 4: Validate the processed information.
        quality_rules = {
            "title": {
                "required": True,
                "type": "str",
                "min_length": 1,
            },
            "url": {
                "required": True,
                "type": "url",
            },
            "headings": {
                "required": True,
                "type": "list",
            },
            "links": {
                "required": True,
                "type": "list",
            },
        }

        validate_data(
            data=enriched_data,
            rules=quality_rules,
        )

        # Step 5: Save the current crawl as a snapshot.
        save_snapshot(
            db=db,
            source_url=source.base_url,
            extracted_data=enriched_data,
        )

        # Step 6: Mark the job as completed.
        job.status = "completed"
        job.completed_runs = 1
        job.finished_at = datetime.now(timezone.utc)
        job.error_message = None

        db.commit()
        db.refresh(job)

        return job

    except Exception as error:
        # Roll back any unfinished database changes.
        db.rollback()

        # Record the failed execution.
        job = (
            db.query(BackfillJob)
            .filter(BackfillJob.id == job_id)
            .first()
        )

        if job is not None:
            job.status = "failed"
            job.finished_at = datetime.now(timezone.utc)
            job.error_message = str(error)[:2000]

            db.commit()
            db.refresh(job)

        return job
