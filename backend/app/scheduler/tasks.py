
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.source import Source
from app.crawler.crawler_service import crawl_page
from app.processing.snapshot_service import save_snapshot
from app.processing.data_quality import validate_data
from app.processing.data_enrichment import enrich_extracted_data
from app.processing.deduplication import remove_duplicate_records

from app.scheduler.celery_app import celery_app
from app.scheduler.retry_policy import (
    MAX_RETRIES,
    RETRY_DELAY_SECONDS,
    should_retry,
)


@celery_app.task(
    name="dataharvest.crawl_source",
    bind=True,
    max_retries=MAX_RETRIES,
)
def crawl_source_task(self, source_id: int, mode: str = "static"):
    """
    Crawl a registered website in the background using Celery.
    """

    if mode not in ("static", "dynamic"):
        raise ValueError(
            "Invalid crawling mode. Choose 'static' or 'dynamic'."
        )

    db: Session = SessionLocal()

    try:
        # Step 1: Find the registered website source.
        source = (
            db.query(Source)
            .filter(Source.id == source_id)
            .first()
        )

        if source is None:
            raise ValueError("Website source not found.")

        if not source.is_active:
            raise ValueError("This website source is inactive.")

        source_url = source.base_url
        source_name = source.name
        extraction_rules = source.extraction_rules

        # Step 2: Crawl the website.
        extracted_data = crawl_page(
            source_url,
            extraction_rules,
            mode=mode,
        )

        # Step 3: Enrich the extracted information.
        enriched_data = enrich_extracted_data(extracted_data)

        # Step 4: Remove duplicate links.
        link_deduplication = remove_duplicate_records(
            enriched_data.get("links", []),
            unique_fields=["url"],
        )

        enriched_data["links"] = (
            link_deduplication["unique_records"]
        )

        deduplication_report = {
            "total_links": link_deduplication["total_records"],
            "unique_links": link_deduplication["unique_count"],
            "duplicate_links_removed": (
                link_deduplication["duplicate_count"]
            ),
        }

        # Step 5: Validate the extracted information.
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

        quality_report = validate_data(
            data=enriched_data,
            rules=quality_rules,
        )

        # Step 6: Save the crawl result in PostgreSQL.
        snapshot_result = save_snapshot(
            db=db,
            source_url=source_url,
            extracted_data=enriched_data,
        )

        return {
            "message": "Background crawl completed successfully.",
            "source_id": source_id,
            "source_name": source_name,
            "crawling_mode": mode,
            "data": enriched_data,
            "data_quality": quality_report,
            "deduplication": deduplication_report,
            "snapshot": snapshot_result,
        }

    except Exception as error:
        db.rollback()

        # Retry only known temporary failures.
        if should_retry(error):
            raise self.retry(
                exc=error,
                countdown=RETRY_DELAY_SECONDS,
                max_retries=MAX_RETRIES,
            )

        raise

    finally:
        db.close()
