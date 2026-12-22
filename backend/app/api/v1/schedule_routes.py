
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.security import verify_api_key
from app.core.rate_limiter import limiter
from app.db.database import get_db
from app.models.crawl_schedule import CrawlSchedule
from app.schemas.schedule_schema import (
    ScheduleCreate,
    ScheduleUpdate,
    ScheduleResponse,
)
from app.scheduler.schedule_manager import (
    create_schedule,
    update_schedule,
    pause_schedule,
    resume_schedule,
    delete_schedule,
)


# Create the Crawl Schedules router and protect all endpoints.
router = APIRouter(
    prefix="/schedules",
    tags=["Crawl Schedules"],
    dependencies=[Depends(verify_api_key)],
)


# 1. Create a new crawl schedule.
@router.post(
    "/",
    response_model=ScheduleResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
def create_new_schedule(
    request: Request,
    schedule_data: ScheduleCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_schedule(
            db=db,
            source_id=schedule_data.source_id,
            interval_minutes=schedule_data.interval_minutes,
            mode=schedule_data.mode,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


# 2. Get all crawl schedules.
@router.get(
    "/",
    response_model=list[ScheduleResponse],
)
@limiter.limit("10/minute")
def get_all_schedules(
    request: Request,
    db: Session = Depends(get_db),
):
    return (
        db.query(CrawlSchedule)
        .order_by(CrawlSchedule.id.asc())
        .all()
    )


# 3. Get one crawl schedule using its ID.
@router.get(
    "/{schedule_id}",
    response_model=ScheduleResponse,
)
@limiter.limit("10/minute")
def get_schedule(
    request: Request,
    schedule_id: int,
    db: Session = Depends(get_db),
):
    schedule = (
        db.query(CrawlSchedule)
        .filter(CrawlSchedule.id == schedule_id)
        .first()
    )

    if schedule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found.",
        )

    return schedule


# 4. Update an existing crawl schedule.
@router.put(
    "/{schedule_id}",
    response_model=ScheduleResponse,
)
@limiter.limit("10/minute")
def update_existing_schedule(
    request: Request,
    schedule_id: int,
    schedule_data: ScheduleUpdate,
    db: Session = Depends(get_db),
):
    try:
        return update_schedule(
            db=db,
            schedule_id=schedule_id,
            interval_minutes=schedule_data.interval_minutes,
            mode=schedule_data.mode,
        )

    except ValueError as error:
        raise HTTPException(
            status=(
                status.HTTP_404_NOT_FOUND
                if str(error) == "Schedule not found."
                else status.HTTP_400_BAD_REQUEST
            ),
            detail=str(error),
        )


# 5. Pause an existing crawl schedule.
@router.patch(
    "/{schedule_id}/pause",
    response_model=ScheduleResponse,
)
@limiter.limit("10/minute")
def pause_existing_schedule(
    request: Request,
    schedule_id: int,
    db: Session = Depends(get_db),
):
    try:
        return pause_schedule(
            db=db,
            schedule_id=schedule_id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


# 6. Resume a paused crawl schedule.
@router.patch(
    "/{schedule_id}/resume",
    response_model=ScheduleResponse,
)
@limiter.limit("10/minute")
def resume_existing_schedule(
    request: Request,
    schedule_id: int,
    db: Session = Depends(get_db),
):
    try:
        return resume_schedule(
            db=db,
            schedule_id=schedule_id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


# 7. Delete an existing crawl schedule.
@router.delete(
    "/{schedule_id}",
)
@limiter.limit("10/minute")
def delete_existing_schedule(
    request: Request,
    schedule_id: int,
    db: Session = Depends(get_db),
):
    try:
        return delete_schedule(
            db=db,
            schedule_id=schedule_id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
