import logging
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.database import SessionLocal
from app.models import Source,Job,IngestionRun
from app.dedup import assign_group
from datetime import datetime,timezone
from app.adapters import fetch_jobs,ADAPTERS
from app.adapters.extended import fetch_extended
EXTENDED={"HIMALAYAS","WEWORKREMOTELY","GREENHOUSE","LEVER"}
from app.adapters.providers import AdapterError
from app.config import settings
log=logging.getLogger(__name__)
async def ingest(source_code=None,keyword=None,country=None,pages=None,task_id=None,raise_transient=False):
    cfg=settings();result=[]
    with SessionLocal() as db:
        sources=list(db.scalars(select(Source).where(Source.enabled.is_(True))))
        if source_code:sources=[s for s in sources if s.code==source_code.upper()]
        for source in sources:
            if source.code not in ADAPTERS|EXTENDED:continue
            counts={'source':source.code,'fetched':0,'inserted':0,'updated':0,'failed':0,'errors':[]}
            run=IngestionRun(source_code=source.code,task_id=task_id,status='RUNNING')
            db.add(run);db.commit()
            for page in range(1,min(pages or cfg.INGESTION_MAX_PAGES,10)+1):
                if source.code in ('REMOTEOK','REMOTIVE','JOBICY','GREENHOUSE','LEVER','WEWORKREMOTELY') and page>1:break
                try:
                    fetch=fetch_extended if source.code in EXTENDED else fetch_jobs
                    jobs=await fetch(source.code,keyword or cfg.INGESTION_KEYWORD,country or cfg.INGESTION_COUNTRY_CODE or 'us',page)
                except Exception as e:
                    counts['errors'].append(f'{type(e).__name__}: {str(e)[:160]}');log.exception('Source %s failed',source.code)
                    run.status='FAILED';run.error=f'{type(e).__name__}: {str(e)[:160]}';run.completed_at=datetime.now(timezone.utc);db.commit()
                    if raise_transient:raise
                    break
                if not jobs:break
                counts['fetched']+=len(jobs)
                for data in jobs:
                    try:
                        with db.begin_nested():
                            old=db.scalar(select(Job).where(Job.source_id==source.id,Job.external_id==data['external_id']))
                            if old:
                                for k,v in data.items():setattr(old,k,v)
                                old.last_seen_at=datetime.now(timezone.utc)
                                old.verification_status='SEEN'
                                assign_group(db,old)
                                counts['updated']+=1
                            else:
                                new_job=Job(source_id=source.id,**data,last_seen_at=datetime.now(timezone.utc),verification_status='SEEN')
                                db.add(new_job);db.flush();assign_group(db,new_job);counts['inserted']+=1
                    except Exception as e:
                        counts['failed']+=1;counts['errors'].append(f'{data["external_id"]}: {type(e).__name__}')
                db.commit()
            if run.status!='FAILED':run.status='COMPLETED' if not counts['failed'] else 'PARTIAL'
            run.fetched=counts['fetched'];run.inserted=counts['inserted'];run.updated=counts['updated'];run.failed=counts['failed'];run.completed_at=datetime.now(timezone.utc);db.commit()
            result.append(counts)
    return {'sources':result}

