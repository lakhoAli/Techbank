"""Platform catalog. SEARCH_LINK entries deliberately do not scrape sites."""
from urllib.parse import urlencode
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field

# URL templates use the provider's public landing/search page, never undocumented APIs.
PLATFORMS={
 'LINKEDIN':('LinkedIn Jobs','SEARCH_LINK','https://www.linkedin.com/jobs/search/','global'),
 'INDEED':('Indeed','SEARCH_LINK','https://www.indeed.com/jobs','global'),
 'GLASSDOOR':('Glassdoor','SEARCH_LINK','https://www.glassdoor.com/Job/index.htm','global'),
 'BAYT':('Bayt','SEARCH_LINK','https://www.bayt.com/en/jobs/','middle-east'),
 'GULFTALENT':('GulfTalent','SEARCH_LINK','https://www.gulftalent.com/jobs','middle-east'),
 'NAUKRIGULF':('NaukriGulf','SEARCH_LINK','https://www.naukrigulf.com/','middle-east'),
 'DICE':('Dice','SEARCH_LINK','https://www.dice.com/jobs','us'),
 'WELLFOUND':('Wellfound','SEARCH_LINK','https://wellfound.com/jobs','global'),
 'WORKINGNOMADS':('Working Nomads','SEARCH_LINK','https://www.workingnomads.com/jobs','remote'),
 'REMOTECO':('Remote.co','SEARCH_LINK','https://remote.co/remote-jobs/','remote'),
 'ROZEE':('Rozee.pk','SEARCH_LINK','https://www.rozee.pk/','pakistan'),
 'MUSTAKBIL':('Mustakbil','SEARCH_LINK','https://www.mustakbil.com/jobs/pakistan','pakistan'),
 'BRIGHTSPYRE':('BrightSpyre','SEARCH_LINK','https://www.brightspyre.com/','pakistan'),
 'EURES':('EURES','SEARCH_LINK','https://eures.europa.eu/','europe'),
 'STEPSTONE':('StepStone','SEARCH_LINK','https://www.stepstone.de/','germany'),
 'XING':('XING Jobs','SEARCH_LINK','https://www.xing.com/jobs','germany'),
 'JOBBANKCANADA':('Job Bank Canada','SEARCH_LINK','https://www.jobbank.gc.ca/jobsearch/jobsearch','canada'),
 'SEEK':('SEEK','SEARCH_LINK','https://www.seek.com.au/','australia'),
 'HIMALAYAS':('Himalayas','API','https://himalayas.app/jobs','remote'),
 'WEWORKREMOTELY':('We Work Remotely','RSS','https://weworkremotely.com/remote-jobs','remote'),
 'GREENHOUSE':('Greenhouse','ATS','https://job-boards.greenhouse.io/','global'),
 'LEVER':('Lever','ATS','https://jobs.lever.co/','global'),
 'REMOTEOK':('RemoteOK','API','https://remoteok.com/','remote'),
 'REMOTIVE':('Remotive','API','https://remotive.com/','remote'),
 'JOBICY':('Jobicy','API','https://jobicy.com/','remote'),
 'ARBEITNOW':('Arbeitnow','API','https://www.arbeitnow.com/','europe'),
 'ADZUNA':('Adzuna','API','https://www.adzuna.com/','global'),
 'JOOBLE':('Jooble','API','https://jooble.org/','global'),
 'USAJOBS':('USAJOBS','API','https://www.usajobs.gov/','us'),
 'REED':('Reed','API','https://www.reed.co.uk/','uk'),
 'MANUAL':('Manual','MANUAL','','global')
}
router=APIRouter(prefix='/api/platforms',tags=['Job Platforms'])
@router.get('')
def list_platforms():
 return [{'code':code,'name':name,'integration_type':kind,'homepage':url,'region':region,'automated':kind in ('API','RSS','ATS')} for code,(name,kind,url,region) in PLATFORMS.items()]
@router.get('/{code}/search-link')
def search_link(code:str,keyword:str='Java Developer',location:str='Pakistan'):
 code=code.upper()
 if code not in PLATFORMS:raise HTTPException(404,'Unknown platform')
 name,kind,url,region=PLATFORMS[code]
 if kind!='SEARCH_LINK':raise HTTPException(400,'Use ingestion for this platform')
 # Known URL query forms only; other portals open their own search interface.
 if code=='LINKEDIN':url+='?'+urlencode({'keywords':keyword,'location':location,'f_TPR':'r604800'})
 elif code=='INDEED':url+='?'+urlencode({'q':keyword,'l':location})
 elif code=='DICE':url+='?'+urlencode({'q':keyword,'location':location})
 elif code=='JOBBANKCANADA':url+='?'+urlencode({'searchstring':keyword})
 return {'source':code,'url':url,'keyword':keyword,'location':location,'note':'Search link only. If filters are not encoded, enter them on the destination site.'}
