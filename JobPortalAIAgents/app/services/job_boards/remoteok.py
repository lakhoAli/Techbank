"""RemoteOK public API - remote jobs, no credentials required."""

from __future__ import annotations

from typing import Any, List

from app.models import JobPosting
from app.services.job_boards.base import JobBoardProvider, strip_html, tokenize_keywords


class RemoteOKProvider(JobBoardProvider):
    """https://remoteok.com - public JSON API (remote-only listings)."""

    name = "remoteok"
    display_name = "RemoteOK (remote jobs)"
    API_URL = "https://remoteok.com/api"

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        data = await self._get_json(self.API_URL)
        if not isinstance(data, list):
            return []
        tokens = tokenize_keywords(keywords)
        location_token = (location or "").strip().lower()
        jobs: List[JobPosting] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            title = (item.get("position") or "").strip()
            company = (item.get("company") or "").strip()
            # The first element of the feed is a legal notice without 'position'.
            if not title or not company:
                continue
            tags = " ".join(str(tag) for tag in (item.get("tags") or []))
            description = strip_html(item.get("description") or "")
            blob = f"{title} {tags} {description}".lower()
            if tokens and not any(token in blob for token in tokens):
                continue
            location_text = (item.get("location") or "Remote").strip() or "Remote"
            if location_token and location_token not in f"{location_text} {blob}".lower():
                continue
            url = item.get("url") or ""
            jobs.append(
                JobPosting(
                    id=f"remoteok-{item.get('slug') or len(jobs)}",
                    title=title,
                    company=company,
                    location=location_text,
                    remote=True,
                    url=url,
                    apply_url=url,
                    salary=self._format_salary(
                        item.get("salary_min"), item.get("salary_max")
                    ),
                    description=self.clean_description(item.get("description") or ""),
                    source="RemoteOK",
                    posted_date=(str(item.get("date") or ""))[:10] or None,
                )
            )
            if len(jobs) >= limit:
                break
        return jobs

    @staticmethod
    def _format_salary(salary_min: Any, salary_max: Any) -> str:
        if salary_min and salary_max:
            return f"{salary_min:,.0f} - {salary_max:,.0f} (annual)"
        if salary_max:
            return f"Up to {salary_max:,.0f} (annual)"
        if salary_min:
            return f"From {salary_min:,.0f} (annual)"
        return "Not specified"
