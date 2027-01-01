
"""Initial unified TechBank Global database schema.

Revision ID: 0001
Revises:
"""

from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():

    # =====================================================
    # COUNTRIES
    # =====================================================

    op.create_table(
        "countries",
        sa.Column("code", sa.String(2), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
    )

    # =====================================================
    # SOURCES
    # =====================================================

    op.create_table(
        "sources",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_sources_code",
        "sources",
        ["code"],
        unique=True,
    )

    # =====================================================
    # LOCATIONS
    # =====================================================

    op.create_table(
        "locations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("country_code", sa.String(2), nullable=False),
        sa.Column("city", sa.String(120), nullable=False),

        sa.ForeignKeyConstraint(
            ["country_code"],
            ["countries.code"],
        ),

        sa.PrimaryKeyConstraint("id"),

        sa.UniqueConstraint(
            "country_code",
            "city",
            name="uq_locations_country_city",
        ),
    )

    op.create_index(
        "ix_locations_country_code",
        "locations",
        ["country_code"],
    )

    # =====================================================
    # JOBS
    # =====================================================

    op.create_table(
        "jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(255), nullable=False),

        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("job_url", sa.String(1500), nullable=False),

        sa.Column("country_code", sa.String(2), nullable=True),
        sa.Column("location_id", sa.Uuid(), nullable=True),

        sa.Column("job_type", sa.String(30), nullable=True),
        sa.Column("work_mode", sa.String(30), nullable=True),
        sa.Column("experience_level", sa.String(30), nullable=True),

        sa.Column("min_experience_years", sa.Integer(), nullable=True),
        sa.Column("max_experience_years", sa.Integer(), nullable=True),

        sa.Column("min_salary", sa.Numeric(14, 2), nullable=True),
        sa.Column("max_salary", sa.Numeric(14, 2), nullable=True),
        sa.Column("salary_currency", sa.String(3), nullable=True),

        sa.Column("skills", sa.JSON(), nullable=False),

        sa.Column("visa_sponsorship", sa.Boolean(), nullable=True),
        sa.Column("is_remote", sa.Boolean(), nullable=False),

        sa.Column(
            "posted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column("status", sa.String(30), nullable=False),

        sa.Column(
            "canonical_fingerprint",
            sa.String(64),
            nullable=True,
        ),

        sa.Column("duplicate_of_id", sa.Uuid(), nullable=True),

        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "verification_status",
            sa.String(30),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["source_id"],
            ["sources.id"],
        ),

        sa.ForeignKeyConstraint(
            ["country_code"],
            ["countries.code"],
        ),

        sa.ForeignKeyConstraint(
            ["location_id"],
            ["locations.id"],
        ),

        sa.PrimaryKeyConstraint("id"),

        sa.UniqueConstraint(
            "source_id",
            "external_id",
            name="uq_jobs_source_external_id",
        ),
    )

    # Individual indexes from index=True in models.py

    op.create_index("ix_jobs_source_id", "jobs", ["source_id"])
    op.create_index("ix_jobs_title", "jobs", ["title"])
    op.create_index("ix_jobs_company_name", "jobs", ["company_name"])
    op.create_index("ix_jobs_country_code", "jobs", ["country_code"])
    op.create_index("ix_jobs_location_id", "jobs", ["location_id"])
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index(
        "ix_jobs_canonical_fingerprint",
        "jobs",
        ["canonical_fingerprint"],
    )
    op.create_index(
        "ix_jobs_duplicate_of_id",
        "jobs",
        ["duplicate_of_id"],
    )

    # Composite index from models.py

    op.create_index(
        "ix_jobs_country_status",
        "jobs",
        ["country_code", "status"],
    )

    # =====================================================
    # APPLICATIONS
    # =====================================================

    op.create_table(
        "applications",
        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("user_sub", sa.String(255), nullable=False),
        sa.Column("candidate_email", sa.String(255), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),

        sa.Column(
            "follow_up_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.ForeignKeyConstraint(
            ["job_id"],
            ["jobs.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("id"),

        sa.UniqueConstraint(
            "job_id",
            "user_sub",
            name="uq_applications_job_user",
        ),
    )

    op.create_index(
        "ix_applications_job_id",
        "applications",
        ["job_id"],
    )

    op.create_index(
        "ix_applications_user_sub",
        "applications",
        ["user_sub"],
    )

    # =====================================================
    # INGESTION RUNS
    # =====================================================

    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("source_code", sa.String(50), nullable=False),
        sa.Column("task_id", sa.String(100), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),

        sa.Column("fetched", sa.Integer(), nullable=False),
        sa.Column("inserted", sa.Integer(), nullable=False),
        sa.Column("updated", sa.Integer(), nullable=False),
        sa.Column("failed", sa.Integer(), nullable=False),

        sa.Column("error", sa.Text(), nullable=True),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_ingestion_runs_source_code",
        "ingestion_runs",
        ["source_code"],
    )

    op.create_index(
        "ix_ingestion_runs_task_id",
        "ingestion_runs",
        ["task_id"],
    )

    # =====================================================
    # HIRING SIGNALS
    # =====================================================

    op.create_table(
        "hiring_signals",
        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("company_key", sa.String(255), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("active_jobs", sa.Integer(), nullable=False),
        sa.Column("recent_jobs", sa.Integer(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("rationale", sa.JSON(), nullable=False),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_hiring_signals_company_key",
        "hiring_signals",
        ["company_key"],
    )

    # =====================================================
    # CONTACTS
    # =====================================================

    op.create_table(
        "contacts",
        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("owner_sub", sa.String(255), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("role", sa.String(120), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_contacts_owner_sub",
        "contacts",
        ["owner_sub"],
    )

    # =====================================================
    # OUTREACH ACTIVITIES
    # =====================================================

    op.create_table(
        "outreach_activities",
        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("owner_sub", sa.String(255), nullable=False),
        sa.Column("contact_id", sa.Uuid(), nullable=False),
        sa.Column("channel", sa.String(30), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),

        sa.Column(
            "follow_up_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.ForeignKeyConstraint(
            ["contact_id"],
            ["contacts.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_outreach_activities_owner_sub",
        "outreach_activities",
        ["owner_sub"],
    )

    op.create_index(
        "ix_outreach_activities_contact_id",
        "outreach_activities",
        ["contact_id"],
    )

    # =====================================================
    # CANDIDATE PROFILES
    # =====================================================

    op.create_table(
        "candidate_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("owner_sub", sa.String(255), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("experience_years", sa.Integer(), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),

        sa.ForeignKeyConstraint(
            ["country_code"],
            ["countries.code"],
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_candidate_profiles_owner_sub",
        "candidate_profiles",
        ["owner_sub"],
    )

    # =====================================================
    # COMPANY SNAPSHOTS
    # =====================================================

    op.create_table(
        "company_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("company_key", sa.String(255), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),

        sa.Column(
            "observed_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("active_jobs", sa.Integer(), nullable=False),
        sa.Column("recent_jobs", sa.Integer(), nullable=False),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_company_snapshots_company_key",
        "company_snapshots",
        ["company_key"],
    )

    op.create_index(
        "ix_company_snapshots_observed_at",
        "company_snapshots",
        ["observed_at"],
    )

    # =====================================================
    # LEAD ASSESSMENTS
    # =====================================================

    op.create_table(
        "lead_assessments",
        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.Column("company_key", sa.String(255), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.String(20), nullable=False),
        sa.Column("factors", sa.JSON(), nullable=False),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_lead_assessments_company_key",
        "lead_assessments",
        ["company_key"],
    )


def downgrade():

    # Drop tables in reverse dependency order.
    # Dropping a table also drops its indexes.

    op.drop_table("lead_assessments")
    op.drop_table("company_snapshots")
    op.drop_table("candidate_profiles")
    op.drop_table("outreach_activities")
    op.drop_table("contacts")
    op.drop_table("hiring_signals")
    op.drop_table("ingestion_runs")
    op.drop_table("applications")
    op.drop_table("jobs")
    op.drop_table("locations")
    op.drop_table("sources")
    op.drop_table("countries")
