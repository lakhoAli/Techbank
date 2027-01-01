from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field, field_validator

TECH = {'core':25,'coding':30,'architecture':20,'database_api':15,'debugging':10}
ENGLISH = {'clarity':25,'listening':25,'technical_explanation':25,'professional':15,'client_simulation':10}

class CaseCreate(BaseModel):
    candidate_id: str = Field(min_length=1,max_length=128)
    consent_to_share: bool = False

class InterviewCreate(BaseModel):
    kind: Literal['technical','english']
    assessor_id: str = Field(min_length=1,max_length=128)
    scheduled_at: datetime
    @field_validator('scheduled_at')
    @classmethod
    def timezone_required(cls,v):
        if v.tzinfo is None or v.utcoffset() is None: raise ValueError('Timezone required')
        return v

class AssessmentCreate(BaseModel):
    interview_id: str
    scores: dict[str,int]
    feedback: str = Field(min_length=1,max_length=5000)

class ReadinessCreate(BaseModel):
    passed: bool
    notes: str = Field(min_length=1,max_length=3000)

class DecisionCreate(BaseModel):
    decision: Literal['VERIFIED','REJECTED','REASSESSMENT_REQUIRED','SUSPENDED']
    reason: str = Field(min_length=1,max_length=3000)

class ConsentUpdate(BaseModel):
    consent_to_share: bool

def validate_scores(kind, scores):
    limits = TECH if kind == 'technical' else ENGLISH
    if set(scores) != set(limits): raise ValueError('Score criteria do not match the assessment template')
    if any(type(scores[k]) is not int or scores[k] < 0 or scores[k] > limit for k,limit in limits.items()):
        raise ValueError('Scores must be integers within the criterion maximum')
    return sum(scores.values())
