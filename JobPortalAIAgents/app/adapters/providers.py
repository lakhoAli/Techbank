"""HTTP API adapters. No unauthorized HTML scraping; providers may require agreements."""
import hashlib,re,html
from datetime import datetime,timezone
from urllib.parse import urlencode
import httpx
from ..config import settings
class AdapterError(Exception):pass
ADAPTERS={'REMOTEOK','ARBEITNOW','REMOTIVE','JOBICY','ADZUNA','JOOBLE','USAJOBS','REED'}
def clean(value):return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',html.unescape(str(value or '')))).strip()
def date(value):
    if not value:return None
    try:
        if isinstance(value,(int,float)):return datetime.fromtimestamp(value,tz=timezone.utc)
        return datetime.fromisoformat(str(value).replace('Z','+00:00')).replace(tzinfo=timezone.utc) if datetime.fromisoformat(str(value).replace('Z','+00:00')).tzinfo is None else datetime.fromisoformat(str(value).replace('Z','+00:00'))
    except (ValueError,TypeError,OverflowError):return None
def normalized(code,raw):
    fields={
      'REMOTEOK':('position','company','url','id','description','date'),
      'ARBEITNOW':('title','company_name','url','slug','description','created_at'),
      'REMOTIVE':('title','company_name','url','id','description','publication_date'),
      'JOBICY':('jobTitle','companyName','url','id','jobDescription','pubDate'),
      'ADZUNA':('title','company','redirect_url','id','description','created'),
      'JOOBLE':('title','company','link','id','snippet','updated'),
      'USAJOBS':('PositionTitle','OrganizationName','PositionURI','PositionID','QualificationSummary','PublicationStartDate'),
      'REED':('jobTitle','employerName','jobUrl','jobId','jobDescription','date'),
    }
    t,c,u,i,d,p=fields[code]
    company=raw.get(c)
    if isinstance(company,dict):company=company.get('display_name')
    title=clean(raw.get(t));company=clean(company) or 'Unknown employer';url=raw.get(u)
    if not title or not url or not str(url).startswith(('https://','http://')):return None
    external=str(raw.get(i) or hashlib.sha256(str(url).encode()).hexdigest())
    country=None
    if code=='ADZUNA':country=(raw.get('location') or {}).get('area',[])
    return dict(external_id=external[:255],title=title[:255],company_name=company[:255],job_url=str(url)[:1500],description=clean(raw.get(d)),posted_at=date(raw.get(p)),is_remote=code in ('REMOTEOK','REMOTIVE','JOBICY'),work_mode='REMOTE' if code in ('REMOTEOK','REMOTIVE','JOBICY') else None,country_code=None,skills=[])
async def fetch_jobs(code,keyword='developer',country='us',page=1):
    cfg=settings();code=code.upper()
    if code not in ADAPTERS:raise AdapterError('Unknown adapter')
    if code=='REMOTIVE' and not cfg.ALLOW_REMOTIVE:raise AdapterError('Remotive permission not enabled')
    headers={'Accept':'application/json','User-Agent':'GlobalJobTracker/2.0 (contact your administrator)'};auth=None
    if code=='REMOTEOK':url='https://remoteok.com/api';params={}
    elif code=='ARBEITNOW':url='https://www.arbeitnow.com/api/job-board-api';params={'page':page}
    elif code=='REMOTIVE':url='https://remotive.com/api/remote-jobs';params={'search':keyword,'limit':cfg.INGESTION_MAX_RESULTS}
    elif code=='JOBICY':url='https://jobicy.com/api/v2/remote-jobs';params={'count':min(50,cfg.INGESTION_MAX_RESULTS),'tag':keyword}
    elif code=='ADZUNA':
        if not cfg.ADZUNA_APP_ID or not cfg.ADZUNA_APP_KEY:raise AdapterError('Adzuna credentials missing')
        url=f'https://api.adzuna.com/v1/api/jobs/{country.lower()}/search/{page}';params={'app_id':cfg.ADZUNA_APP_ID,'app_key':cfg.ADZUNA_APP_KEY,'results_per_page':min(cfg.INGESTION_MAX_RESULTS,50),'what':keyword}
    elif code=='JOOBLE':
        if not cfg.JOOBLE_API_KEY:raise AdapterError('Jooble key missing')
        url='https://jooble.org/api/'+cfg.JOOBLE_API_KEY;params=None
    elif code=='USAJOBS':
        if not cfg.USAJOBS_API_KEY or not cfg.USAJOBS_USER_AGENT:raise AdapterError('USAJOBS credentials missing')
        url='https://data.usajobs.gov/api/search';params={'Keyword':keyword,'Page':page,'ResultsPerPage':min(100,cfg.INGESTION_MAX_RESULTS)};headers.update({'Authorization-Key':cfg.USAJOBS_API_KEY,'User-Agent':cfg.USAJOBS_USER_AGENT})
    else:
        if not cfg.REED_API_KEY:raise AdapterError('Reed key missing')
        url='https://www.reed.co.uk/api/1.0/search';params={'keywords':keyword,'resultsToTake':min(100,cfg.INGESTION_MAX_RESULTS),'resultsToSkip':(page-1)*min(100,cfg.INGESTION_MAX_RESULTS)};auth=(cfg.REED_API_KEY,'')
    async with httpx.AsyncClient(timeout=25,follow_redirects=False) as client:
        if code=='JOOBLE':r=await client.post(url,json={'keywords':keyword,'page':page},headers=headers)
        else:r=await client.get(url,params=params,headers=headers,auth=auth)
        r.raise_for_status();data=r.json()
    if code in ('REMOTEOK',):items=data if isinstance(data,list) else []
    elif code=='ARBEITNOW':items=data.get('data',[])
    elif code=='REMOTIVE':items=data.get('jobs',[])
    elif code=='JOBICY':items=data.get('jobs',[])
    elif code=='ADZUNA':items=data.get('results',[])
    elif code=='JOOBLE':items=data.get('jobs',[])
    elif code=='USAJOBS':items=[dict(x.get('MatchedObjectDescriptor',{})) for x in data.get('SearchResult',{}).get('SearchResultItems',[])]
    else:items=data.get('results',[])
    if not isinstance(items,list):raise AdapterError('Unexpected response format')
    result=[]
    for raw in items[:cfg.INGESTION_MAX_RESULTS]:
        if not isinstance(raw,dict):continue
        job=normalized(code,raw)
        if job and (not keyword or keyword.lower() in (job['title']+' '+job['description']).lower()):result.append(job)
    return result
