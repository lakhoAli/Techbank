"""Backward-compatible exports for job ingestion."""

from app.ai_matching.ingestion.ingestion_service import (
    EXTENDED,
    ingest,
)

__all__ = [
    "EXTENDED",
    "ingest",
]
