"""Additive staffing timesheets, leave and approval API for TechBank Global."""
from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.auth import require_recruiter
from app.config import DATA_DIR

DB_PATH = DATA_DIR / 'tracker.db'
router = APIRouter(prefix='/api/workforce', tags=['Workforce Management'], dependencies=[Depends(require_recruiter)])

SCHEMA = '''
CREATE TABLE IF NOT EXISTS workforce_timesheets (
 id INTEGER PRIMARY KEY AUTOINCREMENT, assignment_id INTEGER NOT NULL,
 week_start TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Draft',
 reviewer TEXT NOT NULL DEFAULT '', submitted_at TEXT, reviewed_at TEXT,
 rejection_reason TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
 updated_at TEXT NOT NULL, UNIQUE(assignment_id, week_start)
);
CREATE TABLE IF NOT EXISTS workforce_entries (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 timesheet_id INTEGER NOT NULL REFERENCES workforce_timesheets(id) ON DELETE CASCADE,
 work_date TEXT NOT NULL, regular_hours REAL NOT NULL DEFAULT 0,
 overtime_hours REAL NOT NULL DEFAULT 0, billable INTEGER NOT NULL DEFAULT 1,
 notes TEXT NOT NULL DEFAULT '', UNIQUE(timesheet_id, work_date)
);
CREATE TABLE IF NOT EXISTS workforce_leave (
 id INTEGER PRIMARY KEY AUTOINCREMENT, assignment_id INTEGER NOT NULL,
 start_date TEXT NOT NULL, end_date TEXT NOT NULL,
 leave_type TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Pending',
 reason TEXT NOT NULL DEFAULT '', reviewer TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS workforce_audit (
 id INTEGER PRIMARY KEY AUTOINCREMENT, entity TEXT NOT NULL,
 entity_id INTEGER NOT NULL, action TEXT NOT NULL, occurred_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_workforce_week ON workforce_timesheets(week_start);
CREATE INDEX IF NOT EXISTS idx_workforce_leave_assignment ON workforce_leave(assignment_id);
'''

def timestamp(): return datetime.now(timezone.utc).isoformat()

@contextmanager
def database():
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

def init_workforce():
    with database() as db: db.executescript(SCHEMA)

def record(db,table,id):
    value=db.execute(f'SELECT * FROM {table} WHERE id=?',(id,)).fetchone()
    if value is None:raise HTTPException(404,'Record not found')
    return dict(value)

def audit(db,entity,id,action):
    db.execute('INSERT INTO workforce_audit(entity,entity_id,action,occurred_at) VALUES (?,?,?,?)',(entity,id,action,timestamp()))

def validate_assignment(db,assignment_id):
    try:
        found=db.execute('SELECT id FROM staffing_assignments WHERE id=?',(assignment_id,)).fetchone()
    except sqlite3.OperationalError as exc:
        raise HTTPException(503,'Staffing module is required before creating workforce records') from exc
    if not found:raise HTTPException(404,'Staffing assignment not found')

class Strict(BaseModel): model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class TimesheetCreate(Strict):
    assignment_id:int=Field(gt=0)
    week_start:date
    @model_validator(mode='after')
    def monday(self):
        if self.week_start.weekday()!=0:raise ValueError('week_start must be Monday')
        return self
class EntryIn(Strict):
    work_date:date
    regular_hours:float=Field(ge=0,le=24)
    overtime_hours:float=Field(default=0,ge=0,le=24)
    billable:bool=True
    notes:str=Field(default='',max_length=2000)
    @model_validator(mode='after')
    def daily_limit(self):
        if self.regular_hours+self.overtime_hours>24:raise ValueError('Total daily hours cannot exceed 24')
        return self
class Decision(Strict):
    decision:Literal['Approved','Rejected']
    reviewer:str=Field(min_length=1,max_length=150)
    reason:str=Field(default='',max_length=2000)
    @model_validator(mode='after')
    def reason_for_rejection(self):
        if self.decision=='Rejected' and not self.reason.strip():raise ValueError('Rejection reason required')
        return self
