"""Read-only, schema-aware recruitment and staffing analytics.
No guessed financial costs, recruiter attribution, or working capacity.
"""
from __future__ import annotations
import sqlite3
from collections import defaultdict
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from app.auth import require_recruiter
from app.config import DATA_DIR

router = APIRouter(prefix='/api/analytics', tags=['Recruitment Analytics'], dependencies=[Depends(require_recruiter)])
DB_PATH = DATA_DIR / 'tracker.db'

@contextmanager
def database():
    if not DB_PATH.is_file():
        raise HTTPException(503, 'Analytics database unavailable')
    db = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        yield db
    finally:
        db.close()

def has_table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None

def columns(db, table):
    if not has_table(db, table): return set()
    return {row['name'] for row in db.execute(f'PRAGMA table_info("{table}")')}

def available(db, table, *names):
    return set(names).issubset(columns(db, table))

def count(db, table, condition='', params=()):
    if not has_table(db, table): return None
    return db.execute(f'SELECT COUNT(*) FROM "{table}" {condition}', params).fetchone()[0]

def money(value):
    try: return Decimal(str(value))
    except (ValueError, TypeError): return Decimal('0')

@router.get('/overview')
def overview():
    with database() as db:
        data = {'candidates': count(db,'candidates'), 'clients': count(db,'clients'),
                'vacancies': count(db,'vacancies'), 'pipeline_entries': count(db,'pipeline'),
                'placements': count(db,'staffing_placements'), 'assignments': count(db,'staffing_assignments')}
        if available(db,'vacancies','status'):
            data['open_vacancies'] = count(db,'vacancies',"WHERE LOWER(status)='open'")
        if available(db,'staffing_placements','status'):
            data['active_placements'] = count(db,'staffing_placements',"WHERE status='Active'")
        return {'metrics': data, 'note': 'Null means table or required column is unavailable; values are not fabricated.'}

@router.get('/funnel')
def funnel():
    stages=['Sourced','Applied','Screening','Shortlisted','Interview','Offer','Hired']
    with database() as db:
        if not available(db,'pipeline','stage'):
            return {'stages':[], 'available':False, 'reason':'Expected pipeline(stage) table not found. Verify the existing backend schema.'}
        rows=db.execute('SELECT stage,COUNT(*) AS total FROM pipeline GROUP BY stage').fetchall()
        counts={str(row['stage']):row['total'] for row in rows}
        return {'available':True,'stages':[{'stage':s,'count':counts.get(s,0)} for s in stages],
                'other_stages':[{'stage':k,'count':v} for k,v in counts.items() if k not in stages]}

@router.get('/time-to-hire')
def time_to_hire():
    with database() as db:
        if not available(db,'pipeline','stage','created_at','updated_at'):
            return {'available':False,'reason':'Pipeline created_at/updated_at timestamps unavailable','average_days':None,'sample_size':0}
        rows=db.execute("SELECT created_at,updated_at FROM pipeline WHERE stage='Hired' AND created_at IS NOT NULL AND updated_at IS NOT NULL").fetchall()
        durations=[]
        for row in rows:
            try:
                from datetime import datetime
                start=datetime.fromisoformat(row['created_at'].replace('Z','+00:00'))
                end=datetime.fromisoformat(row['updated_at'].replace('Z','+00:00'))
                days=(end-start).total_seconds()/86400
                if days>=0: durations.append(days)
            except (ValueError,TypeError): pass
        return {'available':bool(durations),'average_days':round(sum(durations)/len(durations),1) if durations else None,
                'sample_size':len(durations),
                'caveat':'Proxy: pipeline record creation to last update for Hired entries; not a verified hire event timestamp.'}

@router.get('/recruiter-performance')
def recruiter_performance():
    # No verified owner/user attribution column in supplied PipelineEntry model.
    return {'available':False,'reason':'Recruiter ownership and event attribution are not established in the supplied API schema.', 'recruiters':[]}

@router.get('/utilization')
def utilization(start:date=Query(...),end:date=Query(...)):
    if end<start or (end-start).days>366: raise HTTPException(422,'Date range must be 0-366 days')
    with database() as db:
        if not available(db,'workforce_entries','timesheet_id','work_date','billable','regular_hours','overtime_hours') or not available(db,'workforce_timesheets','id','assignment_id','status'):
            return {'available':False,'reason':'Approved timesheet tables unavailable','assignments':[]}
        rows=db.execute('''SELECT t.assignment_id,
            SUM(e.regular_hours+e.overtime_hours) AS worked_hours,
            SUM(CASE WHEN e.billable=1 THEN e.regular_hours+e.overtime_hours ELSE 0 END) AS billable_hours
            FROM workforce_entries e JOIN workforce_timesheets t ON e.timesheet_id=t.id
            WHERE t.status='Approved' AND e.work_date BETWEEN ? AND ?
            GROUP BY t.assignment_id ORDER BY t.assignment_id''',(start.isoformat(),end.isoformat())).fetchall()
        return {'available':True,'assignments':[{'assignment_id':r['assignment_id'],
            'worked_hours':round(r['worked_hours'] or 0,2),'billable_hours':round(r['billable_hours'] or 0,2),
            'billable_share_percent':round(100*(r['billable_hours'] or 0)/r['worked_hours'],1) if r['worked_hours'] else None} for r in rows],
            'caveat':'Billable share of approved worked hours, NOT workforce utilization; available capacity is not recorded.'}

@router.get('/revenue')
def revenue():
    with database() as db:
        required=['id','currency','status','total']
        if not available(db,'billing_invoices',*required):
            return {'available':False,'reason':'Billing invoices unavailable','currencies':[]}
        groups=defaultdict(lambda:{'invoiced':Decimal('0'),'received':Decimal('0'),'outstanding':Decimal('0'),'invoice_count':0})
        paid={}
        if available(db,'billing_payments','invoice_id','amount'):
            for row in db.execute('SELECT invoice_id,amount FROM billing_payments'):
                paid[row['invoice_id']]=paid.get(row['invoice_id'],Decimal('0'))+money(row['amount'])
        for invoice in db.execute('SELECT id,currency,status,total FROM billing_invoices'):
            if invoice['status']=='Draft': continue
            group=groups[invoice['currency']];total=money(invoice['total']);received=paid.get(invoice['id'],Decimal('0'))
            group['invoiced']+=total;group['received']+=received;group['outstanding']+=max(Decimal('0'),total-received);group['invoice_count']+=1
        return {'available':True,'currencies':[{'currency':currency,**{k:str(v) if isinstance(v,Decimal) else v for k,v in values.items()}} for currency,values in sorted(groups.items())],
                'note':'Currencies are not summed together. Draft invoices are excluded.'}

@router.get('/client-profitability')
def client_profitability():
    with database() as db:
        if not available(db,'billing_invoices','client_id','currency','status','total'):
            return {'available':False,'reason':'Client invoice data unavailable','clients':[]}
        grouped=defaultdict(lambda:Decimal('0'))
        for row in db.execute("SELECT client_id,currency,total FROM billing_invoices WHERE status!='Draft'"):
            grouped[(row['client_id'],row['currency'])]+=money(row['total'])
        return {'available':True,'clients':[{'client_id':client,'currency':currency,'invoiced_revenue':str(amount),
                'profit':None,'margin_percent':None} for (client,currency),amount in sorted(grouped.items())],
                'reason':'Cost-of-service, payroll and overhead are not captured; profitability cannot be calculated.'}
