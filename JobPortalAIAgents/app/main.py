
from __future__ import annotations

import asyncio
import csv
import io
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from urllib.parse import urlencode
from uuid import UUID

from fastapi import Request
from fastapi import (
    FastAPI,
    APIRouter,
    Depends,
    HTTPException,
    Query,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

# =========================================================
# TECHBANK GLOBAL IMPORTS
# =========================================================

from app.agents.cover_letter_agent import CoverLetterAgent
from app.agents.interview_agent import InterviewPrepAgent
from app.ai_matching.agents.job_search_agent import JobSearchAgent
from app.ai_matching.agents.match_agent import SKILL_CONFIG, MatchAgent
from app.ai_matching.services.matching_orchestrator import MatchingOrchestrator
from app.agents.resume_agent import ResumeAgent

from app.alerts import AlertSender
from app.audit import AuditLogger
from app.chat import JobChatAgent
from app.config import DATA_DIR, DB_PATH, Settings
from app.database import TrackerDatabase
from app.middleware import RateLimitMiddleware, SafetyPathGuardMiddleware
from app.models import CandidateProfile, SearchRequest
from app.net import close_shared_client
from app.profile import load_startup_profile
from app.runtime import Runtime
from app.scheduler import run_scheduled_refresh
from app.services.safety import SafetyGuardrail

from app.api.auth_routes import router as auth_router
from app.api.recruitment_routes import router as recruitment_router
from app.api.routes import router as core_router

from app.crm import router as crm_router
from app.staffing import router as staffing_router
from app.onboarding import router as onboarding_router
from app.timesheet import router as timesheet_router
from app.billing import router as billing_router
from app.analytics import router as analytics_router
from app.automation import router as automation_router

from app.global_staffing_extension.router import router as screening_router
from app.global_staffing_extension.marketplace import router as marketplace_router

# =========================================================
# JOB TRACKER V2.0 IMPORTS
# =========================================================

from app.database import get_db
from app.config import settings as jt_settings
from app.models import (
    Job,
    Source,
    Country,
    Location,
    Application,
    IngestionRun,
)
from app.schemas import (
    JobInput,
    JobOut,
    SourceIn,
    SourceOut,
    ApplicationIn,
    ApplicationPatch,
    ApplicationOut,
)
from app.security import principal, require_admin
from app.scheduler import start as start_job_scheduler
from app.scheduler import stop as stop_job_scheduler
from app.scheduler import scheduler
from app.ai_matching.ingestion.ingestion_service import ingest
from app.dedup import assign_group
from app.tasks import (
    ingest_source_task,
    expire_stale_jobs,
)
from app.platforms import router as platform_router

# =========================================================
# CONFIGURATION
# =========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)

settings = Settings()

# =========================================================
# JOB TRACKER ROUTER
# =========================================================

job_router = APIRouter(tags=["Global Job Tracker"])


def missing(obj, label):
    if obj is None:
        raise HTTPException(404, f"{label} not found")
    return obj


def save(db: Session):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            409,
            "Duplicate record or invalid foreign key",
        ) from exc


# =========================================================
# JOB TRACKER HEALTH
# =========================================================

@job_router.get("/api/job-tracker/health")
def job_tracker_health(db: Session = Depends(get_db)):
    db.scalar(select(func.count()).select_from(Source))

    return {
        "status": "healthy",
        "scheduler_running": scheduler.running,
    }


# =========================================================
# SOURCES
# =========================================================

@job_router.get("/api/sources", response_model=list[SourceOut])
def sources(db: Session = Depends(get_db)):
    return db.scalars(
        select(Source).order_by(Source.name)
    ).all()


