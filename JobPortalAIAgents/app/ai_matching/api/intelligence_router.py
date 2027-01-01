from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Job
from app.models import CompanySnapshot, LeadAssessment, CandidateProfileRecord as CandidateProfile
from app.security import principal, require_admin
from app.intelligence.company_intelligence import capture
from app.ai_matching.intelligence.semantic_engine import rank


router = APIRouter(prefix="/api", tags=["v5 advanced intelligence"])


def serialize(x):
    return {c.key: getattr(x, c.key) for c in x.__mapper__.columns}


@router.post("/intelligence/snapshots")
def snapshots(
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    return capture(db)


@router.get("/intelligence/growth")
def history(
    company_key: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    q = select(CompanySnapshot)

    if company_key:
        q = q.where(
            CompanySnapshot.company_key == company_key.casefold().strip()
        )

    return [
        serialize(x)
        for x in db.scalars(
            q.order_by(CompanySnapshot.observed_at.desc()).limit(limit)
        )
    ]


@router.get("/leads/advanced")
def leads(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    rows = db.scalars(
        select(LeadAssessment).order_by(
            LeadAssessment.created_at.desc(),
            LeadAssessment.id.desc(),
        )
    ).all()

    latest = {}

    for x in rows:
        latest.setdefault(x.company_key, x)

    return [
        serialize(x)
        for x in sorted(
            latest.values(),
            key=lambda x: x.score,
            reverse=True,
        )[:limit]
    ]


@router.get("/matching/semantic/jobs/{job_id}")
def semantic_matches(
    job_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(principal),
):
    job = db.get(Job, job_id)

    if job is None:
        raise HTTPException(404, "Job not found")

    candidates = db.scalars(
        select(CandidateProfile).where(
            CandidateProfile.owner_sub == user["sub"]
        )
    ).all()

    try:
        return rank(job, candidates)
    except (OSError, ImportError) as e:
        raise HTTPException(
            503,
            "Embedding model unavailable; unset GJT_EMBEDDING_MODEL_PATH "
            "for lexical fallback",
        ) from e
