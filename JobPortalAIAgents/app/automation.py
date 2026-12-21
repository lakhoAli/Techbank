"""TechBank Global Phase 8: deterministic, idempotent internal workflow automation.

This prototype deliberately does NOT send external messages or alter hiring decisions.
The existing pipeline endpoint must explicitly publish stage changes via publish_stage_change().
"""
from __future__ import annotations
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from app.auth import require_recruiter
from app.config import DATA_DIR

DB_PATH = DATA_DIR / 'tracker.db'
router = APIRouter(prefix='/api/automation', tags=['Recruitment Automation'], dependencies=[Depends(require_recruiter)])
STAGES = ('Sourced','Applied','Screening','Shortlisted','Interview','Offer','Hired')

def now() -> str: return datetime.now(timezone.utc).isoformat()

SCHEMA = '''
CREATE TABLE IF NOT EXISTS automation_rules (
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
 trigger_type TEXT NOT NULL, target_stage TEXT NOT NULL,
 action_type TEXT NOT NULL, action_text TEXT NOT NULL,
 enabled INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS automation_events (
 id INTEGER PRIMARY KEY AUTOINCREMENT, event_key TEXT NOT NULL UNIQUE,
 pipeline_entry_id INTEGER NOT NULL, old_stage TEXT NOT NULL,
 new_stage TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS automation_runs (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 event_id INTEGER NOT NULL REFERENCES automation_events(id),
 rule_id INTEGER NOT NULL REFERENCES automation_rules(id),
 status TEXT NOT NULL DEFAULT 'Pending', attempts INTEGER NOT NULL DEFAULT 0,
 last_error TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(event_id,rule_id)
);
CREATE TABLE IF NOT EXISTS automation_tasks (
 id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER NOT NULL UNIQUE REFERENCES automation_runs(id),
 pipeline_entry_id INTEGER NOT NULL, title TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS automation_notifications (
 id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER NOT NULL UNIQUE REFERENCES automation_runs(id),
 pipeline_entry_id INTEGER NOT NULL, message TEXT NOT NULL, read_at TEXT, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_automation_runs_status ON automation_runs(status);
CREATE INDEX IF NOT EXISTS idx_automation_events_pipeline ON automation_events(pipeline_entry_id);
'''

@contextmanager
def database():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DB_PATH,timeout=15)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA busy_timeout=15000')
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:db.close()

def init_automation():
    with database() as db: db.executescript(SCHEMA)

def get(db,table,id):
    item=db.execute(f'SELECT * FROM {table} WHERE id=?',(id,)).fetchone()
    if not item: raise HTTPException(404,'Record not found')
    return dict(item)

class Strict(BaseModel): model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class RuleCreate(Strict):
    name:str=Field(min_length=1,max_length=120)
    trigger_type:Literal['pipeline_stage_changed']='pipeline_stage_changed'
    target_stage:Literal['Sourced','Applied','Screening','Shortlisted','Interview','Offer','Hired']
    action_type:Literal['create_task','internal_notification']
    action_text:str=Field(min_length=1,max_length=500)
    enabled:bool=True
class RuleUpdate(Strict): enabled:bool
class StageEvent(Strict):
    event_key:str=Field(min_length=8,max_length=120,pattern=r'^[a-zA-Z0-9:_-]+$')
    pipeline_entry_id:int=Field(gt=0)
    old_stage:Literal['Sourced','Applied','Screening','Shortlisted','Interview','Offer','Hired']
    new_stage:Literal['Sourced','Applied','Screening','Shortlisted','Interview','Offer','Hired']
class TaskUpdate(Strict): status:Literal['Open','Completed']


def publish_stage_change(db:sqlite3.Connection,*,event_key:str,pipeline_entry_id:int,old_stage:str,new_stage:str):
    """Call within the SAME SQLite transaction as the pipeline PATCH, if feasible.

    The event_key must be stable for retries of one logical stage transition.
    A UNIQUE constraint ensures at-most-once event/run creation per key.
    """
    if old_stage==new_stage: return {'queued':0,'duplicate':False}
    if old_stage not in STAGES or new_stage not in STAGES:raise ValueError('Unknown stage')
    if not re.fullmatch(r'[a-zA-Z0-9:_-]{8,120}',event_key):raise ValueError('Invalid event key')
    try:
        cursor=db.execute('INSERT INTO automation_events(event_key,pipeline_entry_id,old_stage,new_stage,created_at) VALUES (?,?,?,?,?)',
                          (event_key,pipeline_entry_id,old_stage,new_stage,now()))
    except sqlite3.IntegrityError:
        previous=db.execute('SELECT pipeline_entry_id,old_stage,new_stage FROM automation_events WHERE event_key=?',(event_key,)).fetchone()
        if previous and tuple(previous)!=(pipeline_entry_id,old_stage,new_stage):
            raise HTTPException(409,'Idempotency key reused with different event data')
        return {'queued':0,'duplicate':True}
    rules=db.execute('SELECT id FROM automation_rules WHERE enabled=1 AND trigger_type=? AND target_stage=?',('pipeline_stage_changed',new_stage)).fetchall()
    for rule in rules:
        db.execute('INSERT INTO automation_runs(event_id,rule_id,created_at,updated_at) VALUES (?,?,?,?)',
                   (cursor.lastrowid,rule['id'],now(),now()))
    return {'queued':len(rules),'duplicate':False}


