"""Staffing placements, assignments, extensions and history.
Install as an additive router; no existing database tables are changed.
"""
from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.auth import require_recruiter
from app.config import DATA_DIR

DB_PATH = DATA_DIR / 'tracker.db'
router = APIRouter(prefix='/api/staffing', tags=['Staffing'], dependencies=[Depends(require_recruiter)])

SCHEMA = '''
CREATE TABLE IF NOT EXISTS staffing_placements (
 id INTEGER PRIMARY KEY AUTOINCREMENT, candidate_id INTEGER NOT NULL, client_id INTEGER NOT NULL,
 vacancy_id INTEGER, placement_type TEXT NOT NULL, job_title TEXT NOT NULL,
 start_date TEXT NOT NULL, end_date TEXT, status TEXT NOT NULL DEFAULT 'Proposed',
 agreed_rate REAL NOT NULL DEFAULT 0, currency TEXT NOT NULL DEFAULT 'USD',
 notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS staffing_assignments (
 id INTEGER PRIMARY KEY AUTOINCREMENT, placement_id INTEGER NOT NULL REFERENCES staffing_placements(id) ON DELETE CASCADE,
 consultant_name TEXT NOT NULL, assignment_start TEXT NOT NULL, assignment_end TEXT,
 status TEXT NOT NULL DEFAULT 'Active', notes TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS staffing_extensions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, assignment_id INTEGER NOT NULL REFERENCES staffing_assignments(id) ON DELETE CASCADE,
 previous_end TEXT, new_end TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS staffing_history (
 id INTEGER PRIMARY KEY AUTOINCREMENT, placement_id INTEGER NOT NULL REFERENCES staffing_placements(id) ON DELETE CASCADE,
 event TEXT NOT NULL, details TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_placements_client ON staffing_placements(client_id);
CREATE INDEX IF NOT EXISTS idx_placements_candidate ON staffing_placements(candidate_id);
CREATE INDEX IF NOT EXISTS idx_assignments_placement ON staffing_assignments(placement_id);
CREATE INDEX IF NOT EXISTS idx_history_placement ON staffing_history(placement_id);
'''

def now(): return datetime.now(timezone.utc).isoformat()

@contextmanager
def db_session():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DB_PATH,timeout=15)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally: db.close()

def init_staffing():
    with db_session() as db: db.executescript(SCHEMA)

def one(db,table,id):
    row=db.execute(f'SELECT * FROM {table} WHERE id=?',(id,)).fetchone()
    if not row: raise HTTPException(404,'Record not found')
    return dict(row)

def insert(db,table,data):
    columns=list(data)
    cursor=db.execute(f'INSERT INTO {table} ({",".join(columns)}) VALUES ({",".join("?" for _ in columns)})',tuple(data.values()))
    return one(db,table,cursor.lastrowid)

def update(db,table,id,data):
    one(db,table,id)
    db.execute(f'UPDATE {table} SET {",".join(k+"=?" for k in data)} WHERE id=?',(*data.values(),id))
    return one(db,table,id)

def values(model):
    return {k:(v.isoformat() if isinstance(v,date) else v) for k,v in model.model_dump(exclude_none=True).items()}

class Strict(BaseModel): model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class PlacementCreate(Strict):
    candidate_id:int=Field(gt=0)
    client_id:int=Field(gt=0)
    vacancy_id:int|None=None
    placement_type:Literal['Permanent','Contract','Temporary','Staff Augmentation']
    job_title:str=Field(min_length=1,max_length=200)
    start_date:date
    end_date:date|None=None
    agreed_rate:float=Field(default=0,ge=0)
    currency:str=Field(default='USD',pattern=r'^[A-Z]{3}$')
    notes:str=Field(default='',max_length=5000)
    @model_validator(mode='after')
    def dates(self):
        if self.end_date and self.end_date<self.start_date:raise ValueError('end_date before start_date')
        return self
class PlacementUpdate(Strict):
    status:Literal['Proposed','Confirmed','Active','Completed','Cancelled']|None=None
    end_date:date|None=None
    notes:str|None=Field(default=None,max_length=5000)
    agreed_rate:float|None=Field(default=None,ge=0)
class AssignmentCreate(Strict):
    placement_id:int=Field(gt=0)
    consultant_name:str=Field(min_length=1,max_length=200)
    assignment_start:date
    assignment_end:date|None=None
    notes:str=Field(default='',max_length=5000)
    @model_validator(mode='after')
    def dates(self):
        if self.assignment_end and self.assignment_end<self.assignment_start:raise ValueError('assignment_end before assignment_start')
        return self
class AssignmentUpdate(Strict):
    status:Literal['Active','On Hold','Completed','Cancelled']|None=None
    notes:str|None=Field(default=None,max_length=5000)
class ExtensionCreate(Strict):
    new_end:date
    reason:str=Field(default='',max_length=2000)

