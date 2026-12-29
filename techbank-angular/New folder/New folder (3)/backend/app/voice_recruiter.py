"""Phase 3/4 voice practice and recruiter assessment workflows."""
import json,os,uuid
from datetime import datetime,timezone
import httpx,jwt
from fastapi import APIRouter,Depends,Header,HTTPException,UploadFile,File
from pydantic import BaseModel,Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from .advanced import ai_json

router=APIRouter(prefix='/api/interview',tags=['Voice and recruiter assessment'])
DDL='''
CREATE TABLE IF NOT EXISTS mock_voice_turns (
 id UUID PRIMARY KEY,session_id UUID NOT NULL REFERENCES mock_sessions(id) ON DELETE CASCADE,
 candidate_id TEXT NOT NULL,question TEXT NOT NULL,transcript TEXT NOT NULL,
 communication_feedback JSONB,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS idx_mock_voice_owner ON mock_voice_turns(candidate_id,session_id);
CREATE TABLE IF NOT EXISTS mock_assessments (
 id UUID PRIMARY KEY,recruiter_id TEXT NOT NULL,candidate_id TEXT NOT NULL,
 vacancy_id TEXT NOT NULL,session_id UUID REFERENCES mock_sessions(id),
 title TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'assigned' CHECK(status IN ('assigned','reviewed','closed')),
 notes TEXT NOT NULL DEFAULT '',created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS idx_mock_assessment_recruiter ON mock_assessments(recruiter_id,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_mock_assessment_candidate ON mock_assessments(candidate_id,created_at DESC);
'''
def install(engine):
 with engine.begin() as conn:
  for stmt in DDL.strip().split(';'):
   if stmt.strip():conn.execute(text(stmt))

def recruiter(authorization:str|None=Header(default=None)):
 secret=os.getenv('JWT_SECRET')
 if not secret:raise HTTPException(503,'JWT configuration missing')
 if not authorization or not authorization.startswith('Bearer '):raise HTTPException(401,'Bearer token required')
 try:claims=jwt.decode(authorization[7:],secret,algorithms=['HS256'],issuer=os.getenv('JWT_ISSUER','techbank'),audience=os.getenv('JWT_AUDIENCE','techbank-api'),options={'require':['sub','exp','iss','aud']})
 except jwt.PyJWTError:raise HTTPException(401,'Invalid token')
 if str(claims.get('role','')).lower() not in ('recruiter','admin','administrator'):raise HTTPException(403,'Recruiter role required')
 return str(claims['sub'])

class VoicePrompt(BaseModel):
 session_id:uuid.UUID
 target_role:str=Field(min_length=2,max_length=120)
 previous_answer:str=Field(default='',max_length=3000)

class Assignment(BaseModel):
 candidate_id:str=Field(min_length=1,max_length=120)
 vacancy_id:str=Field(min_length=1,max_length=120)
 title:str=Field(min_length=3,max_length=200)
 session_id:uuid.UUID|None=None

class Review(BaseModel):
 notes:str=Field(min_length=1,max_length=6000)
 status:str=Field(default='reviewed',pattern='^(reviewed|closed)$')

