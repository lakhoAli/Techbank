"""Human-controlled TechBank Verified Professional workflow. No automatic badge awards."""
import os,uuid
from datetime import datetime,timezone,timedelta
from typing import Literal
import jwt
from fastapi import APIRouter,Depends,Header,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import text
from sqlalchemy.orm import Session

router=APIRouter(prefix='/api/verification',tags=['Verified Professional'])
STAGES=('technical','english','remote_readiness','mock_interview')
DDL='''
CREATE TABLE IF NOT EXISTS talent_verifications (
 id UUID PRIMARY KEY,candidate_id TEXT NOT NULL UNIQUE,status TEXT NOT NULL DEFAULT 'draft'
 CHECK(status IN ('draft','reviewed','approved','rejected','revoked')),
 recruiter_id TEXT,recruiter_notes TEXT,admin_id TEXT,admin_notes TEXT,
 reviewed_at TIMESTAMPTZ,approved_at TIMESTAMPTZ,updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS talent_verification_evidence (
 id UUID PRIMARY KEY,verification_id UUID NOT NULL REFERENCES talent_verifications(id) ON DELETE CASCADE,
 stage TEXT NOT NULL CHECK(stage IN ('technical','english','remote_readiness','mock_interview')),
 result TEXT NOT NULL CHECK(result IN ('pass','needs_improvement','fail')),
 reviewer_id TEXT NOT NULL,notes TEXT NOT NULL,source_reference TEXT,
 assessed_at TIMESTAMPTZ NOT NULL DEFAULT now(),UNIQUE(verification_id,stage));
CREATE TABLE IF NOT EXISTS talent_badges (
 id UUID PRIMARY KEY,verification_id UUID NOT NULL REFERENCES talent_verifications(id),
 candidate_id TEXT NOT NULL,issued_at TIMESTAMPTZ NOT NULL DEFAULT now(),expires_at TIMESTAMPTZ NOT NULL,
 revoked_at TIMESTAMPTZ,revocation_reason TEXT,issued_by TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS uq_active_talent_badge ON talent_badges(candidate_id) WHERE revoked_at IS NULL;
CREATE TABLE IF NOT EXISTS talent_verification_audit (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,verification_id UUID NOT NULL,
 actor_id TEXT NOT NULL,action TEXT NOT NULL,detail TEXT NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
'''
def install(engine):
 with engine.begin() as conn:
  for stmt in DDL.strip().split(';'):
   if stmt.strip():conn.execute(text(stmt))

def staff(authorization:str|None=Header(default=None)):
 secret=os.getenv('JWT_SECRET')
 if not secret:raise HTTPException(503,'JWT configuration missing')
 if not authorization or not authorization.startswith('Bearer '):raise HTTPException(401,'Bearer token required')
 try:claims=jwt.decode(authorization[7:],secret,algorithms=['HS256'],issuer=os.getenv('JWT_ISSUER','techbank'),audience=os.getenv('JWT_AUDIENCE','techbank-api'),options={'require':['sub','exp','iss','aud']})
 except jwt.PyJWTError:raise HTTPException(401,'Invalid token')
 role=str(claims.get('role','')).lower()
 if role not in ('recruiter','admin','administrator'):raise HTTPException(403,'Staff role required')
 return {'id':str(claims['sub']),'role':role}

def admin(identity=Depends(staff)):
 if identity['role'] not in ('admin','administrator'):raise HTTPException(403,'Administrator approval required')
 return identity

class CandidateRef(BaseModel):candidate_id:str=Field(min_length=1,max_length=120)
class Evidence(BaseModel):
 stage:Literal['technical','english','remote_readiness','mock_interview']
 result:Literal['pass','needs_improvement','fail']
 notes:str=Field(min_length=10,max_length=3000)
 source_reference:str|None=Field(default=None,max_length=200)
class Decision(BaseModel):notes:str=Field(min_length=10,max_length=3000)
class Revoke(BaseModel):reason:str=Field(min_length=10,max_length=3000)

