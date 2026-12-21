"""FastAPI application entry point."""

from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.agents.cover_letter_agent import CoverLetterAgent
from app.agents.interview_agent import InterviewPrepAgent
from app.agents.job_search_agent import JobSearchAgent
from app.agents.match_agent import SKILL_CONFIG, MatchAgent
from app.agents.resume_agent import ResumeAgent
from app.alerts import AlertSender
from app.api.auth_routes import router as auth_router
from app.api.recruitment_routes import router as recruitment_router
from app.api.routes import router
from app.audit import AuditLogger
from app.chat import JobChatAgent
from app.config import DATA_DIR, DB_PATH, STATIC_DIR, Settings
from app.database import TrackerDatabase
from app.middleware import RateLimitMiddleware, SafetyPathGuardMiddleware
from app.models import CandidateProfile
from app.net import close_shared_client
from app.profile import load_startup_profile
from app.runtime import Runtime
from app.scheduler import run_scheduled_refresh
from app.services.safety import SafetyGuardrail

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = Settings()


def _apply_saved_settings(db: TrackerDatabase, profile: CandidateProfile) -> None:
    """Apply persisted matching settings (target roles + skill tiers)."""
    raw = db.get_setting("profile_settings", "")
    if not raw:
        return
    try:
        data = json.loads(raw)
        if data.get("target_roles"):
            profile.target_roles = [role for role in data["target_roles"] if role]
        if data.get("must_have_skills"):
            SKILL_CONFIG.core = [skill for skill in data["must_have_skills"] if skill]
        if data.get("nice_to_have_skills"):
            SKILL_CONFIG.nice = [skill for skill in data["nice_to_have_skills"] if skill]
        logger.info("Applied saved matching settings (%d target roles)", len(profile.target_roles))
    except Exception as exc:
        logger.warning("Could not apply saved profile settings: %s", exc)


async def _refresh_loop(app: FastAPI) -> None:
    while True:
        try:
            await run_scheduled_refresh(app.state.runtime)
        except Exception as exc:  # keep the loop alive no matter what
            logger.warning("Scheduled refresh failed: %s", exc)
        hours = max(0.25, app.state.runtime.settings.REFRESH_HOURS)
        await asyncio.sleep(hours * 3600)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = TrackerDatabase(DB_PATH)
    audit = AuditLogger(DATA_DIR / "audit.log")
    search_agent = JobSearchAgent(settings, db=db)
    # Reload recently persisted jobs so results survive restarts.
    search_agent.store.preload()
    profile = load_startup_profile()
    _apply_saved_settings(db, profile)
    app.state.runtime = Runtime(
        settings=settings,
        db=db,
        audit=audit,
        profile=profile,
        search_agent=search_agent,
        match_agent=MatchAgent(settings),
        resume_agent=ResumeAgent(settings),
        cover_letter_agent=CoverLetterAgent(settings),
        interview_agent=InterviewPrepAgent(settings),
        chat_agent=JobChatAgent(settings),
        safety=SafetyGuardrail(),
        alerts=AlertSender(settings),
    )
    refresh_task = None
    if settings.REFRESH_HOURS > 0:
        refresh_task = asyncio.create_task(_refresh_loop(app))
        logger.info("Auto-refresh enabled (every %.1f hours)", settings.REFRESH_HOURS)
    app.state.runtime.refresh_task = refresh_task
    mode = "LLM mode" if settings.llm_enabled else "heuristic mode (no LLM key configured)"
    logger.info("%s v%s started in %s", settings.APP_NAME, settings.APP_VERSION, mode)
    yield
    if refresh_task:
        refresh_task.cancel()
    await close_shared_client()
    logger.info("%s shut down", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-assisted job search portal: find jobs, evaluate matches, tailor resumes, "
        "draft cover letters, prepare interviews and track applications. Read-only by "
        "design - it never submits applications or performs external actions on your behalf."
    ),
    lifespan=lifespan,
)

# Security middleware: rate limiting + mechanical safety path guard.
app.add_middleware(RateLimitMiddleware, max_requests=120, window_seconds=60)
app.add_middleware(SafetyPathGuardMiddleware)

app.include_router(router)
app.include_router(recruitment_router)
app.include_router(auth_router)
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
