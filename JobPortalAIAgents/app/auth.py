"""Authentication & role-based access control (RBAC).

* Passwords are hashed with PBKDF2-HMAC-SHA256 (240k iterations, per-user
  salt) - never stored in plain text.
* Session tokens are HMAC-SHA256 signed with a server secret (persisted in
  data/secret.key) and expire after 7 days.
* FastAPI dependencies enforce roles: candidates, recruiters and admins see
  only what they are allowed to see.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Optional

from fastapi import HTTPException, Request

from app.config import DATA_DIR
from app.models import User

logger = logging.getLogger(__name__)

TOKEN_TTL_SECONDS = 7 * 24 * 3600
PBKDF2_ITERATIONS = 240_000

_secret_cache: Optional[bytes] = None


def get_secret_key() -> bytes:
    """Load (or create) the persistent server secret used to sign tokens."""
    global _secret_cache
    if _secret_cache is None:
        key_path = DATA_DIR / "secret.key"
        if key_path.exists():
            _secret_cache = key_path.read_bytes()
        else:
            _secret_cache = secrets.token_bytes(32)
            key_path.write_bytes(_secret_cache)
    return _secret_cache


# ---------------------------------------------------------------------- #
# Password hashing
# ---------------------------------------------------------------------- #
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), PBKDF2_ITERATIONS
    ).hex()
    return f"pbkdf2${PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt, digest = stored.split("$")
        if scheme != "pbkdf2":
            return False
        computed = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), int(iterations)
        ).hex()
        return hmac.compare_digest(computed, digest)
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------- #
# Tokens
# ---------------------------------------------------------------------- #
def create_token(user_id: int) -> str:
    payload = {
        "uid": user_id,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
        "nonce": secrets.token_hex(8),
    }
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    signature = hmac.new(get_secret_key(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{signature}"


def verify_token(token: str) -> Optional[int]:
    try:
        body, signature = token.split(".")
        expected = hmac.new(get_secret_key(), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(body))
        if payload.get("exp", 0) < time.time():
            return None
        return int(payload["uid"])
    except Exception:
        return None


# ---------------------------------------------------------------------- #
# FastAPI dependencies (RBAC)
# ---------------------------------------------------------------------- #
def get_current_user(request: Request) -> Optional[User]:
    """Return the signed-in user (or None) from the Authorization header."""
    header = request.headers.get("authorization") or ""
    token = header[7:] if header.lower().startswith("bearer ") else ""
    if not token:
        return None
    user_id = verify_token(token)
    if user_id is None:
        return None
    return request.app.state.runtime.db.get_user(user_id)


def require_user(request: Request) -> User:
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in to continue.")
    if user.status == "Pending":
        raise HTTPException(
            status_code=403,
            detail="Your recruiter account is awaiting administrator approval.",
        )
    if user.status == "Disabled":
        raise HTTPException(status_code=403, detail="This account has been disabled.")
    return user


def require_role(*roles: str):
    """Dependency factory: allow only the given roles."""

    def dependency(request: Request) -> User:
        user = require_user(request)
        if user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail="You don't have permission to access this area.",
            )
        return user

    return dependency


require_candidate = require_role("candidate")
require_recruiter = require_role("recruiter", "admin")
require_admin = require_role("admin")
