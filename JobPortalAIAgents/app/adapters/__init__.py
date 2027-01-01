
"""Unified job-provider integration exports."""

from .registry import (
    PROVIDERS,
    EXTENDED,
    ProviderDefinition,
    ProviderReadiness,
    fetch_provider,
    get_provider_codes,
    get_ready_provider_codes,
    get_provider_definitions,
    get_provider_definition,
    get_provider_metadata,
    get_provider_status,
    get_provider_readiness,
    is_supported_provider,
)

# Backward-compatible exports.
from .providers import ADAPTERS, fetch_jobs
from .extended import fetch_extended

__all__ = [
    "PROVIDERS",
    "EXTENDED",
    "ProviderDefinition",
    "ProviderReadiness",
    "fetch_provider",
    "get_provider_codes",
    "get_ready_provider_codes",
    "get_provider_definitions",
    "get_provider_definition",
    "get_provider_metadata",
    "get_provider_status",
    "get_provider_readiness",
    "is_supported_provider",
    "ADAPTERS",
    "fetch_jobs",
    "fetch_extended",
]
