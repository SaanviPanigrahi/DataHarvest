
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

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


router = APIRouter(
    prefix="/schedules",
    tags=["Crawl Schedules"],
)


@router.post(
    "/",
    response_model=ScheduleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_schedule(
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


@router.get(
    "/",
    response_model=list[ScheduleResponse],
)
def get_all_schedules(
    db: Session = Depends(get_db),
):
    return db.query(CrawlSchedule).order_by(
        CrawlSchedule.id.asc()
    ).all()


@router.get(
    "/{schedule_id}",
    response_model=ScheduleResponse,
)
def get_schedule(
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


@router.put(
    "/{schedule_id}",
    response_model=ScheduleResponse,
)
def update_existing_schedule(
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
            status_code=status.HTTP_404_NOT_FOUND
            if str(error) == "Schedule not found."
            else status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


@router.patch(
    "/{schedule_id}/pause",
    response_model=ScheduleResponse,
)
def pause_existing_schedule(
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


@router.patch(
    "/{schedule_id}/resume",
    response_model=ScheduleResponse,
)
def resume_existing_schedule(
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


@router.delete(
    "/{schedule_id}",
)
def delete_existing_schedule(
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
