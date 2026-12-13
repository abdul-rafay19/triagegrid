"""Celery application and the triage task."""
import socket
import threading

from celery import Celery

from . import settings
from .pipeline import SyncPipeline

celery = Celery("triagegrid", broker=settings.REDIS_URL, backend=settings.REDIS_URL)
celery.conf.update(
    task_acks_late=True,              # acknowledge only after the task finishes
    task_reject_on_worker_lost=True,  # re-queue if the pool process dies
    worker_prefetch_multiplier=1,     # do not let one worker hoard jobs
    task_track_started=True,
    result_expires=settings.RESULT_TTL,
    # If a whole container is killed, its unacknowledged job is restored by
    # another worker after VISIBILITY_TIMEOUT. The default is one hour.
    broker_transport_options={
        "visibility_timeout": settings.VISIBILITY_TIMEOUT,
        "unacked_restore_interval": 5,
        "unacked_restore_throttle": 1,
    },
    broker_connection_retry_on_startup=True,
    worker_send_task_events=True,     # for Flower
    task_send_sent_event=True,
)

# One pipeline per thread, so --pool=threads also works.
_local = threading.local()


@celery.task(bind=True, name="triage", max_retries=2)
def triage_task(self, symptoms: str, age=None, gender=None):
    # Idempotency: a redelivered job that already succeeded is not run again.
    meta = self.backend.get_task_meta(self.request.id, cache=False)
    if meta.get("status") == "SUCCESS":
        return meta["result"]

    if not hasattr(_local, "pipeline"):
        _local.pipeline = SyncPipeline()
    try:
        result = _local.pipeline.run(symptoms=symptoms, age=age, gender=gender)
    except Exception as exc:  # all three models failed, or an unexpected error
        raise self.retry(exc=exc, countdown=2 ** (self.request.retries + 1))

    result["worker"] = socket.gethostname()
    result["retries"] = self.request.retries
    result["redelivered"] = bool((self.request.delivery_info or {}).get("redelivered"))
    return result
