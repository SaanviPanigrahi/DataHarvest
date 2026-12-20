
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import verify_api_key
from app.db.database import get_db
from app.models.backfill_job import BackfillJob
from app.schemas.backfill_schema import (
    BackfillCreate,
    BackfillResponse,
)
from app.services.backfill_service import (
    create_backfill_job,
    execute_backfill_job,
)


# Protect all Backfill Management endpoints with API-key authentication.
router = APIRouter(
    prefix="/backfills",
    tags=["Backfill Management"],
    dependencies=[Depends(verify_api_key)],
)


@router.post(
    "/",
    response_model=BackfillResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_backfill(
    backfill_data: BackfillCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_backfill_job(
            db=db,
            source_id=backfill_data.source_id,
            start_date=backfill_data.start_date,
            end_date=backfill_data.end_date,
        )

    except ValueError as error:
        message = str(error)

        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
                if message == "Website source not found."
                else status.HTTP_400_BAD_REQUEST
            ),
            detail=message,
        )


@router.get(
    "/",
    response_model=list[BackfillResponse],
)
def get_all_backfill_jobs(
    db: Session = Depends(get_db),
):
    return (
        db.query(BackfillJob)
        .order_by(BackfillJob.id.asc())
        .all()
    )


@router.get(
    "/{job_id}",
    response_model=BackfillResponse,
)
def get_backfill_job(
    job_id: int,
    db: Session = Depends(get_db),
):
    job = (
        db.query(BackfillJob)
        .filter(BackfillJob.id == job_id)
        .first()
    )

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Backfill job not found.",
        )

    return job


@router.post(
    "/{job_id}/execute",
    response_model=BackfillResponse,
)
def execute_existing_backfill(
    job_id: int,
    db: Session = Depends(get_db),
):
    try:
        return execute_backfill_job(
            db=db,
            job_id=job_id,
        )

    except ValueError as error:
        message = str(error)

        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
                if message == "Backfill job not found."
                else status.HTTP_400_BAD_REQUEST
            ),
            detail=message,
        )
