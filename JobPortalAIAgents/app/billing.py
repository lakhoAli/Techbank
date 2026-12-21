"""TechBank Global billing prototype: Decimal-based invoices, payments and PDF export."""
from __future__ import annotations
import io
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from app.auth import require_recruiter
from app.config import DATA_DIR

DB_PATH = DATA_DIR / 'tracker.db'
router = APIRouter(prefix='/api/billing', tags=['Billing and Invoicing'], dependencies=[Depends(require_recruiter)])
CENT = Decimal('0.01')
def money(value): return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)
def now(): return datetime.now(timezone.utc).isoformat()

SCHEMA = '''
CREATE TABLE IF NOT EXISTS billing_rates (
 id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL,
 assignment_id INTEGER, description TEXT NOT NULL,
 rate_type TEXT NOT NULL, rate_amount TEXT NOT NULL, currency TEXT NOT NULL,
 active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS billing_invoices (
 id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL,
 invoice_number TEXT NOT NULL UNIQUE, issue_date TEXT NOT NULL, due_date TEXT NOT NULL,
 currency TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Draft',
 subtotal TEXT NOT NULL DEFAULT '0.00', tax_amount TEXT NOT NULL DEFAULT '0.00',
 total TEXT NOT NULL DEFAULT '0.00', notes TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS billing_items (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 invoice_id INTEGER NOT NULL REFERENCES billing_invoices(id) ON DELETE CASCADE,
 description TEXT NOT NULL, quantity TEXT NOT NULL, unit_price TEXT NOT NULL,
 line_total TEXT NOT NULL, source_type TEXT NOT NULL DEFAULT 'Manual', source_id INTEGER
);
CREATE TABLE IF NOT EXISTS billing_payments (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 invoice_id INTEGER NOT NULL REFERENCES billing_invoices(id),
 amount TEXT NOT NULL, paid_on TEXT NOT NULL, reference TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_billing_client ON billing_invoices(client_id);
CREATE INDEX IF NOT EXISTS idx_billing_payments_invoice ON billing_payments(invoice_id);
'''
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
    finally:db.close()

def init_billing():
    with database() as db:db.executescript(SCHEMA)

def find(db,table,id):
    item=db.execute(f'SELECT * FROM {table} WHERE id=?',(id,)).fetchone()
    if item is None:raise HTTPException(404,'Record not found')
    return dict(item)

def insert(db,table,data):
    cols=list(data)
    cur=db.execute(f'INSERT INTO {table} ({",".join(cols)}) VALUES ({",".join("?" for _ in cols)})',tuple(data.values()))
    return find(db,table,cur.lastrowid)

def lines(db,id):return [dict(r) for r in db.execute('SELECT * FROM billing_items WHERE invoice_id=? ORDER BY id',(id,))]
def payments(db,id):return [dict(r) for r in db.execute('SELECT * FROM billing_payments WHERE invoice_id=? ORDER BY id',(id,))]
def details(db,id):
    invoice=find(db,'billing_invoices',id)
    invoice['items']=lines(db,id)
    invoice['payments']=payments(db,id)
    paid=sum((money(p['amount']) for p in invoice['payments']),Decimal('0'))
    invoice['paid_amount']=str(money(paid))
    invoice['balance_due']=str(money(max(Decimal('0'),money(invoice['total'])-paid)))
    return invoice

def recalc(db,id):
    invoice=find(db,'billing_invoices',id)
    subtotal=sum((money(x['line_total']) for x in lines(db,id)),Decimal('0'))
    total=money(subtotal+money(invoice['tax_amount']))
    db.execute('UPDATE billing_invoices SET subtotal=?,total=?,updated_at=? WHERE id=?',(str(money(subtotal)),str(total),now(),id))

class Strict(BaseModel):model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class InvoiceCreate(Strict):
    client_id:int=Field(gt=0)
    invoice_number:str=Field(min_length=1,max_length=70)
    issue_date:date
    due_date:date
    currency:str=Field(default='USD',pattern=r'^[A-Z]{3}$')
    notes:str=Field(default='',max_length=3000)
    @model_validator(mode='after')
    def dates(self):
        if self.due_date<self.issue_date:raise ValueError('Due date must not precede issue date')
        return self
class LineCreate(Strict):
    description:str=Field(min_length=1,max_length=500)
    quantity:Decimal=Field(gt=0,max_digits=12,decimal_places=3)
    unit_price:Decimal=Field(ge=0,max_digits=14,decimal_places=2)
