"""Candidate onboarding workflow with secure document upload and staff review.
This extension uses the existing auth dependencies and an additive SQLite schema.
"""
from __future__ import annotations
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from app.auth import require_candidate, require_recruiter
from app.config import DATA_DIR

DB_PATH = DATA_DIR / 'tracker.db'
DOC_DIR = DATA_DIR / 'onboarding_documents'
MAX_UPLOAD = 5 * 1024 * 1024
ALLOWED = {'.pdf': b'%PDF-', '.png': b'\x89PNG\r\n\x1a\n', '.jpg': b'\xff\xd8\xff', '.jpeg': b'\xff\xd8\xff'}
router = APIRouter(prefix='/api/onboarding', tags=['Candidate Onboarding'])

def now(): return datetime.now(timezone.utc).isoformat()

@contextmanager
def database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn=sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally: conn.close()

SCHEMA = '''
CREATE TABLE IF NOT EXISTS onboarding_records (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 candidate_id INTEGER NOT NULL, placement_id INTEGER,
 job_title TEXT NOT NULL, client_name TEXT NOT NULL DEFAULT '',
 offer_status TEXT NOT NULL DEFAULT 'Pending',
 verification_status TEXT NOT NULL DEFAULT 'Not Started',
 joining_status TEXT NOT NULL DEFAULT 'Not Confirmed',
 joining_date TEXT, notes TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_onboarding_candidate ON onboarding_records(candidate_id);
CREATE TABLE IF NOT EXISTS onboarding_tasks (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 onboarding_id INTEGER NOT NULL REFERENCES onboarding_records(id) ON DELETE CASCADE,
 title TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Pending',
 due_date TEXT, completed_at TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS onboarding_documents (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 onboarding_id INTEGER NOT NULL REFERENCES onboarding_records(id) ON DELETE CASCADE,
 original_name TEXT NOT NULL, stored_name TEXT NOT NULL UNIQUE,
 content_type TEXT NOT NULL, size INTEGER NOT NULL,
 review_status TEXT NOT NULL DEFAULT 'Pending', uploaded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS onboarding_events (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 onboarding_id INTEGER NOT NULL REFERENCES onboarding_records(id) ON DELETE CASCADE,
 event TEXT NOT NULL, actor_role TEXT NOT NULL, created_at TEXT NOT NULL
);
'''

def init_onboarding():
    DOC_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    with database() as db: db.executescript(SCHEMA)

def row(db, table, record_id):
    value=db.execute(f'SELECT * FROM {table} WHERE id=?',(record_id,)).fetchone()
    if not value: raise HTTPException(404,'Record not found')
    return dict(value)

def add(db, table, data):
    keys=list(data)
    cursor=db.execute(f'INSERT INTO {table} ({",".join(keys)}) VALUES ({",".join("?" for _ in keys)})',tuple(data.values()))
    return row(db,table,cursor.lastrowid)

def change(db, table, record_id, data):
    row(db,table,record_id)
    db.execute(f'UPDATE {table} SET {",".join(k+"=?" for k in data)} WHERE id=?',(*data.values(),record_id))
    return row(db,table,record_id)

def event(db,onboarding_id,message,actor):
    add(db,'onboarding_events',{'onboarding_id':onboarding_id,'event':message,'actor_role':actor,'created_at':now()})

def user_candidate_id(user):
    value=getattr(user,'candidate_id',None)
    if value is None: raise HTTPException(403,'Candidate profile not linked to account')
    return int(value)

def owned(db,onboarding_id,user):
    record=row(db,'onboarding_records',onboarding_id)
    if record['candidate_id'] != user_candidate_id(user):raise HTTPException(403,'Not your onboarding record')
    return record

class Strict(BaseModel): model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class CreateOnboarding(Strict):
    candidate_id:int=Field(gt=0)
    placement_id:int|None=None
    job_title:str=Field(min_length=1,max_length=200)
    client_name:str=Field(default='',max_length=200)
    joining_date:str|None=None
    notes:str=Field(default='',max_length=5000)