def process_pending(db:sqlite3.Connection,limit:int=25):
    """Runs internal actions only. Idempotent output via UNIQUE(run_id)."""
    rows=db.execute('''SELECT runs.id, runs.attempts, rules.action_type,rules.action_text,events.pipeline_entry_id
        FROM automation_runs runs JOIN automation_rules rules ON rules.id=runs.rule_id
        JOIN automation_events events ON events.id=runs.event_id
        WHERE runs.status IN ('Pending','Retry') ORDER BY runs.id LIMIT ?''',(limit,)).fetchall()
    results={'completed':0,'failed':0}
    for row in rows:
        run_id=row['id']
        try:
            db.execute('SAVEPOINT automation_action')
            if row['action_type']=='create_task':
                db.execute('INSERT OR IGNORE INTO automation_tasks(run_id,pipeline_entry_id,title,created_at) VALUES (?,?,?,?)',
                           (run_id,row['pipeline_entry_id'],row['action_text'],now()))
            elif row['action_type']=='internal_notification':
                db.execute('INSERT OR IGNORE INTO automation_notifications(run_id,pipeline_entry_id,message,created_at) VALUES (?,?,?,?)',
                           (run_id,row['pipeline_entry_id'],row['action_text'],now()))
            else: raise ValueError('Unsupported action')
            db.execute('UPDATE automation_runs SET status=?,attempts=attempts+1,last_error=?,updated_at=? WHERE id=?',('Completed','',now(),run_id))
            db.execute('RELEASE SAVEPOINT automation_action')
            results['completed']+=1
        except (sqlite3.Error,ValueError) as exc:
            db.execute('ROLLBACK TO SAVEPOINT automation_action')
            db.execute('RELEASE SAVEPOINT automation_action')
            db.execute('UPDATE automation_runs SET status=?,attempts=attempts+1,last_error=?,updated_at=? WHERE id=?',
                       ('Failed' if row['attempts']>=2 else 'Retry',str(exc)[:300],now(),run_id))
            results['failed']+=1
    return results

@router.get('/rules')
def list_rules():
    with database() as db:return [dict(x) for x in db.execute('SELECT * FROM automation_rules ORDER BY id DESC')]
@router.post('/rules',status_code=201)
def create_rule(payload:RuleCreate):
    with database() as db:
        cursor=db.execute('''INSERT INTO automation_rules(name,trigger_type,target_stage,action_type,action_text,enabled,created_at,updated_at)
            VALUES (?,?,?,?,?,?,?,?)''',(payload.name,payload.trigger_type,payload.target_stage,payload.action_type,payload.action_text,int(payload.enabled),now(),now()))
        return get(db,'automation_rules',cursor.lastrowid)
@router.patch('/rules/{id}')
def toggle_rule(id:int,payload:RuleUpdate):
    with database() as db:
        get(db,'automation_rules',id)
        db.execute('UPDATE automation_rules SET enabled=?,updated_at=? WHERE id=?',(int(payload.enabled),now(),id))
        return get(db,'automation_rules',id)
@router.get('/runs')
def list_runs(limit:int=Query(100,ge=1,le=500)):
    with database() as db:
        return [dict(x) for x in db.execute('''SELECT r.*,e.pipeline_entry_id,e.old_stage,e.new_stage,a.name AS rule_name
          FROM automation_runs r JOIN automation_events e ON e.id=r.event_id
          JOIN automation_rules a ON a.id=r.rule_id ORDER BY r.id DESC LIMIT ?''',(limit,))]
@router.get('/tasks')
def list_tasks():
    with database() as db:return [dict(x) for x in db.execute('SELECT * FROM automation_tasks ORDER BY id DESC LIMIT 500')]
@router.patch('/tasks/{id}')
def update_task(id:int,payload:TaskUpdate):
    with database() as db:
        get(db,'automation_tasks',id)
        db.execute('UPDATE automation_tasks SET status=? WHERE id=?',(payload.status,id))
        return get(db,'automation_tasks',id)
@router.get('/notifications')
def list_notifications():
    with database() as db:return [dict(x) for x in db.execute('SELECT * FROM automation_notifications ORDER BY id DESC LIMIT 500')]
@router.post('/runs/process')
def run_pending(limit:int=Query(25,ge=1,le=100)):
    with database() as db:return process_pending(db,limit)
@router.post('/runs/{id}/retry')
def retry_run(id:int):
    with database() as db:
        item=get(db,'automation_runs',id)
        if item['status'] not in ('Failed','Retry'):raise HTTPException(409,'Only failed or retryable runs may be retried')
        db.execute('UPDATE automation_runs SET status=?,attempts=0,updated_at=? WHERE id=?',('Retry',now(),id))
        return get(db,'automation_runs',id)
