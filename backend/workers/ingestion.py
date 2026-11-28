import logging

from celery import shared_task

from core.database import SessionLocal
from services.ingestion import process_version

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, queue="ingestion", autoretry_for=(ConnectionError,), retry_backoff=True)
def process_document_version(self, version_id: str, tenant_id: str):
    db = SessionLocal()
    try:
        return process_version(db, version_id, tenant_id, actor="worker")
    except Exception as exc:
        logger.exception("Ingestion task failed for %s", version_id)
        raise self.retry(exc=exc, countdown=min(300, 2 ** self.request.retries * 15))
    finally:
        db.close()
