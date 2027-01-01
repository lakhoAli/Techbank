
"""
Unified Celery task queue for TechBank Global.

Responsibilities:
1. Ingest jobs from external job sources.
2. Retry transient ingestion failures.
3. Expire stale job postings.
4. Capture V5 daily intelligence.

The APScheduler enqueues tasks.
Celery workers execute tasks.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

import httpx
from celery import Celery
from sqlalchemy import update

from .config import settings
from .database import SessionLocal
from .models import Job
from .ingestion import ingest
from .v5_intelligence import capture

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

cfg = settings()

logger = logging.getLogger(__name__)

celery_app = Celery(
    "global_job_tracker",
    broker=cfg.REDIS_URL,
    backend=cfg.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    broker_connection_retry_on_startup=True,
)


# ---------------------------------------------------------
# 1. External job-source ingestion
# ---------------------------------------------------------

@celery_app.task(
    bind=True,
    max_retries=3,
    name="jobs.ingest_source",
)
def ingest_source_task(
    self,
    source_code: str,
    keyword: str | None = None,
    country: str | None = None,
):
    """
    Ingest jobs from an external source.

    Retries only transient network and server errors.
    """

    try:
        return asyncio.run(
            ingest(
                source_code=source_code,
                keyword=keyword,
                country=country,
                task_id=self.request.id,
                raise_transient=True,
            )
        )

    except Exception as exc:

        # Retry temporary network/server errors only.
        should_retry = isinstance(
            exc,
            (
                httpx.TimeoutException,
                httpx.NetworkError,
            ),
        )

        if isinstance(exc, httpx.HTTPStatusError):
            should_retry = exc.response.status_code in (
                408,
                429,
                500,
                502,
                503,
                504,
            )

        if should_retry:
            countdown = min(
                900,
                30 * (2 ** self.request.retries),
            )

            logger.warning(
                "Transient ingestion failure for %s. "
                "Retrying in %s seconds: %s",
                source_code,
                countdown,
                exc,
            )

            raise self.retry(
                exc=exc,
                countdown=countdown,
            )

        logger.exception(
            "Permanent ingestion failure for source %s",
            source_code,
        )

        raise


# ---------------------------------------------------------
# 2. Expire stale jobs
# ---------------------------------------------------------

@celery_app.task(
    name="jobs.expire_stale",
)
def expire_stale_jobs():
    """
    Expire active jobs that have not been seen recently.

    Jobs without last_seen_at are not expired because
    they may be manually maintained.
    """

    now = datetime.now(timezone.utc)

    cutoff = now - timedelta(
        days=cfg.JOB_STALE_DAYS
    )

    with SessionLocal() as db:

        statement = (
            update(Job)
            .where(
                Job.status == "ACTIVE",
                Job.last_seen_at.is_not(None),
                Job.last_seen_at < cutoff,
            )
            .values(
                status="EXPIRED",
                verification_status="STALE",
            )
        )

        result = db.execute(statement)

        db.commit()

        expired_count = result.rowcount

        logger.info(
            "Expired %s stale job postings",
            expired_count,
        )

        return {
            "expired": expired_count,
            "cutoff": cutoff.isoformat(),
        }


# ---------------------------------------------------------
# 3. V5 daily intelligence
# ---------------------------------------------------------

@celery_app.task(
    bind=True,
    max_retries=2,
    name="app.v5.capture_daily_intelligence",
)
def capture_daily_intelligence(self):
    """
    Capture daily V5 intelligence.

    The actual processing is handled by
    app.v5_intelligence.capture().
    """

    try:

        with SessionLocal() as db:
            result = capture(db)

        logger.info(
            "V5 daily intelligence capture completed"
        )

        return result

    except Exception as exc:

        countdown = 60 * (
            2 ** self.request.retries
        )

        logger.exception(
            "V5 daily intelligence capture failed"
        )

        raise self.retry(
            exc=exc,
            countdown=countdown,
        )
