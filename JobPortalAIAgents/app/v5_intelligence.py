"""Backward-compatible exports for company intelligence."""

from app.intelligence.company_intelligence import (
    aware,
    growth,
    score_lead,
    capture,
)

__all__ = [
    "aware",
    "growth",
    "score_lead",
    "capture",
]
