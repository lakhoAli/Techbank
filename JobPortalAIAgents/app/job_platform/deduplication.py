"""Shared duplicate detection for provider and ingestion workflows."""

from difflib import SequenceMatcher

from app.dedup import assign_group, fingerprint
from app.job_platform.normalizer import normalize_text


def _field(job, *names):
    for name in names:
        if isinstance(job, dict):
            value = job.get(name)
        else:
            value = getattr(job, name, None)

        if value is not None:
            return value

    return ""


def _identity(job):
    title = normalize_text(_field(job, "title"))
    company = normalize_text(
        _field(job, "company_name", "company")
    )
    country = normalize_text(
        _field(job, "country_code", "country")
    )

    return title, company, country


def deduplicate_jobs(jobs, similarity_threshold=0.92):
    """Remove exact and highly similar title/company duplicates.

    Keeps the first occurrence, preserving its original object type.
    """
    result = []
    identities = []

    for job in jobs:
        title, company, country = _identity(job)

        if not title or not company:
            result.append(job)
            identities.append((title, company, country))
            continue

        duplicate = False

        for old_title, old_company, old_country in identities:
            if company != old_company:
                continue

            if country and old_country and country != old_country:
                continue

            title_similarity = SequenceMatcher(
                None, title, old_title
            ).ratio()

            if title == old_title or title_similarity >= similarity_threshold:
                duplicate = True
                break

        if not duplicate:
            result.append(job)
            identities.append((title, company, country))

    return result


__all__ = [
    "assign_group",
    "fingerprint",
    "deduplicate_jobs",
]
