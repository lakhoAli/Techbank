"""Phase 9C: privacy-limited talent discovery and employer-specific shortlisting.
Requires Phase 9A's trusted Actor authentication adapter and screening tables.
"""
import json
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from .models import connect, transaction
from .permissions import Actor, require
from .router import db, audit

router = APIRouter(prefix='/api/marketplace', tags=['Verified Global Talent'])
MIGRATION = Path(__file__).parent/'migrations'/'002_marketplace.sql'

def migrate_marketplace(path: str):
    with connect(path) as c: c.executescript(MIGRATION.read_text(encoding='utf-8'))

def utc(): return datetime.now(timezone.utc).isoformat()
def new_id(): return str(uuid4())

class ProfileUpsert(BaseModel):
    title: str = Field(min_length=3,max_length=120)
    skills: list[str] = Field(min_length=1,max_length=30)
    experience_years: int = Field(ge=0,le=60)
    timezone: str = Field(min_length=2,max_length=60)
    availability: str = Field(min_length=2,max_length=80)
    summary: str = Field(min_length=20,max_length=1500)

class EmployerRegistration(BaseModel):
    employer_id: str = Field(min_length=1,max_length=128)
    company_name: str = Field(min_length=2,max_length=160)

class Verification(BaseModel):
    verified: bool

class ShortlistUpdate(BaseModel):
    status: str

def employer_check(c,actor):
    row=c.execute('SELECT * FROM marketplace_employers WHERE employer_id=?',(actor.id,)).fetchone()
    if not row or not row['verified']: raise HTTPException(403,'Employer account is not verified')
    return row

def visible_sql():
    return """FROM marketplace_profiles p JOIN screening_cases s ON s.id=p.case_id
      WHERE s.status='VERIFIED' AND s.consent_to_share=1
      AND NOT EXISTS (SELECT 1 FROM screening_cases newer WHERE newer.candidate_id=s.candidate_id
        AND (newer.created_at>s.created_at OR (newer.created_at=s.created_at AND newer.id>s.id)))"""

def public_profile(r):
    return {'talent_id':r['case_id'],'title':r['title'],'skills':json.loads(r['skills_json']),
            'experience_years':r['experience_years'],'timezone':r['timezone'],
            'availability':r['availability'],'summary':r['summary'],'verification':'TechBank Global Verified'}

@router.post('/employers',status_code=201)
def register_employer(body:EmployerRegistration,actor:Actor=Depends(require('admin','screening_manager'))):
    with transaction(db()) as c:
        if c.execute('SELECT 1 FROM marketplace_employers WHERE employer_id=?',(body.employer_id,)).fetchone():
            raise HTTPException(409,'Employer already registered')
        c.execute('INSERT INTO marketplace_employers(employer_id,company_name) VALUES (?,?)',(body.employer_id,body.company_name))
        return {'employer_id':body.employer_id,'company_name':body.company_name,'verified':False}

@router.patch('/employers/{employer_id}/verification')
def verify_employer(employer_id:str,body:Verification,actor:Actor=Depends(require('admin','screening_manager'))):
    with transaction(db()) as c:
        if not c.execute('SELECT 1 FROM marketplace_employers WHERE employer_id=?',(employer_id,)).fetchone(): raise HTTPException(404,'Employer not found')
        c.execute('UPDATE marketplace_employers SET verified=?,verified_by=?,verified_at=? WHERE employer_id=?',(int(body.verified),actor.id,utc(),employer_id))
        return {'employer_id':employer_id,'verified':body.verified}

@router.put('/profiles/{case_id}')
def upsert_profile(case_id:str,body:ProfileUpsert,actor:Actor=Depends(require('recruiter','admin','screening_manager'))):
    with transaction(db()) as c:
        row=c.execute('SELECT * FROM screening_cases WHERE id=?',(case_id,)).fetchone()
        if not row: raise HTTPException(404,'Screening case not found')
        if row['status']!='VERIFIED': raise HTTPException(409,'Only verified cases may have marketplace profiles')
        skills=list(dict.fromkeys(s.strip() for s in body.skills if s.strip()))
        if not skills: raise HTTPException(422,'At least one skill required')
        c.execute('''INSERT INTO marketplace_profiles VALUES (?,?,?,?,?,?,?,?)
          ON CONFLICT(case_id) DO UPDATE SET title=excluded.title,skills_json=excluded.skills_json,
          experience_years=excluded.experience_years,timezone=excluded.timezone,
          availability=excluded.availability,summary=excluded.summary,updated_at=excluded.updated_at''',
          (case_id,body.title,json.dumps(skills),body.experience_years,body.timezone,body.availability,body.summary,utc()))
        audit(c,case_id,actor.id,'MARKETPLACE_PROFILE_UPDATED')
        return {'talent_id':case_id,'saved':True,'visible_to_employers':bool(row['consent_to_share'])}

