
"""
TechBank Global platform catalog.

Responsibilities:
1. Maintain metadata for automated job providers.
2. Maintain external search-link platforms.
3. Generate supported public search URLs.
4. Distinguish automated ingestion from manual search links.

SEARCH_LINK platforms deliberately do not scrape websites.
"""

from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException


# ---------------------------------------------------------
# Platform catalog
# ---------------------------------------------------------

# Format:
# CODE: (Display Name, Integration Type, Homepage, Region)

PLATFORMS = {

    # -----------------------------------------------------
    # Automated providers - API
    # -----------------------------------------------------

    "REMOTEOK": (
        "RemoteOK",
        "API",
        "https://remoteok.com/",
        "remote",
    ),

    "ARBEITNOW": (
        "Arbeitnow",
        "API",
        "https://www.arbeitnow.com/",
        "europe",
    ),

    "REMOTIVE": (
        "Remotive",
        "API",
        "https://remotive.com/",
        "remote",
    ),

    "JOBICY": (
        "Jobicy",
        "API",
        "https://jobicy.com/",
        "remote",
    ),

    "ADZUNA": (
        "Adzuna",
        "API",
        "https://www.adzuna.com/",
        "global",
    ),

    "JOOBLE": (
        "Jooble",
        "API",
        "https://jooble.org/",
        "global",
    ),

    "USAJOBS": (
        "USAJOBS",
        "API",
        "https://www.usajobs.gov/",
        "us",
    ),

    "REED": (
        "Reed",
        "API",
        "https://www.reed.co.uk/",
        "uk",
    ),

    # -----------------------------------------------------
    # Automated providers - API / RSS / ATS
    # -----------------------------------------------------

    "HIMALAYAS": (
        "Himalayas",
        "API",
        "https://himalayas.app/jobs",
        "remote",
    ),

    "WEWORKREMOTELY": (
        "We Work Remotely",
        "RSS",
        "https://weworkremotely.com/remote-jobs",
        "remote",
    ),

    "GREENHOUSE": (
        "Greenhouse",
        "ATS",
        "https://job-boards.greenhouse.io/",
        "global",
    ),

    "LEVER": (
        "Lever",
        "ATS",
        "https://jobs.lever.co/",
        "global",
    ),

    # -----------------------------------------------------
    # External search-link platforms
    # No automated scraping or ingestion.
    # -----------------------------------------------------

    "LINKEDIN": (
        "LinkedIn Jobs",
        "SEARCH_LINK",
        "https://www.linkedin.com/jobs/search/",
        "global",
    ),

    "INDEED": (
        "Indeed",
        "SEARCH_LINK",
        "https://www.indeed.com/jobs",
        "global",
    ),

    "GLASSDOOR": (
        "Glassdoor",
        "SEARCH_LINK",
        "https://www.glassdoor.com/Job/index.htm",
        "global",
    ),

    "BAYT": (
        "Bayt",
        "SEARCH_LINK",
        "https://www.bayt.com/en/jobs/",
        "middle-east",
    ),

    "GULFTALENT": (
        "GulfTalent",
        "SEARCH_LINK",
        "https://www.gulftalent.com/jobs",
        "middle-east",
    ),

    "NAUKRIGULF": (
        "NaukriGulf",
        "SEARCH_LINK",
        "https://www.naukrigulf.com/",
        "middle-east",
    ),

    "DICE": (
        "Dice",
        "SEARCH_LINK",
        "https://www.dice.com/jobs",
        "us",
    ),

    "WELLFOUND": (
        "Wellfound",
        "SEARCH_LINK",
        "https://wellfound.com/jobs",
        "global",
    ),

    "WORKINGNOMADS": (
        "Working Nomads",
        "SEARCH_LINK",
        "https://www.workingnomads.com/jobs",
        "remote",
    ),

    "REMOTECO": (
        "Remote.co",
        "SEARCH_LINK",
        "https://remote.co/remote-jobs/",
        "remote",
    ),

    "ROZEE": (
        "Rozee.pk",
        "SEARCH_LINK",
        "https://www.rozee.pk/",
        "pakistan",
    ),

    "MUSTAKBIL": (
        "Mustakbil",
        "SEARCH_LINK",
        "https://www.mustakbil.com/jobs/pakistan",
        "pakistan",
    ),

    "BRIGHTSPYRE": (
        "BrightSpyre",
        "SEARCH_LINK",
        "https://www.brightspyre.com/",
        "pakistan",
    ),

    "EURES": (
        "EURES",
        "SEARCH_LINK",
        "https://eures.europa.eu/",
        "europe",
    ),

    "STEPSTONE": (
        "StepStone",
        "SEARCH_LINK",
        "https://www.stepstone.de/",
        "germany",
    ),

    "XING": (
        "XING Jobs",
        "SEARCH_LINK",
        "https://www.xing.com/jobs",
        "germany",
    ),

    "JOBBANKCANADA": (
        "Job Bank Canada",
        "SEARCH_LINK",
        "https://www.jobbank.gc.ca/jobsearch/jobsearch",
        "canada",
    ),

    "SEEK": (
        "SEEK",
        "SEARCH_LINK",
        "https://www.seek.com.au/",
        "australia",
    ),

    # -----------------------------------------------------
    # Internal source
    # -----------------------------------------------------

    "MANUAL": (
        "Manual",
        "MANUAL",
        "",
        "global",
    ),
}


