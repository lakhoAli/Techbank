
"""
Unified background scheduler.

Responsibilities:
1. Refresh saved job searches and alert on strong new matches.
2. Enqueue external job-source ingestion through Celery.
3. Expire stale jobs periodically.
4. Trigger V5 daily intelligence capture at 02:15 UTC.

The scheduler never applies for jobs on behalf of users.

Configuration:
- REFRESH_HOURS > 0 enables saved-search refresh.
- SCHEDULER_ENABLED enables source ingestion and stale-job cleanup.
- V5 daily intelligence runs whenever the scheduler is started.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Dict, List

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models import JobPosting, SearchRequest, Source
from app.ai_matching.agents.job_search_agent import DEFAULT_SOURCES
from app.alerts import AlertSender
from app.tasks import ingest_source_task, expire_stale_jobs

# Unified provider registry.
from app.adapters import get_provider_codes

logger = logging.getLogger(__name__)

# One centralized scheduler instance.
scheduler = AsyncIOScheduler(timezone="UTC")


# ---------------------------------------------------------
# Saved-search refresh
# ---------------------------------------------------------

def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )


def _request_from_saved(
    saved: Dict[str, object],
) -> SearchRequest:

    work_types = list(saved.get("work_types") or [])

    if not work_types and saved.get("remote_only"):
        work_types = ["remote"]

    return SearchRequest(
        keywords=str(saved.get("keywords") or ""),
        location=str(saved.get("location") or ""),
        country=str(saved.get("country") or ""),
        work_types=work_types,
        fan_out=bool(saved.get("fan_out", True)),
        sources=list(saved.get("sources") or []) or DEFAULT_SOURCES,
        limit=40,
    )


async def run_scheduled_refresh(runtime) -> Dict[str, object]:
    """
    Run saved searches and notify users about new,
    high-scoring jobs.

    This function only researches jobs. It never applies.
    """

    rt = runtime
    db = rt.db
    threshold = rt.settings.ALERT_SCORE_THRESHOLD

    saved = db.list_saved_searches()

    if saved:
        requests = [
            _request_from_saved(entry)
            for entry in saved
        ]
    else:
        requests = [
            SearchRequest(
                keywords="Java Spring Boot Microservices",
                sources=DEFAULT_SOURCES,
            )
        ]

    last_refresh = db.get_setting("last_refresh_at", "")

    seen_before = set()

    if last_refresh:
        for job in db.list_jobs(1000):
            seen_before.add(job.id)

    all_jobs: List[JobPosting] = []

    for request in requests:
        try:
            results = await rt.search_agent.search(
                request,
                rt.profile,
            )
            all_jobs.extend(results)

        except Exception as exc:
            logger.warning(
                "Scheduled search failed for %s: %s",
                request.keywords,
                exc,
            )

    new_jobs = [
        job for job in all_jobs
        if job.id not in seen_before
    ]

    new_high = [
        job for job in new_jobs
        if (job.quick_score or 0) >= threshold
    ]

    new_high.sort(
        key=lambda job: job.quick_score or 0,
        reverse=True,
    )

    summary = {
        "ran_at": _utcnow_iso(),
        "searches": len(requests),
        "jobs_found": len(all_jobs),
        "new_jobs": len(new_jobs),
        "new_high_scoring": len(new_high),
        "alert_threshold": threshold,
    }

    db.set_setting(
        "last_refresh_at",
        summary["ran_at"],
    )

    rt.audit.log(
        "scheduled_refresh",
        **summary,
    )

    if new_high:
        lines = [
            (
                f"{index}. {job.title} @ {job.company} "
                f"(score {job.quick_score}) - {job.url}"
            )
            for index, job in enumerate(
                new_high[:10],
                start=1,
            )
        ]

        body = (
            f"{len(new_high)} new job(s) scored >= "
            f"{threshold} in the latest refresh:\n\n"
            + "\n".join(lines)
            + "\n\nReview them in the portal. "
            "Nothing was applied on your behalf."
        )

        sender = AlertSender(rt.settings)

        await sender.send(
            "Job Portal: new strong matches",
            body,
        )

        summary["alerted"] = True

    else:
        summary["alerted"] = False

    return summary


# ---------------------------------------------------------
# External job-source ingestion
# ---------------------------------------------------------

def enqueue_sources():
    """
    Find enabled sources and enqueue their ingestion tasks
    using Celery workers.

    Only providers registered in the unified registry
    are eligible for ingestion.
    """

    with SessionLocal() as db:
        codes = list(
            db.scalars(
                select(Source.code).where(
                    Source.enabled.is_(True)
                )
            )
        )

    queued = []

    # Single source of truth for supported providers.
    available_sources = get_provider_codes()

    for code in codes:

        provider_code = (code or "").strip().upper()

        if not provider_code:
            continue

        if provider_code not in available_sources:
            logger.warning(
                "Skipping unsupported job source: %s",
                provider_code,
            )
            continue

        try:
            task = ingest_source_task.delay(provider_code)

            queued.append({
                "source": provider_code,
                "task_id": task.id,
            })

            logger.info(
                "Queued ingestion for provider: %s (task: %s)",
                provider_code,
                task.id,
            )

        except Exception:
            logger.exception(
                "Failed to enqueue source: %s",
                provider_code,
            )

    logger.info(
        "Queued %s source-ingestion tasks",
        len(queued),
    )

    return queued


# ---------------------------------------------------------
# V5 daily intelligence
# ---------------------------------------------------------

def enqueue_v5_daily_intelligence():
    """
    Enqueue V5 daily intelligence capture through Celery.

    The actual intelligence processing runs in the worker,
    not inside the APScheduler process.
    """

    from celery import current_app

    try:
        task = current_app.send_task(
            "app.v5.capture_daily_intelligence"
        )

        logger.info(
            "V5 daily intelligence task queued: %s",
            task.id,
        )

        return task.id

    except Exception:
        logger.exception(
            "Failed to enqueue V5 daily intelligence task"
        )
        raise


def register_v5_schedule():
    """
    Register the V5 daily intelligence job at 02:15 UTC.
    """

    scheduler.add_job(
        enqueue_v5_daily_intelligence,
        trigger="cron",
        hour=2,
        minute=15,
        timezone="UTC",
        id="v5_daily_intelligence",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    logger.info(
        "V5 daily intelligence scheduled for 02:15 UTC"
    )


# ---------------------------------------------------------
# Scheduler lifecycle
# ---------------------------------------------------------

def start(runtime=None):
    """
    Start all enabled background jobs.

    runtime:
        Required to enable saved-search refresh.

    SCHEDULER_ENABLED:
        Enables source ingestion and stale-job cleanup.

    V5 daily intelligence:
        Registered whenever the scheduler starts.
    """

    cfg = settings()

    if scheduler.running:
        logger.info("Scheduler is already running")
        return

    # External source ingestion and stale-job cleanup.
    if cfg.SCHEDULER_ENABLED:

        if cfg.INGESTION_INTERVAL_MINUTES < 1:
            raise ValueError(
                "Scheduler interval must be positive"
            )

        scheduler.add_job(
            enqueue_sources,
            trigger="interval",
            minutes=cfg.INGESTION_INTERVAL_MINUTES,
            id="ingest",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            expire_stale_jobs.delay,
            trigger="interval",
            hours=24,
            id="expire",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        logger.info(
            "Source ingestion and stale-job cleanup configured"
        )

    # Saved-search refresh.
    if runtime is not None:

        refresh_hours = getattr(
            runtime.settings,
            "REFRESH_HOURS",
            0,
        )

        if refresh_hours > 0:
            scheduler.add_job(
                run_scheduled_refresh,
                trigger="interval",
                hours=refresh_hours,
                args=[runtime],
                id="saved_search_refresh",
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )

            logger.info(
                "Saved-search refresh enabled: every %s hours",
                refresh_hours,
            )

    # V5 daily intelligence.
    register_v5_schedule()

    scheduler.start()

    logger.info("Background scheduler started")


def stop():
    """Stop all scheduled background jobs."""

    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Background scheduler stopped")
