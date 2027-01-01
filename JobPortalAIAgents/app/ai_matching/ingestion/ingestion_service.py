
"""
Unified public job ingestion service.

Uses the unified provider registry and stores public jobs
in PostgreSQL.

AI_SEARCH remains separate from this ingestion workflow.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Source, Job, IngestionRun
from app.job_platform.deduplication import assign_group

from app.job_platform.providers import (
    EXTENDED,
    fetch_provider,
    get_provider_codes,
    get_provider_definition,
    get_provider_status,
)

from app.config import settings


log = logging.getLogger(__name__)


def utc_now():
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


async def ingest(
    source_code=None,
    keyword=None,
    country=None,
    pages=None,
    task_id=None,
    raise_transient=False,
):
    """
    Ingest jobs from enabled and ready providers.

    Provider must:
    - Exist in the unified registry.
    - Be enabled in the PostgreSQL Source table.
    - Have the required configuration.
    """

    cfg = settings()

    result = []
    skipped = []

    supported_providers = get_provider_codes()

    configured_max_pages = (
        pages
        if pages is not None
        else cfg.INGESTION_MAX_PAGES
    )

    max_pages = max(
        1,
        min(int(configured_max_pages), 10),
    )

    search_keyword = (
        keyword or cfg.INGESTION_KEYWORD
    )

    search_country = (
        country
        or cfg.INGESTION_COUNTRY_CODE
        or "us"
    )

    with SessionLocal() as db:

        # -------------------------------------------------
        # LOAD ENABLED DATABASE SOURCES
        # -------------------------------------------------

        sources = list(
            db.scalars(
                select(Source).where(
                    Source.enabled.is_(True)
                )
            )
        )

        if source_code:

            requested_code = source_code.strip().upper()

            sources = [
                source
                for source in sources
                if source.code.strip().upper()
                == requested_code
            ]

        # -------------------------------------------------
        # PROCESS PROVIDERS
        # -------------------------------------------------

        for source in sources:

            provider_code = source.code.strip().upper()

            # Check provider registration.
            if provider_code not in supported_providers:

                message = "Provider is not registered"

                log.warning(
                    "Skipping %s: %s",
                    provider_code,
                    message,
                )

                skipped.append({
                    "source": provider_code,
                    "status": "UNSUPPORTED",
                    "reason": message,
                })

                continue

            provider = get_provider_definition(
                provider_code
            )

            if provider is None:

                skipped.append({
                    "source": provider_code,
                    "status": "UNSUPPORTED",
                    "reason": "Provider definition not found",
                })

                continue

            # Check credentials and configuration.
            readiness = get_provider_status(
                provider_code
            )

            if not readiness or not readiness["ready"]:

                status = (
                    readiness["status"]
                    if readiness
                    else "UNSUPPORTED"
                )

                missing = (
                    readiness["missing_configuration"]
                    if readiness
                    else []
                )

                reason = (
                    ", ".join(missing)
                    if missing
                    else status
                )

                log.warning(
                    "Skipping provider %s: status=%s reason=%s",
                    provider_code,
                    status,
                    reason,
                )

                skipped.append({
                    "source": provider_code,
                    "status": status,
                    "reason": reason,
                    "missing_configuration": missing,
                })

                continue

            counts = {
                "source": provider_code,
                "fetched": 0,
                "inserted": 0,
                "updated": 0,
                "failed": 0,
                "errors": [],
            }

            # -------------------------------------------------
            # CREATE INGESTION RUN
            # -------------------------------------------------

            run = IngestionRun(
                source_code=provider_code,
                task_id=task_id,
                status="RUNNING",
            )

            db.add(run)
            db.commit()

            # -------------------------------------------------
            # PAGINATION
            # -------------------------------------------------

            provider_max_pages = min(
                max_pages,
                provider.max_pages,
            )

            log.info(
                "Starting ingestion: provider=%s type=%s "
                "keyword=%s country=%s pages=%s",
                provider_code,
                provider.integration_type,
                search_keyword,
                search_country,
                provider_max_pages,
            )

            # -------------------------------------------------
            # FETCH AND STORE JOBS
            # -------------------------------------------------

            for page in range(
                1,
                provider_max_pages + 1,
            ):

                try:

                    jobs = await fetch_provider(
                        source_code=provider_code,
                        keyword=search_keyword,
                        country=search_country,
                        page=page,
                    )

                except Exception as e:

                    error_message = (
                        f"{type(e).__name__}: {str(e)[:160]}"
                    )

                    counts["errors"].append(
                        error_message
                    )

                    log.exception(
                        "Provider failed: %s page=%s",
                        provider_code,
                        page,
                    )

                    run.status = "FAILED"
                    run.error = error_message
                    run.completed_at = utc_now()

                    db.commit()

                    if raise_transient:
                        raise

                    break

                if not jobs:
                    log.info(
                        "No more jobs: provider=%s page=%s",
                        provider_code,
                        page,
                    )
                    break

                counts["fetched"] += len(jobs)

                # -------------------------------------------------
                # SAVE INDIVIDUAL JOBS
                # -------------------------------------------------

                for data in jobs:

                    external_id = "UNKNOWN"

                    try:

                        if not isinstance(data, dict):

                            raise ValueError(
                                "Provider returned an invalid job record"
                            )

                        external_id = data.get(
                            "external_id"
                        )

                        if not external_id:

                            counts["failed"] += 1

                            counts["errors"].append(
                                "Job skipped: missing external_id"
                            )

                            continue

                        with db.begin_nested():

                            old = db.scalar(
                                select(Job).where(
                                    Job.source_id == source.id,
                                    Job.external_id == external_id,
                                )
                            )

                            if old:

                                # Update existing job.
                                for key, value in data.items():

                                    if hasattr(old, key):
                                        setattr(
                                            old,
                                            key,
                                            value,
                                        )

                                old.last_seen_at = utc_now()
                                old.verification_status = "SEEN"

                                assign_group(db, old)

                                counts["updated"] += 1

                            else:

                                # Insert new job.
                                new_job = Job(
                                    source_id=source.id,
                                    **data,
                                    last_seen_at=utc_now(),
                                    verification_status="SEEN",
                                )

                                db.add(new_job)
                                db.flush()

                                assign_group(db, new_job)

                                counts["inserted"] += 1

                    except Exception as e:

                        counts["failed"] += 1

                        error_message = (
                            f"{external_id}: "
                            f"{type(e).__name__}: {str(e)[:120]}"
                        )

                        counts["errors"].append(
                            error_message
                        )

                        log.exception(
                            "Failed to save job from %s",
                            provider_code,
                        )

                db.commit()

            # -------------------------------------------------
            # COMPLETE INGESTION RUN
            # -------------------------------------------------

            if run.status != "FAILED":

                run.status = (
                    "COMPLETED"
                    if counts["failed"] == 0
                    else "PARTIAL"
                )

            run.fetched = counts["fetched"]
            run.inserted = counts["inserted"]
            run.updated = counts["updated"]
            run.failed = counts["failed"]

            run.completed_at = utc_now()

            db.commit()

            result.append(counts)

            log.info(
                "Ingestion completed: provider=%s "
                "fetched=%s inserted=%s updated=%s "
                "failed=%s status=%s",
                provider_code,
                counts["fetched"],
                counts["inserted"],
                counts["updated"],
                counts["failed"],
                run.status,
            )

    return {
        "sources": result,
        "skipped": skipped,
    }

