"""Backward-compatible exports for the AI matching module."""

from app.ai_matching.agents.job_search_agent import (
    DEFAULT_SOURCES,
    MAX_RESULTS,
    FALLBACK_QUERY,
    ALL_WORK_TYPES,
    JobStore,
    JobSearchAgent,
)

__all__ = [
    "DEFAULT_SOURCES",
    "MAX_RESULTS",
    "FALLBACK_QUERY",
    "ALL_WORK_TYPES",
    "JobStore",
    "JobSearchAgent",
]
