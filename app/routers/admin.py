"""
Admin-only. Every endpoint here requires require_admin — a regular
user hitting these gets a 403, not a 401, so it's clear it's a
permissions issue, not a login issue.
"""

from fastapi import APIRouter, Depends, HTTPException
from app.core.models import CreateUserRequest, LoginResponse
from app.auth.deps import require_admin
from app.auth.users import create_user, list_users, set_user_active, usage_count

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.post("/users", response_model=LoginResponse)
def create_new_user(req: CreateUserRequest):
    try:
        user = create_user(req.username, req.password, req.role, req.robot_access)
    except Exception as e:
        raise HTTPException(400, f"Could not create user (username may already exist): {e}")
    return LoginResponse(username=user["username"], role=user["role"], api_key=user["api_key"])


@router.get("/users")
def get_all_users():
    users = list_users()
    for u in users:
        u["usage_count"] = usage_count(u["id"])
        u["active"] = bool(u["active"])
    return {"users": users}


@router.post("/users/{user_id}/revoke")
def revoke_user(user_id: int):
    set_user_active(user_id, False)
    return {"message": f"User {user_id} revoked."}


@router.post("/users/{user_id}/restore")
def restore_user(user_id: int):
    set_user_active(user_id, True)
    return {"message": f"User {user_id} restored."}
