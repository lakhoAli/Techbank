"""Adzuna jobs API - requires free credentials (https://developer.adzuna.com)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from app.models import JobPosting
from app.services.job_boards.base import JobBoardProvider


class AdzunaProvider(JobBoardProvider):
    """https://adzuna.com - aggregated listings, free developer tier."""

    name = "adzuna"
    display_name = "Adzuna"
    requires_credentials = True
    supports_keyword_search = True
    API_URL_TEMPLATE = "https://api.adzuna.com/v1/api/jobs/{country}/search/1"

    def has_credentials(self) -> bool:
        return self.settings.adzuna_enabled

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        if not self.has_credentials():
            return []
        params: Dict[str, Any] = {
            "app_id": self.settings.ADZUNA_APP_ID,
            "app_key": self.settings.ADZUNA_APP_KEY,
            "results_per_page": min(max(limit, 1), 50),
        }
        if keywords:
            params["what"] = keywords
        if location:
            params["where"] = location
        # The selected country drives the Adzuna market when provided.
        market = (
            country.strip().lower()
            if country and country.strip().lower() not in {"", "any"}
            else self.settings.ADZUNA_COUNTRY
        )
        url = self.API_URL_TEMPLATE.format(country=market)
        data = await self._get_json(url, params)

        jobs: List[JobPosting] = []
        for item in data.get("results", []):
            title = (item.get("title") or "").strip()
            company = ((item.get("company") or {}).get("display_name") or "").strip()
            if not title or not company:
                continue
            location_text = (
                (item.get("location") or {}).get("display_name") or ""
            ).strip() or "Not specified"
            description = item.get("description") or ""
            blob = f"{title} {location_text} {description}".lower()
            is_remote = "remote" in blob
            if remote_only and not is_remote:
                continue

            redirect_url = item.get("redirect_url") or ""
            created = item.get("created")
            posted = None
            if isinstance(created, (int, float)):
                posted = datetime.fromtimestamp(created, tz=timezone.utc).strftime("%Y-%m-%d")

            jobs.append(
                JobPosting(
                    id=f"adzuna-{item.get('id') or len(jobs)}",
                    title=title,
                    company=company,
                    location=location_text,
                    remote=is_remote,
                    url=redirect_url,
                    apply_url=redirect_url,
                    salary=self._format_salary(item.get("salary_min"), item.get("salary_max")),
                    description=self.clean_description(description),
                    source="Adzuna",
                    posted_date=posted,
                )
            )
            if len(jobs) >= limit:
                break
        return jobs

    @staticmethod
    def _format_salary(salary_min: Any, salary_max: Any) -> str:
        if salary_min and salary_max:
            return f"{salary_min:,.0f} - {salary_max:,.0f} (annual)"
        if salary_min:
            return f"From {salary_min:,.0f} (annual)"
        if salary_max:
            return f"Up to {salary_max:,.0f} (annual)"
        return "Not specified"
