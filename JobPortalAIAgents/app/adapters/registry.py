
"""
Unified registry for all external job providers.

Responsibilities:
- Register automated providers from the platform catalog.
- Route requests to existing provider implementations.
- Expose provider metadata and pagination capabilities.
- Validate provider configuration readiness.
- Provide one common fetch interface.

Provider implementations remain in:
    providers.py
    extended.py
"""

import re
from dataclasses import dataclass
from typing import Awaitable, Callable

from app.platforms import PLATFORMS, AUTOMATED_TYPES
from app.config import settings

from .providers import ADAPTERS as API_ADAPTERS
from .providers import fetch_jobs
from .extended import fetch_extended


# ---------------------------------------------------------
# Provider definitions
# ---------------------------------------------------------

@dataclass(frozen=True)
class ProviderDefinition:
    code: str
    name: str
    integration_type: str
    homepage: str
    region: str
    fetcher: Callable[..., Awaitable[list[dict]]]
    max_pages: int


@dataclass(frozen=True)
class ProviderReadiness:
    code: str
    name: str
    status: str
    ready: bool
    missing_configuration: tuple[str, ...]
    integration_type: str


PROVIDERS: dict[str, ProviderDefinition] = {}


# ---------------------------------------------------------
# Provider implementation groups
# ---------------------------------------------------------

API_PROVIDER_CODES = set(API_ADAPTERS)

EXTENDED_PROVIDER_CODES = {
    "HIMALAYAS",
    "WEWORKREMOTELY",
    "GREENHOUSE",
    "LEVER",
}

IMPLEMENTED_PROVIDER_CODES = (
    API_PROVIDER_CODES | EXTENDED_PROVIDER_CODES
)

# Backward-compatible alias.
EXTENDED = EXTENDED_PROVIDER_CODES


# ---------------------------------------------------------
# Pagination capabilities
# ---------------------------------------------------------

SINGLE_PAGE_PROVIDERS = {
    "REMOTEOK",
    "REMOTIVE",
    "JOBICY",
    "GREENHOUSE",
    "LEVER",
    "WEWORKREMOTELY",
}


# ---------------------------------------------------------
# Registration
# ---------------------------------------------------------

def register_provider(
    code: str,
    name: str,
    integration_type: str,
    homepage: str,
    region: str,
    fetcher: Callable[..., Awaitable[list[dict]]],
    max_pages: int = 10,
) -> None:
    """Register one automated job provider."""

    normalized_code = code.strip().upper()

    if normalized_code in PROVIDERS:
        raise ValueError(
            f"Provider already registered: {normalized_code}"
        )

    if max_pages < 1:
        raise ValueError("max_pages must be at least 1")

    PROVIDERS[normalized_code] = ProviderDefinition(
        code=normalized_code,
        name=name,
        integration_type=integration_type,
        homepage=homepage,
        region=region,
        fetcher=fetcher,
        max_pages=max_pages,
    )


for code, (name, integration_type, homepage, region) in PLATFORMS.items():

    normalized_code = code.strip().upper()

    if integration_type not in AUTOMATED_TYPES:
        continue

    if normalized_code not in IMPLEMENTED_PROVIDER_CODES:
        continue

    if normalized_code in API_PROVIDER_CODES:
        fetcher = fetch_jobs
    else:
        fetcher = fetch_extended

    register_provider(
        code=normalized_code,
        name=name,
        integration_type=integration_type,
        homepage=homepage,
        region=region,
        fetcher=fetcher,
        max_pages=(
            1
            if normalized_code in SINGLE_PAGE_PROVIDERS
            else 10
        ),
    )


# ---------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------

BOARD_TOKEN_PATTERN = re.compile(
    r"^[A-Za-z0-9_-]{1,100}$"
)


def _configured_tokens(value: str) -> list[str]:
    """Return valid comma-separated board/site tokens."""

    if not value:
        return []

    return [
        token
        for token in (
            item.strip()
            for item in value.split(",")
        )
        if BOARD_TOKEN_PATTERN.fullmatch(token)
    ]


# ---------------------------------------------------------
# Provider readiness
# ---------------------------------------------------------

