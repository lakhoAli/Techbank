"""REST API routes for the Job Portal AI Agents application.

All endpoints are read-only or local-data operations. There is deliberately
NO endpoint that submits applications, creates accounts or performs any
external action on the user's behalf - the SafetyPathGuardMiddleware
enforces this mechanically for any future code, too.

Agent analyses are cached in SQLite keyed by job id, so LLM results are
reused across restarts instead of re-billed.
"""

from __future__ import annotations

import csv
import io
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape as xml_escape

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.ai_matching.agents.match_agent import SKILL_CONFIG
from app.alerts import AlertSender
from app.config import DATA_DIR
from app.countries import COUNTRIES
from app.database import APPLICATION_STATUSES, INTERVIEW_STATUSES
from app.models import (
    CareerGap,
    ChatTurn,
    CoverLetter,
    InterviewPrep,
    JobPosting,
    MatchAnalysis,
    ProfileSettings,
    ResumeTailoringReport,
    ResumeVersionCreate,
    SavedSearch,
    SavedSearchCreate,
    SearchRequest,
    TrackedApplication,
    TrackedApplicationCreate,
    TrackedApplicationUpdate,
)
from app.profile import get_profile as get_default_profile
from app.resume_parser import (
    ALLOWED_EXTENSIONS,
    MAX_UPLOAD_BYTES,
    build_profile_from_resume,
    extract_text,
)
from app.scheduler import run_scheduled_refresh
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


class RefreshRequest(BaseModel):
    """Optional POST body to bypass the analysis cache."""

    refresh: bool = False


class CoverLetterRequest(BaseModel):
    """Optional POST body for the cover letter (tone + cache bypass)."""

    tone: str = "formal"
    refresh: bool = False


def _runtime(request: Request):
    return request.app.state.runtime


def _get_job(request: Request, job_id: str) -> JobPosting:
    job = _runtime(request).search_agent.store.get(job_id)
    if job is None:
        raise HTTPException(
            status_code=404,
            detail=f"Job '{job_id}' not found. Run a search first, then retry.",
        )
    return job


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")[:40] or "job"


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


async def _cached_analysis(request: Request, job_id: str, kind: str, refresh: bool):
    """Return a cached analysis payload, or None."""
    rt = _runtime(request)
    if refresh:
        return None
    cached = rt.db.get_analysis(job_id, kind)
    if cached:
        rt.audit.log("analysis_cache_hit", job_id=job_id, kind=kind)
    return cached


# ---------------------------------------------------------------------- #
# Status / profile / settings
# ---------------------------------------------------------------------- #
@router.get("/status")
async def status(request: Request):
    rt = _runtime(request)
    return {
        "app": rt.settings.APP_NAME,
        "version": rt.settings.APP_VERSION,
        "llm_enabled": rt.match_agent.llm_enabled,
        "llm_model": rt.settings.LLM_MODEL if rt.match_agent.llm_enabled else None,
        "resume_loaded": rt.profile.resume_loaded,
        "profile_name": rt.profile.name,
        "sources": rt.search_agent.available_sources(),
        "safety_policy": rt.safety.policy_statements(),
        "auto_refresh_hours": rt.settings.REFRESH_HOURS,
        "alerts_configured": rt.alerts.configured,
    }


@router.get("/profile")
async def get_profile(request: Request):
    return _runtime(request).profile


@router.get("/statuses")
async def statuses():
    return {"application": APPLICATION_STATUSES, "interview": INTERVIEW_STATUSES}


@router.get("/countries")
async def countries():
    """Country catalog for the search form's country selector."""
    return {"countries": COUNTRIES}


@router.get("/audit")
async def recent_audit(request: Request):
    """Recent agent/tracker activity (append-only audit log)."""
    return {"entries": _runtime(request).audit.recent(100)}


@router.get("/profile/settings", response_model=ProfileSettings)
async def get_profile_settings(request: Request):
    """Current matching configuration (target roles + skill tiers)."""
    rt = _runtime(request)
    raw = rt.db.get_setting("profile_settings", "")
    if raw:
        try:
            return ProfileSettings(**json.loads(raw))
        except Exception:
            pass
    return ProfileSettings(
        target_roles=rt.profile.target_roles,
        must_have_skills=SKILL_CONFIG.core,
        nice_to_have_skills=SKILL_CONFIG.nice,
    )


