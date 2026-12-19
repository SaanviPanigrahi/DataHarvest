import os

from celery import Celery


# Redis acts as the message broker and result backend.
REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://127.0.0.1:6379/0",
)

celery_app = Celery(
    "dataharvest",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        "app.scheduler.tasks",
        "app.scheduler.runner",
    ],
)

celery_app.conf.update(
    broker_connection_retry_on_startup=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    result_expires=3600,
    broker_transport_options={
        "global_keyprefix": "dataharvest:",
    },
    result_backend_transport_options={
        "global_keyprefix": "dataharvest:",
    },
    broker_connection_timeout=10,
    beat_schedule={
        "check-due-crawl-schedules-every-minute": {
            "task": "dataharvest.check_due_schedules",
            "schedule": 60.0,
        },
    },
)