"""Opt-in sentence-transformer semantic matching with deterministic lexical fallback."""
import os
import re
from functools import lru_cache
from math import sqrt

@lru_cache(maxsize=1)
def model():
    path=os.getenv('GJT_EMBEDDING_MODEL_PATH','').strip()
    if not path:return None
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(path,local_files_only=True)

def lexical(a,b):
    tokens=lambda s:set(re.findall(r'[a-z0-9+#.]+',s.casefold()))
    x,y=tokens(a),tokens(b)
    return len(x&y)/sqrt(len(x)*len(y)) if x and y else 0.0

def similarity(a,b):
    if not a.strip() or not b.strip():return 0.0,'insufficient_text'
    encoder=model()
    if encoder is None:return round(lexical(a,b),4),'lexical_fallback'
    vectors=encoder.encode([a,b],normalize_embeddings=True)
    return round(max(0.0,min(1.0,float(vectors[0] @ vectors[1]))),4),'sentence_transformer'

def rank(job,candidates):
    required=' '.join(job.skills or [])+' '+(job.description or '')[:3000]
    output=[]
    for candidate in candidates:
        candidate_text=' '.join(candidate.skills or [])+' '+(candidate.notes or '')[:3000]
        sim,method=similarity(required,candidate_text)
        exp=1 if job.min_experience_years is None or candidate.experience_years>=job.min_experience_years else candidate.experience_years/max(job.min_experience_years,1)
        location=1 if job.country_code and candidate.country_code and job.country_code.upper()==candidate.country_code.upper() else 0
        score=round(100*(0.8*sim+0.15*exp+0.05*location))
        output.append({'candidate_id':str(candidate.id),'name':candidate.name,'score':score,'semantic_similarity':sim,'method':method,'experience_factor':round(exp,3),'country_match':bool(location)})
    return sorted(output,key=lambda r:r['score'],reverse=True)