@router.put("/profile/settings", response_model=ProfileSettings)
async def update_profile_settings(request: Request, settings: ProfileSettings):
    """Update matching configuration; persisted and applied immediately."""
    rt = _runtime(request)
    if settings.target_roles:
        rt.profile.target_roles = [role.strip() for role in settings.target_roles if role.strip()]
    if settings.must_have_skills:
        SKILL_CONFIG.core = [skill.strip() for skill in settings.must_have_skills if skill.strip()]
    if settings.nice_to_have_skills:
        SKILL_CONFIG.nice = [
            skill.strip() for skill in settings.nice_to_have_skills if skill.strip()
        ]
    rt.db.set_setting("profile_settings", json.dumps(settings.model_dump()))
    rt.audit.log("settings_update")
    return settings


# ---------------------------------------------------------------------- #
# Resume upload & analysis
# ---------------------------------------------------------------------- #
@router.post("/resume/upload")
async def upload_resume(request: Request, file: UploadFile = File(...)):
    """Upload a resume (PDF/DOCX/TXT), analyze it and re-profile all agents.

    The uploaded file is persisted to data/uploads/ and reloaded at startup.
    Every profile field comes from the uploaded document or falls back to
    the built-in profile - nothing is fabricated.
    """
    rt = _runtime(request)
    data = await file.read()
    if not data:
        raise HTTPException(status_code=422, detail="Empty file.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB).")
    try:
        text = extract_text(file.filename or "", data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    profile, info = build_profile_from_resume(text, rt.profile)

    # Persist the upload (replacing any previous one) so it survives restarts.
    upload_dir = DATA_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    extension = Path(file.filename or "resume.txt").suffix.lower()
    for old_extension in ALLOWED_EXTENSIONS:
        (upload_dir / f"resume{old_extension}").unlink(missing_ok=True)
    (upload_dir / f"resume{extension}").write_bytes(data)

    rt.profile = profile
    rt.audit.log(
        "resume_upload",
        filename=file.filename,
        chars=len(text),
        skills=len(info["detected_skills"]),  # type: ignore[arg-type]
    )
    return {"analysis": info, "profile": profile}


@router.post("/resume/reset")
async def reset_resume(request: Request):
    """Remove any uploaded resume and revert to the built-in profile."""
    rt = _runtime(request)
    upload_dir = DATA_DIR / "uploads"
    if upload_dir.exists():
        for old_extension in ALLOWED_EXTENSIONS:
            (upload_dir / f"resume{old_extension}").unlink(missing_ok=True)
    rt.profile = get_default_profile()
    rt.audit.log("resume_reset")
    return rt.profile


# ---------------------------------------------------------------------- #
# Job search & analysis
#
#@router.post("/search", response_model=List[JobPosting])
#async def search_jobs(request: Request, search: SearchRequest):
#    rt = _runtime(request)
#    jobs = await rt.search_agent.search(search, rt.profile)
#    rt.audit.log(
#        "search",
#        keywords=search.keywords,
#        fan_out=search.fan_out,
#        country=search.country,
#        sources=search.sources,
#        results=len(jobs),
#      )
#    return jobs
# ---------------------------------------------------------------------- #

@router.post("/search")
async def search_jobs(request: Request, search: SearchRequest):
    rt = _runtime(request)

    # Fetch and rank jobs as before
    jobs = await rt.search_agent.search(search, rt.profile)

    # Generate LinkedIn links
    external_links = rt.search_agent.get_external_search_links(
        search,
        rt.profile,
    )

    logger.info(
        "[API] Search completed: %d jobs, %d LinkedIn links",
        len(jobs),
        len(external_links),
    )

    rt.audit.log(
        "search",
        keywords=search.keywords,
        fan_out=search.fan_out,
        country=search.country,
        sources=search.sources,
        results=len(jobs),
    )

    return {
        "jobs": jobs,
        "external_links": external_links,
    }

@router.get("/jobs", response_model=List[JobPosting])
async def list_jobs(request: Request):
    return _runtime(request).search_agent.store.all()


@router.get("/jobs/{job_id}", response_model=JobPosting)
async def get_job(request: Request, job_id: str):
    return _get_job(request, job_id)


@router.get("/new-jobs")
async def new_jobs(request: Request):
    """Jobs first seen after your last 'mark all seen' (or the 50 newest)."""
    rt = _runtime(request)
    since = rt.db.get_setting("last_seen_at", "")
    jobs = rt.db.new_jobs_since(since)
    return {"since": since or None, "jobs": jobs}


@router.post("/new-jobs/seen")
async def mark_new_jobs_seen(request: Request):
    rt = _runtime(request)
    now = _utcnow()
    rt.db.set_setting("last_seen_at", now)
    rt.audit.log("new_jobs_seen", at=now)
    return {"last_seen_at": now}


@router.post("/jobs/{job_id}/match", response_model=MatchAnalysis)
async def analyze_match(
    request: Request, job_id: str, body: Optional[RefreshRequest] = None
):
    rt = _runtime(request)
    job = _get_job(request, job_id)
    refresh = bool(body and body.refresh)
    cached = await _cached_analysis(request, job_id, "match", refresh)
    if cached:
        try:
            return MatchAnalysis(**cached)
        except Exception:
            pass  # corrupt cache - recompute below
    analysis = await rt.matching_orchestrator.match_candidate_to_job(job, rt.profile)
    rt.db.save_analysis(job_id, "match", analysis.model_dump())
    rt.audit.log(
        "match_analysis",
        job_id=job_id,
        mode=analysis.analysis_mode,
        score=analysis.match_score,
    )
    return analysis


@router.post("/jobs/{job_id}/resume", response_model=ResumeTailoringReport)
async def tailor_resume(
    request: Request, job_id: str, body: Optional[RefreshRequest] = None
):
    rt = _runtime(request)
    job = _get_job(request, job_id)
    refresh = bool(body and body.refresh)
    cached = await _cached_analysis(request, job_id, "resume", refresh)
    if cached:
        try:
            return ResumeTailoringReport(**cached)
        except Exception:
            pass
    report = await rt.resume_agent.tailor(job, rt.profile)
    rt.db.save_analysis(job_id, "resume", report.model_dump())
    rt.audit.log(
        "resume_report", job_id=job_id, mode=report.analysis_mode, ats=report.ats_match_percentage
    )
    return report


@router.post("/jobs/{job_id}/cover-letter", response_model=CoverLetter)
async def generate_cover_letter(
    request: Request, job_id: str, body: Optional[CoverLetterRequest] = None
):
    rt = _runtime(request)
    job = _get_job(request, job_id)
    tone = (body.tone if body and body.tone else "formal").lower()
    refresh = bool(body and body.refresh)
    kind = f"cover:{tone}"
    cached = await _cached_analysis(request, job_id, kind, refresh)
    if cached:
        try:
            return CoverLetter(**cached)
        except Exception:
            pass
    analysis_payload = rt.db.get_analysis(job_id, "match")
    analysis = MatchAnalysis(**analysis_payload) if analysis_payload else None
    letter = await rt.cover_letter_agent.generate(job, rt.profile, analysis, tone=tone)
    rt.db.save_analysis(job_id, kind, letter.model_dump())
    rt.audit.log("cover_letter", job_id=job_id, mode=letter.analysis_mode, tone=tone)
    return letter


@router.post("/jobs/{job_id}/interview", response_model=InterviewPrep)
async def prepare_interview(
    request: Request, job_id: str, body: Optional[RefreshRequest] = None
):
    rt = _runtime(request)
    job = _get_job(request, job_id)
    refresh = bool(body and body.refresh)
    cached = await _cached_analysis(request, job_id, "interview", refresh)
    if cached:
        try:
            return InterviewPrep(**cached)
        except Exception:
            pass
    prep = await rt.interview_agent.prepare(job, rt.profile)
    rt.db.save_analysis(job_id, "interview", prep.model_dump())
    rt.audit.log("interview_prep", job_id=job_id, mode=prep.analysis_mode)
    return prep


@router.post("/jobs/{job_id}/pack")
async def generate_pack(request: Request, job_id: str):
    """One click: match analysis + resume report + cover letter + interview prep."""
    rt = _runtime(request)
    job = _get_job(request, job_id)

    match_payload = rt.db.get_analysis(job_id, "match")
    match: Optional[MatchAnalysis] = None
    if match_payload:
        try:
            match = MatchAnalysis(**match_payload)
        except Exception:
            match = None
    if match is None:
        match = await rt.matching_orchestrator.match_candidate_to_job(job, rt.profile)
        rt.db.save_analysis(job_id, "match", match.model_dump())

    resume_payload = rt.db.get_analysis(job_id, "resume")
    resume: Optional[ResumeTailoringReport] = None
    if resume_payload:
        try:
            resume = ResumeTailoringReport(**resume_payload)
        except Exception:
            resume = None
    if resume is None:
        resume = await rt.resume_agent.tailor(job, rt.profile, match)
        rt.db.save_analysis(job_id, "resume", resume.model_dump())

    cover_payload = rt.db.get_analysis(job_id, "cover:formal")
    cover: Optional[CoverLetter] = None
    if cover_payload:
        try:
            cover = CoverLetter(**cover_payload)
        except Exception:
            cover = None
    if cover is None:
        cover = await rt.cover_letter_agent.generate(job, rt.profile, match, tone="formal")
        rt.db.save_analysis(job_id, "cover:formal", cover.model_dump())

    interview_payload = rt.db.get_analysis(job_id, "interview")
    prep: Optional[InterviewPrep] = None
    if interview_payload:
        try:
            prep = InterviewPrep(**interview_payload)
        except Exception:
            prep = None
    if prep is None:
        prep = await rt.interview_agent.prepare(job, rt.profile)
        rt.db.save_analysis(job_id, "interview", prep.model_dump())

    rt.audit.log("application_pack", job_id=job_id)
    return {
        "match": match,
        "resume": resume,
        "cover_letter": cover,
        "interview": prep,
    }


@router.post("/jobs/{job_id}/chat")
async def job_chat(request: Request, job_id: str, turn: ChatTurn):
    """Interactive chat: mock interviewer or JD assistant."""
    rt = _runtime(request)
    job = _get_job(request, job_id)
    mode = turn.mode if turn.mode in ("interviewer", "jd_assistant") else "interviewer"
    result = await rt.chat_agent.turn(job, rt.profile, turn.message, mode)
    rt.audit.log("chat", job_id=job_id, mode=mode)
    return result


@router.get("/career-gaps")
async def career_gaps(request: Request):
    """Aggregate missing skills across your top-ranked analyzed jobs."""
    rt = _runtime(request)
    jobs = sorted(
        rt.search_agent.store.all(),
        key=lambda job: job.quick_score or 0.0,
        reverse=True,
    )[:20]
    counter: Dict[str, int] = {}
    analyzed = 0
    for job in jobs:
        payload = rt.db.get_analysis(job.id, "match")
        if not payload:
            continue
        analyzed += 1
        for skill in payload.get("missing_skills", []):
            counter[skill] = counter.get(skill, 0) + 1
    gaps = [
        CareerGap(
            skill=skill,
            frequency=count,
            percent=round(count / analyzed * 100, 1) if analyzed else 0.0,
        )
        for skill, count in sorted(counter.items(), key=lambda item: -item[1])
    ]
    return {"analyzed_jobs": analyzed, "gaps": gaps[:15]}


# ---------------------------------------------------------------------- #
# Resume export (DOCX / PDF) + versioning
# ---------------------------------------------------------------------- #
def _resume_report_for_export(request: Request, job_id: str) -> ResumeTailoringReport:
    rt = _runtime(request)
    job = _get_job(request, job_id)
    payload = rt.db.get_analysis(job_id, "resume")
    report: Optional[ResumeTailoringReport] = None
    if payload:
        try:
            report = ResumeTailoringReport(**payload)
        except Exception:
            report = None
    return report  # type: ignore[return-value]


def _experience_lines(resume_text: str, max_chars: int = 4000) -> List[str]:
    text = (resume_text or "")[:max_chars]
    return [line.strip() for line in text.splitlines() if line.strip()]


@router.post("/jobs/{job_id}/resume/export")
async def export_resume(request: Request, job_id: str, format: str = "docx"):
    """Download the tailored resume as an ATS-friendly .docx or .pdf file."""
    rt = _runtime(request)
    job = _get_job(request, job_id)
    report = _resume_report_for_export(request, job_id)
    if report is None:
        report = await rt.resume_agent.tailor(job, rt.profile)
        rt.db.save_analysis(job_id, "resume", report.model_dump())

    output_format = (format or "docx").lower()
    filename_base = f"resume_{_slug(job.company)}_{_slug(job.title)}"
    rt.audit.log("resume_export", job_id=job_id, format=output_format)

    if output_format == "pdf":
        content = _build_resume_pdf(rt.profile, report)
        media_type = "application/pdf"
        filename = f"{filename_base}.pdf"
    else:
        content = _build_resume_docx(rt.profile, report)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"{filename_base}.docx"

    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _build_resume_docx(profile, report: ResumeTailoringReport) -> bytes:
    from docx import Document

    document = Document()
    resume = report.optimized_resume
    document.add_heading(profile.name, 0)
    document.add_paragraph(profile.headline)
    document.add_heading("Professional Summary", level=1)
    document.add_paragraph(resume.professional_summary or report.after_summary or "")
    document.add_heading("Core Competencies", level=1)
    for item in resume.core_competencies:
        document.add_paragraph(item, style="List Bullet")
    document.add_heading("Technical Skills", level=1)
    for item in resume.technical_skills:
        document.add_paragraph(item, style="List Bullet")
    document.add_heading("Key Achievements", level=1)
    for item in resume.key_achievements:
        document.add_paragraph(item, style="List Bullet")
    document.add_heading("Project Highlights", level=1)
    for item in resume.project_highlights:
        document.add_paragraph(item, style="List Bullet")
    experience = _experience_lines(profile.resume_text)
    if experience:
        document.add_heading("Experience (from your resume)", level=1)
        for line in experience:
            document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _build_resume_pdf(profile, report: ResumeTailoringReport) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    styles = getSampleStyleSheet()
    heading = ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"], spaceBefore=14, spaceAfter=4
    )
    body = ParagraphStyle("ResumeBody", parent=styles["Normal"], fontSize=9.5, leading=13)

    def para(text: str) -> Paragraph:
        return Paragraph(xml_escape(text or ""), body)

    resume = report.optimized_resume
    story = [
        Paragraph(xml_escape(profile.name), styles["Title"]),
        para(profile.headline),
        Spacer(1, 0.3 * cm),
        Paragraph("Professional Summary", heading),
        para(resume.professional_summary or report.after_summary or ""),
        Paragraph("Core Competencies", heading),
        para(" â€¢ ".join(resume.core_competencies)),
        Paragraph("Technical Skills", heading),
        para(" â€¢ ".join(resume.technical_skills)),
        Paragraph("Key Achievements", heading),
    ]
    for item in resume.key_achievements:
        story.append(para(f"â€¢ {item}"))
    story.append(Paragraph("Project Highlights", heading))
    for item in resume.project_highlights:
        story.append(para(f"â€¢ {item}"))
    experience = _experience_lines(profile.resume_text)
    if experience:
        story.append(Paragraph("Experience (from your resume)", heading))
        for line in experience:
            story.append(para(line))

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title=f"{profile.name} - Resume",
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )
    document.build(story)
    return buffer.getvalue()


