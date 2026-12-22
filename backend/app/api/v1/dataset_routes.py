
import csv
import io
import json

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.security import verify_api_key
from app.core.rate_limiter import limiter
from app.db.database import get_db
from app.models.crawl_snapshot import CrawlSnapshot
from app.schemas.dataset_schema import DatasetResponse


router = APIRouter(
    prefix="/datasets",
    tags=["Dataset Delivery"],
    dependencies=[Depends(verify_api_key)],
)


# Helper: Retrieve datasets with optional URL filtering.
def get_filtered_datasets(
    db: Session,
    source_url: str | None = None,
):
    query = db.query(CrawlSnapshot)

    if source_url:
        query = query.filter(
            CrawlSnapshot.source_url.ilike(f"%{source_url}%")
        )

    return (
        query
        .order_by(
            CrawlSnapshot.crawled_at.desc(),
            CrawlSnapshot.id.desc(),
        )
        .all()
    )


# 1. Retrieve saved datasets with pagination and URL filtering.
@router.get(
    "/",
    response_model=list[DatasetResponse],
)
@limiter.limit("10/minute")
def get_all_datasets(
    request: Request,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    source_url: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(CrawlSnapshot)

    if source_url:
        query = query.filter(
            CrawlSnapshot.source_url.ilike(f"%{source_url}%")
        )

    return (
        query
        .order_by(
            CrawlSnapshot.crawled_at.desc(),
            CrawlSnapshot.id.desc(),
        )
        .offset(skip)
        .limit(limit)
        .all()
    )


# 2. Export saved datasets as JSON.
@router.get("/export/json")
@limiter.limit("10/minute")
def export_datasets_json(
    request: Request,
    source_url: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    datasets = get_filtered_datasets(db, source_url)

    data = [
        DatasetResponse.model_validate(dataset).model_dump(mode="json")
        for dataset in datasets
    ]

    json_content = json.dumps(data, indent=4)

    return StreamingResponse(
        io.BytesIO(json_content.encode("utf-8")),
        media_type="application/json",
        headers={
            "Content-Disposition": (
                'attachment; filename="dataharvest_datasets.json"'
            )
        },
    )


# 3. Export saved datasets as CSV.
@router.get("/export/csv")
@limiter.limit("10/minute")
def export_datasets_csv(
    request: Request,
    source_url: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    datasets = get_filtered_datasets(db, source_url)

    output = io.StringIO()

    fieldnames = [
        "id",
        "source_url",
        "extracted_data",
        "fingerprint",
        "crawled_at",
    ]

    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames,
    )

    writer.writeheader()

    for dataset in datasets:
        writer.writerow({
            "id": dataset.id,
            "source_url": dataset.source_url,
            "extracted_data": json.dumps(dataset.extracted_data),
            "fingerprint": dataset.fingerprint,
            "crawled_at": dataset.crawled_at.isoformat(),
        })

    csv_content = output.getvalue()

    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                'attachment; filename="dataharvest_datasets.csv"'
            )
        },
    )


# 4. Retrieve one dataset using its snapshot ID.
@router.get(
    "/{snapshot_id}",
    response_model=DatasetResponse,
)
@limiter.limit("10/minute")
def get_dataset(
    request: Request,
    snapshot_id: int,
    db: Session = Depends(get_db),
):
    dataset = (
        db.query(CrawlSnapshot)
        .filter(CrawlSnapshot.id == snapshot_id)
        .first()
    )

    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found.",
        )

    return dataset
