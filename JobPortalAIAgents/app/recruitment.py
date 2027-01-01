"""Backward-compatible exports for candidate-vacancy evaluation."""

from app.ai_matching.services.candidate_job_matcher import (
    evaluate_candidate_for_vacancy,
)

__all__ = [
    "evaluate_candidate_for_vacancy",
]