@router.post("/jobs/{job_id}/resume/versions", status_code=201)
async def save_resume_version(
    request: Request, job_id: str, payload: ResumeVersionCreate
):
    """Snapshot the current tailored resume under a version label."""
    rt = _runtime(request)
    job = _get_job(request, job_id)
    report_payload = rt.db.get_analysis(job_id, "resume")
    if not report_payload:
        report = await rt.resume_agent.tailor(job, rt.profile)
        report_payload = report.model_dump()
        rt.db.save_analysis(job_id, "resume", report_payload)
    label = (payload.label or "v1").strip()[:40]
    rt.db.save_resume_version(job_id, label, report_payload)
    rt.audit.log("resume_version_saved", job_id=job_id, label=label)
    return {"saved": True, "label": label, "versions": rt.db.list_resume_versions(job_id)}


@router.get("/jobs/{job_id}/resume/versions")
async def list_resume_versions(request: Request, job_id: str):
    _get_job(request, job_id)
    return {"versions": _runtime(request).db.list_resume_versions(job_id)}


# ---------------------------------------------------------------------- #
# Feedback (thumbs up/down)
# ---------------------------------------------------------------------- #
@router.post("/feedback")
async def add_feedback(request: Request, payload: Dict[str, str]):
    rt = _runtime(request)
    direction = (payload.get("direction") or "").lower()
    if direction not in ("up", "down"):
        raise HTTPException(status_code=422, detail="direction must be 'up' or 'down'.")
    rt.db.add_feedback(
        payload.get("job_id") or "",
        payload.get("company") or "",
        payload.get("title") or "",
        direction,
    )
    rt.audit.log("feedback", direction=direction, company=payload.get("company"))
    return {"saved": True, "direction": direction}


