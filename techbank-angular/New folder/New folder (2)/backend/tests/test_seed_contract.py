"""Offline contract tests: run with pytest without a database."""
import csv
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

def test_seed_has_500_questions():
    sql=(ROOT/'database/seed.sql').read_text()
    assert sql.count('INSERT INTO interview_questions (')==500
    assert sql.count('INSERT INTO interview_categories (')==12
    assert 'ON CONFLICT (id) DO UPDATE' in sql

def test_all_questions_have_answers_and_difficulty():
    sql=(ROOT/'database/seed.sql').read_text()
    for level in ['Beginner','Intermediate','Advanced','Expert']:
        assert level in sql
    assert 'model_answer TEXT NOT NULL' in sql

def test_phase2_endpoints_and_owner_scope():
    source=(ROOT/'backend/app/advanced.py').read_text()
    for endpoint in ['/profiles','/questions','/follow-up','/coaching','/readiness','/coaching-history']:
        assert endpoint in source
    assert 'candidate_id=:user' in source
    assert 'candidate_id=:u' in source

def test_frontend_calls_all_phase2_endpoints():
    source=(ROOT/'frontend/src/app/mock-interview/mock-interview.service.ts').read_text()
    for endpoint in ['/profiles','/questions','/follow-up','/coaching','/readiness']:
        assert endpoint in source
