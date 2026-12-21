"""Himalayas public API - remote jobs, no credentials required.

The API shape is handled defensively: if the response format changes, the
provider simply returns no results instead of failing the search.
"""

from __future__ import annotations

from typing import Any, List

from app.models import JobPosting
from app.services.job_boards.base import JobBoardProvider, strip_html, tokenize_keywords


class HimalayasProvider(JobBoardProvider):
    """https://himalayas.app - public remote-jobs API."""

    name = "himalayas"
    display_name = "Himalayas (remote jobs)"
    API_URL = "https://api.himalayas.app/jobs"

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        data = await self._get_json(self.API_URL, {"limit": min(max(limit, 1), 50)})
        items: Any = data.get("jobs") if isinstance(data, dict) else data
        if not isinstance(items, list):
            return []
        tokens = tokenize_keywords(keywords)
        location_token = (location or "").strip().lower()
        jobs: List[JobPosting] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            title = (item.get("title") or item.get("position") or "").strip()
            company = (item.get("companyName") or item.get("company") or "").strip()
            if not title or not company:
                continue
            description = strip_html(item.get("description") or "")
            tags = " ".join(str(tag) for tag in (item.get("tags") or []))
            blob = f"{title} {tags} {description}".lower()
            if tokens and not any(token in blob for token in tokens):
                continue
            raw_location = item.get("location") or "Remote"
            if isinstance(raw_location, dict):
                raw_location = ", ".join(str(v) for v in raw_location.values() if v)
            location_text = str(raw_location).strip() or "Remote"
            if location_token and location_token not in f"{location_text} {blob}".lower():
                continue
            url = item.get("applyUrl") or item.get("url") or ""
            jobs.append(
                JobPosting(
                    id=f"himalayas-{item.get('id') or len(jobs)}",
                    title=title,
                    company=company,
                    location=location_text,
                    remote=True,
                    url=url,
                    apply_url=url,
                    salary="Not specified",
                    description=self.clean_description(item.get("description") or ""),
                    source="Himalayas",
                    posted_date=(str(item.get("pubDate") or item.get("date") or ""))[:10]
                    or None,
                )
            )
            if len(jobs) >= limit:
                break
        return jobs
