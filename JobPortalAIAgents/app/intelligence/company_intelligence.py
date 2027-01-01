"""Historical company intelligence. Snapshots must be collected on separate days."""
from datetime import datetime, timedelta, timezone
from math import log1p
from sqlalchemy import select
from app.models import Job
from app.models import CompanySnapshot, LeadAssessment
from app.v5_router import company_key

def aware(d):
    return d.replace(tzinfo=timezone.utc) if d and d.tzinfo is None else d

def growth(previous, current):
    if previous is None or previous <= 0:
        return None
    return round(100 * (current-previous)/previous, 2)

def score_lead(active, recent, growth_pct, diversity):
    # Volume 30, freshness 25, growth 30, distinct job roles 15.
    volume = min(30, round(30*log1p(active)/log1p(20)))
    freshness = min(25, round(25*recent/max(active,1)))
    momentum = 0 if growth_pct is None else max(0,min(30,round(15+growth_pct*0.15)))
    roles = min(15,diversity*3)
    return min(100,volume+freshness+momentum+roles), {'volume':volume,'freshness':freshness,'growth':momentum,'role_diversity':roles,'growth_pct':growth_pct}

def capture(db, now=None):
    now=now or datetime.now(timezone.utc)
    jobs=db.scalars(select(Job).where(Job.status=='ACTIVE',Job.duplicate_of_id.is_(None))).all()
    groups={}
    for j in jobs:
        key=company_key(j.company_name or '')
        if key:groups.setdefault(key,[]).append(j)
    output=[]
    for key,rows in groups.items():
        # At most one snapshot per company per UTC day; refresh it on repeated runs.
        day=now.replace(hour=0,minute=0,second=0,microsecond=0)
        existing=db.scalars(select(CompanySnapshot).where(CompanySnapshot.company_key==key,CompanySnapshot.observed_at>=day,CompanySnapshot.observed_at<day+timedelta(days=1)).order_by(CompanySnapshot.observed_at.desc())).first()
        recent=sum(bool(j.posted_at and aware(j.posted_at)>=now-timedelta(days=30)) for j in rows)
        x=existing or CompanySnapshot(company_key=key,company_name=rows[0].company_name,observed_at=now,active_jobs=0,recent_jobs=0)
        x.active_jobs=len(rows);x.recent_jobs=recent
        if not existing:db.add(x)
        output.append((x,rows))
    db.flush()
    assessments=[]
    for snap,rows in output:
        # Compare to latest observation at least seven days earlier, not a same-day rerun.
        prior=db.scalars(select(CompanySnapshot).where(CompanySnapshot.company_key==snap.company_key,CompanySnapshot.observed_at<=now-timedelta(days=7)).order_by(CompanySnapshot.observed_at.desc())).first()
        delta=growth(prior.active_jobs if prior else None,snap.active_jobs)
        score,factors=score_lead(snap.active_jobs,snap.recent_jobs,delta,len({j.title.strip().casefold() for j in rows}))
        factors['baseline_at']=prior.observed_at.isoformat() if prior else None
        confidence='HISTORICAL' if delta is not None else 'BASELINE_ONLY'
        assessment=LeadAssessment(company_key=snap.company_key,score=score,confidence=confidence,factors=factors)
        db.add(assessment);assessments.append(assessment)
    db.commit()
    return {'snapshots':len(output),'assessments':len(assessments),'growth_requires_days':7}

