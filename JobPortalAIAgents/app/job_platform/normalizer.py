"""Canonical job-field normalization shared by job workflows."""

import re
import unicodedata
from datetime import datetime, timezone


def _value(item, *names, default=None):
    for name in names:
        if isinstance(item, dict):
            value = item.get(name)
        else:
            value = getattr(item, name, None)

        if value is not None:
            return value

    return default


def _text(value, default=""):
    if value is None:
        return default
    return str(value).strip()


def normalize_job(item):
    """Convert a provider job or JobPosting into a common dictionary."""

    title = _text(_value(item, "title"))
    company = _text(
        _value(item, "company_name", "company", "employer")
    )

    url = _text(
        _value(item, "job_url", "apply_url", "url", "link")
    )

    description = _text(_value(item, "description"))

    country = _text(
        _value(item, "country_code", "country")
    ).upper()

    skills = _value(item, "skills", default=[])
    if not isinstance(skills, (list, tuple, set)):
        skills = []

    posted_at = _value(
        item, "posted_at", "posted_date", "publication_date"
    )

    if isinstance(posted_at, str):
        try:
            posted_at = datetime.fromisoformat(
                posted_at.replace("Z", "+00:00")
            )
        except ValueError:
            posted_at = None

    if isinstance(posted_at, datetime) and posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)

    remote = bool(
        _value(item, "is_remote", "remote", default=False)
    )

    return {
        "external_id": _text(
            _value(item, "external_id", "id")
        ),
        "title": title,
        "company_name": company,
        "job_url": url,
        "description": description,
        "posted_at": posted_at,
        "country_code": country or None,
        "is_remote": remote,
        "work_mode": _text(
            _value(item, "work_mode", "work_type")
        ).lower() or ("remote" if remote else None),
        "job_type": _text(
            _value(item, "job_type", "employment_type")
        ).upper() or None,
        "experience_level": _text(
            _value(item, "experience_level", "seniority")
        ).upper() or None,
        "skills": list(skills),
    }


def normalize_jobs(items):
    return [normalize_job(item) for item in items]


def normalize_text(value):
    value = unicodedata.normalize("NFKC", _text(value)).casefold()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()