def get_provider_status(code: str) -> dict | None:
    """
    Return current configuration readiness for one provider.

    Status values:
        READY
        MISSING_CONFIGURATION
        DISABLED
        UNSUPPORTED
    """

    if not code:
        return None

    normalized_code = code.strip().upper()

    provider = PROVIDERS.get(normalized_code)

    if provider is None:
        return {
            "code": normalized_code,
            "name": normalized_code,
            "status": "UNSUPPORTED",
            "ready": False,
            "missing_configuration": [],
            "integration_type": None,
        }

    cfg = settings()
    missing = []
    status = "READY"

    # API credentials.
    if normalized_code == "ADZUNA":
        if not cfg.ADZUNA_APP_ID.strip():
            missing.append("ADZUNA_APP_ID")

        if not cfg.ADZUNA_APP_KEY.strip():
            missing.append("ADZUNA_APP_KEY")

    elif normalized_code == "JOOBLE":
        if not cfg.JOOBLE_API_KEY.strip():
            missing.append("JOOBLE_API_KEY")

    elif normalized_code == "USAJOBS":
        if not cfg.USAJOBS_API_KEY.strip():
            missing.append("USAJOBS_API_KEY")

        if not cfg.USAJOBS_USER_AGENT.strip():
            missing.append("USAJOBS_USER_AGENT")

    elif normalized_code == "REED":
        if not cfg.REED_API_KEY.strip():
            missing.append("REED_API_KEY")

    # Optional permission-controlled provider.
    elif normalized_code == "REMOTIVE":
        if not cfg.ALLOW_REMOTIVE:
            status = "DISABLED"

    # Employer ATS board configuration.
    elif normalized_code == "GREENHOUSE":
        if not _configured_tokens(cfg.GREENHOUSE_BOARD_TOKENS):
            missing.append("GREENHOUSE_BOARD_TOKENS")

    elif normalized_code == "LEVER":
        if not _configured_tokens(cfg.LEVER_SITE_TOKENS):
            missing.append("LEVER_SITE_TOKENS")

    # Himalayas supports unauthenticated access in the
    # current adapter implementation. Its API key is optional.

    if missing:
        status = "MISSING_CONFIGURATION"

    return {
        "code": normalized_code,
        "name": provider.name,
        "status": status,
        "ready": status == "READY",
        "missing_configuration": missing,
        "integration_type": provider.integration_type,
    }


def get_provider_readiness() -> list[dict]:
    """Return readiness information for all registered providers."""

    return [
        get_provider_status(code)
        for code in PROVIDERS
    ]


def get_ready_provider_codes() -> set[str]:
    """Return providers currently ready for ingestion."""

    return {
        code
        for code in PROVIDERS
        if get_provider_status(code)["ready"]
    }


# ---------------------------------------------------------
# Provider fetching
# ---------------------------------------------------------

async def fetch_provider(
    source_code: str,
    keyword: str = "developer",
    country: str = "us",
    page: int = 1,
) -> list[dict]:
    """Fetch jobs using the unified provider registry."""

    if not source_code:
        raise ValueError("Provider code is required")

    code = source_code.strip().upper()

    provider = PROVIDERS.get(code)

    if provider is None:
        raise ValueError(
            f"Unsupported job provider: {code}"
        )

    if page < 1:
        raise ValueError("Page must be greater than zero")

    if page > provider.max_pages:
        return []

    readiness = get_provider_status(code)

    if not readiness["ready"]:
        raise ValueError(
            f"Provider {code} is not ready: "
            f"{readiness['status']} "
            f"{readiness['missing_configuration']}"
        )

    return await provider.fetcher(
        code,
        keyword=keyword,
        country=country,
        page=page,
    )


# ---------------------------------------------------------
# Registry helpers
# ---------------------------------------------------------

def get_provider_codes() -> set[str]:
    """Return all registered provider codes."""
    return set(PROVIDERS)


def get_provider_definitions() -> list[ProviderDefinition]:
    """Return all provider definitions."""
    return list(PROVIDERS.values())


def get_provider_definition(
    code: str,
) -> ProviderDefinition | None:
    """Return one provider definition."""
    if not code:
        return None

    return PROVIDERS.get(code.strip().upper())


def get_provider_metadata() -> list[dict]:
    """Return provider metadata with current readiness."""

    result = []

    for provider in PROVIDERS.values():

        readiness = get_provider_status(provider.code)

        result.append({
            "code": provider.code,
            "name": provider.name,
            "integration_type": provider.integration_type,
            "homepage": provider.homepage,
            "region": provider.region,
            "max_pages": provider.max_pages,
            "status": readiness["status"],
            "ready": readiness["ready"],
            "missing_configuration": (
                readiness["missing_configuration"]
            ),
        })

    return result


def is_supported_provider(code: str) -> bool:
    """Check whether a provider is registered."""

    if not code:
        return False

    return code.strip().upper() in PROVIDERS