def endpoints(db_dep,user_dep):
 @router.post('/voice/question')
 async def voice_question(payload:VoicePrompt,db:Session=Depends(db_dep),user:str=Depends(user_dep)):
  if not db.execute(text('SELECT 1 FROM mock_sessions WHERE id=:id AND candidate_id=:u'),{'id':payload.session_id,'u':user}).scalar():raise HTTPException(404,'Session not found')
  result=await ai_json('Act as a professional practice interviewer. Return {"question":"one concise spoken interview question"}. Do not make hiring judgments.',{'target_role':payload.target_role,'previous_answer':payload.previous_answer})
  if not isinstance(result.get('question'),str):raise HTTPException(502,'Invalid AI response')
  return {'question':result['question'][:2000]}

 @router.post('/voice/transcribe')
 async def transcribe(session_id:uuid.UUID,question:str,file:UploadFile=File(...),db:Session=Depends(db_dep),user:str=Depends(user_dep)):
  if not db.execute(text('SELECT 1 FROM mock_sessions WHERE id=:id AND candidate_id=:u'),{'id':session_id,'u':user}).scalar():raise HTTPException(404,'Session not found')
  endpoint=os.getenv('STT_ENDPOINT');key=os.getenv('STT_API_KEY')
  if not endpoint or not key:raise HTTPException(503,'Speech-to-text provider not configured')
  if file.content_type not in ('audio/webm','audio/ogg','audio/mp4','audio/wav','audio/mpeg'):raise HTTPException(415,'Unsupported audio type')
  data=await file.read(5_000_001)
  if not data or len(data)>5_000_000:raise HTTPException(413,'Audio must be 1 byte to 5 MB')
  try:
   async with httpx.AsyncClient(timeout=60) as client:
    response=await client.post(endpoint,headers={'Authorization':'Bearer '+key},files={'file':(file.filename or 'answer.webm',data,file.content_type)},data={'model':os.getenv('STT_MODEL','whisper-1')})
    response.raise_for_status();transcript=response.json()['text']
   if not isinstance(transcript,str) or not transcript.strip():raise ValueError('Empty transcript')
  except (httpx.HTTPError,ValueError,KeyError) as exc:raise HTTPException(502,'Transcription failed') from exc
  # Persist transcript only; do not persist raw audio.
  turn_id=uuid.uuid4()
  db.execute(text('INSERT INTO mock_voice_turns(id,session_id,candidate_id,question,transcript) VALUES (:id,:s,:u,:q,:t)'),{'id':turn_id,'s':session_id,'u':user,'q':question[:2000],'t':transcript[:12000]})
  db.commit();return {'turn_id':str(turn_id),'transcript':transcript[:12000]}

 @router.post('/voice/turns/{turn_id}/feedback')
 async def communication_feedback(turn_id:uuid.UUID,db:Session=Depends(db_dep),user:str=Depends(user_dep)):
  row=db.execute(text('SELECT question,transcript FROM mock_voice_turns WHERE id=:id AND candidate_id=:u'),{'id':turn_id,'u':user}).mappings().first()
  if not row:raise HTTPException(404,'Voice turn not found')
  result=await ai_json('Give constructive communication coaching based on text transcript only. Do not claim to assess accent, pronunciation, confidence or vocal tone. Format {"clarity":"...","structure":"...","improvements":["..."],"suggested_response":"..."}.',dict(row))
  if not isinstance(result.get('improvements'),list):raise HTTPException(502,'Invalid feedback')
  db.execute(text('UPDATE mock_voice_turns SET communication_feedback=CAST(:f AS jsonb) WHERE id=:id'),{'id':turn_id,'f':json.dumps(result)})
  db.commit();return result

 @router.get('/voice/sessions/{session_id}/transcript')
 def transcript(session_id:uuid.UUID,db:Session=Depends(db_dep),user:str=Depends(user_dep)):
  if not db.execute(text('SELECT 1 FROM mock_sessions WHERE id=:id AND candidate_id=:u'),{'id':session_id,'u':user}).scalar():raise HTTPException(404,'Session not found')
  return [dict(r) for r in db.execute(text('SELECT id,question,transcript,communication_feedback,created_at FROM mock_voice_turns WHERE session_id=:s AND candidate_id=:u ORDER BY created_at'),{'s':session_id,'u':user}).mappings()]

 @router.post('/recruiter/assessments',status_code=201)
 def assign(payload:Assignment,db:Session=Depends(db_dep),staff:str=Depends(recruiter)):
  if payload.session_id:
   found=db.execute(text('SELECT 1 FROM mock_sessions WHERE id=:s AND candidate_id=:c'),{'s':payload.session_id,'c':payload.candidate_id}).scalar()
   if not found:raise HTTPException(422,'Session does not belong to candidate')
  aid=uuid.uuid4()
  db.execute(text('INSERT INTO mock_assessments(id,recruiter_id,candidate_id,vacancy_id,title,session_id) VALUES (:id,:r,:c,:v,:t,:s)'),{'id':aid,'r':staff,'c':payload.candidate_id,'v':payload.vacancy_id,'t':payload.title,'s':payload.session_id})
  db.commit();return {'id':str(aid),'status':'assigned'}

 @router.get('/recruiter/assessments')
 def list_assessments(db:Session=Depends(db_dep),staff:str=Depends(recruiter)):
  return [dict(r) for r in db.execute(text('SELECT * FROM mock_assessments WHERE recruiter_id=:r ORDER BY created_at DESC LIMIT 100'),{'r':staff}).mappings()]

 @router.post('/recruiter/assessments/{aid}/review')
 def review(aid:uuid.UUID,payload:Review,db:Session=Depends(db_dep),staff:str=Depends(recruiter)):
  result=db.execute(text('UPDATE mock_assessments SET notes=:n,status=:status WHERE id=:id AND recruiter_id=:r RETURNING id'),{'n':payload.notes,'status':payload.status,'id':aid,'r':staff}).scalar()
  if not result:raise HTTPException(404,'Assessment not found')
  db.commit();return {'id':str(aid),'status':payload.status}

 @router.get('/recruiter/assessments/{aid}/report')
 def report(aid:uuid.UUID,db:Session=Depends(db_dep),staff:str=Depends(recruiter)):
  a=db.execute(text('SELECT * FROM mock_assessments WHERE id=:id AND recruiter_id=:r'),{'id':aid,'r':staff}).mappings().first()
  if not a:raise HTTPException(404,'Assessment not found')
  items=[]
  if a['session_id']:
   items=[dict(r) for r in db.execute(text('SELECT q.question,sq.answer,sq.feedback FROM mock_session_questions sq JOIN interview_questions q ON q.id=sq.question_id WHERE sq.session_id=:sid ORDER BY sq.position'),{'sid':a['session_id']}).mappings()]
  return {'assessment':dict(a),'answers':items,'disclaimer':'AI feedback is coaching support, not a verified hiring decision.'}

 @router.get('/recruiter/assessments/compare/by-vacancy/{vacancy_id}')
 def compare(vacancy_id:str,db:Session=Depends(db_dep),staff:str=Depends(recruiter)):
  return [dict(r) for r in db.execute(text('''SELECT a.id,a.candidate_id,a.title,a.status,a.notes,
 count(sq.answer) AS answered,round(avg(CASE WHEN sq.feedback->>'method'='ai' AND sq.feedback->>'score' ~ '^[0-9]+$' THEN (sq.feedback->>'score')::numeric END),1) AS avg_practice_score
 FROM mock_assessments a LEFT JOIN mock_session_questions sq ON sq.session_id=a.session_id
 WHERE a.recruiter_id=:r AND a.vacancy_id=:v GROUP BY a.id ORDER BY a.created_at DESC'''),{'r':staff,'v':vacancy_id}).mappings()]
