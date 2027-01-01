
"""Shared Pydantic domain models and SQLAlchemy ORM models.

TechBank Global + Global Job Tracker.
"""

from __future__ import annotations

import uuid

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from sqlalchemy import (
    String,
    Text,
    ForeignKey,
    DateTime,
    Boolean,
    Integer,
    Numeric,
    JSON,
    UniqueConstraint,
    Index,
    Uuid,
    func,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

# IMPORTANT:
# All SQLAlchemy models must use the same shared DeclarativeBase.
from .db_base import Base


# ============================================================
# PART 1: TECHBANK GLOBAL PYDANTIC DOMAIN MODELS
# ============================================================


class CandidateProfile(BaseModel):
    """The candidate the agents work for."""

    name: str
    headline: str
    current_title: str
    location: str = ""
    contact: str = ""
    experience_summary: str = ""
    years_experience: Optional[int] = None
    core_skills: List[str] = Field(default_factory=list)
    leadership_skills: List[str] = Field(default_factory=list)
    target_roles: List[str] = Field(default_factory=list)
    key_achievements: List[str] = Field(default_factory=list)
    resume_text: str = ""
    resume_loaded: bool = False


class JobPosting(BaseModel):
    """Normalized job posting from any supported board."""

    id: str
    title: str
    company: str
    location: str = "Not specified"
    remote: bool = False
    work_type: str = "unknown"
    url: str = ""
    apply_url: str = ""
    salary: str = "Not specified"
    description: str = ""
    source: str = "unknown"
    posted_date: Optional[str] = None
    quick_score: Optional[float] = None


class SearchRequest(BaseModel):
    """Parameters for the Job Search Agent."""

    keywords: str = ""
    location: str = ""
    country: str = ""
    work_types: List[str] = Field(default_factory=list)
    remote_only: Optional[bool] = None
    fan_out: bool = True
    limit: int = Field(default=40, ge=5, le=100)
    sources: List[str] = Field(default_factory=list)
    posted_within_days: int = Field(default=0, ge=0, le=90)
    exclude_keywords: str = ""


class MatchAnalysis(BaseModel):
    """Result of the Match Evaluation Agent."""

    match_score: float
    matching_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    salary_information: str = "Not specified"
    reasons_for_recommendation: List[str] = Field(default_factory=list)
    remote_suitable: bool = False
    recommendation: str = ""
    score_breakdown: Dict[str, float] = Field(default_factory=dict)
    semantic_similarity: Optional[float] = None
    analysis_mode: str = "heuristic"


class OptimizedResume(BaseModel):
    professional_summary: str = ""
    core_competencies: List[str] = Field(default_factory=list)
    technical_skills: List[str] = Field(default_factory=list)
    key_achievements: List[str] = Field(default_factory=list)
    project_highlights: List[str] = Field(default_factory=list)


class ResumeTailoringReport(BaseModel):
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    ats_keywords: List[str] = Field(default_factory=list)
    leadership_responsibilities: List[str] = Field(default_factory=list)
    before_summary: str = ""
    after_summary: str = ""
    added_keywords: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    ats_match_percentage: float = 0.0
    suggested_improvements: List[str] = Field(default_factory=list)
    optimized_resume: OptimizedResume = Field(
        default_factory=OptimizedResume
    )
    analysis_mode: str = "heuristic"


class CoverLetter(BaseModel):
    content: str
    tone: str = "formal"
    analysis_mode: str = "heuristic"


class InterviewQuestion(BaseModel):
    question: str
    suggested_answer: str = ""


class InterviewPrep(BaseModel):
    technical_questions: List[InterviewQuestion] = Field(
        default_factory=list
    )
    system_design_questions: List[InterviewQuestion] = Field(
        default_factory=list
    )
    behavioral_questions: List[InterviewQuestion] = Field(
        default_factory=list
    )
    architecture_leadership_questions: List[InterviewQuestion] = Field(
        default_factory=list
    )
    analysis_mode: str = "heuristic"


# ============================================================
# PART 2: APPLICATION TRACKER MODELS
# ============================================================


class TrackedApplicationCreate(BaseModel):
    company: str
    position: str
    location: str = "Not specified"
    apply_url: str = ""
    match_score: Optional[float] = None
    ats_score: Optional[float] = None
    resume_version: str = "v1"
    notes: str = ""
    allow_duplicate: bool = False


class TrackedApplicationUpdate(BaseModel):
    application_status: Optional[str] = None
    interview_status: Optional[str] = None
    resume_version: Optional[str] = None
    notes: Optional[str] = None
    match_score: Optional[float] = None
    ats_score: Optional[float] = None
    interview_date: Optional[str] = None


class TrackedApplication(BaseModel):
    id: int
    company: str
    position: str
    location: str
    apply_url: str
    match_score: Optional[float] = None
    ats_score: Optional[float] = None
    resume_version: str = ""
    application_status: str = "Not Applied"
    interview_status: str = "None"
    interview_date: Optional[str] = None
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""


# ============================================================
# PART 3: PROFILE SETTINGS
# ============================================================


class ProfileSettings(BaseModel):
    target_roles: List[str] = Field(default_factory=list)
    must_have_skills: List[str] = Field(default_factory=list)
    nice_to_have_skills: List[str] = Field(default_factory=list)


# ============================================================
# PART 4: FEEDBACK
# ============================================================


class FeedbackPayload(BaseModel):
    job_id: str
    company: str
    title: str
    direction: str


# ============================================================
# PART 5: SAVED SEARCHES
# ============================================================


class SavedSearchCreate(BaseModel):
    name: str
    keywords: str = ""
    location: str = ""
    country: str = ""
    work_types: List[str] = Field(default_factory=list)
    remote_only: bool = False
    fan_out: bool = True
    sources: List[str] = Field(default_factory=list)


class SavedSearch(BaseModel):
    id: int
    name: str
    keywords: str
    location: str
    country: str
    work_types: List[str] = Field(default_factory=list)
    remote_only: bool = False
    fan_out: bool
    sources: List[str] = Field(default_factory=list)
    created_at: str = ""


# ============================================================
# PART 6: CHAT
# ============================================================


class ChatTurn(BaseModel):
    message: str
    mode: str = "interviewer"


# ============================================================
# PART 7: RESUME VERSIONING
# ============================================================


class ResumeVersionCreate(BaseModel):
    label: str = "v1"


# ============================================================
# PART 8: CAREER GAP ANALYSIS
# ============================================================


class CareerGap(BaseModel):
    skill: str
    frequency: int
    percent: float


# ============================================================
# PART 9: AUTHENTICATION AND RBAC
# ============================================================


USER_ROLES = ["candidate", "recruiter", "admin"]

USER_STATUSES = ["Active", "Pending", "Disabled"]


class UserRegister(BaseModel):
    name: str
    email: str
    password: str
    role: str = "candidate"


class UserLogin(BaseModel):
    email: str
    password: str


class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    role: str = "recruiter"


class UserStatusUpdate(BaseModel):
    status: str


class User(BaseModel):
    id: int
    name: str
    email: str
    role: str
    status: str
    candidate_id: Optional[int] = None
    created_at: str = ""


class TokenResponse(BaseModel):
    token: str
    user: User


# ============================================================
# PART 10: RECRUITMENT PLATFORM
# ============================================================


PIPELINE_STAGES = [
    "Sourced",
    "Applied",
    "Screening",
    "Shortlisted",
    "Interview",
    "Offer",
    "Hired",
    "Rejected",
]

CANDIDATE_STATUSES = [
    "Active",
    "On Hold",
    "Placed",
    "Archived",
]

CLIENT_STATUSES = [
    "Active",
    "Inactive",
]

VACANCY_STATUSES = [
    "Open",
    "On Hold",
    "Filled",
    "Closed",
]


class CandidateCreate(BaseModel):
    name: str
    email: str = ""
    phone: str = ""
    location: str = ""
    current_title: str = ""
    years_experience: Optional[int] = None
    skills: List[str] = Field(default_factory=list)
    source: str = "Manual"
    notes: str = ""


class CandidateUpdate(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    current_title: Optional[str] = None
    years_experience: Optional[int] = None
    skills: Optional[List[str]] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class Candidate(BaseModel):
    id: int
    name: str
    email: str = ""
    phone: str = ""
    location: str = ""
    current_title: str = ""
    years_experience: Optional[int] = None
    skills: List[str] = Field(default_factory=list)
    resume_text: str = ""
    resume_filename: str = ""
    source: str = ""
    status: str = "Active"
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""


class ClientCreate(BaseModel):
    name: str
    industry: str = ""
    location: str = ""
    website: str = ""
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    notes: str = ""


class ClientUpdate(BaseModel):
    industry: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class Client(BaseModel):
    id: int
    name: str
    industry: str = ""
    location: str = ""
    website: str = ""
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    status: str = "Active"
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""


class VacancyCreate(BaseModel):
    client_id: int
    title: str
    description: str = ""
    location: str = ""
    country: str = ""
    work_type: str = "onsite"
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    required_skills: List[str] = Field(default_factory=list)
    nice_skills: List[str] = Field(default_factory=list)


class VacancyUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    work_type: Optional[str] = None
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    required_skills: Optional[List[str]] = None
    nice_skills: Optional[List[str]] = None
    status: Optional[str] = None


class Vacancy(BaseModel):
    id: int
    client_id: int
    client_name: str = ""
    title: str
    description: str = ""
    location: str = ""
    country: str = ""
    work_type: str = "onsite"
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    required_skills: List[str] = Field(default_factory=list)
    nice_skills: List[str] = Field(default_factory=list)
    status: str = "Open"
    created_at: str = ""
    updated_at: str = ""


class PipelineCreate(BaseModel):
    candidate_id: int
    vacancy_id: int
    stage: str = "Sourced"
    notes: str = ""


class PipelineUpdate(BaseModel):
    stage: Optional[str] = None
    notes: Optional[str] = None
    match_score: Optional[float] = None
    interview_date: Optional[str] = None


class PipelineEntry(BaseModel):
    id: int
    candidate_id: int
    vacancy_id: int
    candidate_name: str = ""
    candidate_title: str = ""
    vacancy_title: str = ""
    client_name: str = ""
    stage: str
    match_score: Optional[float] = None
    interview_date: Optional[str] = None
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""


class PortalApply(BaseModel):
    vacancy_id: int
    name: str
    email: str
    phone: str = ""
    location: str = ""
    current_title: str = ""
    message: str = ""


class CandidateEvaluation(BaseModel):
    match_score: float
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    title_alignment: float = 0.0
    recommendation: str = ""
    verdict: str = ""
    resume_score: float = 0.0
    matching_jobs: int = 0
    interview_readiness: float = 0.0


# ============================================================
# PART 11: GLOBAL JOB TRACKER SQLALCHEMY ORM MODELS
# ============================================================


class Identified:
    """Shared UUID and creation timestamp fields."""

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


# ============================================================
# SOURCE
# ============================================================


class Source(Identified, Base):
    __tablename__ = "sources"

    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
    )

    source_type: Mapped[str] = mapped_column(
        String(30),
        default="API",
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    jobs: Mapped[list["Job"]] = relationship(
        back_populates="source",
    )


# ============================================================
# COUNTRY
# ============================================================


class Country(Base):
    __tablename__ = "countries"

    code: Mapped[str] = mapped_column(
        String(2),
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
    )

    locations: Mapped[list["Location"]] = relationship(
        back_populates="country",
    )


# ============================================================
# LOCATION
# ============================================================


class Location(Identified, Base):
    __tablename__ = "locations"

    __table_args__ = (
        UniqueConstraint(
            "country_code",
            "city",
            name="uq_locations_country_city",
        ),
    )

    country_code: Mapped[str] = mapped_column(
        ForeignKey("countries.code"),
        nullable=False,
        index=True,
    )

    city: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    country: Mapped["Country"] = relationship(
        back_populates="locations",
    )

    jobs: Mapped[list["Job"]] = relationship(
        back_populates="location",
    )


# ============================================================
# JOB
# ============================================================


class Job(Identified, Base):
    __tablename__ = "global_jobs"

    __table_args__ = (
        UniqueConstraint(
            "source_id",
            "external_id",
            name="uq_global_jobs_source_external_id",
        ),
        Index(
            "ix_global_jobs_country_status",
            "country_code",
            "status",
        ),
    )

    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id"),
        nullable=False,
        index=True,
    )

    external_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    company_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    job_url: Mapped[str] = mapped_column(
        String(1500),
        nullable=False,
    )

    country_code: Mapped[str | None] = mapped_column(
        ForeignKey("countries.code"),
        nullable=True,
        index=True,
    )

    location_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("locations.id"),
        nullable=True,
        index=True,
    )

    job_type: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    work_mode: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    experience_level: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    min_experience_years: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    max_experience_years: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    min_salary: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )

    max_salary: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )

    salary_currency: Mapped[str | None] = mapped_column(
        String(3),
        nullable=True,
    )

    skills: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    visa_sponsorship: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    is_remote: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    posted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="ACTIVE",
        nullable=False,
        index=True,
    )

    canonical_fingerprint: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True,
    )

    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        index=True,
    )

    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    verification_status: Mapped[str] = mapped_column(
        String(30),
        default="UNVERIFIED",
        nullable=False,
    )

    source: Mapped["Source"] = relationship(
        back_populates="jobs",
    )

    location: Mapped["Location | None"] = relationship(
        back_populates="jobs",
    )

    applications: Mapped[list["Application"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


# ============================================================
# JOB APPLICATION
# ============================================================


class Application(Identified, Base):
    __tablename__ = "global_applications"

    __table_args__ = (
        UniqueConstraint(
            "job_id",
            "user_sub",
            name="uq_global_applications_job_user",
        ),
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("global_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user_sub: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    candidate_email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="SAVED",
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    follow_up_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    job: Mapped["Job"] = relationship(
        back_populates="applications",
    )


# ============================================================
# INGESTION RUN
# ============================================================


class IngestionRun(Identified, Base):
    __tablename__ = "ingestion_runs"

    source_code: Mapped[str] = mapped_column(
        String(50),
        index=True,
        nullable=False,
    )

    task_id: Mapped[str | None] = mapped_column(
        String(100),
        index=True,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="RUNNING",
        nullable=False,
    )

    fetched: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    inserted: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    updated: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    failed: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


# ============================================================
# PART 12: V5 INTELLIGENCE, STAFFING AND OUTREACH ORM MODELS
# ============================================================


class HiringSignal(Identified, Base):
    """Aggregated hiring activity and company hiring signals."""

    __tablename__ = "hiring_signals"

    company_key: Mapped[str] = mapped_column(
        String(255),
        index=True,
        nullable=False,
    )

    company_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    active_jobs: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    recent_jobs: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    rationale: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )


class Contact(Identified, Base):
    """Recruiter or business contact belonging to a user."""

    __tablename__ = "contacts"

    owner_sub: Mapped[str] = mapped_column(
        String(255),
        index=True,
        nullable=False,
    )

    company_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    role: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    outreach_activities: Mapped[list["OutreachActivity"]] = relationship(
        back_populates="contact",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class OutreachActivity(Identified, Base):
    """Tracks outreach activities performed against contacts."""

    __tablename__ = "outreach_activities"

    owner_sub: Mapped[str] = mapped_column(
        String(255),
        index=True,
        nullable=False,
    )

    contact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("contacts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    channel: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="DRAFT",
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    follow_up_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    contact: Mapped["Contact"] = relationship(
        back_populates="outreach_activities",
    )


class CandidateProfileRecord(Identified, Base):
    """
    SQLAlchemy database record for candidate profile intelligence.

    CandidateProfile remains the existing Pydantic domain model.
    """

    __tablename__ = "candidate_profiles"

    owner_sub: Mapped[str] = mapped_column(
        String(255),
        index=True,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    skills: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    experience_years: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    country_code: Mapped[str | None] = mapped_column(
        ForeignKey("countries.code"),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )


class CompanySnapshot(Identified, Base):
    """Historical snapshot of a company's hiring activity."""

    __tablename__ = "company_snapshots"

    company_key: Mapped[str] = mapped_column(
        String(255),
        index=True,
        nullable=False,
    )

    company_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
        nullable=False,
    )

    active_jobs: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    recent_jobs: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )


class LeadAssessment(Identified, Base):
    """AI-generated assessment of a potential recruitment lead."""

    __tablename__ = "lead_assessments"

    company_key: Mapped[str] = mapped_column(
        String(255),
        index=True,
        nullable=False,
    )

    score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    confidence: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    factors: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )
