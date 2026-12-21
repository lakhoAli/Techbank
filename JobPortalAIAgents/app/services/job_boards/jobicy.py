"""Jobicy public API - remote jobs, no credentials required."""

from __future__ import annotations

from typing import List

from app.models import JobPosting
from app.services.job_boards.base import JobBoardProvider, strip_html, tokenize_keywords


class JobicyProvider(JobBoardProvider):
    """https://jobicy.com - public remote-jobs API (v2)."""

    name = "jobicy"
    display_name = "Jobicy (remote jobs)"
    API_URL = "https://jobicy.com/api/v2/remote-jobs"

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        params = {"count": min(max(limit, 1), 50)}
        data = await self._get_json(self.API_URL, params)
        tokens = tokenize_keywords(keywords)
        location_token = (location or "").strip().lower()
        jobs: List[JobPosting] = []
        for item in data.get("jobs", []) or []:
            title = (item.get("jobTitle") or "").strip()
            company = (item.get("companyName") or "").strip()
            if not title or not company:
                continue
            description = strip_html(item.get("jobDescription") or "")
            level = str(item.get("jobLevel") or "")
            blob = f"{title} {level} {description}".lower()
            if tokens and not any(token in blob for token in tokens):
                continue
            location_text = (item.get("jobGeo") or "Remote").strip() or "Remote"
            if location_token and location_token not in f"{location_text} {blob}".lower():
                continue
            url = item.get("url") or ""
            jobs.append(
                JobPosting(
                    id=f"jobicy-{item.get('id') or len(jobs)}",
                    title=title,
                    company=company,
                    location=location_text,
                    remote=True,
                    url=url,
                    apply_url=url,
                    salary="Not specified",
                    description=self.clean_description(item.get("jobDescription") or ""),
                    source="Jobicy",
                    posted_date=(str(item.get("pubDate") or ""))[:10] or None,
                )
            )
            if len(jobs) >= limit:
                break
        return jobs
