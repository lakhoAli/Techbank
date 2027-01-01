"""Trusted job-platform execution policies.

Do not accept arbitrary policy values from public client requests.
The API endpoint selects the policy according to its access rules.
"""

from enum import Enum


class ExecutionPolicy(str, Enum):
    PUBLIC_LIVE = "PUBLIC_LIVE"
    AI_SEARCH = "AI_SEARCH"
    INTERNAL = "INTERNAL"
    INGESTION = "INGESTION"