@router.get('/talent')
def search_talent(skill:str|None=Query(None,max_length=80),q:str|None=Query(None,max_length=100),
                  min_experience:int=Query(0,ge=0,le=60),limit:int=Query(20,ge=1,le=100),
                  offset:int=Query(0,ge=0,le=10000),actor:Actor=Depends(require('employer','admin','screening_manager'))):
    with connect(db()) as c:
        if 'employer' in actor.roles and not (actor.roles & {'admin','screening_manager'}): employer_check(c,actor)
        rows=c.execute('SELECT p.* '+visible_sql()+' AND p.experience_years>=? ORDER BY p.updated_at DESC LIMIT ? OFFSET ?',
                       (min_experience,10000,0)).fetchall()
        term=(q or '').casefold().strip(); skillterm=(skill or '').casefold().strip()
        result=[]
        for r in rows:
            profile=public_profile(r)
            if term and not any(term in str(profile[k]).casefold() for k in ('title','summary','skills')):continue
            if skillterm and not any(skillterm in s.casefold() for s in profile['skills']):continue
            result.append(profile)
        return {'items':result[offset:offset+limit],'total':len(result)}

@router.get('/talent/{case_id}')
def talent_detail(case_id:str,actor:Actor=Depends(require('employer','admin','screening_manager'))):
    with connect(db()) as c:
        if 'employer' in actor.roles and not (actor.roles & {'admin','screening_manager'}): employer_check(c,actor)
        r=c.execute('SELECT p.* '+visible_sql()+' AND p.case_id=?',(case_id,)).fetchone()
        if not r: raise HTTPException(404,'Talent profile unavailable')
        return public_profile(r)

@router.post('/shortlists/{case_id}',status_code=201)
def shortlist(case_id:str,actor:Actor=Depends(require('employer'))):
    with transaction(db()) as c:
        employer_check(c,actor)
        if not c.execute('SELECT p.case_id '+visible_sql()+' AND p.case_id=?',(case_id,)).fetchone():
            raise HTTPException(404,'Talent profile unavailable')
        try:
            ident=new_id(); ts=utc()
            c.execute('INSERT INTO marketplace_shortlists VALUES (?,?,?,?,?,?)',(ident,actor.id,case_id,'SHORTLISTED',ts,ts))
        except sqlite3.IntegrityError: raise HTTPException(409,'Already shortlisted')
        audit(c,case_id,actor.id,'EMPLOYER_SHORTLISTED')
        return {'id':ident,'talent_id':case_id,'status':'SHORTLISTED'}

@router.get('/shortlists')
def my_shortlists(actor:Actor=Depends(require('employer'))):
    with connect(db()) as c:
        employer_check(c,actor)
        rows=c.execute('''SELECT l.id,l.case_id,l.status,l.created_at,p.title FROM marketplace_shortlists l
          JOIN marketplace_profiles p ON p.case_id=l.case_id JOIN screening_cases s ON s.id=l.case_id
          WHERE l.employer_id=? AND s.status='VERIFIED' AND s.consent_to_share=1 ORDER BY l.created_at DESC''',(actor.id,)).fetchall()
        return [{'id':r['id'],'talent_id':r['case_id'],'status':r['status'],'created_at':r['created_at'],'title':r['title']} for r in rows]

@router.delete('/shortlists/{shortlist_id}',status_code=204)
def remove_shortlist(shortlist_id:str,actor:Actor=Depends(require('employer'))):
    with transaction(db()) as c:
        employer_check(c,actor)
        row=c.execute('SELECT * FROM marketplace_shortlists WHERE id=? AND employer_id=?',(shortlist_id,actor.id)).fetchone()
        if not row: raise HTTPException(404,'Shortlist not found')
        c.execute('DELETE FROM marketplace_shortlists WHERE id=?',(shortlist_id,))
        audit(c,row['case_id'],actor.id,'EMPLOYER_REMOVED_SHORTLIST')