class TaxUpdate(Strict):tax_amount:Decimal=Field(ge=0,max_digits=14,decimal_places=2)
class PaymentCreate(Strict):
    amount:Decimal=Field(gt=0,max_digits=14,decimal_places=2)
    paid_on:date
    reference:str=Field(default='',max_length=200)
class RateCreate(Strict):
    client_id:int=Field(gt=0)
    assignment_id:int|None=None
    description:str=Field(min_length=1,max_length=200)
    rate_type:Literal['Hourly','Monthly','Fixed','Placement']
    rate_amount:Decimal=Field(ge=0,max_digits=14,decimal_places=2)
    currency:str=Field(default='USD',pattern=r'^[A-Z]{3}$')
class PlacementFee(Strict):
    placement_id:int=Field(gt=0)
    fee_type:Literal['Fixed','Percentage']
    value:Decimal=Field(ge=0,max_digits=14,decimal_places=2)
    salary_base:Decimal|None=Field(default=None,ge=0,max_digits=14,decimal_places=2)
class ContractBilling(Strict):
    assignment_id:int=Field(gt=0)
    start:date
    end:date
    hourly_rate:Decimal=Field(ge=0,max_digits=14,decimal_places=2)
    @model_validator(mode='after')
    def dates(self):
        if self.end<self.start:raise ValueError('Invalid date range')
        return self

@router.get('/invoices')
def list_invoices():
    with database() as db:return [details(db,r['id']) for r in db.execute('SELECT id FROM billing_invoices ORDER BY id DESC LIMIT 500')]
@router.post('/invoices',status_code=201)
def create_invoice(payload:InvoiceCreate):
    with database() as db:
        try:
            result=insert(db,'billing_invoices',{'client_id':payload.client_id,'invoice_number':payload.invoice_number,'issue_date':payload.issue_date.isoformat(),'due_date':payload.due_date.isoformat(),'currency':payload.currency,'notes':payload.notes,'created_at':now(),'updated_at':now()})
        except sqlite3.IntegrityError as exc:raise HTTPException(409,'Invoice number already exists') from exc
        return details(db,result['id'])
@router.get('/invoices/{id}')
def get_invoice(id:int):
    with database() as db:return details(db,id)
@router.post('/invoices/{id}/items',status_code=201)
def add_item(id:int,payload:LineCreate):
    with database() as db:
        invoice=find(db,'billing_invoices',id)
        if invoice['status']!='Draft':raise HTTPException(409,'Only draft invoices can be edited')
        total=money(payload.quantity*payload.unit_price)
        insert(db,'billing_items',{'invoice_id':id,'description':payload.description,'quantity':str(payload.quantity),'unit_price':str(money(payload.unit_price)),'line_total':str(total)})
        recalc(db,id)
        return details(db,id)
@router.patch('/invoices/{id}/tax')
def update_tax(id:int,payload:TaxUpdate):
    with database() as db:
        if find(db,'billing_invoices',id)['status']!='Draft':raise HTTPException(409,'Invoice is not a draft')
        db.execute('UPDATE billing_invoices SET tax_amount=? WHERE id=?',(str(money(payload.tax_amount)),id))
        recalc(db,id)
        return details(db,id)
@router.post('/invoices/{id}/issue')
def issue_invoice(id:int):
    with database() as db:
        invoice=details(db,id)
        if invoice['status']!='Draft':raise HTTPException(409,'Invoice already issued')
        if not invoice['items']:raise HTTPException(422,'Add at least one line item')
        db.execute("UPDATE billing_invoices SET status='Issued',updated_at=? WHERE id=?",(now(),id))
        return details(db,id)
@router.post('/invoices/{id}/payments',status_code=201)
def record_payment(id:int,payload:PaymentCreate):
    with database() as db:
        invoice=details(db,id)
        if invoice['status'] not in ('Issued','Partially Paid'):raise HTTPException(409,'Only issued invoices accept payments')
        if money(payload.amount)>money(invoice['balance_due']):raise HTTPException(422,'Payment exceeds balance due')
        insert(db,'billing_payments',{'invoice_id':id,'amount':str(money(payload.amount)),'paid_on':payload.paid_on.isoformat(),'reference':payload.reference,'created_at':now()})
        balance=money(invoice['balance_due'])-money(payload.amount)
        db.execute('UPDATE billing_invoices SET status=?,updated_at=? WHERE id=?',('Paid' if balance==0 else 'Partially Paid',now(),id))
        return details(db,id)
@router.get('/rates')
def list_rates():
    with database() as db:return [dict(x) for x in db.execute('SELECT * FROM billing_rates ORDER BY id DESC')]