@job_router.post(
    "/api/sources",
    response_model=SourceOut,
    status_code=201,
)
def create_source(
    data: SourceIn,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    source = Source(**data.model_dump())
    source.code = source.code.upper()

    db.add(source)
    save(db)
    db.refresh(source)

    return source


@job_router.patch("/api/sources/{source_id}", response_model=SourceOut)
def source_status(
    source_id: UUID,
    enabled: bool,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    source = missing(db.get(Source, source_id), "Source")

    source.enabled = enabled

    save(db)
    db.refresh(source)

    return source


# =========================================================
# COUNTRIES
# =========================================================

@job_router.get("/api/locations/countries")
def countries(db: Session = Depends(get_db)):
    return [
        {"code": c.code, "name": c.name}
        for c in db.scalars(
            select(Country).order_by(Country.name)
        )
    ]


@job_router.post("/api/locations/countries", status_code=201)
def add_country(
    code: str,
    name: str,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    if len(code) != 2 or not code.isalpha():
        raise HTTPException(422, "ISO country code required")

    country = Country(
        code=code.upper(),
        name=name,
    )

    db.add(country)
    save(db)

    return {
        "code": country.code,
        "name": country.name,
    }


# =========================================================
# LOCATIONS
# =========================================================

@job_router.get("/api/locations")
def locations(
    country_code: str | None = None,
    db: Session = Depends(get_db),
):
    query = select(Location)

    if country_code:
        query = query.where(
            Location.country_code == country_code.upper()
        )

    return [
        {
            "id": str(location.id),
            "country_code": location.country_code,
            "city": location.city,
        }
        for location in db.scalars(query)
    ]


@job_router.post("/api/locations", status_code=201)
def add_location(
    country_code: str,
    city: str,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    country = missing(
        db.get(Country, country_code.upper()),
        "Country",
    )

    location = Location(
        country_code=country.code,
        city=city.strip(),
    )

    db.add(location)
    save(db)
    db.refresh(location)

    return {
        "id": str(location.id),
        "city": location.city,
        "country_code": location.country_code,
    }


# =========================================================
# CREATE JOB
# =========================================================

@job_router.post(
    "/api/jobs",
    response_model=JobOut,
    status_code=201,
)
def create_job(
    data: JobInput,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    source = missing(
        db.get(Source, data.source_id),
        "Source",
    )

    if not source.enabled:
        raise HTTPException(400, "Source disabled")

    values = data.model_dump()
    values["job_url"] = str(values["job_url"])

    job = Job(**values)

    db.add(job)
    db.flush()

    assign_group(db, job)

    save(db)
    db.refresh(job)

    return job


# =========================================================
# JOB SEARCH
# =========================================================

@job_router.get("/api/jobs/search")
async def jobs(
    request: Request,
    keyword: str | None = None,
    country_code: str | None = None,
    source_id: UUID | None = None,
    status: str = "ACTIVE",
    remote_only: bool = False,
    work_mode: str | None = None,
    city: str | None = None,
    min_salary: float | None = None,
    max_salary: float | None = None,
    salary_currency: str | None = None,
    job_type: str | None = None,
    experience_level: str | None = None,
    min_experience_years: int | None = Query(None, ge=0),
    max_experience_years: int | None = Query(None, ge=0),
    visa_sponsorship: bool | None = None,
    skills: str | None = None,
    posted_after: str | None = None,
    exclude_duplicates: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = select(Job)

    if keyword:
        query = query.where(
            or_(
                Job.title.ilike(f"%{keyword}%"),
                Job.company_name.ilike(f"%{keyword}%"),
                Job.description.ilike(f"%{keyword}%"),
            )
        )

    if country_code:
        query = query.where(
            Job.country_code == country_code.upper()
        )

    if source_id:
        query = query.where(Job.source_id == source_id)

    if status:
        query = query.where(Job.status == status.upper())

    if remote_only:
        query = query.where(Job.is_remote.is_(True))

    if work_mode:
        query = query.where(
            Job.work_mode == work_mode.upper()
        )

    if max_salary is not None:
        query = query.where(Job.min_salary <= max_salary)

    if min_salary is not None:
        query = query.where(Job.max_salary >= min_salary)

    if salary_currency:
        query = query.where(
            Job.salary_currency == salary_currency.upper()
        )

    if job_type:
        query = query.where(
            Job.job_type == job_type.upper()
        )

    if experience_level:
        query = query.where(
            Job.experience_level == experience_level.upper()
        )

    if min_experience_years is not None:
        query = query.where(
            Job.max_experience_years >= min_experience_years
        )

    if max_experience_years is not None:
        query = query.where(
            Job.min_experience_years <= max_experience_years
        )

    if visa_sponsorship is not None:
        query = query.where(
            Job.visa_sponsorship.is_(visa_sponsorship)
        )

    if skills:
        for skill in [
            item.strip()
            for item in skills.split(",")
            if item.strip()
        ]:
            if db.bind.dialect.name == "postgresql":
                from sqlalchemy import cast
                from sqlalchemy.dialects.postgresql import JSONB

                query = query.where(
                    cast(Job.skills, JSONB).contains([skill])
                )
            else:
                query = query.where(
                    Job.skills.contains([skill])
                )

    if posted_after:
        try:
            parsed = datetime.fromisoformat(
                posted_after.replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise HTTPException(
                422,
                "posted_after must be ISO-8601",
            ) from exc

        query = query.where(Job.posted_at >= parsed)

    if exclude_duplicates:
        query = query.where(
            Job.duplicate_of_id.is_(None)
        )

    if city:
        query = query.join(Job.location).where(
            Location.city.ilike(f"%{city}%")
        )

    total = (
        db.scalar(
            select(func.count()).select_from(
                query.order_by(None).subquery()
            )
        )
        or 0
    )

    items = db.scalars(
        query.order_by(
            Job.posted_at.desc().nullslast(),
            Job.created_at.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()


    # -----------------------------------------------------
    # PUBLIC_LIVE fallback
    # Existing database results always take priority.
    # -----------------------------------------------------
    live_items = None

    unsupported_live_filters = any([
        source_id is not None,
        work_mode is not None,
        min_salary is not None,
        max_salary is not None,
        salary_currency is not None,
        job_type is not None,
        experience_level is not None,
        min_experience_years is not None,
        max_experience_years is not None,
        visa_sponsorship is not None,
        skills is not None,
        posted_after is not None,
        exclude_duplicates,
    ])

    if total == 0 and keyword and not unsupported_live_filters:
        runtime = getattr(request.app.state, "runtime", None)

        if runtime is None or runtime.search_agent is None:
            raise HTTPException(
                status_code=503,
                detail="Live job search is not initialized."
            )

        search_request = SearchRequest(
            keywords=keyword.strip(),
            location=city or "",
            country=country_code or "",
            remote_only=True if remote_only else None,
            fan_out=False,
            limit=100,
        )

        try:
            # Public searches must not use the startup candidate's profile.
            external_jobs = await runtime.search_agent.search(
                search_request,
                CandidateProfile(name="Public Search", headline="", current_title=""),
                persist=False,
            )
        except Exception as exc:
            logging.getLogger(__name__).exception(
                "PUBLIC_LIVE job search failed."
            )
            raise HTTPException(
                status_code=502,
                detail="External job search is temporarily unavailable."
            ) from exc

        normalized_items = []

        for job in external_jobs:
            normalized_items.append({
                "id": job.id,
                "source_id": None,
                "external_id": job.id,
                "title": job.title,
                "company_name": job.company,
                "description": job.description,
                "job_url": job.apply_url or job.url,
                "country_code": country_code.upper() if country_code else None,
                "location_id": None,
                "job_type": None,
                "work_mode": job.work_type.upper() if job.work_type else None,
                "experience_level": None,
                "min_experience_years": None,
                "max_experience_years": None,
                "min_salary": None,
                "max_salary": None,
                "salary_currency": None,
                "skills": [],
                "visa_sponsorship": None,
                "is_remote": job.remote,
                "posted_at": job.posted_date,
                "status": "ACTIVE",
                "created_at": None,
                "source": job.source,
                "location": job.location,
                "apply_url": job.apply_url,
                "salary": job.salary,
                "quick_score": job.quick_score,
            })

        total = len(normalized_items)
        start = (page - 1) * page_size
        live_items = normalized_items[start:start + page_size]

    return {
        "items": live_items if live_items is not None else [
            JobOut.model_validate(item)
            for item in items
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (
            total + page_size - 1
        ) // page_size,
    }


# =========================================================
# JOB DETAILS
# =========================================================

@job_router.get("/api/jobs/{job_id}", response_model=JobOut, operation_id="get_global_job_by_id")
def get_job(
    job_id: UUID,
    db: Session = Depends(get_db),
):
    return missing(
        db.get(Job, job_id),
        "Job",
    )


@job_router.get("/api/jobs/{job_id}/details")
def job_details(
    job_id: UUID,
    db: Session = Depends(get_db),
):
    job = missing(
        db.get(Job, job_id),
        "Job",
    )

    result = JobOut.model_validate(job).model_dump()

    result["source_name"] = job.source.name

    return result


# =========================================================
# UPDATE JOB
# =========================================================

@job_router.patch("/api/jobs/{job_id}", response_model=JobOut)
def update_job(
    job_id: UUID,
    patch: dict,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    job = missing(db.get(Job, job_id), "Job")

    allowed = (
        set(JobInput.model_fields)
        - {"source_id", "external_id"}
        | {"status"}
    )

    if not patch or not set(patch) <= allowed:
        raise HTTPException(
            422,
            "Unsupported patch fields",
        )

    data = JobOut.model_validate(job).model_dump()
    data.update(patch)

    try:
        candidate = JobInput.model_validate({
            key: value
            for key, value in data.items()
            if key in JobInput.model_fields
        })
    except Exception as exc:
        raise HTTPException(
            422,
            "Invalid job update",
        ) from exc

    for key in patch:
        value = (
            getattr(candidate, key)
            if key != "status"
            else patch[key]
        )

        if key == "job_url":
            value = str(value)

        setattr(job, key, value)

    assign_group(db, job)

    save(db)
    db.refresh(job)

    return job


# =========================================================
# CLOSE AND DELETE JOB
# =========================================================

@job_router.patch(
    "/api/jobs/{job_id}/close",
    response_model=JobOut,
)
def close_job(
    job_id: UUID,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    job = missing(db.get(Job, job_id), "Job")

    job.status = "CLOSED"

    save(db)
    db.refresh(job)

    return job


@job_router.delete("/api/jobs/{job_id}")
def delete_job(
    job_id: UUID,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    job = missing(db.get(Job, job_id), "Job")

    db.query(Application).filter(
        Application.job_id == job_id
    ).delete()

    db.delete(job)

    save(db)

    return {"message": "Deleted"}


# =========================================================
# APPLICATIONS
# =========================================================

@job_router.post(
    "/api/applications",
    response_model=ApplicationOut,
    status_code=201,
)
def apply(
    data: ApplicationIn,
    db: Session = Depends(get_db),
    user: dict = Depends(principal),
):
    job = missing(
        db.get(Job, data.job_id),
        "Job",
    )

    if job.status != "ACTIVE":
        raise HTTPException(400, "Job inactive")

    application = Application(
        job_id=job.id,
        user_sub=user["sub"],
        candidate_email=user.get("email"),
        notes=data.notes,
    )

    db.add(application)

    save(db)
    db.refresh(application)

    return application


@job_router.get(
    "/api/applications",
    response_model=list[ApplicationOut],
)
def applications(
    db: Session = Depends(get_db),
    user: dict = Depends(principal),
):
    return db.scalars(
        select(Application)
        .where(Application.user_sub == user["sub"])
        .order_by(Application.created_at.desc())
    ).all()


@job_router.get(
    "/api/applications/{application_id}",
    response_model=ApplicationOut,
)
def application(
    application_id: UUID,
    db: Session = Depends(get_db),
    user: dict = Depends(principal),
):
    return missing(
        db.scalar(
            select(Application).where(
                Application.id == application_id,
                Application.user_sub == user["sub"],
            )
        ),
        "Application",
    )


@job_router.patch(
    "/api/applications/{application_id}",
    response_model=ApplicationOut,
)
def update_application(
    application_id: UUID,
    patch: ApplicationPatch,
    db: Session = Depends(get_db),
    user: dict = Depends(principal),
):
    item = application(application_id, db, user)

    for key, value in patch.model_dump(
        exclude_unset=True
    ).items():
        setattr(item, key, value)

    save(db)
    db.refresh(item)

    return item


@job_router.delete(
    "/api/applications/{application_id}",
)
def delete_application(
    application_id: UUID,
    db: Session = Depends(get_db),
    user: dict = Depends(principal),
):
    item = application(application_id, db, user)

    db.delete(item)
    save(db)

    return {"message": "Deleted"}


# =========================================================
# CSV EXPORT
# =========================================================

@job_router.get("/api/export/jobs")
def export_jobs(
    db: Session = Depends(get_db),
    _user=Depends(principal),
):
    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "id",
        "title",
        "company",
        "country",
        "url",
        "source",
    ])

    jobs = db.scalars(
        select(Job)
        .order_by(Job.created_at.desc())
        .limit(10000)
    )

    for job in jobs:

        def safe(value):
            text = str(value or "")

            if text.lstrip().startswith(
                ("=", "+", "-", "@", "\t", "\r")
            ):
                return "'" + text

            return text

        writer.writerow([
            safe(job.id),
            safe(job.title),
            safe(job.company_name),
            safe(job.country_code),
            safe(job.job_url),
            safe(job.source.code),
        ])

    return StreamingResponse(
        iter([output.getvalue().encode("utf-8-sig")]),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=jobs.csv"
        },
    )


# =========================================================
# LINKEDIN SEARCH
# =========================================================

@job_router.get("/api/search-links/linkedin")
def linkedin(
    keyword: str = "Java Developer",
    location: str = "Pakistan",
):
    return {
        "url": (
            "https://www.linkedin.com/jobs/search/?"
            + urlencode({
                "keywords": keyword,
                "location": location,
                "f_TPR": "r604800",
            })
        )
    }


# =========================================================
# INGESTION HISTORY
# =========================================================

@job_router.get("/api/ingestion/history")
def ingestion_history(
    source_code: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    query = (
        select(IngestionRun)
        .order_by(IngestionRun.created_at.desc())
        .limit(limit)
    )

    if source_code:
        query = query.where(
            IngestionRun.source_code == source_code.upper()
        )

    return [
        {
            "id": str(item.id),
            "source": item.source_code,
            "status": item.status,
            "fetched": item.fetched,
            "inserted": item.inserted,
            "updated": item.updated,
            "failed": item.failed,
            "error": item.error,
            "created_at": item.created_at,
            "completed_at": item.completed_at,
        }
        for item in db.scalars(query)
    ]


# =========================================================
# EXPIRE STALE JOBS
# =========================================================

@job_router.post("/api/jobs/expire-stale")
def expire_stale(
    _admin=Depends(require_admin),
):
    task = expire_stale_jobs.delay()

    return {
        "task_id": task.id,
        "status": "QUEUED",
    }


# =========================================================
# RUN INGESTION
# =========================================================

@job_router.post("/api/ingestion/run")
async def run_ingestion(
    source_code: str | None = None,
    keyword: str | None = None,
    country: str | None = None,
    _admin=Depends(require_admin),
):
    if not source_code:
        raise HTTPException(
            422,
            "Specify source_code to enqueue a bounded task",
        )

    from app.adapters import ADAPTERS
    from app.ai_matching.ingestion.ingestion_service import EXTENDED

    source_code = source_code.upper()

    if source_code not in ADAPTERS | EXTENDED:
        raise HTTPException(
            422,
            "Source has no ingestion adapter",
        )

    task = ingest_source_task.delay(
        source_code,
        keyword,
        country,
    )

    return {
        "task_id": task.id,
        "status": "QUEUED",
        "source": source_code,
    }


# =========================================================
# TECHBANK PROFILE SETTINGS
# =========================================================

def _apply_saved_settings(
    db: TrackerDatabase,
    profile: CandidateProfile,
):
    raw = db.get_setting("profile_settings", "")

    if not raw:
        return

    try:
        data = json.loads(raw) if isinstance(raw, str) else raw

        if data.get("target_roles"):
            profile.target_roles = [
                role for role in data["target_roles"] if role
            ]

        if data.get("must_have_skills"):
            SKILL_CONFIG.core = data["must_have_skills"]

        if data.get("nice_to_have_skills"):
            SKILL_CONFIG.nice = data["nice_to_have_skills"]

    except Exception as exc:
        logger.warning("Could not apply saved settings: %s", exc)


async def _refresh_loop(app: FastAPI):
    while True:
        try:
            await run_scheduled_refresh(app.state.runtime)

        except Exception as exc:
            logger.warning(
                "Scheduled refresh failed: %s",
                exc,
            )

        hours = max(
            0.25,
            app.state.runtime.settings.REFRESH_HOURS,
        )

        await asyncio.sleep(hours * 3600)


# =========================================================
# SINGLE APPLICATION LIFESPAN
# =========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    # TechBank initialization
    db = TrackerDatabase(DB_PATH)

    audit = AuditLogger(DATA_DIR / "audit.log")

    profile = load_startup_profile()

    _apply_saved_settings(db, profile)

    match_agent = MatchAgent(settings)
    search_agent = JobSearchAgent(
        settings,
        db=db,
        match_agent=match_agent,
    )
    search_agent.store.preload()

    matching_orchestrator = MatchingOrchestrator(match_agent)

    app.state.runtime = Runtime(
        settings=settings,
        db=db,
        audit=audit,
        profile=profile,
        search_agent=search_agent,
        match_agent=match_agent,
        matching_orchestrator=matching_orchestrator,
        resume_agent=ResumeAgent(settings),
        cover_letter_agent=CoverLetterAgent(settings),
        interview_agent=InterviewPrepAgent(settings),
        chat_agent=JobChatAgent(settings),
        safety=SafetyGuardrail(),
        alerts=AlertSender(settings),
    )

    # Job Tracker initialization
    start_job_scheduler()

    refresh_task = None

    if settings.REFRESH_HOURS > 0:
        refresh_task = asyncio.create_task(
            _refresh_loop(app)
        )

    app.state.runtime.refresh_task = refresh_task

    logger.info(
        "%s started successfully",
        settings.APP_NAME,
    )

    try:
        yield

    finally:

        if refresh_task:
            refresh_task.cancel()

            try:
                await refresh_task

            except asyncio.CancelledError:
                pass

        stop_job_scheduler()

        await close_shared_client()

        logger.info("%s shut down", settings.APP_NAME)


# =========================================================
# SINGLE FASTAPI INSTANCE
# =========================================================

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "TechBank Global: Recruitment, Career Preparation, "
        "Global Job Tracking, CRM, Staffing and Workforce Operations."
    ),
    lifespan=lifespan,
)


# =========================================================
# MIDDLEWARE
# =========================================================

app.add_middleware(
    RateLimitMiddleware,
    max_requests=120,
    window_seconds=60,
)

app.add_middleware(SafetyPathGuardMiddleware)

# Preserve CORS for Job Tracker API clients.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in jt_settings().CORS_ORIGINS.split(",")
        if origin.strip()
    ],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


# =========================================================
# ROUTER REGISTRATION
# =========================================================

# Register Global Job Tracker first.
# Static routes such as /api/jobs/search must precede
# parameterized routes such as /api/jobs/{job_id}.
app.include_router(job_router)
app.include_router(platform_router)

# Core
app.include_router(core_router)
app.include_router(recruitment_router)
app.include_router(auth_router)

# Business
app.include_router(crm_router)
app.include_router(staffing_router)
app.include_router(onboarding_router)
app.include_router(timesheet_router)
app.include_router(billing_router)
app.include_router(analytics_router)
app.include_router(automation_router)

# Global staffing
app.include_router(screening_router)
app.include_router(marketplace_router)


# APPLICATION HEALTH
# =========================================================

@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "scheduler_running": scheduler.running,
    }








