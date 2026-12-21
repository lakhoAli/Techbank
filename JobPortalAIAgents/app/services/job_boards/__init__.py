"""Job board providers.

All providers are read-only: they issue HTTP GET requests to public job APIs
and never authenticate or act on the user's behalf.
"""

from app.services.job_boards.adzuna import AdzunaProvider
from app.services.job_boards.arbeitnow import ArbeitnowProvider
from app.services.job_boards.base import JobBoardProvider
from app.services.job_boards.greenhouse import GreenhouseProvider
from app.services.job_boards.himalayas import HimalayasProvider
from app.services.job_boards.jobicy import JobicyProvider
from app.services.job_boards.lever import LeverProvider
from app.services.job_boards.remotive import RemotiveProvider
from app.services.job_boards.remoteok import RemoteOKProvider

ALL_PROVIDERS = [
    RemotiveProvider,
    ArbeitnowProvider,
    RemoteOKProvider,
    JobicyProvider,
    HimalayasProvider,
    AdzunaProvider,
    GreenhouseProvider,
    LeverProvider,
]

__all__ = [
    "JobBoardProvider",
    "RemotiveProvider",
    "ArbeitnowProvider",
    "RemoteOKProvider",
    "JobicyProvider",
    "HimalayasProvider",
    "AdzunaProvider",
    "GreenhouseProvider",
    "LeverProvider",
    "ALL_PROVIDERS",
]