@router.post('/rates',status_code=201)
def create_rate(payload:RateCreate):
    with database() as db:
        return insert(db,'billing_rates',{'client_id':payload.client_id,'assignment_id':payload.assignment_id,'description':payload.description,'rate_type':payload.rate_type,'rate_amount':str(money(payload.rate_amount)),'currency':payload.currency,'created_at':now()})
@router.post('/calculate/placement-fee')
def calculate_placement_fee(payload:PlacementFee):
    with database() as db:
        try:placement=db.execute('SELECT id FROM staffing_placements WHERE id=?',(payload.placement_id,)).fetchone()
        except sqlite3.OperationalError as exc:raise HTTPException(503,'Staffing module unavailable') from exc
        if not placement:raise HTTPException(404,'Placement not found')
    if payload.fee_type=='Percentage':
        if payload.salary_base is None:raise HTTPException(422,'Salary base required for percentage fees')
        if payload.value>100:raise HTTPException(422,'Percentage cannot exceed 100')
        amount=money(payload.salary_base*payload.value/100)
    else:amount=money(payload.value)
    return {'placement_id':payload.placement_id,'fee_type':payload.fee_type,'calculated_fee':str(amount)}
@router.post('/calculate/contract-billing')
def calculate_contract_billing(payload:ContractBilling):
    with database() as db:
        try:assignment=db.execute('SELECT id FROM staffing_assignments WHERE id=?',(payload.assignment_id,)).fetchone()
        except sqlite3.OperationalError as exc:raise HTTPException(503,'Staffing module unavailable') from exc
        if not assignment:raise HTTPException(404,'Assignment not found')
        try:
            result=db.execute('''SELECT COALESCE(SUM(CASE WHEN e.billable=1 THEN e.regular_hours+e.overtime_hours ELSE 0 END),0)
            FROM workforce_entries e JOIN workforce_timesheets t ON t.id=e.timesheet_id
            WHERE t.assignment_id=? AND t.status='Approved' AND e.work_date BETWEEN ? AND ?''',(payload.assignment_id,payload.start.isoformat(),payload.end.isoformat())).fetchone()
        except sqlite3.OperationalError as exc:raise HTTPException(503,'Approved timesheets unavailable') from exc
    hours=Decimal(str(result[0]))
    return {'assignment_id':payload.assignment_id,'approved_billable_hours':str(hours),'hourly_rate':str(money(payload.hourly_rate)),'amount':str(money(hours*payload.hourly_rate))}
@router.get('/reports/revenue')
def revenue_report():
    with database() as db:
        rows=[details(db,x['id']) for x in db.execute('SELECT id FROM billing_invoices')]
    return {'invoice_count':len(rows),'invoiced':str(money(sum((money(x['total']) for x in rows if x['status']!='Draft'),Decimal('0')))),
            'received':str(money(sum((money(x['paid_amount']) for x in rows),Decimal('0')))),
            'outstanding':str(money(sum((money(x['balance_due']) for x in rows if x['status']!='Draft'),Decimal('0'))))}
@router.get('/invoices/{id}/pdf')
def export_pdf(id:int):
    with database() as db:invoice=details(db,id)
    buffer=io.BytesIO();pdf=Canvas(buffer,pagesize=A4)
    width,height=A4;y=height-55
    pdf.setFont('Helvetica-Bold',18);pdf.drawString(45,y,'TechBank Global - Invoice');y-=38
    pdf.setFont('Helvetica',10)
    for line in [f"Invoice: {invoice['invoice_number']}",f"Client ID: {invoice['client_id']}",f"Issued: {invoice['issue_date']}  Due: {invoice['due_date']}",f"Status: {invoice['status']}"]:
        pdf.drawString(45,y,line);y-=19
    y-=20
    for item in invoice['items']:
        if y<110:pdf.showPage();y=height-60
        desc=item['description'].replace('\n',' ')[:70]
        pdf.drawString(45,y,desc)
        pdf.drawRightString(width-45,y,f"{item['quantity']} x {item['unit_price']} = {item['line_total']}")
        y-=20
    y-=25
    for label,value in [('Subtotal',invoice['subtotal']),('Tax',invoice['tax_amount']),('Total',invoice['total']),('Paid',invoice['paid_amount']),('Balance due',invoice['balance_due'])]:
        if y<90:pdf.showPage();y=height-60
        pdf.drawString(45,y,label);pdf.drawRightString(width-45,y,f"{invoice['currency']} {value}");y-=19
    pdf.save()
    return Response(buffer.getvalue(),media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="invoice-{id}.pdf"'})