@router.get("/feedback")
async def list_feedback(request: Request):
    return {"feedback": _runtime(request).db.list_feedback()}


# ---------------------------------------------------------------------- #
# Saved searches
# ---------------------------------------------------------------------- #
@router.post("/saved-searches", response_model=SavedSearch, status_code=201)
async def create_saved_search(request: Request, payload: SavedSearchCreate):
    rt = _runtime(request)
    if not payload.name.strip():
        raise HTTPException(status_code=422, detail="Name is required.")
    work_types = payload.work_types or (["remote"] if payload.remote_only else [])
    saved = rt.db.save_search(
        payload.name.strip()[:60],
        payload.keywords,
        payload.location,
        payload.country,
        payload.fan_out,
        payload.sources or [],
        work_types=work_types,
    )
    rt.audit.log("saved_search_add", name=saved.name)
    return saved


@router.get("/saved-searches")
async def list_saved_searches(request: Request):
    rt = _runtime(request)
    return {
        "saved_searches": [
            SavedSearch(**entry) for entry in rt.db.list_saved_searches()
        ]
    }


@router.delete("/saved-searches/{search_id}", status_code=204)
async def delete_saved_search(request: Request, search_id: int):
    rt = _runtime(request)
    if not rt.db.delete_saved_search(search_id):
        raise HTTPException(status_code=404, detail=f"Saved search {search_id} not found.")
    rt.audit.log("saved_search_delete", search_id=search_id)


