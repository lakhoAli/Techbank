"""Integration seam: replace the dependency override with verified existing auth."""
from dataclasses import dataclass
from fastapi import HTTPException, Depends

@dataclass(frozen=True)
class Actor:
    id: str
    roles: frozenset[str]

async def current_actor() -> Actor:
    # FAIL CLOSED: no trusted authentication adapter has been wired.
    raise HTTPException(503, 'Screening authentication adapter is not configured')

def require(*roles):
    async def guard(actor: Actor = Depends(current_actor)):
        if not actor.id or not (actor.roles & set(roles)):
            raise HTTPException(403, 'Insufficient screening permissions')
        return actor
    return guard
