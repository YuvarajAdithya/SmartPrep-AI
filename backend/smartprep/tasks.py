"""Separate queues; no code execution or AI generation enabled in Stage 1."""

from celery import Celery

from .config import Settings

settings = Settings.from_env()
celery = Celery("smartprep", broker=settings.redis_url, backend=settings.redis_url)
celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_default_queue="maintenance",
    task_track_started=True,
    task_soft_time_limit=20,
    task_time_limit=30,
    result_expires=3600,
    broker_connection_retry_on_startup=True,
    worker_prefetch_multiplier=1,
)


@celery.task(name="smartprep.maintenance.ping")
def ping():
    return {"status": "ok", "stage": 1}
