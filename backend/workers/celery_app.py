from celery import Celery
import os

from core.config import get_settings

redis_url = get_settings().redis_url or os.getenv("REDIS_URL", "redis://redis:6379/0")

celery_app = Celery(
    "docusentinel_worker",
    broker=redis_url,
    backend=redis_url,
    include=["workers.ingestion"],
)
celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_track_started=True,
    broker_transport_options={"visibility_timeout": 3600},
    result_expires=86400,
    broker_connection_retry_on_startup=True,
)
