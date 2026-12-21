"""Arbeitnow public job board API - no credentials required.

The API returns the latest postings paginated by ``page``; we fetch a few
pages in parallel and filter client-side by keywords.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.models import JobPosting
from app.services.job_boards.base import JobBoardProvider, strip_html, tokenize_keywords

logger = logging.getLogger(__name__)


class ArbeitnowProvider(JobBoardProvider):
    """https://www.arbeitnow.com - free job board API (latest postings)."""

    name = "arbeitnow"
    display_name = "Arbeitnow"
    API_URL = "https://www.arbeitnow.com/api/job-board-api"
    PAGES = 3

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        pages = await asyncio.gather(
            *[self._fetch_page(page) for page in range(1, self.PAGES + 1)]
        )
        tokens = tokenize_keywords(keywords)
        location_token = (location or "").strip().lower()
        jobs: List[JobPosting] = []
        seen_slugs = set()
        for page in pages:
            for item in page.get("data", []) or []:
                slug = item.get("slug")
                if slug and slug in seen_slugs:
                    continue
                if slug:
                    seen_slugs.add(slug)
                if remote_only and not item.get("remote"):
                    continue
                title = (item.get("title") or "").strip()
                company = (item.get("company_name") or "").strip()
                if not title or not company:
                    continue
                description = strip_html(item.get("description") or "")
                tags = [str(tag) for tag in (item.get("tags") or [])]
                blob = " ".join([title, " ".join(tags), description]).lower()
                if tokens and not any(token in blob for token in tokens):
                    continue

                raw_location = item.get("location")
                if isinstance(raw_location, dict):
                    raw_location = ", ".join(str(v) for v in raw_location.values() if v)
                location_text = str(raw_location or "").strip() or "Not specified"
                if location_token and location_token not in location_text.lower():
                    continue

                created = item.get("created_at")
                posted = None
                if isinstance(created, (int, float)):
                    posted = datetime.fromtimestamp(created, tz=timezone.utc).strftime(
                        "%Y-%m-%d"
                    )

                url = item.get("url") or ""
                jobs.append(
                    JobPosting(
                        id=f"arbeitnow-{slug or len(jobs)}",
                        title=title,
                        company=company,
                        location=location_text,
                        remote=bool(item.get("remote")),
                        url=url,
                        apply_url=url,
                        salary="Not specified",
                        description=self.clean_description(item.get("description") or ""),
                        source="Arbeitnow",
                        posted_date=posted,
                    )
                )
                if len(jobs) >= limit:
                    return jobs
        return jobs

    async def _fetch_page(self, page: int) -> Dict[str, Any]:
        try:
            return await self._get_json(self.API_URL, {"page": page})
        except Exception as exc:
            logger.debug("Arbeitnow page %d unavailable: %s", page, exc)
            return {}