# ---------------------------------------------------------------------- #
# Scheduled refresh & alerts
# ---------------------------------------------------------------------- #
@router.post("/refresh")
async def manual_refresh(request: Request):
    """Run the scheduled refresh immediately (saved searches + alerting)."""
    rt = _runtime(request)
    summary = await run_scheduled_refresh(rt)
    return summary


@router.post("/alerts/test")
async def test_alerts(request: Request):
    """Send a test alert through every configured channel."""
    rt = _runtime(request)
    sender = AlertSender(rt.settings)
    result = await sender.send(
        "Job Portal AI Agents - test alert",
        "Alerts are configured correctly. As always, nothing was applied on your behalf.",
    )
    rt.audit.log("alert_test", result=result)
    return {"configured": sender.configured, "results": result}


# ---------------------------------------------------------------------- #
# Application tracker
# ---------------------------------------------------------------------- #
@router.get("/tracker", response_model=List[TrackedApplication])
async def list_tracker(request: Request):
    return _runtime(request).db.list()


@router.get("/tracker/stats")
async def tracker_stats(request: Request):
    return _runtime(request).db.stats()


@router.get("/tracker/funnel")
async def tracker_funnel(request: Request):
    """Status counts plus weekly application activity."""
    return _runtime(request).db.funnel()


