
"""ROZEE.PK job search provider."""

from __future__ import annotations

import logging
from typing import List

import httpx

from app.models import JobPosting
from app.services.job_boards.base import (
    JobBoardProvider,
    tokenize_keywords,
)

logger = logging.getLogger(__name__)


class RozeeProvider(JobBoardProvider):
    """ROZEE.PK jobs through API.SH."""

    name = "rozee"
    display_name = "Rozee.pk"

    API_URL = "https://api.api.sh/rozee/v1/search"

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:

        api_key = getattr(
            self.settings, "APISH_API_KEY", ""
        )

        if not api_key:
            logger.warning("Rozee API key is not configured")
            return []

        params = {
            "q": keywords,
            "page": 1,
        }

        if location:
            params["city"] = location.lower()

        jobs: List[JobPosting] = []
        tokens = tokenize_keywords(keywords)

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:

                while len(jobs) < limit:

                    response = await client.get(
                        self.API_URL,
                        params=params,
                        headers={
                            "x-api-key": api_key,
                        },
                    )

                    response.raise_for_status()
                    data = response.json()

                    if not data.get("success", True):
                        logger.warning(
                            "Rozee API error: %s",
                            data.get("error"),
                        )
                        break

                    items = data.get("jobs", [])

                    if not items:
                        break

                    for item in items:

                        title = (
                            item.get("title") or ""
                        ).strip()

                        if not title:
                            continue

                        description = (
                            item.get("description") or ""
                        )

                        searchable = (
                            f"{title} {description}"
                        ).lower()

                        if tokens and not any(
                            token in searchable
                            for token in tokens
                        ):
                            continue

                        city = (
                            item.get("city")
                            or item.get("cities")
                            or "Not specified"
                        )

                        if isinstance(city, list):
                            city = ", ".join(
                                str(value) for value in city
                            )

                        city = str(city)

                        is_remote = (
                            "remote" in searchable
                            or "remote" in city.lower()
                        )

                        if remote_only and not is_remote:
                            continue

                        job_url = item.get("url") or ""

                        job_id = item.get("id")

                        if not job_id:
                            job_id = len(jobs)

                        jobs.append(
                            JobPosting(
                                id=f"rozee-{job_id}",
                                title=title,
                                company=(
                                    item.get("company")
                                    or "Not specified"
                                ),
                                location=city,
                                remote=is_remote,
                                url=job_url,
                                apply_url=job_url,
                                salary=(
                                    item.get("salary")
                                    or "Not specified"
                                ),
                                description=self.clean_description(
                                    description
                                ),
                                source="Rozee.pk",
                                posted_date=(
                                    item.get("posted_at") or ""
                                )[:10] or None,
                            )
                        )

                        if len(jobs) >= limit:
                            break

                    next_page = data.get("next_page")

                    if not next_page:
                        break

                    params["page"] = next_page

        except httpx.HTTPStatusError as exc:
            logger.warning(
                "Rozee HTTP error: %s",
                exc.response.status_code,
            )

        except Exception:
            logger.exception("Rozee job search failed")

        logger.info(
            "Rozee returned %d jobs for query '%s'",
            len(jobs),
            keywords,
        )

        return jobs[:limit]
