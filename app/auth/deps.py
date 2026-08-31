"""
FastAPI dependencies for auth.

Two ways to prove who you are, checked in this order:
  1. Session cookie — set automatically after /auth/login. Used by the
     website (browser).
  2. X-API-Key header — a user's personal API key, shown on their
     dashboard. Used by programs with no browser, e.g. the IRIS voice
     assistant calling this API directly.

Every route that depends on get_current_user or require_admin accepts
EITHER method — the route code itself never needs to know or care
which one was used. Permissions, robot access, and usage logging all
work the same regardless of how the caller identified themselves.
"""

from fastapi import Cookie, Header, HTTPException, status
from app.auth.users import get_user_by_session, get_user_by_api_key


async def get_current_user(
    session_token: str | None = Cookie(default=None),
    x_api_key: str | None = Header(default=None),
) -> dict:
    # Try the session cookie first (the common case for the website).
    if session_token:
        user = get_user_by_session(session_token)
        if user:
            return user
        # A cookie was sent but it's invalid/expired — fall through and
        # try the API key too, in case both happen to be present.

    # Try the API key (the common case for external programs).
    if x_api_key:
        user = get_user_by_api_key(x_api_key)
        if user:
            return user
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key.")

    raise HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Not logged in. Log in via the website, or send your API key as the 'X-API-Key' header.",
    )


async def require_admin(
    session_token: str | None = Cookie(default=None),
    x_api_key: str | None = Header(default=None),
) -> dict:
    user = await get_current_user(session_token, x_api_key)
    if user["role"] != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required.")
    return user
