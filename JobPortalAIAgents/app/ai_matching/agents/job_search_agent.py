"""Job Search Agent: aggregates public job boards and ranks results.

Result-expansion strategies:
* Multi-query fan-out - one query per target role for boards that support
  native keyword search, merged and deduplicated (fuzzy title matching).
* Freshness and exclude-keyword filters.
* Prompt-injection neutralization at ingestion.
* Feedback loops - thumbs up/down per company and tracker activity adjust
  ranking slightly.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Set

from app.ai_matching.agents.match_agent import MatchAgent
from app.config import Settings
from app.job_platform.deduplication import deduplicate_jobs
from app.countries import country_by_code, filter_jobs_by_country
from app.database import TrackerDatabase
from app.models import CandidateProfile, JobPosting, SearchRequest
from app.job_platform.providers import build_search_providers
from app.services.job_boards.base import (
    JobBoardProvider,
    detect_work_type,
    tokenize_keywords,
)
from app.services.job_boards.linkedin import (
    LinkedInSearchProvider,
)
from app.services.safety import sanitize_untrusted_text

logger = logging.getLogger(__name__)

DEFAULT_SOURCES = ["remotive", "arbeitnow", "remoteok", "jobicy", "himalayas"]
MAX_RESULTS = 150
FALLBACK_QUERY = "Java Spring Boot"
ALL_WORK_TYPES = ["remote", "hybrid", "onsite"]

# Tokens removed from titles for fuzzy cross-board deduplication.
_DEDUP_STOPWORDS = {
    "senior",
    "snr",
    "sr",
    "jr",
    "junior",
    "staff",
    "principal",
    "lead",
    "remote",
    "fulltime",
    "full",
}


class JobStore:
    """Job store backed by memory + SQLite so results survive restarts."""

    def __init__(self, db: Optional[TrackerDatabase] = None) -> None:
        self._jobs: Dict[str, JobPosting] = {}
        self._db = db

    def add(self, jobs: List[JobPosting]) -> None:
        for job in jobs:
            self._jobs[job.id] = job
        if self._db:
            self._db.upsert_jobs(jobs)

    def get(self, job_id: str) -> Optional[JobPosting]:
        job = self._jobs.get(job_id)
        if job is not None:
            return job
        if self._db:
            row = self._db.get_job(job_id)
            if row is not None:
                job = JobPosting(**row)
                self._jobs[job.id] = job
                return job
        return None

    def all(self) -> List[JobPosting]:
        return list(self._jobs.values())

    def preload(self, limit: int = 200) -> None:
        """Load recently persisted jobs into memory at startup."""
        if self._db:
            for row in self._db.get_jobs(limit=limit):
                job = JobPosting(**row)
                self._jobs.setdefault(job.id, job)

class JobSearchAgent:
    """Finds relevant jobs from public job boards and company career pages."""

    def __init__(
        self,
        settings: Settings,
        db: Optional[TrackerDatabase] = None,
        match_agent: Optional[MatchAgent] = None,
    ) -> None:
        self.settings = settings
        self.db = db
        self.store = JobStore(db)
        self.match_agent = match_agent or MatchAgent(settings)
        self.providers: Dict[str, JobBoardProvider] = build_search_providers(settings)

    def available_sources(self) -> List[Dict[str, object]]:
        """Metadata for the UI: which boards are available/configured."""
        return [
            {
                "name": provider.name,
                "display_name": provider.display_name,
                "requires_credentials": provider.requires_credentials,
                "credentials_configured": provider.has_credentials(),
                "default": provider.name in DEFAULT_SOURCES,
                "supports_keyword_search": provider.supports_keyword_search,
            }
            for provider in self.providers.values()
        ]

    async def search(
        self,
        request: SearchRequest,
        profile: CandidateProfile,
        persist: bool = True,
    ) -> List[JobPosting]:
        """Query the selected boards, dedupe, filter, sanitize, rank, persist."""
        sources = request.sources or DEFAULT_SOURCES
        queries = self._build_queries(request, profile)

        # Generate external LinkedIn search links
        #external_links = self.get_external_search_links(request, profile)
        #logger.info("[JobSearchAgent] External LinkedIn links: %d",len(external_links))

        tasks = []
        for source in sources:
            provider = self.providers.get(source)
            if provider is None:
                logger.warning("Unknown job source requested: %s", source)
                continue
            if provider.requires_credentials and not provider.has_credentials():
                continue
            if provider.supports_keyword_search:
                # Fan out: one native search per query (keywords + target roles).
                for query in queries:
                    variant = request.model_copy(
                        update={"keywords": query, "limit": min(request.limit, 50)}
                    )
                    tasks.append(self._safe_search(provider, variant))
            else:
                # Filter-based boards: single fetch, filter on all query tokens.
                combined = " ".join(queries)
                variant = request.model_copy(update={"keywords": combined})
                tasks.append(self._safe_search(provider, variant))

        batches = await asyncio.gather(*tasks) if tasks else []
        jobs = deduplicate_jobs([job for batch in batches for job in batch])

        # Central work-type detection (onsite / hybrid / remote) for every
        # job, regardless of which board it came from.
        for job in jobs:
            job.work_type = detect_work_type(job.location, job.description, job.remote)

        # Work-type filter: keep only the requested arrangements. When all
        # types are requested nothing is dropped (unknown types are kept).
        work_types = self._normalize_work_types(request)
        if set(work_types) != set(ALL_WORK_TYPES):
            jobs = [job for job in jobs if job.work_type in work_types]

        # Country filter: keep roles located in the selected country plus
        # remote roles that are open anywhere; drop roles pinned elsewhere.
        country = country_by_code(request.country)
        if country:
            jobs = filter_jobs_by_country(jobs, country)

        # Freshness filter: only jobs posted within N days (undated jobs kept).
        if request.posted_within_days > 0:
            jobs = self._filter_fresh(jobs, request.posted_within_days)

        # Exclude keywords: drop jobs whose title/description mention them.
        exclude_tokens = tokenize_keywords(request.exclude_keywords)
        if exclude_tokens:
            jobs = [
                job
                for job in jobs
                if not any(
                    token in f"{job.title} {job.description}".lower()
                    for token in exclude_tokens
                )
            ]

        # Prompt-injection neutralization at ingestion: every consumer
        # (UI, heuristics, LLM prompts) receives already-sanitized text.
        for job in jobs:
            job.description = sanitize_untrusted_text(job.description)

        boost_companies = self._boost_companies()
        # Aggregate existing SQLite feedback records by company.
        # TrackerDatabase exposes get_feedback(), not feedback_scores().
        feedback = {}
        if self.db:
            try:
                for entry in self.db.get_feedback(limit=5000):
                    company_name = str(entry.get("company") or "").strip().lower()
                    direction = str(entry.get("direction") or "").strip().lower()

                    if not company_name:
                        continue

                    if direction in {
                        "up", "like", "liked", "positive",
                        "thumbs_up", "thumbsup", "upvote", "1"
                    }:
                        feedback[company_name] = feedback.get(company_name, 0.0) + 1.0

                    elif direction in {
                        "down", "dislike", "disliked", "negative",
                        "thumbs_down", "thumbsdown", "downvote", "-1"
                    }:
                        feedback[company_name] = feedback.get(company_name, 0.0) - 1.0

            except Exception:
                logger.exception("Unable to load company feedback; continuing without feedback scores.")
                feedback = {}
        for job in jobs:
            company = job.company.lower().strip()
            net = feedback.get(company, 0.0)
            if net > 0:
                adjustment = 0.3 * min(net, 3.0)
            elif net < 0:
                adjustment = 0.5 * max(net, -3.0)
            else:
                adjustment = 0.0
            job.quick_score = self.match_agent.quick_score(
                job,
                profile,
                boost=company in boost_companies,
                feedback_adjustment=adjustment,
            )
        jobs.sort(key=lambda job: (job.quick_score or 0.0), reverse=True)
        jobs = jobs[:MAX_RESULTS]

        if persist:
            self.store.add(jobs)
        logger.info(
            "Job search returned %d unique jobs from %d queries across: %s",
            len(jobs),
            len(queries),
            ", ".join(sources),
        )
        return jobs

    async def _safe_search(
        self, provider: JobBoardProvider, request: SearchRequest
    ) -> List[JobPosting]:
        try:
            # Use named arguments to prevent positional type mismatches.
            # Public search inputs are normalized before reaching providers.
            keywords = request.keywords if isinstance(request.keywords, str) else ""
            location = request.location if isinstance(request.location, str) else ""
            country = request.country if isinstance(request.country, str) else ""

            return await provider.search(
                keywords=keywords.strip(),
                location=location.strip(),
                remote_only=False,  # Filter work arrangements centrally.
                limit=request.limit,
                country=country.strip(),
            )
        except Exception:
            logger.exception(
                "Job board '%s' failed. Provider search argument types: "
                "keywords=%s, location=%s, country=%s",
                provider.name,
                type(request.keywords).__name__,
                type(request.location).__name__,
                type(request.country).__name__,
            )
            return []

    def _build_queries(
        self, request: SearchRequest, profile: CandidateProfile
    ) -> List[str]:
        """Build the query list: user keywords + one query per target role."""
        queries: List[str] = []
        if request.keywords.strip():
            queries.append(request.keywords.strip())
        if request.fan_out:
            existing = {query.lower() for query in queries}
            for role in profile.target_roles:
                if role.lower() not in existing:
                    queries.append(role)
                    existing.add(role.lower())
        if not queries:
            queries = [FALLBACK_QUERY]
        return queries[:8]

    @staticmethod
    def _normalize_work_types(request: SearchRequest) -> List[str]:
        """Resolve the requested work types (empty/legacy -> all types)."""
        if request.work_types:
            types = [t for t in request.work_types if t in ALL_WORK_TYPES]
            if types:
                return types
        if request.remote_only is True:
            return ["remote"]
        return list(ALL_WORK_TYPES)

    def _boost_companies(self) -> Set[str]:
        """Companies with an active application get a small ranking boost."""
        if not self.db:
            return set()
        try:
            return {
                application.company.lower().strip()
                for application in self.db.list()
                if application.application_status != "Not Applied"
            }
        except Exception:
            return set()

    @staticmethod
    def _filter_fresh(jobs: List[JobPosting], days: int) -> List[JobPosting]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, days))
        fresh: List[JobPosting] = []
        for job in jobs:
            if not job.posted_date:
                fresh.append(job)  # undated jobs are kept
                continue
            try:
                posted = datetime.strptime(
                    str(job.posted_date)[:10], "%Y-%m-%d"
                ).replace(tzinfo=timezone.utc)
            except ValueError:
                fresh.append(job)  # unparseable dates are kept
                continue
            if posted >= cutoff:
                fresh.append(job)
        return fresh

    @staticmethod
    def _dedupe_key(job: JobPosting) -> tuple:
        """Fuzzy key: company + title without seniority/remote noise words."""
        title = re.sub(r"[^a-z0-9 ]", " ", job.title.lower())
        tokens = [token for token in title.split() if token not in _DEDUP_STOPWORDS]
        return (job.company.lower().strip(), " ".join(tokens))

    @classmethod
    def _dedupe(cls, jobs: List[JobPosting]) -> List[JobPosting]:
        seen = set()
        unique: List[JobPosting] = []
        for job in jobs:
            key = cls._dedupe_key(job)
            if key in seen:
                continue
            seen.add(key)
            unique.append(job)
        return unique

    def get_external_search_links(
        self,
        request: SearchRequest,
        profile: CandidateProfile,
    ) -> List[Dict[str, str]]:
        """Build external LinkedIn job-search links."""

        logger.info("[JobSearchAgent] Generating external search links")
        queries = self._build_queries(request, profile)
        logger.info("[JobSearchAgent] LinkedIn queries: %s", queries)
        logger.info("[JobSearchAgent] LinkedIn location: %s", request.location)


        links = LinkedInSearchProvider.build_searches(
            queries=queries,
            location=request.location,
        )

        logger.info("[JobSearchAgent] LinkedIn links generated: %d", len(links))

        return links
