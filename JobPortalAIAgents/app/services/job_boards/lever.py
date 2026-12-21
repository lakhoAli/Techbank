"""Public Lever job postings for selected companies (read-only)."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import List

from app.models import JobPosting
from app.services.job_boards.base import JobBoardProvider, tokenize_keywords

logger = logging.getLogger(__name__)


class LeverProvider(JobBoardProvider):
    """Company career pages hosted on Lever (public postings API)."""

    name = "lever"
    display_name = "Lever (company career pages)"
    API_URL_TEMPLATE = "https://api.lever.co/v0/postings/{company}?mode=json"
    DEFAULT_COMPANIES = [
        "brex",
        "plaid",
        "netflix",
        "spotify",
        "lyft",
        "twitch",
        "linear",
        "monzo",
        "doordash",
    ]

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        configured = [c.strip() for c in self.settings.LEVER_COMPANIES.split(",") if c.strip()]
        companies = configured or self.DEFAULT_COMPANIES
        tasks = [
            self._search_company(company, keywords, location, remote_only, limit)
            for company in companies
        ]
        batches = await asyncio.gather(*tasks, return_exceptions=True)
        jobs: List[JobPosting] = []
        for batch in batches:
            if isinstance(batch, BaseException):
                continue
            jobs.extend(batch)
        return jobs[:limit]

    async def _search_company(
        self, company_slug: str, keywords: str, location: str, remote_only: bool, limit: int
    ) -> List[JobPosting]:
        try:
            data = await self._get_json(self.API_URL_TEMPLATE.format(company=company_slug))
        except Exception as exc:
            logger.debug("Lever company '%s' unavailable: %s", company_slug, exc)
            return []
        if not isinstance(data, list):
            return []

        tokens = tokenize_keywords(keywords)
        location_token = (location or "").strip().lower()
        company = company_slug.replace("-", " ").replace("_", " ").title()
        jobs: List[JobPosting] = []
        for item in data:
            title = (item.get("text") or "").strip()
            if not title:
                continue
            categories = item.get("categories") or {}
            location_text = (categories.get("location") or "").strip() or "Not specified"
            description = item.get("descriptionPlain") or item.get("description") or ""
            if tokens and not any(t in f"{title} {description}".lower() for t in tokens):
                continue
            if location_token and location_token not in location_text.lower():
                continue

            is_remote = "remote" in f"{title} {location_text}".lower()
            if remote_only and not is_remote:
                continue

            created = item.get("createdAt")
            posted = None
            if isinstance(created, (int, float)):
                posted = datetime.fromtimestamp(created / 1000, tz=timezone.utc).strftime(
                    "%Y-%m-%d"
                )

            url = item.get("hostedUrl") or ""
            jobs.append(
                JobPosting(
                    id=f"lever-{item.get('id') or len(jobs)}",
                    title=title,
                    company=company,
                    location=location_text,
                    remote=is_remote,
                    url=url,
                    apply_url=item.get("applyUrl") or url,
                    salary="Not specified",
                    description=self.clean_description(description),
                    source=f"Lever ({company})",
                    posted_date=posted,
                )
            )
            if len(jobs) >= limit:
                break
        return jobs
