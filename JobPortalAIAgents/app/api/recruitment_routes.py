"""Recruitment platform API for TechBank Global ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â with RBAC.

Two sides:
* Recruiter dashboard endpoints (/api/recruitment/...) ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â **recruiter or
  admin role required** (enforced by the backend, not just the UI).
* Public candidate portal endpoints (/api/portal/...) ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â browsing vacancies
  is public; applying and tracking applications requires a candidate
  account. Applications flow straight into the recruiter pipeline with an
  automatic AI match score.

AI can recommend candidates but never automatically rejects them ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â moving a
candidate to "Rejected" is always a human action.
"""

from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from app.auth import require_candidate, require_recruiter
from app.models import (
    CANDIDATE_STATUSES,
    CLIENT_STATUSES,
    PIPELINE_STAGES,
    VACANCY_STATUSES,
    Candidate,
    CandidateCreate,
    CandidateEvaluation,
    CandidateUpdate,
    Client,
    ClientCreate,
    ClientUpdate,
    PipelineCreate,
    PipelineEntry,
    PipelineUpdate,
    PortalApply,
    User,
    Vacancy,
    VacancyCreate,
    VacancyUpdate,
)

from app.resume_parser import (
    MAX_UPLOAD_BYTES,
    analyze_resume_text,
    extract_text,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")


def _runtime(request: Request):
    return request.app.state.runtime


# ---------------------------------------------------------------------- #
# Catalogs (any authenticated staff)
# ---------------------------------------------------------------------- #
@router.get("/recruitment/catalog")
async def recruitment_catalog(user: User = Depends(require_recruiter)):
    return {
        "pipeline_stages": PIPELINE_STAGES,
        "candidate_statuses": CANDIDATE_STATUSES,
        "client_statuses": CLIENT_STATUSES,
        "vacancy_statuses": VACANCY_STATUSES,
    }


@router.get("/recruitment/overview")
async def recruitment_overview(request: Request, user: User = Depends(require_recruiter)):
    """Dashboard stats for the recruiter overview."""
    rt = _runtime(request)
    stats = rt.db.recruitment_stats()
    recent = rt.db.list_pipeline()[:10]
    return {
        "stats": stats,
        "recent_pipeline": [entry.model_dump() for entry in recent],
    }


# ---------------------------------------------------------------------- #
# Candidates (recruiter/admin only)
# ---------------------------------------------------------------------- #
@router.get("/recruitment/candidates", response_model=List[Candidate])
async def list_candidates(
    request: Request, search: str = "", user: User = Depends(require_recruiter)
):
    return _runtime(request).db.list_candidates(search)


@router.post("/recruitment/candidates", response_model=Candidate, status_code=201)
async def create_candidate(
    request: Request, payload: CandidateCreate, user: User = Depends(require_recruiter)
):
    if not payload.name.strip():
        raise HTTPException(status_code=422, detail="Candidate name is required.")
    rt = _runtime(request)
    if payload.email.strip():
        existing = rt.db.find_candidate_by_email(payload.email)
        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"A candidate with this email already exists: {existing.name}.",
            )
    try:
        candidate = rt.db.add_candidate(payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    rt.audit.log("candidate_add", candidate_id=candidate.id, name=candidate.name, by=user.id)
    return candidate


@router.patch("/recruitment/candidates/{candidate_id}", response_model=Candidate)
async def update_candidate(
    request: Request,
    candidate_id: int,
    fields: CandidateUpdate,
    user: User = Depends(require_recruiter),
):
    rt = _runtime(request)
    try:
        updated = rt.db.update_candidate(candidate_id, fields)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found.")
    rt.audit.log("candidate_update", candidate_id=candidate_id, by=user.id)
    return updated


@router.delete("/recruitment/candidates/{candidate_id}", status_code=204)
async def delete_candidate(
    request: Request, candidate_id: int, user: User = Depends(require_recruiter)
):
    rt = _runtime(request)
    try:
        deleted = rt.db.delete_candidate(candidate_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if not deleted:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found.")

    rt.audit.log("candidate_delete", candidate_id=candidate_id, by=user.id)

@router.post("/recruitment/candidates/{candidate_id}/resume")
async def upload_candidate_resume(
    request: Request,
    candidate_id: int,
    file: UploadFile = File(...),
    user: User = Depends(require_recruiter),
):
    """Upload/replace a candidate's resume; re-analyzes skills automatically."""
    rt = _runtime(request)
    candidate = rt.db.get_candidate(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found.")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=422, detail="Empty file.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB).")
    try:
        text = extract_text(file.filename or "", data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    info = analyze_resume_text(text)
    skills = list(info["detected_skills"])  # type: ignore[arg-type]
    updated = rt.db.update_candidate_resume(
        candidate_id,
        resume_text=text,
        resume_filename=file.filename or "",
        skills=skills,
        current_title=str(info["title"] or "") or None,  # type: ignore[arg-type]
        years_experience=int(info["years"]) if info["years"] else None,  # type: ignore[arg-type]
        location=None,
        phone=str(info["phone"] or "") or None,  # type: ignore[arg-type]
    )
    rt.audit.log(
        "candidate_resume",
        candidate_id=candidate_id,
        filename=file.filename,
        skills=len(skills),
        by=user.id,
    )
    return {"candidate": updated, "analysis": info}


@router.post(
    "/recruitment/candidates/{candidate_id}/evaluate/{vacancy_id}",
    response_model=CandidateEvaluation,
)
async def evaluate_candidate(
    request: Request,
    candidate_id: int,
    vacancy_id: int,
    user: User = Depends(require_recruiter),
):
    """AI-powered evaluation of a candidate against a vacancy.

    The AI only recommends - it never automatically rejects a candidate;
    every rejection is a human decision made in the pipeline.
    """
    rt = _runtime(request)
    candidate = rt.db.get_candidate(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found.")
    vacancy = rt.db.get_vacancy(vacancy_id)
    if vacancy is None:
        raise HTTPException(status_code=404, detail=f"Vacancy {vacancy_id} not found.")
    result = rt.matching_orchestrator.evaluate_candidate_for_vacancy(
        candidate.model_dump(), vacancy.model_dump()
    )

    # Matching Jobs: how many OTHER open vacancies this candidate also
    # matches (score >= 6) - useful context for the recruiter.
    matching_jobs = 0
    for other_vacancy in rt.db.list_vacancies(status="Open"):
        if other_vacancy.id == vacancy_id:
            continue
        other_result = rt.matching_orchestrator.evaluate_candidate_for_vacancy(
            candidate.model_dump(), other_vacancy.model_dump()
        )
        if other_result["match_score"] >= 6:
            matching_jobs += 1
    result["matching_jobs"] = matching_jobs

    rt.audit.log(
        "candidate_evaluate",
        candidate_id=candidate_id,
        vacancy_id=vacancy_id,
        score=result["match_score"],
        by=user.id,
    )
    return CandidateEvaluation(**result)


# ---------------------------------------------------------------------- #
# Clients (recruiter/admin only)
# ---------------------------------------------------------------------- #
@router.get("/recruitment/clients", response_model=List[Client])
async def list_clients(
    request: Request, search: str = "", user: User = Depends(require_recruiter)
):
    return _runtime(request).db.list_clients(search)


@router.post("/recruitment/clients", response_model=Client, status_code=201)
async def create_client(
    request: Request, payload: ClientCreate, user: User = Depends(require_recruiter)
):
    if not payload.name.strip():
        raise HTTPException(status_code=422, detail="Client name is required.")
    rt = _runtime(request)
    client = rt.db.add_client(payload)
    rt.audit.log("client_add", client_id=client.id, name=client.name, by=user.id)
    return client


@router.patch("/recruitment/clients/{client_id}", response_model=Client)
async def update_client(
    request: Request,
    client_id: int,
    fields: ClientUpdate,
    user: User = Depends(require_recruiter),
):
    rt = _runtime(request)
    try:
        updated = rt.db.update_client(client_id, fields)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Client {client_id} not found.")
    rt.audit.log("client_update", client_id=client_id, by=user.id)
    return updated


@router.delete("/recruitment/clients/{client_id}", status_code=204)
async def delete_client(
    request: Request, client_id: int, user: User = Depends(require_recruiter)
):
    rt = _runtime(request)
    try:
        deleted = rt.db.delete_client(client_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if not deleted:
        raise HTTPException(status_code=404, detail=f"Client {client_id} not found.")
    rt.audit.log("client_delete", client_id=client_id, by=user.id)


# ---------------------------------------------------------------------- #
# Vacancies (recruiter/admin only to manage; public to browse)
# ---------------------------------------------------------------------- #
@router.get("/recruitment/vacancies", response_model=List[Vacancy])
async def list_vacancies(
    request: Request,
    status: str = "",
    client_id: Optional[int] = None,
    user: User = Depends(require_recruiter),
):
    return _runtime(request).db.list_vacancies(status=status, client_id=client_id)


@router.post("/recruitment/vacancies", response_model=Vacancy, status_code=201)
async def create_vacancy(
    request: Request, payload: VacancyCreate, user: User = Depends(require_recruiter)
):
    rt = _runtime(request)
    if not payload.title.strip():
        raise HTTPException(status_code=422, detail="Vacancy title is required.")
    if rt.db.get_client(payload.client_id) is None:
        raise HTTPException(
            status_code=404, detail=f"Client {payload.client_id} not found."
        )
    try:
        vacancy = rt.db.add_vacancy(payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    rt.audit.log("vacancy_add", vacancy_id=vacancy.id, title=vacancy.title, by=user.id)
    return vacancy


@router.patch("/recruitment/vacancies/{vacancy_id}", response_model=Vacancy)
async def update_vacancy(
    request: Request,
    vacancy_id: int,
    fields: VacancyUpdate,
    user: User = Depends(require_recruiter),
):
    rt = _runtime(request)
    try:
        updated = rt.db.update_vacancy(vacancy_id, fields)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Vacancy {vacancy_id} not found.")
    rt.audit.log("vacancy_update", vacancy_id=vacancy_id, by=user.id)
    return updated


@router.delete("/recruitment/vacancies/{vacancy_id}", status_code=204)
async def delete_vacancy(
    request: Request, vacancy_id: int, user: User = Depends(require_recruiter)
):
    rt = _runtime(request)
    try:
        deleted = rt.db.delete_vacancy(vacancy_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if not deleted:
        raise HTTPException(status_code=404, detail=f"Vacancy {vacancy_id} not found.")
    rt.audit.log("vacancy_delete", vacancy_id=vacancy_id, by=user.id)


# ---------------------------------------------------------------------- #
# Pipeline (recruiter/admin only)
# ---------------------------------------------------------------------- #
@router.get("/recruitment/pipeline", response_model=List[PipelineEntry])
async def list_pipeline(
    request: Request, stage: str = "", user: User = Depends(require_recruiter)
):
    try:
        return _runtime(request).db.list_pipeline(stage)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/recruitment/pipeline", response_model=PipelineEntry, status_code=201)
async def create_pipeline_entry(
    request: Request, payload: PipelineCreate, user: User = Depends(require_recruiter)
):
    rt = _runtime(request)

    candidate = rt.db.get_candidate(payload.candidate_id)
    if candidate is None:
        raise HTTPException(
            status_code=404, detail=f"Candidate {payload.candidate_id} not found."
        )

    vacancy = rt.db.get_vacancy(payload.vacancy_id)
    if vacancy is None:
        raise HTTPException(
            status_code=404, detail=f"Vacancy {payload.vacancy_id} not found."
        )

    try:
        entry = rt.db.add_pipeline(payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    match_score = None

    try:
        evaluation = rt.matching_orchestrator.evaluate_candidate_for_vacancy(
            candidate.model_dump(),
            vacancy.model_dump(),
        )
        match_score = evaluation["match_score"]

        updated = rt.db.update_pipeline(
            entry.id, PipelineUpdate(match_score=match_score)
        )
        if updated is not None:
            entry = updated
        else:
            match_score = None

    except Exception:
        match_score = None
        logger.exception(
            "Pipeline match evaluation or score persistence failed "
            "for pipeline entry %s",
            entry.id,
        )

    rt.audit.log(
        "pipeline_add",
        candidate_id=payload.candidate_id,
        vacancy_id=payload.vacancy_id,
        stage=payload.stage,
        by=user.id,
        score=match_score,
    )
    return entry

@router.patch("/recruitment/pipeline/{entry_id}", response_model=PipelineEntry)
async def update_pipeline_entry(
    request: Request,
    entry_id: int,
    fields: PipelineUpdate,
    user: User = Depends(require_recruiter),
):
    rt = _runtime(request)

    update_data = (
        fields.model_dump(exclude_unset=True)
        if hasattr(fields, "model_dump")
        else fields.dict(exclude_unset=True)
    )

    if "match_score" in update_data:
        raise HTTPException(
            status_code=422,
            detail="Match score is calculated automatically and cannot be edited.",
        )

    try:
        updated = rt.db.update_pipeline(entry_id, fields)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Pipeline entry {entry_id} not found.")
    rt.audit.log(
        "pipeline_update", entry_id=entry_id, stage=updated.stage, by=user.id
    )
    return updated


@router.delete("/recruitment/pipeline/{entry_id}", status_code=204)
async def delete_pipeline_entry(
    request: Request, entry_id: int, user: User = Depends(require_recruiter)
):
    rt = _runtime(request)
    if not rt.db.delete_pipeline_entry(entry_id):
        raise HTTPException(
            status_code=404, detail=f"Pipeline entry {entry_id} not found."
        )
    rt.audit.log("pipeline_delete", entry_id=entry_id, by=user.id)


# ---------------------------------------------------------------------- #
# Public candidate portal
# ---------------------------------------------------------------------- #
@router.get("/portal/vacancies", response_model=List[Vacancy])
async def portal_vacancies(request: Request):
    """Open TechBank Global positions ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â anyone can browse (no login needed)."""
    return _runtime(request).db.list_vacancies(status="Open")


@router.post("/portal/apply", status_code=201)
async def portal_apply(
    request: Request, payload: PortalApply, user: User = Depends(require_candidate)
):
    """Apply to a TechBank Global vacancy (candidate account required).

    The application is recorded in the recruiter pipeline at the 'Applied'
    stage with an automatic AI match score. Nothing is ever submitted to an
    external job board.
    """
    rt = _runtime(request)
    vacancy = rt.db.get_vacancy(payload.vacancy_id)
    if vacancy is None or vacancy.status != "Open":
        raise HTTPException(status_code=404, detail="This position is no longer open.")

    # Resolve the authenticated account's candidate record safely.
    try:
        candidate = rt.db.create_portal_candidate(
            user_id=user.id,
            name=user.name,
            email=user.email,
            notes=payload.message,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if candidate is None:
        raise HTTPException(
            status_code=500,
            detail="Unable to prepare the candidate profile.",
        )

    if payload.message:
        rt.db.update_candidate(
            candidate.id, CandidateUpdate(notes=payload.message)
        )
    try:
        entry = rt.db.add_pipeline(
            PipelineCreate(
                candidate_id=candidate.id,
                vacancy_id=payload.vacancy_id,
                stage="Applied",
                notes=f"Applied via public portal. {payload.message}".strip(),
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    # Attach an AI match score for the recruiter when evaluation succeeds.
    match_score = None

    try:
        evaluation = rt.matching_orchestrator.evaluate_candidate_for_vacancy(
            candidate.model_dump(),
            vacancy.model_dump(),
        )
        match_score = evaluation["match_score"]

        updated = rt.db.update_pipeline(
            entry.id, PipelineUpdate(match_score=match_score)
        )
        if updated is not None:
            entry = updated
        else:
            match_score = None

    except Exception:
        match_score = None
        logger.exception(
            "Portal application match evaluation or score persistence failed "
            "for pipeline entry %s",
            entry.id,
        )

    rt.audit.log(
        "portal_apply",
        candidate_id=candidate.id,
        vacancy_id=payload.vacancy_id,
        score=match_score,
        user_id=user.id,
    )
    return {
        "applied": True,
        "candidate_id": candidate.id,
        "pipeline_id": entry.id,
        "match_score": match_score,
        "message": "Thank you for applying! Our recruitment team will review your application.",
    }

@router.get("/portal/my-applications")
async def my_applications(request: Request, user: User = Depends(require_candidate)):
    """A candidate's own TechBank Global applications and their status."""
    rt = _runtime(request)
    if user.candidate_id is None:
        return {"applications": []}
    entries = [
        entry
        for entry in rt.db.list_pipeline()
        if entry.candidate_id == user.candidate_id
    ]
    return {"applications": [entry.model_dump() for entry in entries]}