@router.get('/overview')
def overview():
    with db_session() as db:
        return {'placements':db.execute('SELECT COUNT(*) FROM staffing_placements').fetchone()[0],
                'active_placements':db.execute("SELECT COUNT(*) FROM staffing_placements WHERE status='Active'").fetchone()[0],
                'assignments':db.execute('SELECT COUNT(*) FROM staffing_assignments').fetchone()[0],
                'extensions':db.execute('SELECT COUNT(*) FROM staffing_extensions').fetchone()[0]}

@router.get('/placements')
def list_placements(client_id:int|None=None,status:str|None=None,limit:int=Query(100,ge=1,le=500),offset:int=Query(0,ge=0)):
    sql='SELECT * FROM staffing_placements WHERE 1=1';args=[]
    if client_id is not None:sql+=' AND client_id=?';args.append(client_id)
    if status:sql+=' AND status=?';args.append(status)
    with db_session() as db:
        return [dict(r) for r in db.execute(sql+' ORDER BY id DESC LIMIT ? OFFSET ?',(*args,limit,offset))]

@router.post('/placements',status_code=201)
def create_placement(payload:PlacementCreate):
    data=values(payload);data.update(status='Proposed',created_at=now(),updated_at=now())
    with db_session() as db:
        row=insert(db,'staffing_placements',data)
        insert(db,'staffing_history',{'placement_id':row['id'],'event':'Placement created','details':row['placement_type'],'created_at':now()})
        return row

@router.patch('/placements/{id}')
def patch_placement(id:int,payload:PlacementUpdate):
    data=values(payload)
    if not data:raise HTTPException(422,'No changes supplied')
    with db_session() as db:
        current=one(db,'staffing_placements',id)
        if 'end_date' in data and data['end_date']<current['start_date']:raise HTTPException(422,'End date before start date')
        data['updated_at']=now()
        row=update(db,'staffing_placements',id,data)
        insert(db,'staffing_history',{'placement_id':id,'event':'Placement updated','details':', '.join(k for k in data if k!='updated_at'),'created_at':now()})
        return row

@router.get('/placements/{id}/history')
def placement_history(id:int):
    with db_session() as db:
        one(db,'staffing_placements',id)
        return [dict(r) for r in db.execute('SELECT * FROM staffing_history WHERE placement_id=? ORDER BY id DESC',(id,))]

@router.get('/assignments')
def list_assignments(placement_id:int|None=None):
    with db_session() as db:
        if placement_id is None:rows=db.execute('SELECT * FROM staffing_assignments ORDER BY id DESC')
        else:rows=db.execute('SELECT * FROM staffing_assignments WHERE placement_id=? ORDER BY id DESC',(placement_id,))
        return [dict(r) for r in rows]

@router.post('/assignments',status_code=201)
def create_assignment(payload:AssignmentCreate):
    with db_session() as db:
        placement=one(db,'staffing_placements',payload.placement_id)
        data=values(payload);data.update(status='Active',created_at=now(),updated_at=now())
        row=insert(db,'staffing_assignments',data)
        insert(db,'staffing_history',{'placement_id':placement['id'],'event':'Assignment created','details':row['consultant_name'],'created_at':now()})
        return row

@router.patch('/assignments/{id}')
def patch_assignment(id:int,payload:AssignmentUpdate):
    data=values(payload)
    if not data:raise HTTPException(422,'No changes supplied')
    with db_session() as db:
        old=one(db,'staffing_assignments',id)
        data['updated_at']=now();row=update(db,'staffing_assignments',id,data)
        insert(db,'staffing_history',{'placement_id':old['placement_id'],'event':'Assignment updated','details':', '.join(k for k in data if k!='updated_at'),'created_at':now()})
        return row

@router.get('/assignments/{id}/extensions')
def extensions(id:int):
    with db_session() as db:
        one(db,'staffing_assignments',id)
        return [dict(r) for r in db.execute('SELECT * FROM staffing_extensions WHERE assignment_id=? ORDER BY id DESC',(id,))]

@router.post('/assignments/{id}/extensions',status_code=201)
def extend_assignment(id:int,payload:ExtensionCreate):
    with db_session() as db:
        assignment=one(db,'staffing_assignments',id)
        old=assignment['assignment_end']
        if payload.new_end.isoformat()<= (old or assignment['assignment_start']):raise HTTPException(422,'New end must be after existing end/start')
        row=insert(db,'staffing_extensions',{'assignment_id':id,'previous_end':old,'new_end':payload.new_end.isoformat(),'reason':payload.reason,'created_at':now()})
        update(db,'staffing_assignments',id,{'assignment_end':payload.new_end.isoformat(),'updated_at':now()})
        insert(db,'staffing_history',{'placement_id':assignment['placement_id'],'event':'Contract extended','details':payload.new_end.isoformat(),'created_at':now()})
        return row