def audit(db,vid,actor,action,detail):
 db.execute(text('INSERT INTO talent_verification_audit(verification_id,actor_id,action,detail) VALUES (:v,:a,:x,:d)'),{'v':vid,'a':actor,'x':action,'d':detail})
def get_case(db,vid):
 row=db.execute(text('SELECT * FROM talent_verifications WHERE id=:id FOR UPDATE'),{'id':vid}).mappings().first()
 if not row:raise HTTPException(404,'Verification not found')
 return row

def stages(db,vid):
 return [dict(r) for r in db.execute(text('SELECT stage,result,notes,reviewer_id,source_reference,assessed_at FROM talent_verification_evidence WHERE verification_id=:v ORDER BY stage'),{'v':vid}).mappings()]

def endpoints(db_dep,candidate_dep):
 @router.post('/cases',status_code=201)
 def create(payload:CandidateRef,db:Session=Depends(db_dep),actor=Depends(staff)):
  # Existing CRM must enforce recruiter-to-candidate tenant authorization here.
  vid=uuid.uuid4()
  row=db.execute(text('INSERT INTO talent_verifications(id,candidate_id) VALUES (:v,:c) ON CONFLICT(candidate_id) DO UPDATE SET updated_at=now() RETURNING id'),{'v':vid,'c':payload.candidate_id}).scalar_one()
  audit(db,row,actor['id'],'case_opened','Verification case opened or retrieved');db.commit()
  return {'id':str(row)}

 @router.post('/cases/{vid}/evidence')
 def add_evidence(vid:uuid.UUID,payload:Evidence,db:Session=Depends(db_dep),actor=Depends(staff)):
  case=get_case(db,vid)
  if case['status'] not in ('draft','rejected'):raise HTTPException(409,'Case locked after recruiter review')
  db.execute(text('''INSERT INTO talent_verification_evidence(id,verification_id,stage,result,reviewer_id,notes,source_reference)
  VALUES (:id,:v,:s,:r,:u,:n,:ref) ON CONFLICT(verification_id,stage) DO UPDATE SET result=EXCLUDED.result,reviewer_id=EXCLUDED.reviewer_id,notes=EXCLUDED.notes,source_reference=EXCLUDED.source_reference,assessed_at=now()'''),{'id':uuid.uuid4(),'v':vid,'s':payload.stage,'r':payload.result,'u':actor['id'],'n':payload.notes,'ref':payload.source_reference})
  audit(db,vid,actor['id'],'evidence_updated',payload.stage+':'+payload.result)
  db.execute(text("UPDATE talent_verifications SET status='draft',updated_at=now() WHERE id=:v"),{'v':vid});db.commit();return {'saved':True}

 @router.post('/cases/{vid}/recruiter-review')
 def recruiter_review(vid:uuid.UUID,payload:Decision,db:Session=Depends(db_dep),actor=Depends(staff)):
  case=get_case(db,vid)
  if case['status'] not in ('draft','rejected'):raise HTTPException(409,'Case cannot be reviewed')
  ev=stages(db,vid)
  if len(ev)!=4 or {x['stage'] for x in ev}!=set(STAGES) or any(x['result']!='pass' for x in ev):raise HTTPException(422,'All four human-reviewed assessment stages must pass')
  db.execute(text("UPDATE talent_verifications SET status='reviewed',recruiter_id=:r,recruiter_notes=:n,reviewed_at=now(),updated_at=now() WHERE id=:v"),{'v':vid,'r':actor['id'],'n':payload.notes})
  audit(db,vid,actor['id'],'recruiter_review','Submitted for administrator approval');db.commit();return {'status':'reviewed'}

 @router.post('/cases/{vid}/approve')
 def approve(vid:uuid.UUID,payload:Decision,db:Session=Depends(db_dep),actor=Depends(admin)):
  case=get_case(db,vid)
  if case['status']!='reviewed':raise HTTPException(409,'Recruiter review required')
  if case['recruiter_id']==actor['id']:raise HTTPException(403,'Reviewer cannot approve their own case')
  ev=stages(db,vid)
  if len(ev)!=4 or any(x['result']!='pass' for x in ev):raise HTTPException(422,'Assessment evidence incomplete')
  existing=db.execute(text('SELECT id FROM talent_badges WHERE candidate_id=:c AND revoked_at IS NULL'),{'c':case['candidate_id']}).scalar()
  if existing:raise HTTPException(409,'Active badge already exists; revoke before reissuing')
  badge=uuid.uuid4()
  db.execute(text("UPDATE talent_verifications SET status='approved',admin_id=:a,admin_notes=:n,approved_at=now(),updated_at=now() WHERE id=:v"),{'v':vid,'a':actor['id'],'n':payload.notes})
  db.execute(text("INSERT INTO talent_badges(id,verification_id,candidate_id,expires_at,issued_by) VALUES (:b,:v,:c,now()+interval '365 days',:a)"),{'b':badge,'v':vid,'c':case['candidate_id'],'a':actor['id']})
  audit(db,vid,actor['id'],'badge_issued',str(badge));db.commit()
  return {'status':'approved','badge_id':str(badge),'valid_days':365}

 @router.post('/cases/{vid}/reject')
 def reject(vid:uuid.UUID,payload:Decision,db:Session=Depends(db_dep),actor=Depends(admin)):
  case=get_case(db,vid)
  if case['status']!='reviewed':raise HTTPException(409,'Case not pending approval')
  db.execute(text("UPDATE talent_verifications SET status='rejected',admin_id=:a,admin_notes=:n,updated_at=now() WHERE id=:v"),{'v':vid,'a':actor['id'],'n':payload.notes})
  audit(db,vid,actor['id'],'rejected',payload.notes);db.commit();return {'status':'rejected'}

 @router.post('/badges/{bid}/revoke')
 def revoke(bid:uuid.UUID,payload:Revoke,db:Session=Depends(db_dep),actor=Depends(admin)):
  row=db.execute(text('UPDATE talent_badges SET revoked_at=now(),revocation_reason=:reason WHERE id=:id AND revoked_at IS NULL RETURNING verification_id'),{'id':bid,'reason':payload.reason}).scalar()
  if not row:raise HTTPException(404,'Active badge not found')
  db.execute(text("UPDATE talent_verifications SET status='revoked',updated_at=now() WHERE id=:v"),{'v':row})
  audit(db,row,actor['id'],'badge_revoked',payload.reason);db.commit();return {'status':'revoked'}

 @router.get('/cases/{vid}')
 def case_detail(vid:uuid.UUID,db:Session=Depends(db_dep),actor=Depends(staff)):
  # Staff access is broad in this standalone module; restrict to CRM tenant in host app.
  case=db.execute(text('SELECT * FROM talent_verifications WHERE id=:v'),{'v':vid}).mappings().first()
  if not case:raise HTTPException(404,'Case not found')
  return {'case':dict(case),'evidence':stages(db,vid)}

 @router.get('/cases')
 def cases(db:Session=Depends(db_dep),actor=Depends(staff)):
  return [dict(r) for r in db.execute(text('SELECT id,candidate_id,status,recruiter_id,updated_at FROM talent_verifications ORDER BY updated_at DESC LIMIT 100')).mappings()]

 @router.get('/my-badge')
 def my_badge(db:Session=Depends(db_dep),user:str=Depends(candidate_dep)):
  row=db.execute(text('''SELECT id,issued_at,expires_at FROM talent_badges WHERE candidate_id=:u AND revoked_at IS NULL AND expires_at>now() ORDER BY issued_at DESC LIMIT 1'''),{'u':user}).mappings().first()
  return {'verified':bool(row),'badge':dict(row) if row else None,'label':'TechBank Verified Professional' if row else None}

 @router.get('/badges/{bid}/verify')
 def verify_public(bid:uuid.UUID,db:Session=Depends(db_dep)):
  row=db.execute(text('SELECT issued_at,expires_at,revoked_at FROM talent_badges WHERE id=:b'),{'b':bid}).mappings().first()
  if not row:return {'valid':False}
  return {'valid':row['revoked_at'] is None and row['expires_at']>datetime.now(timezone.utc),'issued_at':row['issued_at'],'expires_at':row['expires_at']}