class LeaveCreate(Strict):
    assignment_id:int=Field(gt=0)
    start_date:date
    end_date:date
    leave_type:Literal['Annual','Sick','Unpaid','Other']
    reason:str=Field(default='',max_length=2000)
    @model_validator(mode='after')
    def dates(self):
        if self.end_date<self.start_date:raise ValueError('End date before start date')
        return self
class LeaveDecision(Strict):
    decision:Literal['Approved','Rejected']
    reviewer:str=Field(min_length=1,max_length=150)

def totals(db,id):
    values=db.execute('SELECT COALESCE(SUM(regular_hours),0),COALESCE(SUM(overtime_hours),0),COALESCE(SUM(CASE WHEN billable=1 THEN regular_hours+overtime_hours ELSE 0 END),0) FROM workforce_entries WHERE timesheet_id=?',(id,)).fetchone()
    return {'regular_hours':round(values[0],2),'overtime_hours':round(values[1],2),'billable_hours':round(values[2],2),'total_hours':round(values[0]+values[1],2)}

def sheet(db,id):
    result=record(db,'workforce_timesheets',id)
    result.update(totals(db,id))
    return result

@router.post('/timesheets',status_code=201)
def create_timesheet(payload:TimesheetCreate):
    with database() as db:
        validate_assignment(db,payload.assignment_id)
        try:
            cur=db.execute('INSERT INTO workforce_timesheets(assignment_id,week_start,created_at,updated_at) VALUES (?,?,?,?)',(payload.assignment_id,payload.week_start.isoformat(),timestamp(),timestamp()))
        except sqlite3.IntegrityError as exc:raise HTTPException(409,'Timesheet already exists for this assignment and week') from exc
        audit(db,'timesheet',cur.lastrowid,'Created')
        return sheet(db,cur.lastrowid)

@router.get('/timesheets')
def list_timesheets(assignment_id:int|None=None,status:str|None=None,limit:int=Query(100,ge=1,le=500)):
    sql='SELECT id FROM workforce_timesheets WHERE 1=1';params=[]
    if assignment_id is not None:sql+=' AND assignment_id=?';params.append(assignment_id)
    if status:sql+=' AND status=?';params.append(status)
    with database() as db:return [sheet(db,r['id']) for r in db.execute(sql+' ORDER BY week_start DESC,id DESC LIMIT ?',(*params,limit))]

@router.get('/timesheets/{id}')
def get_timesheet(id:int):
    with database() as db:
        result=sheet(db,id)
        result['entries']=[dict(r) for r in db.execute('SELECT * FROM workforce_entries WHERE timesheet_id=? ORDER BY work_date',(id,))]
        return result

@router.put('/timesheets/{id}/entries')
def upsert_entry(id:int,payload:EntryIn):
    with database() as db:
        current=sheet(db,id)
        if current['status'] not in ('Draft','Rejected'):raise HTTPException(409,'Only Draft or Rejected timesheets may be edited')
        start=date.fromisoformat(current['week_start'])
        if not start<=payload.work_date<=start+timedelta(days=6):raise HTTPException(422,'Entry date must be within the timesheet week')
        db.execute('INSERT INTO workforce_entries(timesheet_id,work_date,regular_hours,overtime_hours,billable,notes) VALUES (?,?,?,?,?,?) ON CONFLICT(timesheet_id,work_date) DO UPDATE SET regular_hours=excluded.regular_hours,overtime_hours=excluded.overtime_hours,billable=excluded.billable,notes=excluded.notes',(id,payload.work_date.isoformat(),payload.regular_hours,payload.overtime_hours,int(payload.billable),payload.notes))
        audit(db,'timesheet',id,'Hours saved')
        return sheet(db,id)

