
"""
Periodic scheduler runner for DataHarvest.

Celery Beat triggers this task at regular intervals.
The task checks PostgreSQL for due crawling schedules.
"""

from app.scheduler.celery_app import celery_app


@celery_app.task(
    name="dataharvest.check_due_schedules"
)
def scheduled_schedule_check():
    """
    Check and submit all due crawling schedules.
    """

    # Import inside the function to avoid circular imports.
    from app.scheduler.schedule_manager import check_due_schedules

    return check_due_schedules()
