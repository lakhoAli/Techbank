"""Remotive public API - remote-focused job board, no credentials required."""

from __future__ import annotations

from typing import Any, Dict, List

from app.models import JobPosting
from app.services.job_boards.base import JobBoardProvider


class RemotiveProvider(JobBoardProvider):
    """https://remotive.com - every listing is remote by definition."""

    name = "remotive"
    display_name = "Remotive (remote jobs)"
    supports_keyword_search = True
    API_URL = "https://remotive.com/api/remote-jobs"

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        params: Dict[str, Any] = {"limit": min(max(limit, 1), 50)}
        if keywords:
            params["search"] = keywords
        data = await self._get_json(self.API_URL, params)
        jobs: List[JobPosting] = []
        for item in data.get("jobs", [])[:limit]:
            title = (item.get("title") or "").strip()
            company = (item.get("company_name") or "").strip()
            if not title or not company:
                continue
            url = item.get("url") or ""
            location_text = (item.get("candidate_required_location") or "").strip()
            jobs.append(
                JobPosting(
                    id=f"remotive-{item.get('id') or len(jobs)}",
                    title=title,
                    company=company,
                    location=location_text or "Remote",
                    remote=True,
                    url=url,
                    apply_url=url,
                    salary=self._format_salary(item.get("salary")),
                    description=self.clean_description(item.get("description") or ""),
                    source="Remotive",
                    posted_date=(item.get("publication_date") or "")[:10] or None,
                )
            )
        return jobs

    @staticmethod
    def _format_salary(salary: Any) -> str:
        if salary is None or salary == "":
            return "Not specified"
        if isinstance(salary, dict):
            parts = [f"{key}: {value}" for key, value in salary.items() if value]
            return ", ".join(parts) if parts else "Not specified"
        if isinstance(salary, (int, float)):
            return f"{salary:,.0f}"
        return str(salary).strip() or "Not specified"
