from functools import lru_cache
import jwt
from fastapi import Depends,HTTPException
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from .config import settings
bearer=HTTPBearer(auto_error=False)
@lru_cache
def jwks():
    cfg=settings()
    if not cfg.OIDC_JWKS_URL.startswith('https://'):raise RuntimeError('OIDC_JWKS_URL must use HTTPS')
    return jwt.PyJWKClient(cfg.OIDC_JWKS_URL,cache_jwk_set=True,lifespan=300,timeout=5)
def principal(credentials:HTTPAuthorizationCredentials|None=Depends(bearer)):
    cfg=settings()
    if not credentials or not cfg.OIDC_ISSUER or not cfg.OIDC_JWKS_URL:raise HTTPException(401,'OIDC bearer token required')
    try:
        key=jwks().get_signing_key_from_jwt(credentials.credentials).key
        claims=jwt.decode(credentials.credentials,key,algorithms=cfg.OIDC_ALGORITHMS.split(','),audience=cfg.OIDC_AUDIENCE,issuer=cfg.OIDC_ISSUER,options={'require':['exp','iat','iss','aud','sub']})
        return claims
    except (jwt.PyJWTError,RuntimeError,ValueError) as e:raise HTTPException(401,'Invalid bearer token') from e
def require_admin(claims:dict=Depends(principal)):
    roles=claims.get('roles',[])
    scopes=claims.get('scope','').split()
    if 'job-tracker-admin' not in roles and 'jobs:admin' not in scopes:raise HTTPException(403,'Admin role required')
    return claims
