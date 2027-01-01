"""Central provider access for all job-platform workflows.

The existing adapters registry remains the source of truth for
external ingestion providers. Legacy search providers are exposed
through this same package until their implementations are unified.
"""

from app.adapters import (
    EXTENDED,
    ADAPTERS,
    fetch_extended,
    fetch_jobs,
    fetch_provider,
    get_provider_codes,
    get_provider_definition,
    get_provider_definitions,
    get_provider_metadata,
    get_provider_readiness,
    get_provider_status,
    get_ready_provider_codes,
    is_supported_provider,
)

from app.services.job_boards import ALL_PROVIDERS


def build_search_providers(settings):
    """Create the existing search providers through one central entry point."""
    return {
        provider.name: provider(settings)
        for provider in ALL_PROVIDERS
    }


__all__ = [
    "EXTENDED",
    "ADAPTERS",
    "ALL_PROVIDERS",
    "fetch_extended",
    "fetch_jobs",
    "fetch_provider",
    "get_provider_codes",
    "get_provider_definition",
    "get_provider_definitions",
    "get_provider_metadata",
    "get_provider_readiness",
    "get_provider_status",
    "get_ready_provider_codes",
    "is_supported_provider",
    "build_search_providers",
]
