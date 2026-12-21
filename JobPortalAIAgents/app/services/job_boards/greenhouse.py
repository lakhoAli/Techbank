"""Public Greenhouse job boards for selected companies (read-only)."""

from __future__ import annotations

import asyncio
import logging
from typing import List

from app.models import JobPosting
from app.services.job_boards.base import JobBoardProvider, tokenize_keywords

logger = logging.getLogger(__name__)


class GreenhouseProvider(JobBoardProvider):
    """Company career pages hosted on Greenhouse (public board API)."""

    name = "greenhouse"
    display_name = "Greenhouse (company career pages)"
    API_URL_TEMPLATE = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"
    DEFAULT_BOARDS = [
        "stripe",
        "dropbox",
        "netflix",
        "coinbase",
        "duolingo",
        "cloudflare",
        "docusign",
        "instacart",
        "robinhood",
        "figma",
        "affirm",
        "samsara",
        "grammarly",
    ]

    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        configured = [b.strip() for b in self.settings.GREENHOUSE_BOARDS.split(",") if b.strip()]
        boards = configured or self.DEFAULT_BOARDS
        tasks = [
            self._search_board(board, keywords, location, remote_only, limit)
            for board in boards
        ]
        batches = await asyncio.gather(*tasks, return_exceptions=True)
        jobs: List[JobPosting] = []
        for batch in batches:
            if isinstance(batch, BaseException):
                continue
            jobs.extend(batch)
        return jobs[:limit]

    async def _search_board(
        self, board: str, keywords: str, location: str, remote_only: bool, limit: int
    ) -> List[JobPosting]:
        try:
            data = await self._get_json(self.API_URL_TEMPLATE.format(board=board))
        except Exception as exc:
            logger.debug("Greenhouse board '%s' unavailable: %s", board, exc)
            return []

        tokens = tokenize_keywords(keywords)
        location_token = (location or "").strip().lower()
        company = board.replace("-", " ").replace("_", " ").title()
        jobs: List[JobPosting] = []
        for item in data.get("jobs", []):
            title = (item.get("title") or "").strip()
            if not title:
                continue
            content = item.get("content") or ""
            if tokens and not any(t in f"{title} {content}".lower() for t in tokens):
                continue

            location_obj = item.get("location") or {}
            location_text = (
                location_obj.get("name") if isinstance(location_obj, dict) else str(location_obj)
            ) or "Not specified"
            if location_token and location_token not in str(location_text).lower():
                continue

            is_remote = "remote" in f"{title} {location_text}".lower()
            if remote_only and not is_remote:
                continue

            absolute_url = item.get("absolute_url") or ""
            jobs.append(
                JobPosting(
                    id=f"greenhouse-{item.get('id') or len(jobs)}",
                    title=title,
                    company=company,
                    location=str(location_text),
                    remote=is_remote,
                    url=absolute_url,
                    apply_url=absolute_url,
                    salary="Not specified",
                    description=self.clean_description(content),
                    source=f"Greenhouse ({company})",
                    posted_date=(item.get("updated_at") or "")[:10] or None,
                )
            )
            if len(jobs) >= limit:
                break
        return jobs
