
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import verify_api_key
from app.core.rate_limiter import limiter
from app.schemas.source_schema import SourceCreate, SourceUpdate
from app.crawler.crawler_service import crawl_page
from app.db.database import SessionLocal
from app.models.source import Source
from app.processing.snapshot_service import save_snapshot
from app.processing.data_quality import validate_data
from app.processing.data_enrichment import enrich_extracted_data
from app.processing.deduplication import remove_duplicate_records


# Create the Sources router and protect all its endpoints.
router = APIRouter(
    prefix="/sources",
    tags=["Sources"],
    dependencies=[Depends(verify_api_key)],
)


# 1. Register a new website source.
@router.post("/", status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def register_source(request: Request, source: SourceCreate):
    db: Session = SessionLocal()

    try:
        existing_source = (
            db.query(Source)
            .filter(Source.name.ilike(source.name.strip()))
            .first()
        )

        if existing_source:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A source with this name already exists.",
            )

        new_source = Source(
            name=source.name,
            base_url=str(source.base_url),
            description=source.description,
            extraction_rules=source.extraction_rules,
            is_active=True,
        )

        db.add(new_source)
        db.commit()
        db.refresh(new_source)

        return {
            "message": "Website source registered successfully.",
            "source": {
                "id": new_source.id,
                "name": new_source.name,
                "base_url": new_source.base_url,
                "description": new_source.description,
                "extraction_rules": new_source.extraction_rules,
                "is_active": new_source.is_active,
            },
        }

    except HTTPException:
        raise

    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A source with this name already exists.",
        ) from error

    finally:
        db.close()


# 2. List all registered website sources.
@router.get("/")
@limiter.limit("10/minute")
def list_sources(request: Request):
    db: Session = SessionLocal()

    try:
        saved_sources = (
            db.query(Source)
            .order_by(Source.id.asc())
            .all()
        )

        return {
            "total": len(saved_sources),
            "sources": [
                {
                    "id": item.id,
                    "name": item.name,
                    "base_url": item.base_url,
                    "description": item.description,
                    "extraction_rules": item.extraction_rules,
                    "is_active": item.is_active,
                }
                for item in saved_sources
            ],
        }

    finally:
        db.close()


# 3. Get one registered source using its ID.
@router.get("/{source_id}")
@limiter.limit("10/minute")
def get_source(request: Request, source_id: int):
    db: Session = SessionLocal()

    try:
        source = db.query(Source).filter(
            Source.id == source_id
        ).first()

        if source is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Website source not found.",
            )

        return {
            "source": {
                "id": source.id,
                "name": source.name,
                "base_url": source.base_url,
                "description": source.description,
                "extraction_rules": source.extraction_rules,
                "is_active": source.is_active,
            }
        }

    finally:
        db.close()


# 4. Update an existing website source.
@router.put("/{source_id}")
@limiter.limit("10/minute")
def update_source(
    request: Request,
    source_id: int,
    source_data: SourceUpdate,
):
    db: Session = SessionLocal()

    try:
        source = db.query(Source).filter(
            Source.id == source_id
        ).first()

        if source is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Website source not found.",
            )

        update_data = source_data.model_dump(
            exclude_unset=True
        )

        if update_data.get("name") is not None:
            existing_source = (
                db.query(Source)
                .filter(
                    Source.name.ilike(update_data["name"]),
                    Source.id != source_id,
                )
                .first()
            )

            if existing_source:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A source with this name already exists.",
                )

        for field, value in update_data.items():
            if value is None:
                continue

            if field == "base_url":
                value = str(value)

            setattr(source, field, value)

        db.commit()
        db.refresh(source)

        return {
            "message": "Website source updated successfully.",
            "source": {
                "id": source.id,
                "name": source.name,
                "base_url": source.base_url,
                "description": source.description,
                "extraction_rules": source.extraction_rules,
                "is_active": source.is_active,
            },
        }

    except HTTPException:
        raise

    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A source with this name already exists.",
        ) from error

    finally:
        db.close()