@router.get("/tracker/followups")
async def tracker_followups(request: Request, days: int = 7):
    """Applications waiting for a follow-up (no update for >= N days)."""
    return {"followups": _runtime(request).db.followups(days)}


@router.post("/tracker", response_model=TrackedApplication, status_code=201)
async def add_to_tracker(request: Request, payload: TrackedApplicationCreate):
    if not payload.company.strip() or not payload.position.strip():
        raise HTTPException(status_code=422, detail="Company and position are required.")
    rt = _runtime(request)
    if not payload.allow_duplicate:
        existing = rt.db.find_duplicate(payload.company, payload.position)
        if existing:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Already tracked: {existing.position} at {existing.company} "
                    f"(since {existing.created_at})."
                ),
            )
    application = rt.db.add(payload)
    rt.audit.log(
        "tracker_add",
        application_id=application.id,
        company=application.company,
        position=application.position,
    )
    return application


@router.patch("/tracker/{app_id}", response_model=TrackedApplication)
async def update_tracked(request: Request, app_id: int, fields: TrackedApplicationUpdate):
    try:
        updated = _runtime(request).db.update(app_id, fields)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Application {app_id} not found.")
    _runtime(request).audit.log(
        "tracker_update",
        application_id=app_id,
        application_status=updated.application_status,
        interview_status=updated.interview_status,
    )
    return updated


@router.delete("/tracker/{app_id}", status_code=204)
async def delete_tracked(request: Request, app_id: int):
    rt = _runtime(request)
    if not rt.db.delete(app_id):
        raise HTTPException(status_code=404, detail=f"Application {app_id} not found.")
    rt.audit.log("tracker_delete", application_id=app_id)


