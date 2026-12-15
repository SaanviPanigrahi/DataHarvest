
from fastapi import APIRouter, HTTPException, status

from app.schemas.source_schema import SourceCreate
from app.crawler.crawler_service import crawl_page
from app.db.database import SessionLocal
from app.processing.snapshot_service import save_snapshot
from app.processing.data_quality import validate_data
from app.processing.data_enrichment import enrich_extracted_data
from app.processing.deduplication import remove_duplicate_records

router = APIRouter(
    prefix="/sources",
    tags=["Sources"],
)

# Temporary source storage until PostgreSQL source integration.
sources = []
next_source_id = 1


@router.post("/", status_code=status.HTTP_201_CREATED)
def register_source(source: SourceCreate):
    global next_source_id

    for existing_source in sources:
        if existing_source["name"].lower() == source.name.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A source with this name already exists.",
            )

    new_source = {
        "id": next_source_id,
        **source.model_dump(mode="json"),
        "is_active": True,
    }

    sources.append(new_source)
    next_source_id += 1

    return {
        "message": "Website source registered successfully.",
        "source": new_source,
    }


@router.get("/")
def list_sources():
    return {
        "total": len(sources),
        "sources": sources,
    }


@router.post("/{source_id}/crawl")
def crawl_registered_source(source_id: int):
    source = next(
        (item for item in sources if item["id"] == source_id),
        None,
    )

    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website source not found.",
        )

    if not source["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This website source is inactive.",
        )

    try:
        extracted_data = crawl_page(
            source["base_url"],
            source["extraction_rules"],
        )

    except PermissionError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(error),
        ) from error

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    # Step 1: Clean and enrich extracted data.
    enriched_data = enrich_extracted_data(extracted_data)

    # Step 2: Detect duplicate links.
    link_deduplication = remove_duplicate_records(
        enriched_data.get("links", []),
        unique_fields=["url"],
    )

    # Use the unique links in the final extracted data.
    enriched_data["links"] = link_deduplication["unique_records"]

    deduplication_report = {
        "total_links": link_deduplication["total_records"],
        "unique_links": link_deduplication["unique_count"],
        "duplicate_links_removed": link_deduplication["duplicate_count"],
    }

    # Step 3: Validate enriched and deduplicated data.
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

    # Step 4: Save processed data as a PostgreSQL snapshot.
    db = SessionLocal()

    try:
        snapshot_result = save_snapshot(
            db=db,
            source_url=source["base_url"],
            extracted_data=enriched_data,
        )

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save crawl snapshot.",
        ) from error

    finally:
        db.close()

    return {
        "message": "Website crawled successfully.",
        "source_id": source_id,
        "source_name": source["name"],
        "data": enriched_data,
        "data_quality": quality_report,
        "deduplication": deduplication_report,
        "snapshot": snapshot_result,
    }