class OfferDecision(Strict): decision:Literal['Accepted','Declined']
class StatusUpdate(Strict):
    verification_status:Literal['Not Started','In Progress','Verified','Needs Review','Failed']|None=None
    joining_status:Literal['Not Confirmed','Confirmed','Joined','No Show']|None=None
    joining_date:str|None=None
    notes:str|None=Field(default=None,max_length=5000)
class TaskCreate(Strict):
    title:str=Field(min_length=1,max_length=250)
    due_date:str|None=None
class TaskUpdate(Strict):status:Literal['Pending','In Progress','Completed']
class DocumentReview(Strict):status:Literal['Pending','Approved','Rejected']

@router.get('/records',dependencies=[Depends(require_recruiter)])
def list_records():
    with database() as db:return [dict(x) for x in db.execute('SELECT * FROM onboarding_records ORDER BY id DESC LIMIT 500')]

@router.post('/records',status_code=201,dependencies=[Depends(require_recruiter)])
def create_record(payload:CreateOnboarding):
    with database() as db:
        data=payload.model_dump();data.update(created_at=now(),updated_at=now())
        result=add(db,'onboarding_records',data)
        event(db,result['id'],'Onboarding created','recruiter')
        return result

@router.patch('/records/{record_id}',dependencies=[Depends(require_recruiter)])
def update_record(record_id:int,payload:StatusUpdate):
    data=payload.model_dump(exclude_unset=True)
    if not data:raise HTTPException(422,'No updates provided')
    data['updated_at']=now()
    with database() as db:
        result=change(db,'onboarding_records',record_id,data)
        event(db,record_id,'Record updated: '+', '.join(k for k in data if k!='updated_at'),'recruiter')
        return result

@router.get('/my',dependencies=[Depends(require_candidate)])
def my_records(user=Depends(require_candidate)):
    with database() as db:return [dict(x) for x in db.execute('SELECT * FROM onboarding_records WHERE candidate_id=? ORDER BY id DESC',(user_candidate_id(user),))]

@router.post('/records/{record_id}/offer',dependencies=[Depends(require_candidate)])
def decide_offer(record_id:int,payload:OfferDecision,user=Depends(require_candidate)):
    with database() as db:
        record=owned(db,record_id,user)
        if record['offer_status']!='Pending':raise HTTPException(409,'Offer already decided')
        result=change(db,'onboarding_records',record_id,{'offer_status':payload.decision,'updated_at':now()})
        event(db,record_id,'Offer '+payload.decision,'candidate')
        return result

@router.get('/records/{record_id}/tasks',dependencies=[Depends(require_recruiter)])
def list_tasks(record_id:int):
    with database() as db:
        row(db,'onboarding_records',record_id)
        return [dict(x) for x in db.execute('SELECT * FROM onboarding_tasks WHERE onboarding_id=? ORDER BY id',(record_id,))]

@router.get('/my/{record_id}/tasks',dependencies=[Depends(require_candidate)])
def my_tasks(record_id:int,user=Depends(require_candidate)):
    with database() as db:
        owned(db,record_id,user)
        return [dict(x) for x in db.execute('SELECT * FROM onboarding_tasks WHERE onboarding_id=? ORDER BY id',(record_id,))]

@router.post('/records/{record_id}/tasks',status_code=201,dependencies=[Depends(require_recruiter)])
def create_task(record_id:int,payload:TaskCreate):
    with database() as db:
        row(db,'onboarding_records',record_id)
        result=add(db,'onboarding_tasks',{'onboarding_id':record_id,'title':payload.title,'due_date':payload.due_date,'status':'Pending','created_at':now()})
        event(db,record_id,'Checklist task added','recruiter')
        return result

@router.patch('/records/{record_id}/tasks/{task_id}',dependencies=[Depends(require_recruiter)])
def update_task(record_id:int,task_id:int,payload:TaskUpdate):
    with database() as db:
        task=row(db,'onboarding_tasks',task_id)
        if task['onboarding_id']!=record_id:raise HTTPException(404,'Task not found')
        result=change(db,'onboarding_tasks',task_id,{'status':payload.status,'completed_at':now() if payload.status=='Completed' else None})
        event(db,record_id,'Task status: '+payload.status,'recruiter')
        return result

