from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel,ConfigDict,Field,HttpUrl,model_validator
class JobInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    source_id:UUID
    external_id:str=Field(min_length=1,max_length=255)
    title:str=Field(min_length=2,max_length=255)
    company_name:str=Field(min_length=1,max_length=255)
    description:str|None=None
    job_url:HttpUrl
    country_code:str|None=Field(default=None,min_length=2,max_length=2)
    location_id:UUID|None=None
    job_type:str|None=None
    work_mode:str|None=None
    experience_level:str|None=None
    min_experience_years:int|None=Field(default=None,ge=0)
    max_experience_years:int|None=Field(default=None,ge=0)
    min_salary:Decimal|None=Field(default=None,ge=0)
    max_salary:Decimal|None=Field(default=None,ge=0)
    salary_currency:str|None=Field(default=None,min_length=3,max_length=3)
    skills:list[str]=Field(default_factory=list)
    visa_sponsorship:bool|None=None
    is_remote:bool=False
    posted_at:datetime|None=None
    @model_validator(mode='after')
    def ranges(self):
        for a,b in [('min_salary','max_salary'),('min_experience_years','max_experience_years')]:
            if getattr(self,a) is not None and getattr(self,b) is not None and getattr(self,a)>getattr(self,b):raise ValueError(f'{a} exceeds {b}')
        return self
class JobOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:UUID
    source_id:UUID
    external_id:str
    title:str
    company_name:str
    description:str|None
    job_url:str
    country_code:str|None
    location_id:UUID|None
    job_type:str|None
    work_mode:str|None
    experience_level:str|None
    min_experience_years:int|None
    max_experience_years:int|None
    min_salary:Decimal|None
    max_salary:Decimal|None
    salary_currency:str|None
    skills:list[str]
    visa_sponsorship:bool|None
    is_remote:bool
    posted_at:datetime|None
    status:str
    created_at:datetime
class SourceIn(BaseModel):
    code:str=Field(min_length=2,max_length=50)
    name:str=Field(min_length=2,max_length=100)
    source_type:str='API'
    enabled:bool=True
class SourceOut(SourceIn):
    model_config=ConfigDict(from_attributes=True)
    id:UUID
class ApplicationIn(BaseModel):
    job_id:UUID
    notes:str|None=None
class ApplicationPatch(BaseModel):
    status:str|None=None
    notes:str|None=None
    follow_up_at:datetime|None=None
class ApplicationOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:UUID
    job_id:UUID
    user_sub:str
    candidate_email:str|None
    status:str
    notes:str|None
    follow_up_at:datetime|None
