
"""Reset the development job-ingestion database tables."""

from sqlalchemy import text

from app.database import engine, SessionLocal
from app.db_base import Base

# Import all ORM models so their tables are registered.
import app.models


TABLES_TO_RESET = [
    "job_applications",
    "source_jobs",
    "applications",
    "jobs",
    "locations",
    "sources",
    "countries",
]


def reset_database():
    print("Starting development database reset...")

    with engine.begin() as connection:
        # Disable FK checks temporarily for the reset.
        if engine.dialect.name == "sqlite":
            connection.execute(text("PRAGMA foreign_keys=OFF"))

        for table in TABLES_TO_RESET:
            connection.execute(
                text(f'DROP TABLE IF EXISTS "{table}"')
            )

        if engine.dialect.name == "sqlite":
            connection.execute(text("PRAGMA foreign_keys=ON"))

    # Recreate every registered ORM table.
    Base.metadata.create_all(bind=engine)

    # Seed default countries and sources.
    from app.models import Country, Source

    with SessionLocal() as db:
        countries = [
            ("PK", "Pakistan"),
            ("AE", "United Arab Emirates"),
            ("US", "United States"),
            ("GB", "United Kingdom"),
            ("CA", "Canada"),
            ("DE", "Germany"),
            ("SA", "Saudi Arabia"),
        ]

        for code, name in countries:
            exists = db.query(Country).filter_by(code=code).first()
            if not exists:
                db.add(Country(code=code, name=name))

        sources = [
            ("MANUAL", "Manual"),
            ("REMOTEOK", "RemoteOK"),
            ("ARBEITNOW", "Arbeitnow"),
            ("REMOTIVE", "Remotive"),
            ("GOOGLE_NEWS", "Google News RSS"),
            ("LINKEDIN", "LinkedIn"),
        ]

        for code, name in sources:
            exists = db.query(Source).filter_by(code=code).first()
            if not exists:
                db.add(Source(id=code, code=code, name=name, enabled=True))

        db.commit()

    print("Development database reset completed successfully.")


if __name__ == "__main__":
    reset_database()
