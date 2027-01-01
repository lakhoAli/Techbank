from sqlalchemy import select
from .database import SessionLocal
from .models import Country,Source
from .platforms import PLATFORMS
COUNTRIES={'PK':'Pakistan','AE':'United Arab Emirates','US':'United States','SA':'Saudi Arabia','CA':'Canada','GB':'United Kingdom','DE':'Germany','NL':'Netherlands','IE':'Ireland','FR':'France','SE':'Sweden','PL':'Poland'}
SOURCES={'ADZUNA':'Adzuna','JOOBLE':'Jooble','REMOTEOK':'RemoteOK','REMOTIVE':'Remotive','JOBICY':'Jobicy','ARBEITNOW':'Arbeitnow','USAJOBS':'USAJOBS','REED':'Reed','LINKEDIN':'LinkedIn','BAYT':'Bayt','GULFTALENT':'GulfTalent','EURES':'EURES','MANUAL':'Manual'}
def main():
    with SessionLocal() as db:
        for code,name in COUNTRIES.items():
            if not db.get(Country,code):db.add(Country(code=code,name=name))
        for code,(name,kind,url,region) in PLATFORMS.items():
            if not db.scalar(select(Source).where(Source.code==code)):
                db.add(Source(code=code,name=name,source_type=kind,enabled=code in {'REMOTEOK','ARBEITNOW','JOBICY','MANUAL','HIMALAYAS','WEWORKREMOTELY'}))
        db.commit()
if __name__=='__main__':main()
