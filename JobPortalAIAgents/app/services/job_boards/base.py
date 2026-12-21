"""Base class and shared helpers for job board providers.

Every provider is strictly read-only: it performs HTTP GET requests against
public job APIs and never authenticates or acts on the user's behalf. All
providers share one pooled AsyncClient (see app.net.get_shared_client).
"""

from __future__ import annotations

import html
import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from app.config import Settings
from app.models import JobPosting
from app.net import get_shared_client

logger = logging.getLogger(__name__)

_HTML_TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str) -> str:
    """Minimal HTML -> text conversion, sufficient for job descriptions."""
    if not text:
        return ""
    text = _HTML_TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def truncate(text: str, limit: int) -> str:
    """Trim text to ``limit`` characters on a word boundary."""
    text = text or ""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def tokenize_keywords(keywords: str) -> List[str]:
    """Split a keyword string into lowercase tokens of length >= 3."""
    return [t for t in re.split(r"[,\s|]+", (keywords or "").lower()) if len(t) >= 3]


_REMOTE_MARKERS = (
    "remote",
    "work from home",
    "wfh",
    "anywhere",
    "distributed",
    "telecommut",
)
_HYBRID_MARKERS = ("hybrid",)
_OFFICE_MARKERS = ("onsite", "on-site", "in-office", "in office", "office-based")


def detect_work_type(location: str, description: str, remote_hint: bool = False) -> str:
    """Detect the work arrangement: "remote", "hybrid", "onsite" or "unknown".

    Heuristic, location-first: a "Hybrid - Berlin" location wins over remote
    markers; a concrete city without remote markers means onsite. ``remote_hint``
    is used by boards that are remote-only by nature (Remotive, RemoteOK, ...).
    """
    loc = (location or "").strip().lower()
    desc = (description or "")[:3000].lower()
    desc_head = desc[:600]

    if any(marker in loc for marker in _HYBRID_MARKERS):
        return "hybrid"
    if any(marker in loc for marker in _REMOTE_MARKERS) or remote_hint:
        return "remote"
    if any(marker in desc_head for marker in _HYBRID_MARKERS):
        return "hybrid"
    if any(
        marker in desc_head
        for marker in ("fully remote", "100% remote", "work from home", "remote-first", "remote first", "telecommut")
    ):
        return "remote"
    if loc and loc not in ("not specified", "unknown", ""):
        return "onsite"
    if any(marker in desc_head for marker in _OFFICE_MARKERS):
        return "onsite"
    return "unknown"


class JobBoardProvider(ABC):
    """A read-only source of public job postings."""

    name: str = "base"
    display_name: str = "Base Provider"
    requires_credentials: bool = False
    # True when the API natively accepts a keyword/query parameter; the Job
    # Search Agent fans out one query per target role for such providers.
    supports_keyword_search: bool = False

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    async def search(
        self,
        keywords: str,
        location: str,
        remote_only: bool,
        limit: int,
        country: str = "",
    ) -> List[JobPosting]:
        """Search the board. Implementations must only perform HTTP GETs."""

    def has_credentials(self) -> bool:
        return True

    async def _get_json(self, url: str, params: Optional[Dict[str, Any]] = None) -> Any:
        client = get_shared_client(self.settings)
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()

    def clean_description(self, text: str) -> str:
        return truncate(strip_html(text), self.settings.MAX_DESCRIPTION_CHARS)
