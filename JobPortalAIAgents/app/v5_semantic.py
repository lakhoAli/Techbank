"""Backward-compatible exports for semantic matching."""

from app.ai_matching.intelligence.semantic_engine import (
    model,
    lexical,
    similarity,
    rank,
)

__all__ = [
    "model",
    "lexical",
    "similarity",
    "rank",
]
