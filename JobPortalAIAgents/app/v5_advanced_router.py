"""Backward-compatible exports for the advanced intelligence API."""

from app.ai_matching.api.intelligence_router import (
    router,
    serialize,
    snapshots,
    history,
    leads,
    semantic_matches,
)

__all__ = [
    "router",
    "serialize",
    "snapshots",
    "history",
    "leads",
    "semantic_matches",
]
