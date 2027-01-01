"""Coordinates TechBank Global matching engines.

This service delegates to existing matching implementations.
It does not combine or recalculate their scores.
"""

from typing import Any, Dict, Iterable

from app.ai_matching.agents.match_agent import MatchAgent
from app.ai_matching.services.candidate_job_matcher import (
    evaluate_candidate_for_vacancy,
)
from app.ai_matching.intelligence.semantic_engine import rank


class SemanticModelUnavailable(RuntimeError):
    """Raised when the configured local semantic model cannot load."""


class MatchingOrchestrator:
    """Coordinate candidate, recruiter, and semantic matching workflows."""

    def __init__(self, match_agent: MatchAgent):
        self.match_agent = match_agent

    async def match_candidate_to_job(
        self,
        job: Any,
        profile: Any,
    ) -> Any:
        """Run the existing candidate-facing MatchAgent."""
        return await self.match_agent.analyze(job, profile)

    def evaluate_candidate_for_vacancy(
        self,
        candidate: Dict[str, Any],
        vacancy: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Run the existing recruiter-facing vacancy evaluator."""
        return evaluate_candidate_for_vacancy(candidate, vacancy)

    def rank_database_candidates(
        self,
        job: Any,
        candidates: Iterable[Any],
    ) -> list:
        """Run semantic ranking on compatible database records."""
        try:
            return rank(job, candidates)
        except (OSError, ImportError) as exc:
            raise SemanticModelUnavailable(
                "Embedding model unavailable; unset "
                "GJT_EMBEDDING_MODEL_PATH for lexical fallback"
            ) from exc
