"""Authentication & user management routes.

* Public: candidate self-registration (instant) and recruiter registration
  (pending administrator approval), login, current-user.
* Admin only: list users, create recruiter accounts, approve/disable users.

Security: passwords are PBKDF2-hashed (never stored in plain text); tokens
are HMAC-signed and expire after 7 days.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth import (
    create_token,
    hash_password,
    require_admin,
    require_user,
    verify_password,
)
from app.models import (
    USER_ROLES,
    TokenResponse,
    User,
    UserCreate,
    UserLogin,
    UserRegister,
    UserStatusUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")


def _runtime(request: Request):
    return request.app.state.runtime


# ---------------------------------------------------------------------- #
# Public authentication
# ---------------------------------------------------------------------- #
@router.post("/auth/register", status_code=201)
async def register(request: Request, payload: UserRegister):
    """Register candidates instantly and recruiters pending approval.

    The first account becomes the administrator through protected bootstrap.
    """
    rt = _runtime(request)
    name = payload.name.strip()
    email = payload.email.strip().lower()

    if not name or not email or len(payload.password) < 8:
        raise HTTPException(
            status_code=422,
            detail="Name, email and a password of at least 8 characters are required.",
        )

    role = payload.role if payload.role in ("candidate", "recruiter") else "candidate"

    if rt.db.get_user_by_email(email):
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    is_first_user = rt.db.count_users() == 0

    #if is_first_user:
    #    role = "admin"
    #    status = "Active"
    if role == "recruiter":
        status = "Pending"
    else:
        status = "Active"

    password_hash = hash_password(payload.password)

    try:
        if role == "candidate":
            user = rt.db.register_candidate_user(
                name=name,
                email=email,
                password_hash=password_hash,
            )
        else:
            user = rt.db.create_user(
                name=name,
                email=email,
                password_hash=password_hash,
                role=role,
                status=status,
                candidate_id=None,
                bootstrap=False,
            )
    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    rt.audit.log("user_register", user_id=user.id, role=role, status=status)

    if status == "Pending":
        return {
            "registered": True,
            "status": "Pending",
            "message": (
                "Registration received! Your recruiter account is pending "
                "administrator approval - you will be able to sign in once approved."
            ),
        }

    return TokenResponse(token=create_token(user.id), user=user)

@router.post("/auth/login", response_model=TokenResponse)
async def login(request: Request, payload: UserLogin):
    rt = _runtime(request)
    user = rt.db.get_user_by_email(payload.email)
    stored_hash = rt.db.get_password_hash(user.id) if user else ""
    if user is None or not verify_password(payload.password, stored_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    if user.status == "Pending":
        raise HTTPException(
            status_code=403,
            detail="Your recruiter account is awaiting administrator approval.",
        )
    if user.status == "Disabled":
        raise HTTPException(status_code=403, detail="This account has been disabled.")
    rt.audit.log("user_login", user_id=user.id, role=user.role)
    return TokenResponse(token=create_token(user.id), user=user)


@router.get("/auth/me", response_model=User)
async def me(request: Request, user: User = Depends(require_user)):
    return user


# ---------------------------------------------------------------------- #
# Admin user management
# ---------------------------------------------------------------------- #
@router.get("/admin/users")
async def list_users(request: Request, admin: User = Depends(require_admin)):
    return {"users": _runtime(request).db.list_users()}


@router.post("/admin/users", response_model=User, status_code=201)
async def create_user(request: Request, payload: UserCreate, admin: User = Depends(require_admin)):
    """Administrator creates staff accounts (recruiters or admins)."""
    rt = _runtime(request)
    name = payload.name.strip()
    email = payload.email.strip().lower()

    if not name or not email or len(payload.password) < 8:
        raise HTTPException(
            status_code=422,
            detail="Name, email and a password of at least 8 characters are required.",
        )

    if payload.role not in USER_ROLES:
        raise HTTPException(status_code=422, detail=f"Invalid role: {payload.role}")

    if rt.db.get_user_by_email(email):
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    try:
        user = rt.db.create_user(
            name=name,
            email=email,
            password_hash=hash_password(payload.password),
            role=payload.role,
            status="Active",
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    rt.audit.log("user_create", user_id=user.id, role=user.role, by=admin.id)
    return user

@router.patch("/admin/users/{user_id}", response_model=User)
async def update_user_status(
    request: Request,
    user_id: int,
    fields: UserStatusUpdate,
    admin: User = Depends(require_admin),
):
    """Approve (Active), disable or re-pend any account."""
    rt = _runtime(request)
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot change your own status.")
    try:
        updated = rt.db.update_user_status(user_id, fields.status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if updated is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found.")
    rt.audit.log("user_status", user_id=user_id, status=fields.status, by=admin.id)
    return updated


@router.delete("/admin/users/{user_id}", status_code=204)
async def delete_user(request: Request, user_id: int, admin: User = Depends(require_admin)):
    rt = _runtime(request)
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account.")
    try:
        deleted = rt.db.delete_user(user_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found.")
    rt.audit.log("user_delete", user_id=user_id, by=admin.id)
