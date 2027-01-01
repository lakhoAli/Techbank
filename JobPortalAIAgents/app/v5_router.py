from datetime import datetime, timedelta, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from .database import get_db
from .models import Job
from app.models import HiringSignal, Contact, OutreachActivity, CandidateProfileRecord as CandidateProfile
from .security import principal, require_admin

router = APIRouter(prefix='/api', tags=['v5 intelligence and outreach'])

def company_key(name: str) -> str:
    return ' '.join(name.casefold().split())

class ContactIn(BaseModel):
    company_name: str = Field(min_length=1, max_length=255)
    name: str = Field(min_length=1, max_length=255)
    email: str | None = Field(None, max_length=255)
    role: str | None = Field(None, max_length=120)
    notes: str | None = None

class OutreachIn(BaseModel):
    contact_id: UUID
    channel: str = Field(pattern='^(EMAIL|LINKEDIN|PHONE|OTHER)$')
    status: str = Field(default='DRAFT', pattern='^(DRAFT|SENT|REPLIED|CLOSED)$')
    notes: str | None = None
    follow_up_at: datetime | None = None

class CandidateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    skills: list[str] = Field(default_factory=list, max_length=100)
    experience_years: int = Field(ge=0, le=80)
    country_code: str | None = Field(None, min_length=2, max_length=2)
    notes: str | None = None

def view(x):
    return {k: getattr(x, k) for k in x.__mapper__.columns.keys()}

@router.post('/intelligence/analyze')
def analyze(db: Session = Depends(get_db), _admin=Depends(require_admin)):
    # Deduplicated, active listings only. This is a snapshot, not a growth estimate.
    jobs = db.scalars(select(Job).where(Job.status == 'ACTIVE', Job.duplicate_of_id.is_(None))).all()
    groups = {}
    for job in jobs:
        key = company_key(job.company_name or '')
        if key:
            groups.setdefault(key, []).append(job)
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    results = []
    for key, rows in groups.items():
        recent = sum(1 for j in rows if j.posted_at and (j.posted_at.replace(tzinfo=timezone.utc) if j.posted_at.tzinfo is None else j.posted_at) >= cutoff)
        # Transparent heuristic: 60 points for volume, 40 for recency.
        score = min(60, len(rows)*10) + min(40, recent*10)
        signal = HiringSignal(company_key=key, company_name=rows[0].company_name, active_jobs=len(rows), recent_jobs=recent, score=score, rationale={'volume_points': min(60,len(rows)*10), 'recency_points': min(40,recent*10), 'window_days':30})
        db.add(signal); results.append(signal)
    db.commit()
    return {'companies_analyzed':len(results), 'method':'volume_and_recency_snapshot', 'note':'No hiring growth inferred without historical snapshots'}

@router.get('/intelligence/signals')
def signals(limit: int=Query(50,ge=1,le=200), db:Session=Depends(get_db), _admin=Depends(require_admin)):
    # Latest signal per company; avoids duplicates across analysis runs.
    rows=db.scalars(select(HiringSignal).order_by(HiringSignal.created_at.desc(), HiringSignal.id.desc())).all()
    latest={}
    for x in rows:
        latest.setdefault(x.company_key,x)
    return [view(x) for x in sorted(latest.values(),key=lambda x:x.score,reverse=True)[:limit]]

@router.get('/opportunities')
def opportunities(min_score:int=Query(50,ge=0,le=100),db:Session=Depends(get_db),_admin=Depends(require_admin)):
    return [x for x in signals(200,db,_admin) if x['score']>=min_score]

@router.post('/contacts',status_code=201)
def add_contact(data:ContactIn,db:Session=Depends(get_db),user=Depends(principal)):
    x=Contact(owner_sub=user['sub'],**data.model_dump());db.add(x);db.commit();db.refresh(x);return view(x)

@router.get('/contacts')
def contacts(db:Session=Depends(get_db),user=Depends(principal)):
    return [view(x) for x in db.scalars(select(Contact).where(Contact.owner_sub==user['sub']).order_by(Contact.created_at.desc()))]

@router.post('/outreach',status_code=201)
def add_outreach(data:OutreachIn,db:Session=Depends(get_db),user=Depends(principal)):
    contact=db.scalar(select(Contact).where(Contact.id==data.contact_id,Contact.owner_sub==user['sub']))
    if not contact:raise HTTPException(404,'Contact not found')
    x=OutreachActivity(owner_sub=user['sub'],**data.model_dump());db.add(x);db.commit();db.refresh(x);return view(x)

@router.get('/outreach/history')
def outreach(db:Session=Depends(get_db),user=Depends(principal)):
    return [view(x) for x in db.scalars(select(OutreachActivity).where(OutreachActivity.owner_sub==user['sub']).order_by(OutreachActivity.created_at.desc()))]

@router.get('/outreach/followups')
def followups(db:Session=Depends(get_db),user=Depends(principal)):
    return [view(x) for x in db.scalars(select(OutreachActivity).where(OutreachActivity.owner_sub==user['sub'],OutreachActivity.follow_up_at.is_not(None),OutreachActivity.status!='CLOSED').order_by(OutreachActivity.follow_up_at))]

@router.post('/candidates',status_code=201)
def add_candidate(data:CandidateIn,db:Session=Depends(get_db),user=Depends(principal)):
    x=CandidateProfile(owner_sub=user['sub'],**data.model_dump());db.add(x);db.commit();db.refresh(x);return view(x)

@router.get('/candidates')
def candidates(db:Session=Depends(get_db),user=Depends(principal)):
    return [view(x) for x in db.scalars(select(CandidateProfile).where(CandidateProfile.owner_sub==user['sub']))]

@router.get('/matching/jobs/{job_id}')
def match(job_id:UUID,db:Session=Depends(get_db),user=Depends(principal)):
    job=db.get(Job,job_id)
    if not job:raise HTTPException(404,'Job not found')
    required={s.strip().casefold() for s in (job.skills or []) if isinstance(s,str) and s.strip()}
    output=[]
    for c in db.scalars(select(CandidateProfile).where(CandidateProfile.owner_sub==user['sub'])):
        offered={s.strip().casefold() for s in (c.skills or []) if isinstance(s,str) and s.strip()}
        skill_score=round(70*len(required & offered)/len(required)) if required else 0
        experience_score=20 if job.min_experience_years is None or c.experience_years>=job.min_experience_years else round(20*c.experience_years/max(job.min_experience_years,1))
        country_score=10 if job.country_code and c.country_code and job.country_code.upper()==c.country_code.upper() else 0
        output.append({'candidate_id':c.id,'name':c.name,'score':min(100,skill_score+experience_score+country_score),'matched_skills':sorted(required & offered),'missing_skills':sorted(required-offered),'score_breakdown':{'skills':skill_score,'experience':experience_score,'country':country_score}})
    return sorted(output,key=lambda x:x['score'],reverse=True)
