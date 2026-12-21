"""HTTP middleware: inbound rate limiting and a mechanical safety path guard."""

from __future__ import annotations

import time
from collections import deque
from typing import Deque, Dict

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple sliding-window rate limiter (per client IP).

    Protects the portal - and by extension the public job boards - from
    accidental hammering.
    """

    def __init__(self, app, max_requests: int = 120, window_seconds: int = 60) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = {}

    async def dispatch(self, request: Request, call_next):
        client = request.client.host if request.client else "unknown"
        now = time.time()
        bucket = self._hits.setdefault(client, deque())
        while bucket and now - bucket[0] > self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            return JSONResponse(
                {"detail": "Rate limit exceeded. Please slow down."}, status_code=429
            )
        bucket.append(now)
        return await call_next(request)


class SafetyPathGuardMiddleware(BaseHTTPMiddleware):
    """Mechanically blocks any API path that resembles a disallowed action.

    Even if future code accidentally introduced an endpoint like
    ``/api/apply`` or ``/api/submit``, this guard would refuse it - the
    safety policy is enforced by the platform, not just by convention.
    """

    BLOCKED_TOKENS = (
        "apply",
        "submit",
        "login",
        "register",
        "signup",
        "captcha",
        "impersonate",
        "authenticate",
    )
    # Paths explicitly allowed despite containing a blocked token:
    # /api/portal/apply only records an application in TechBank Global's own
    # local pipeline - it never submits anything to an external job board.
    # /api/auth/register and /api/auth/login are TechBank Global's own
    # account system (required for candidates and staff) - they never touch
    # any external site.
    ALLOWED_PATHS = {
        "/api/portal/apply",
        "/api/auth/register",
        "/api/auth/login",
    }

    async def dispatch(self, request: Request, call_next):
        path = request.url.path.lower()
        if (
            path.startswith("/api")
            and path not in self.ALLOWED_PATHS
            and any(token in path for token in self.BLOCKED_TOKENS)
        ):
            return JSONResponse(
                {
                    "detail": (
                        "Blocked by the portal safety policy: this portal never submits "
                        "applications, creates accounts or authenticates on your behalf."
                    )
                },
                status_code=403,
            )
        return await call_next(request)