@router.get("/tracker/{app_id}/ics")
async def export_interview_ics(request: Request, app_id: int):
    """Download the scheduled interview as a calendar (.ics) file."""
    rt = _runtime(request)
    application = rt.db.get(app_id)
    if application is None:
        raise HTTPException(status_code=404, detail=f"Application {app_id} not found.")
    if not application.interview_date:
        raise HTTPException(
            status_code=400,
            detail="No interview date set. Add one in the tracker first.",
        )
    raw = str(application.interview_date).strip()
    try:
        if "T" in raw or " " in raw:
            parsed = datetime.fromisoformat(raw.replace(" ", "T"))
        else:
            parsed = datetime.fromisoformat(raw)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unparseable interview date: {raw}")

    stamp = parsed.strftime("%Y%m%dT%H%M%S")
    if parsed.tzinfo is None:
        stamp += "Z"
    else:
        stamp = parsed.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    now_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary = f"Interview: {application.position} @ {application.company}"
    description = (
        f"Application status: {application.application_status}. "
        f"Interview stage: {application.interview_status}. "
        f"Apply URL: {application.apply_url}"
    )
    ics = "\r\n".join(
        [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//JobPortalAIAgents//EN",
            "BEGIN:VEVENT",
            f"UID:jobportal-interview-{app_id}@jobportal.local",
            f"DTSTAMP:{now_stamp}",
            f"DTSTART:{stamp}",
            f"SUMMARY:{summary}",
            f"DESCRIPTION:{description}",
            "END:VEVENT",
            "END:VCALENDAR",
        ]
    )
    filename = f"interview_{_slug(application.company)}.ics"
    rt.audit.log("ics_export", application_id=app_id)
    return StreamingResponse(
        iter([ics]),
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/tracker/export")
async def export_tracker(request: Request):
    rows = _runtime(request).db.list()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Company",
            "Position",
            "Location",
            "Apply URL",
            "Match Score",
            "ATS Score",
            "Resume Version",
            "Application Status",
            "Interview Status",
            "Interview Date",
            "Notes",
            "Created",
            "Updated",
        ]
    )
    for app in rows:
        writer.writerow(
            [
                app.company,
                app.position,
                app.location,
                app.apply_url,
                app.match_score,
                app.ats_score,
                app.resume_version,
                app.application_status,
                app.interview_status,
                app.interview_date,
                app.notes,
                app.created_at,
                app.updated_at,
            ]
        )
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=application_tracker.csv"},
    )


# ---------------------------------------------------------------------- #
# Backup / restore
# ---------------------------------------------------------------------- #
@router.get("/backup")
async def export_backup(request: Request):
    """Download a JSON backup of all local data."""
    rt = _runtime(request)
    backup = {
        "exported_at": _utcnow(),
        "applications": [app.model_dump() for app in rt.db.list()],
        "saved_searches": rt.db.list_saved_searches(),
        "feedback": rt.db.list_feedback(),
        "profile_settings": rt.db.get_setting("profile_settings", ""),
    }
    rt.audit.log("backup_export", applications=len(backup["applications"]))
    return backup


@router.post("/backup/restore")
async def restore_backup(request: Request, payload: Dict[str, Any]):
    """Restore applications from a JSON backup (duplicates are skipped)."""
    rt = _runtime(request)
    entries = payload.get("applications") or []
    restored = 0
    skipped = 0
    for entry in entries:
        try:
            create = TrackedApplicationCreate(
                company=str(entry.get("company") or ""),
                position=str(entry.get("position") or ""),
                location=str(entry.get("location") or "Not specified"),
                apply_url=str(entry.get("apply_url") or ""),
                match_score=entry.get("match_score"),
                ats_score=entry.get("ats_score"),
                resume_version=str(entry.get("resume_version") or "v1"),
                notes=str(entry.get("notes") or ""),
            )
        except Exception:
            skipped += 1
            continue
        if not create.company.strip() or not create.position.strip():
            skipped += 1
            continue
        if rt.db.find_duplicate(create.company, create.position):
            skipped += 1
            continue
        rt.db.add(create)
        restored += 1
    rt.audit.log("backup_restore", restored=restored, skipped=skipped)
    return {"restored": restored, "skipped": skipped}

