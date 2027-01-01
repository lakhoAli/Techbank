"""Additional documented feeds and employer-specific ATS boards."""
import hashlib,re
from datetime import datetime,timezone
from urllib.parse import quote
import httpx,feedparser
from .providers import clean,date,AdapterError
from ..config import settings

def job(external,title,company,url,description='',posted=None,remote=False):
    if not title or not url or not str(url).startswith('https://'):return None
    return {'external_id':str(external)[:255],'title':clean(title)[:255],'company_name':clean(company or 'Unknown employer')[:255], 'job_url':str(url)[:1500], 'description':clean(description), 'posted_at':date(posted), 'is_remote':remote,'work_mode':'REMOTE' if remote else None,'country_code':None,'skills':[]}

async def fetch_extended(code,keyword='developer',country='us',page=1):
    cfg=settings();code=code.upper()
    headers={'User-Agent':'GlobalJobTracker/3.0','Accept':'application/json'}
    async with httpx.AsyncClient(timeout=25,follow_redirects=False,headers=headers) as client:
        if code=='HIMALAYAS':
            headers={}
            if cfg.HIMALAYAS_API_KEY:headers['Authorization']='Bearer '+cfg.HIMALAYAS_API_KEY
            r=await client.get('https://himalayas.app/jobs/api/search',params={'q':keyword,'page':page},headers=headers);r.raise_for_status();data=r.json()
            items=data.get('jobs',[])
            return [x for raw in items if (x:=job(raw.get('guid') or raw.get('slug') or raw.get('id'),raw.get('title'),raw.get('companyName') or (raw.get('company') or {}).get('name') if isinstance(raw.get('company'),dict) else raw.get('companyName') or raw.get('company'),raw.get('applicationLink') or raw.get('url'),raw.get('description'),raw.get('pubDate'),True))]
        if code=='WEWORKREMOTELY':
            if page>1:return []
            r=await client.get('https://weworkremotely.com/categories/remote-programming-jobs.rss');r.raise_for_status()
            feed=feedparser.parse(r.content)
            result=[]
            for entry in feed.entries[:cfg.INGESTION_MAX_RESULTS]:
                title=entry.get('title','');company,title=(title.split(': ',1)+[''])[:2] if ': ' in title else ('Unknown employer',title)
                x=job(entry.get('id') or hashlib.sha256(entry.get('link','').encode()).hexdigest(),title,company,entry.get('link'),entry.get('summary',''),None,True)
                if x and keyword.lower() in (x['title']+' '+x['description']).lower():result.append(x)
            return result
        if code=='GREENHOUSE':
            if page>1:return []
            result=[]
            for token in cfg.GREENHOUSE_BOARD_TOKENS.split(','):
                token=token.strip()
                if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',token):continue
                r=await client.get(f'https://boards-api.greenhouse.io/v1/boards/{token}/jobs',params={'content':'true'});r.raise_for_status()
                for raw in r.json().get('jobs',[]):
                    x=job(f'{token}:{raw.get("id")}',raw.get('title'),raw.get('company_name') or token,raw.get('absolute_url'),raw.get('content'),raw.get('first_published'))
                    if x and keyword.lower() in (x['title']+' '+x['description']).lower():result.append(x)
            return result[:cfg.INGESTION_MAX_RESULTS]
        if code=='LEVER':
            if page>1:return []
            result=[]
            for token in cfg.LEVER_SITE_TOKENS.split(','):
                token=token.strip()
                if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',token):continue
                host='api.eu.lever.co' if cfg.LEVER_EU else 'api.lever.co'
                r=await client.get(f'https://{host}/v0/postings/{token}',params={'mode':'json'});r.raise_for_status()
                for raw in r.json():
                    x=job(f'{token}:{raw.get("id")}',raw.get('text'),token,raw.get('hostedUrl'),raw.get('descriptionPlain'),(raw.get('createdAt') or 0)/1000 if raw.get('createdAt') else None,raw.get('workplaceType')=='remote')
                    if x and keyword.lower() in (x['title']+' '+x['description']).lower():result.append(x)
            return result[:cfg.INGESTION_MAX_RESULTS]
    raise AdapterError('Unsupported extended adapter')