@router.post('/records/{record_id}/documents',status_code=201,dependencies=[Depends(require_recruiter)])
async def upload_document_staff(record_id:int,file:UploadFile=File(...)):
    return await save_document(record_id,file,None)

@router.post('/my/{record_id}/documents',status_code=201,dependencies=[Depends(require_candidate)])
async def upload_document_candidate(record_id:int,file:UploadFile=File(...),user=Depends(require_candidate)):
    return await save_document(record_id,file,user)

async def save_document(record_id,file,user):
    with database() as db:
        if user is None:row(db,'onboarding_records',record_id)
        else:owned(db,record_id,user)
    original=Path(file.filename or '').name[:180]
    suffix=Path(original).suffix.lower()
    if suffix not in ALLOWED:raise HTTPException(415,'Only PDF, PNG and JPEG files are allowed')
    content=await file.read(MAX_UPLOAD+1)
    if not content or len(content)>MAX_UPLOAD:raise HTTPException(413,'Document must be between 1 byte and 5 MB')
    if not content.startswith(ALLOWED[suffix]):raise HTTPException(415,'File content does not match extension')
    stored=secrets.token_hex(24)+suffix
    DOC_DIR.mkdir(parents=True,exist_ok=True,mode=0o700)
    path=DOC_DIR/stored
    try:
        with path.open('xb') as out:out.write(content)
        os.chmod(path,0o600)
        with database() as db:
            result=add(db,'onboarding_documents',{'onboarding_id':record_id,'original_name':original,'stored_name':stored,'content_type':'application/pdf' if suffix=='.pdf' else 'image/png' if suffix=='.png' else 'image/jpeg','size':len(content),'uploaded_at':now()})
            event(db,record_id,'Document uploaded','candidate' if user else 'recruiter')
            return {k:v for k,v in result.items() if k!='stored_name'}
    except Exception:
        path.unlink(missing_ok=True)
        raise

@router.get('/records/{record_id}/documents',dependencies=[Depends(require_recruiter)])
def list_documents(record_id:int):
    with database() as db:
        row(db,'onboarding_records',record_id)
        return [{k:v for k,v in dict(x).items() if k!='stored_name'} for x in db.execute('SELECT * FROM onboarding_documents WHERE onboarding_id=?',(record_id,))]

@router.get('/my/{record_id}/documents',dependencies=[Depends(require_candidate)])
def my_documents(record_id:int,user=Depends(require_candidate)):
    with database() as db:
        owned(db,record_id,user)
        return [{k:v for k,v in dict(x).items() if k!='stored_name'} for x in db.execute('SELECT * FROM onboarding_documents WHERE onboarding_id=?',(record_id,))]

@router.get('/records/{record_id}/documents/{doc_id}/download',dependencies=[Depends(require_recruiter)])
def download_document(record_id:int,doc_id:int):
    with database() as db:
        doc=row(db,'onboarding_documents',doc_id)
        if doc['onboarding_id']!=record_id:raise HTTPException(404,'Document not found')
    return FileResponse(DOC_DIR/doc['stored_name'],media_type=doc['content_type'],filename=doc['original_name'])

@router.patch('/records/{record_id}/documents/{doc_id}',dependencies=[Depends(require_recruiter)])
def review_document(record_id:int,doc_id:int,payload:DocumentReview):
    with database() as db:
        doc=row(db,'onboarding_documents',doc_id)
        if doc['onboarding_id']!=record_id:raise HTTPException(404,'Document not found')
        result=change(db,'onboarding_documents',doc_id,{'review_status':payload.status})
        event(db,record_id,'Document review: '+payload.status,'recruiter')
        return {k:v for k,v in result.items() if k!='stored_name'}

@router.get('/records/{record_id}/events',dependencies=[Depends(require_recruiter)])
def events(record_id:int):
    with database() as db:
        row(db,'onboarding_records',record_id)
        return [dict(x) for x in db.execute('SELECT * FROM onboarding_events WHERE onboarding_id=? ORDER BY id DESC',(record_id,))]