@router.post('/timesheets/{id}/submit')
def submit(id:int):
    with database() as db:
        current=sheet(db,id)
        if current['status'] not in ('Draft','Rejected'):raise HTTPException(409,'Timesheet cannot be submitted from this status')
        if current['total_hours']<=0:raise HTTPException(422,'Enter working hours before submitting')
        db.execute("UPDATE workforce_timesheets SET status='Submitted',submitted_at=?,updated_at=?,rejection_reason='' WHERE id=?",(timestamp(),timestamp(),id))
        audit(db,'timesheet',id,'Submitted')
        return sheet(db,id)

@router.post('/timesheets/{id}/review')
def review(id:int,payload:Decision):
    with database() as db:
        current=sheet(db,id)
        if current['status']!='Submitted':raise HTTPException(409,'Only Submitted timesheets can be reviewed')
        db.execute('UPDATE workforce_timesheets SET status=?,reviewer=?,reviewed_at=?,rejection_reason=?,updated_at=? WHERE id=?',(payload.decision,payload.reviewer,timestamp(),payload.reason,timestamp(),id))
        audit(db,'timesheet',id,payload.decision)
        return sheet(db,id)

@router.post('/leave',status_code=201)
def create_leave(payload:LeaveCreate):
    with database() as db:
        validate_assignment(db,payload.assignment_id)
        cur=db.execute('INSERT INTO workforce_leave(assignment_id,start_date,end_date,leave_type,reason,created_at,updated_at) VALUES (?,?,?,?,?,?,?)',(payload.assignment_id,payload.start_date.isoformat(),payload.end_date.isoformat(),payload.leave_type,payload.reason,timestamp(),timestamp()))
        audit(db,'leave',cur.lastrowid,'Created')
        return record(db,'workforce_leave',cur.lastrowid)

@router.get('/leave')
def list_leave(assignment_id:int|None=None):
    with database() as db:
        if assignment_id is None:rows=db.execute('SELECT * FROM workforce_leave ORDER BY id DESC LIMIT 500')
        else:rows=db.execute('SELECT * FROM workforce_leave WHERE assignment_id=? ORDER BY id DESC LIMIT 500',(assignment_id,))
        return [dict(r) for r in rows]

@router.post('/leave/{id}/review')
def review_leave(id:int,payload:LeaveDecision):
    with database() as db:
        current=record(db,'workforce_leave',id)
        if current['status']!='Pending':raise HTTPException(409,'Leave already reviewed')
        db.execute('UPDATE workforce_leave SET status=?,reviewer=?,updated_at=? WHERE id=?',(payload.decision,payload.reviewer,timestamp(),id))
        audit(db,'leave',id,payload.decision)
        return record(db,'workforce_leave',id)

@router.get('/reports/attendance')
def attendance_report(start:date,end:date,assignment_id:int|None=None):
    if end<start:raise HTTPException(422,'End date before start date')
    if (end-start).days>366:raise HTTPException(422,'Report range cannot exceed 366 days')
    sql='''SELECT t.assignment_id,COUNT(DISTINCT e.work_date) days_worked,
    COALESCE(SUM(e.regular_hours),0) regular_hours,
    COALESCE(SUM(e.overtime_hours),0) overtime_hours,
    COALESCE(SUM(CASE WHEN e.billable=1 THEN e.regular_hours+e.overtime_hours ELSE 0 END),0) billable_hours
    FROM workforce_entries e JOIN workforce_timesheets t ON t.id=e.timesheet_id
    WHERE e.work_date BETWEEN ? AND ? AND t.status='Approved' '''
    args=[start.isoformat(),end.isoformat()]
    if assignment_id is not None:sql+=' AND t.assignment_id=?';args.append(assignment_id)
    sql+=' GROUP BY t.assignment_id ORDER BY t.assignment_id'
    with database() as db:return [dict(r) for r in db.execute(sql,args)]
