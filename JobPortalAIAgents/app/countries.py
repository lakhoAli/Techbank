"""Country catalog and matching helpers for location-aware job search."""

from __future__ import annotations

from typing import Dict, List, Optional

# Curated country list (code -> display name + location aliases).
COUNTRIES: List[Dict[str, object]] = [
    {"code": "any", "name": "Anywhere (no country filter)", "aliases": []},
    {"code": "us", "name": "United States", "aliases": ["usa", "united states", "u.s.", "america"]},
    {"code": "gb", "name": "United Kingdom", "aliases": ["uk", "united kingdom", "britain", "england", "scotland"]},
    {"code": "de", "name": "Germany", "aliases": ["germany", "deutschland"]},
    {"code": "pk", "name": "Pakistan", "aliases": ["pakistan", "karachi", "lahore", "islamabad"]},
    {"code": "sa", "name": "Saudi Arabia", "aliases": ["saudi arabia", "saudi", "ksa", "riyadh", "jeddah"]},
    {"code": "ae", "name": "United Arab Emirates", "aliases": ["uae", "united arab emirates", "dubai", "abu dhabi", "sharjah"]},
    {"code": "qa", "name": "Qatar", "aliases": ["qatar", "doha"]},
    {"code": "in", "name": "India", "aliases": ["india", "bangalore", "bengaluru", "hyderabad", "pune", "mumbai", "delhi"]},
    {"code": "ca", "name": "Canada", "aliases": ["canada", "toronto", "vancouver", "montreal"]},
    {"code": "au", "name": "Australia", "aliases": ["australia", "sydney", "melbourne"]},
    {"code": "nl", "name": "Netherlands", "aliases": ["netherlands", "amsterdam", "holland"]},
    {"code": "sg", "name": "Singapore", "aliases": ["singapore"]},
    {"code": "pl", "name": "Poland", "aliases": ["poland", "warsaw", "krakow"]},
    {"code": "eg", "name": "Egypt", "aliases": ["egypt", "cairo"]},
    {"code": "tr", "name": "Turkey", "aliases": ["turkey", "istanbul"]},
]

# Location strings that mean "open to candidates anywhere".
_GENERIC_MARKERS = ("worldwide", "anywhere", "global", "earth")


def country_by_code(code: str) -> Optional[Dict[str, object]]:
    """Return the country entry for a code ('' and 'any' return None)."""
    if not code or str(code).strip().lower() == "any":
        return None
    normalized = str(code).strip().lower()
    for country in COUNTRIES:
        if country["code"] == normalized:
            return country
    return None


def matches_country(location_text: str, country: Dict[str, object]) -> bool:
    """True when the location string mentions the country or one of its aliases."""
    lowered = (location_text or "").lower()
    name = str(country["name"]).lower()
    aliases = [name] + [str(a).lower() for a in country.get("aliases", [])]  # type: ignore[arg-type]
    return any(alias in lowered for alias in aliases)


def is_generic_remote(location_text: str) -> bool:
    """True when a remote role is open to candidates anywhere (not region-pinned)."""
    lowered = (location_text or "").strip().lower()
    if not lowered or lowered in {"not specified", "unknown", ""}:
        return False
    if lowered == "remote" or lowered.startswith("remote -") or lowered == "100% remote":
        return True
    return any(marker in lowered for marker in _GENERIC_MARKERS)


def filter_jobs_by_country(jobs: List, country: Dict[str, object]) -> List:
    """Keep jobs located in the selected country plus worldwide remote roles.

    Roles pinned to other countries are removed. Remote roles that are open
    anywhere are always kept (they are valid for the candidate regardless of
    the selected country). Hybrid/onsite roles must be located in the
    selected country.
    """
    return [
        job
        for job in jobs
        if matches_country(job.location, country)
        or (
            getattr(job, "work_type", "unknown") == "remote"
            and is_generic_remote(job.location)
        )
    ]