# 5. Activate a registered website source.
@router.patch("/{source_id}/activate")
@limiter.limit("10/minute")
def activate_source(request: Request, source_id: int):
    db: Session = SessionLocal()

    try:
        source = db.query(Source).filter(
            Source.id == source_id
        ).first()

        if source is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Website source not found.",
            )

        if source.is_active:
            return {
                "message": "Website source is already active.",
                "source_id": source.id,
                "is_active": True,
            }

        source.is_active = True

        db.commit()
        db.refresh(source)

        return {
            "message": "Website source activated successfully.",
            "source_id": source.id,
            "is_active": source.is_active,
        }

    finally:
        db.close()


# 6. Deactivate a registered website source.
@router.patch("/{source_id}/deactivate")
@limiter.limit("10/minute")
def deactivate_source(request: Request, source_id: int):
    db: Session = SessionLocal()

    try:
        source = db.query(Source).filter(
            Source.id == source_id
        ).first()

        if source is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Website source not found.",
            )

        if not source.is_active:
            return {
                "message": "Website source is already inactive.",
                "source_id": source.id,
                "is_active": False,
            }

        source.is_active = False

        db.commit()
        db.refresh(source)

        return {
            "message": "Website source deactivated successfully.",
            "source_id": source.id,
            "is_active": source.is_active,
        }

    finally:
        db.close()


# 7. Delete a registered website source.
@router.delete("/{source_id}")
@limiter.limit("10/minute")
def delete_source(request: Request, source_id: int):
    db: Session = SessionLocal()

    try:
        source = db.query(Source).filter(
            Source.id == source_id
        ).first()

        if source is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Website source not found.",
            )

        db.delete(source)
        db.commit()

        return {
            "message": "Website source deleted successfully.",
            "source_id": source_id,
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# 8. Crawl a registered website source.
@router.post("/{source_id}/crawl")
@limiter.limit("10/minute")
def crawl_registered_source(
    request: Request,
    source_id: int,
    mode: str = "static",
):
    # Validate the requested crawling mode.
    if mode not in ("static", "dynamic"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid crawling mode. Choose 'static' or 'dynamic'.",
        )

    db: Session = SessionLocal()

    try:
        source = db.query(Source).filter(
            Source.id == source_id
        ).first()

        if source is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Website source not found.",
            )

        if not source.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This website source is inactive.",
            )

        source_url = source.base_url
        source_name = source.name
        extraction_rules = source.extraction_rules

    finally:
        db.close()

    # Select static or dynamic crawling.
    try:
        if mode == "static":
            extracted_data = crawl_page(
                source_url,
                extraction_rules,
            )
        else:
            extracted_data = crawl_page(
                source_url,
                extraction_rules,
                mode="dynamic",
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

    # Step 1: Enrich extracted data.
    enriched_data = enrich_extracted_data(extracted_data)

    # Step 2: Detect duplicate links.
    link_deduplication = remove_duplicate_records(
        enriched_data.get("links", []),
        unique_fields=["url"],
    )

    enriched_data["links"] = link_deduplication["unique_records"]

    deduplication_report = {
        "total_links": link_deduplication["total_records"],
        "unique_links": link_deduplication["unique_count"],
        "duplicate_links_removed": link_deduplication["duplicate_count"],
    }

    # Step 3: Validate processed data.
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

    # Step 4: Save processed data as a snapshot.
    snapshot_db: Session = SessionLocal()

    try:
        snapshot_result = save_snapshot(
            db=snapshot_db,
            source_url=source_url,
            extracted_data=enriched_data,
        )

    except Exception as error:
        snapshot_db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save crawl snapshot.",
        ) from error

    finally:
        snapshot_db.close()

    return {
        "message": "Website crawled successfully.",
        "source_id": source_id,
        "source_name": source_name,
        "crawling_mode": mode,
        "data": enriched_data,
        "data_quality": quality_report,
        "deduplication": deduplication_report,
        "snapshot": snapshot_result,
    }