# ---------------------------------------------------------
# Integration classifications
# ---------------------------------------------------------

AUTOMATED_TYPES = {
    "API",
    "RSS",
    "ATS",
}

SEARCH_LINK_TYPE = "SEARCH_LINK"


def get_automated_platform_codes():
    """Return platform codes supported for automated ingestion."""

    return {
        code
        for code, (_, kind, _, _) in PLATFORMS.items()
        if kind in AUTOMATED_TYPES
    }


def get_search_link_platform_codes():
    """Return external platforms that use manual search links."""

    return {
        code
        for code, (_, kind, _, _) in PLATFORMS.items()
        if kind == SEARCH_LINK_TYPE
    }


def get_platform_metadata(code):
    """Return metadata for a platform."""

    normalized_code = code.strip().upper()

    platform = PLATFORMS.get(normalized_code)

    if platform is None:
        return None

    name, kind, url, region = platform

    return {
        "code": normalized_code,
        "name": name,
        "integration_type": kind,
        "homepage": url,
        "region": region,
        "automated": kind in AUTOMATED_TYPES,
    }


# ---------------------------------------------------------
# FastAPI router
# ---------------------------------------------------------

router = APIRouter(
    prefix="/api/platforms",
    tags=["Job Platforms"],
)


# ---------------------------------------------------------
# List platforms
# ---------------------------------------------------------

@router.get("")
def list_platforms():
    """
    Return all available job platforms.

    Includes automated integrations and external
    search-link platforms.
    """

    return [
        get_platform_metadata(code)
        for code in PLATFORMS
    ]


# ---------------------------------------------------------
# External search links
# ---------------------------------------------------------

@router.get("/{code}/search-link")
def search_link(
    code: str,
    keyword: str = "Java Developer",
    location: str = "Pakistan",
):
    """
    Generate a public search URL.

    Only SEARCH_LINK platforms are supported here.
    Automated providers must use the ingestion system.
    """

    normalized_code = code.strip().upper()

    platform = PLATFORMS.get(normalized_code)

    if platform is None:
        raise HTTPException(
            status_code=404,
            detail="Unknown platform",
        )

    name, kind, url, region = platform

    if kind != SEARCH_LINK_TYPE:
        raise HTTPException(
            status_code=400,
            detail="This platform uses automated ingestion",
        )

    if not url:
        raise HTTPException(
            status_code=400,
            detail="No public search URL configured",
        )

    # Only encode query parameters whose formats are known.
    params = None

    if normalized_code == "LINKEDIN":
        params = {
            "keywords": keyword,
            "location": location,
            "f_TPR": "r604800",
        }

    elif normalized_code == "INDEED":
        params = {
            "q": keyword,
            "l": location,
        }

    elif normalized_code == "DICE":
        params = {
            "q": keyword,
            "location": location,
        }

    elif normalized_code == "JOBBANKCANADA":
        params = {
            "searchstring": keyword,
        }

    search_url = url

    if params:
        search_url = f"{url}?{urlencode(params)}"

    return {
        "source": normalized_code,
        "name": name,
        "url": search_url,
        "keyword": keyword,
        "location": location,
        "region": region,
        "note": (
            "Search link only. If filters are not encoded, "
            "enter them on the destination site."
        ),
    }
