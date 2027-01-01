"""Conservative exact cross-source duplicate grouping; never delete source records."""
import hashlib,re,unicodedata
from sqlalchemy import select
from .models import Job

def norm(value):
    value=unicodedata.normalize('NFKC',str(value or '')).casefold()
    return re.sub(r'[^a-z0-9]+',' ',value).strip()
def fingerprint(title,company,country):
    if not title or not company or not country:return None
    key='|'.join([norm(title),norm(company),norm(country)])
    if not all(key.split('|')):return None
    return hashlib.sha256(key.encode()).hexdigest()
def assign_group(db,job):
    fp=fingerprint(job.title,job.company_name,job.country_code)
    job.canonical_fingerprint=fp
    if not fp:
        job.duplicate_of_id=None;return
    candidate=db.scalar(select(Job).where(Job.canonical_fingerprint==fp,Job.id!=job.id,Job.source_id!=job.source_id).order_by(Job.created_at.asc()).limit(1))
    job.duplicate_of_id=(candidate.duplicate_of_id or candidate.id) if candidate else None
