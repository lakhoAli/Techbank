"""Networking helpers shared by job board providers and LLM clients."""

from __future__ import annotations

import logging
import ssl
from typing import Optional

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


def build_verify_setting(verify_ssl: str) -> object:
    """Return an httpx ``verify`` setting.

    Corporate machines often route traffic through SSL-inspecting proxies
    whose CA is trusted by the OS certificate store but not by certifi's
    bundle. By default we therefore build an SSLContext that also loads OS
    certificates (on Windows this includes the corporate proxy CA).

    Set VERIFY_SSL=false in .env to disable verification entirely (not
    recommended, but sometimes the only option on locked-down networks).
    """
    if str(verify_ssl if verify_ssl is not None else "").strip().lower() in {"false", "0", "no", "off"}:
        logger.warning("SSL certificate verification is DISABLED (VERIFY_SSL=false).")
        return False
    try:
        context = ssl.create_default_context()
        # create_default_context() already loads default certificates, which
        # on Windows come from the OS certificate stores (CA + ROOT).
        return context
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Could not build SSL context (%s); using default verification.", exc)
        return True


# ---------------------------------------------------------------------- #
# Shared AsyncClient (connection pooling across all job board requests)
# ---------------------------------------------------------------------- #
_shared_client: Optional[httpx.AsyncClient] = None


def get_shared_client(settings: Settings) -> httpx.AsyncClient:
    """Lazily create a shared AsyncClient so all providers reuse one pool."""
    global _shared_client
    if _shared_client is None or _shared_client.is_closed:
        _shared_client = httpx.AsyncClient(
            timeout=settings.REQUEST_TIMEOUT,
            headers={
                "User-Agent": settings.USER_AGENT,
                "Accept": "application/json",
            },
            follow_redirects=True,
            verify=build_verify_setting(settings.VERIFY_SSL),
        )
    return _shared_client


async def close_shared_client() -> None:
    """Close the shared client on application shutdown."""
    global _shared_client
    if _shared_client is not None and not _shared_client.is_closed:
        await _shared_client.aclose()
    _shared_client = None
