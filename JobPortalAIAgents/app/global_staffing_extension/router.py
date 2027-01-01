import json
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Query
from .models import connect, transaction
from .schemas import CaseCreate, InterviewCreate, AssessmentCreate, ReadinessCreate, DecisionCreate, ConsentUpdate, validate_scores
from .permissions import Actor, current_actor, require

router = APIRouter(prefix='/api/screening', tags=['Internal Screening'])
DB_PATH = None

def configure(db_path: str):
    global DB_PATH
    DB_PATH = db_path

def db():
    if not DB_PATH: raise HTTPException(503, 'Screening database is not configured')
    return DB_PATH

def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return str(uuid4())
def one(c,case_id):
    row=c.execute('SELECT * FROM screening_cases WHERE id=?',(case_id,)).fetchone()
    if row is None: raise HTTPException(404,'Screening case not found')
    return dict(row)
def audit(c,case_id,actor,action,details=''):
    c.execute('INSERT INTO screening_audit VALUES (?,?,?,?,?,?)',(uid(),case_id,actor,action,details,now()))
def set_status(c,case_id,status):
    c.execute('UPDATE screening_cases SET status=?,updated_at=?,version=version+1 WHERE id=?',(status,now(),case_id))
def summary(c,case_id):
    return {r['kind']:r['total'] for r in c.execute('SELECT kind,total FROM screening_assessments WHERE case_id=?',(case_id,))}

@router.post('/cases',status_code=201)
def create_case(body:CaseCreate, actor:Actor=Depends(require('recruiter','admin','screening_manager'))):
    with transaction(db()) as c:
        case_id=uid(); ts=now()
        c.execute('INSERT INTO screening_cases VALUES (?,?,?,?,?,?,?,?)',(case_id,body.candidate_id,'REGISTERED',actor.id,ts,ts,0,int(body.consent_to_share)))
        audit(c,case_id,actor.id,'CREATED')
        return one(c,case_id)

@router.get('/cases')
def list_cases(limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0),actor:Actor=Depends(require('recruiter','admin','screening_manager'))):
    with connect(db()) as c:
        return [dict(r) for r in c.execute('SELECT * FROM screening_cases ORDER BY created_at DESC LIMIT ? OFFSET ?',(limit,offset))]

@router.get('/cases/{case_id}')
def get_case(case_id:str,actor:Actor=Depends(require('recruiter','admin','screening_manager'))):
    with connect(db()) as c: return one(c,case_id)

@router.post('/cases/{case_id}/interviews',status_code=201)
def schedule(case_id:str,body:InterviewCreate,actor:Actor=Depends(require('recruiter','admin','screening_manager'))):
    with transaction(db()) as c:
        row=one(c,case_id)
        if row['status'] in ('VERIFIED','REJECTED','SUSPENDED'): raise HTTPException(409,'Case is closed')
        iid=uid()
        c.execute('INSERT INTO screening_interviews VALUES (?,?,?,?,?,?,?)',(iid,case_id,body.kind,body.assessor_id,body.scheduled_at.isoformat(),actor.id,now()))
        set_status(c,case_id,'TECHNICAL_PENDING' if body.kind=='technical' else 'ENGLISH_PENDING')
        audit(c,case_id,actor.id,'INTERVIEW_SCHEDULED',iid)
        return {'id':iid,'case_id':case_id,'kind':body.kind,'assessor_id':body.assessor_id}

@router.post('/cases/{case_id}/assessments/{kind}',status_code=201)
def submit_assessment(case_id:str,kind:str,body:AssessmentCreate,actor:Actor=Depends(require('technical_interviewer','communication_assessor','admin'))):
    if kind not in ('technical','english'): raise HTTPException(404,'Unknown assessment')
    required='technical_interviewer' if kind=='technical' else 'communication_assessor'
    if required not in actor.roles and 'admin' not in actor.roles: raise HTTPException(403,'Wrong assessor role')
    try: total=validate_scores(kind,body.scores)
    except ValueError as exc: raise HTTPException(422,str(exc))
    with transaction(db()) as c:
        row=one(c,case_id)
        if row['status'] in ('VERIFIED','REJECTED','SUSPENDED'): raise HTTPException(409,'Case is closed')
        interview=c.execute('SELECT * FROM screening_interviews WHERE id=? AND case_id=? AND kind=?',(body.interview_id,case_id,kind)).fetchone()
        if not interview: raise HTTPException(404,'Assigned interview not found')
        if interview['assessor_id']!=actor.id: raise HTTPException(403,'Only the assigned assessor may submit')
        if c.execute('SELECT 1 FROM screening_assessments WHERE case_id=? AND kind=?',(case_id,kind)).fetchone(): raise HTTPException(409,'Assessment already submitted')
        c.execute('INSERT INTO screening_assessments VALUES (?,?,?,?,?,?,?,?,?)',(uid(),case_id,kind,body.interview_id,actor.id,json.dumps(body.scores),total,body.feedback,now()))
        set_status(c,case_id,'TECHNICAL_COMPLETED' if kind=='technical' else 'ENGLISH_COMPLETED')
        audit(c,case_id,actor.id,'ASSESSMENT_SUBMITTED',kind)
        return {'kind':kind,'total':total,'passed':total>=70}

