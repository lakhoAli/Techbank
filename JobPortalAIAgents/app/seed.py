
"""
Database seed data.

Responsibilities:
1. Seed supported countries.
2. Register all providers from the unified provider registry.
3. Preserve legacy platform records.
4. Avoid overwriting existing administrator enable/disable choices.

The unified provider registry is the source of truth
for supported external job integrations.
"""

import logging

from sqlalchemy import select

from .database import SessionLocal
from .models import Country, Source
from .platforms import PLATFORMS

from .adapters import get_provider_definitions


logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# Countries
# ---------------------------------------------------------

COUNTRIES = {
    "PK": "Pakistan",
    "AE": "United Arab Emirates",
    "US": "United States",
    "SA": "Saudi Arabia",
    "CA": "Canada",
    "GB": "United Kingdom",
    "DE": "Germany",
    "NL": "Netherlands",
    "IE": "Ireland",
    "FR": "France",
    "SE": "Sweden",
    "PL": "Poland",
}


# ---------------------------------------------------------
# Legacy sources
# ---------------------------------------------------------

# Retain older source records for backward compatibility.
# These are not automatically treated as registered providers.

LEGACY_SOURCES = {
    "LINKEDIN": "LinkedIn",
    "BAYT": "Bayt",
    "GULFTALENT": "GulfTalent",
    "EURES": "EURES",
    "MANUAL": "Manual",
}


# ---------------------------------------------------------
# Default-enabled providers
# ---------------------------------------------------------

# These defaults apply only when a Source record is created.
# Existing administrator settings are never overwritten.

DEFAULT_ENABLED_PROVIDERS = {
    "REMOTEOK",
    "ARBEITNOW",
    "JOBICY",
    "HIMALAYAS",
    "WEWORKREMOTELY",
}


# ---------------------------------------------------------
# Provider metadata
# ---------------------------------------------------------

def get_provider_metadata():

    metadata = {}

    # Preserve existing platform metadata.
    for code, details in PLATFORMS.items():

        normalized_code = code.strip().upper()

        name, kind, url, region = details

        metadata[normalized_code] = {
            "name": name,
            "source_type": kind,
            "url": url,
            "region": region,
        }

    # Unified registry supplies all supported integrations.
    for provider in get_provider_definitions():

        code = provider.code

        existing = metadata.get(code, {})

        metadata[code] = {
            "name": existing.get("name") or provider.name,
            "source_type": (
                existing.get("source_type")
                or provider.integration_type
            ),
            "url": existing.get("url"),
            "region": existing.get("region"),
        }

    return metadata


# ---------------------------------------------------------
# Seed database
# ---------------------------------------------------------

def main():

    with SessionLocal() as db:

        # Countries.
        for code, name in COUNTRIES.items():

            existing = db.get(Country, code)

            if existing is None:

                db.add(
                    Country(
                        code=code,
                        name=name,
                    )
                )

        # Provider metadata.
        provider_metadata = get_provider_metadata()

        created_sources = 0
        updated_sources = 0

        for code, metadata in provider_metadata.items():

            source = db.scalar(
                select(Source).where(
                    Source.code == code
                )
            )

            if source is None:

                source = Source(
                    code=code,
                    name=metadata["name"],
                    source_type=metadata["source_type"],
                    enabled=(
                        code in DEFAULT_ENABLED_PROVIDERS
                    ),
                )

                db.add(source)

                created_sources += 1

                logger.info(
                    "Created source: %s (enabled=%s)",
                    code,
                    source.enabled,
                )

            else:

                # Refresh descriptive metadata only.
                # Never overwrite the administrator's enabled flag.

                source.name = metadata["name"]
                source.source_type = metadata["source_type"]

                updated_sources += 1

        # Preserve legacy source records.
        for code, name in LEGACY_SOURCES.items():

            source = db.scalar(
                select(Source).where(
                    Source.code == code
                )
            )

            if source is None:

                db.add(
                    Source(
                        code=code,
                        name=name,
                        source_type="MANUAL",
                        enabled=(code == "MANUAL"),
                    )
                )

                created_sources += 1

        db.commit()

        # Report final provider status.
        registered_codes = {
            provider.code
            for provider in get_provider_definitions()
        }

        source_rows = list(
            db.scalars(
                select(Source).order_by(Source.code)
            )
        )

        logger.info("Database seeding completed")
        logger.info("Created sources: %s", created_sources)
        logger.info("Updated sources: %s", updated_sources)
        logger.info("Registered providers: %s", len(registered_codes))

        for source in source_rows:

            if source.code in registered_codes:

                logger.info(
                    "Provider: %-18s Enabled: %s",
                    source.code,
                    source.enabled,
                )


if __name__ == "__main__":
    main()
