
"""LinkedIn job search URL builder (no scraping or API calls)."""

from __future__ import annotations

import logging
from typing import Dict, List
from urllib.parse import urlencode

logger = logging.getLogger(__name__)


class LinkedInSearchProvider:
    """Build LinkedIn job-search links."""

    name = "linkedin"
    display_name = "LinkedIn"

    BASE_URL = "https://www.linkedin.com/jobs/search/"

    @classmethod
    def build_search_url(
        cls,
        keywords: str,
        location: str = "",
    ) -> str:
        logger.info(
            "[LinkedIn] Building URL | keywords=%s | location=%s",
            keywords,
            location,
        )

        params = {}

        if keywords and keywords.strip():
            params["keywords"] = keywords.strip()

        if location and location.strip():
            params["location"] = location.strip()

        url = f"{cls.BASE_URL}?{urlencode(params)}"

        logger.info("[LinkedIn] Generated URL: %s", url)

        return url

    @classmethod
    def build_searches(
        cls,
        queries: List[str],
        location: str = "",
    ) -> List[Dict[str, str]]:
        """Build one LinkedIn search link per unique query."""

        logger.info(
            "[LinkedIn] build_searches() called | queries=%s | location=%s",
            queries,
            location,
        )

        searches = []
        seen = set()

        for query in queries:
            query = query.strip()

            if not query or query.lower() in seen:
                logger.debug("[LinkedIn] Skipping duplicate/empty query: %s", query)
                continue

            seen.add(query.lower())

            search_url = cls.build_search_url(query, location)

            searches.append({
                "source": cls.name,
                "display_name": cls.display_name,
                "keywords": query,
                "location": location,
                "url": search_url,
            })

            logger.info(
                "[LinkedIn] Search link created | keyword=%s",
                query,
            )

        logger.info(
            "[LinkedIn] Successfully generated %d LinkedIn search links",
            len(searches),
        )

        return searches