@router.post('/cases/{case_id}/readiness')
def readiness(case_id:str,body:ReadinessCreate,actor:Actor=Depends(require('recruiter','admin','screening_manager'))):
    with transaction(db()) as c:
        row=one(c,case_id)
        if row['status'] in ('VERIFIED','REJECTED','SUSPENDED'): raise HTTPException(409,'Case is closed')
        if c.execute('SELECT 1 FROM screening_readiness WHERE case_id=?',(case_id,)).fetchone(): raise HTTPException(409,'Readiness already submitted')
        c.execute('INSERT INTO screening_readiness VALUES (?,?,?,?,?)',(case_id,actor.id,int(body.passed),body.notes,now()))
        set_status(c,case_id,'INTERNAL_REVIEW')
        audit(c,case_id,actor.id,'READINESS_SUBMITTED')
        return {'passed':body.passed}

@router.post('/cases/{case_id}/decision')
def decide(case_id:str,body:DecisionCreate,actor:Actor=Depends(require('screening_manager','admin'))):
    with transaction(db()) as c:
        row=one(c,case_id)
        if row['status'] in ('REJECTED','SUSPENDED') or (row['status']=='VERIFIED' and body.decision!='SUSPENDED'):
            raise HTTPException(409,'Decision is final; start a new screening case')
        if body.decision=='VERIFIED':
            scores=summary(c,case_id)
            readiness=c.execute('SELECT passed FROM screening_readiness WHERE case_id=?',(case_id,)).fetchone()
            assessors=[r['assessor_id'] for r in c.execute('SELECT assessor_id FROM screening_assessments WHERE case_id=?',(case_id,))]
            if scores.get('technical',-1)<70 or scores.get('english',-1)<70 or not readiness or not readiness['passed']:
                raise HTTPException(409,'Required assessments/readiness have not passed')
            if actor.id in assessors: raise HTTPException(403,'Assessor cannot approve own case')
        set_status(c,case_id,body.decision)
        c.execute('INSERT INTO screening_decisions VALUES (?,?,?,?,?,?)',(uid(),case_id,body.decision,actor.id,body.reason,now()))
        audit(c,case_id,actor.id,'DECISION',body.decision)
        return one(c,case_id)

@router.patch('/cases/{case_id}/consent')
def consent(case_id:str,body:ConsentUpdate,actor:Actor=Depends(require('recruiter','admin','screening_manager'))):
    with transaction(db()) as c:
        one(c,case_id)
        c.execute('UPDATE screening_cases SET consent_to_share=?,updated_at=?,version=version+1 WHERE id=?',(int(body.consent_to_share),now(),case_id))
        audit(c,case_id,actor.id,'CONSENT_UPDATED',str(body.consent_to_share))
        return one(c,case_id)

@router.get('/cases/{case_id}/history')
def history(case_id:str,actor:Actor=Depends(require('recruiter','admin','screening_manager'))):
    with connect(db()) as c:
        one(c,case_id)
        return [dict(r) for r in c.execute('SELECT * FROM screening_audit WHERE case_id=? ORDER BY created_at,id',(case_id,))]

@router.get('/my-status')
def my_status(actor:Actor=Depends(require('candidate'))):
    with connect(db()) as c:
        return [dict(r) for r in c.execute('SELECT id,status,created_at,updated_at FROM screening_cases WHERE candidate_id=? ORDER BY created_at DESC',(actor.id,))]

@router.get('/verified')
def verified(limit:int=Query(50,ge=1,le=100),actor:Actor=Depends(require('employer','recruiter','admin','screening_manager'))):
    with connect(db()) as c:
        return [{'talent_id':r['id'],'candidate_reference':r['candidate_id'],'verification':'TechBank Global Verified'} for r in c.execute("SELECT id,candidate_id FROM screening_cases WHERE status='VERIFIED' AND consent_to_share=1 ORDER BY updated_at DESC LIMIT ?",(limit,))]
