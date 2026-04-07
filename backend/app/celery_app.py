from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "autopilot_ai",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
)

celery_app.conf.beat_schedule = {
    "run-due-workflows-every-minute": {
        "task": "app.tasks.scan_and_schedule_due_workflows",
        "schedule": crontab(minute="*"),
    }
}
