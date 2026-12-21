"""Background auto-refresh: runs saved searches periodically and alerts on
strong new matches. Disabled unless REFRESH_HOURS > 0 in .env.

This is a *research* loop only - it never applies to anything on your behalf;
it just finds new jobs and (optionally) notifies you.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Dict, List

from app.agents.job_search_agent import DEFAULT_SOURCES
from app.alerts import AlertSender
from app.models import JobPosting, SearchRequest

logger = logging.getLogger(__name__)


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _request_from_saved(saved: Dict[str, object]) -> SearchRequest:
    work_types = list(saved.get("work_types") or [])  # type: ignore[arg-type]
    if not work_types and saved.get("remote_only"):
        work_types = ["remote"]
    return SearchRequest(
        keywords=str(saved.get("keywords") or ""),
        location=str(saved.get("location") or ""),
        country=str(saved.get("country") or ""),
        work_types=work_types,  # type: ignore[arg-type]
        fan_out=bool(saved.get("fan_out", True)),
        sources=list(saved.get("sources") or []) or DEFAULT_SOURCES,  # type: ignore[arg-type]
        limit=40,
    )


async def run_scheduled_refresh(runtime) -> Dict[str, object]:
    """Run all saved searches (or a sensible default) and alert on new
    high-scoring jobs. Returns a summary dict."""
    rt = runtime
    db = rt.db
    threshold = rt.settings.ALERT_SCORE_THRESHOLD

    saved = db.list_saved_searches()
    if saved:
        requests = [_request_from_saved(entry) for entry in saved]
    else:
        requests = [
            SearchRequest(keywords="Java Spring Boot Microservices", sources=DEFAULT_SOURCES)
        ]

    last_refresh = db.get_setting("last_refresh_at", "")
    seen_before: set = set()
    if last_refresh:
        for job in db.list_jobs(1000):
            seen_before.add(job.id)

    all_jobs: List[JobPosting] = []
    for request in requests:
        try:
            all_jobs.extend(await rt.search_agent.search(request, rt.profile))
        except Exception as exc:
            logger.warning("Scheduled search failed for %s: %s", request.keywords, exc)

    # New = not present before this run.
    new_jobs = [job for job in all_jobs if job.id not in seen_before]
    new_high = [
        job for job in new_jobs if (job.quick_score or 0) >= threshold
    ]
    new_high.sort(key=lambda job: (job.quick_score or 0), reverse=True)

    summary = {
        "ran_at": _utcnow_iso(),
        "searches": len(requests),
        "jobs_found": len(all_jobs),
        "new_jobs": len(new_jobs),
        "new_high_scoring": len(new_high),
        "alert_threshold": threshold,
    }
    db.set_setting("last_refresh_at", summary["ran_at"])  # type: ignore[arg-type]
    rt.audit.log("scheduled_refresh", **summary)

    if new_high:
        lines = [
            f"{index}. {job.title} @ {job.company} "
            f"(score {job.quick_score}) - {job.url}"
            for index, job in enumerate(new_high[:10], start=1)
        ]
        body = (
            f"{len(new_high)} new job(s) scored >= {threshold} in the latest refresh:\n\n"
            + "\n".join(lines)
            + "\n\nReview them in the portal - nothing was applied on your behalf."
        )
        sender = AlertSender(rt.settings)
        await sender.send("Job Portal: new strong matches", body)
        summary["alerted"] = True

    return summary
