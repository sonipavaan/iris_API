"""
Login sets a session cookie the browser sends automatically on
subsequent requests — this is what lets the website "remember" who's
logged in without the user re-entering a password on every click.
"""

from fastapi import APIRouter, Response, Depends, HTTPException
from app.core.models import LoginRequest, LoginResponse, MeResponse
from app.auth.users import verify_password, create_session, usage_count
from app.auth.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest, response: Response):
    user = verify_password(req.username, req.password)
    if not user:
        raise HTTPException(401, "Invalid username or password.")

    token = create_session(user["id"])
    response.set_cookie("session_token", token, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 7)

    return LoginResponse(username=user["username"], role=user["role"], api_key=user["api_key"])


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("session_token")
    return {"message": "Logged out."}


@router.get("/me", response_model=MeResponse)
def me(user: dict = Depends(get_current_user)):
    return MeResponse(
        username=user["username"],
        role=user["role"],
        api_key=user["api_key"],
        robot_access=user["robot_access"],
        usage_count=usage_count(user["id"]),
    )
