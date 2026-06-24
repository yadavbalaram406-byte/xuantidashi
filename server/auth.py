"""Simple password-based authentication for 选题论证大师.

Uses HMAC-signed cookies (no database, no external dependencies).
One shared password from env var AUTH_PASSWORD.
"""

import hashlib
import hmac
import logging
import os
import time
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response as StarletteResponse

logger = logging.getLogger(__name__)

AUTH_PASSWORD = os.environ.get("AUTH_PASSWORD", "xuantidashi2026")
COOKIE_NAME = "xuantidashi_session"
SESSION_TTL = 86400  # 24 hours

# ── paths exempt from auth ──────────────────────────────────────────
_AUTH_WHITELIST_PREFIX = (
    "/login.html",
    "/api/auth/login",
    "/api/auth/status",
    "/api/health",
    "/demo/",
    "/assets/",
    "/favicon.ico",
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


# ── token helpers ────────────────────────────────────────────────────

def _create_token() -> str:
    """Create a signed session token: timestamp:random:sig"""
    payload = f"{time.time():.6f}:{os.urandom(12).hex()}"
    sig = hmac.new(
        AUTH_PASSWORD.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload}:{sig}"


def verify_token(token: str) -> bool:
    """Verify token signature and expiry. Returns True if valid."""
    try:
        parts = token.split(":")
        if len(parts) != 3:
            return False
        ts_str, rand_str, sig = parts
        payload = f"{ts_str}:{rand_str}"

        expected = hmac.new(
            AUTH_PASSWORD.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(sig, expected):
            return False

        if time.time() - float(ts_str) > SESSION_TTL:
            return False

        return True
    except (ValueError, Exception):
        return False


# ── cookie helpers ───────────────────────────────────────────────────

def _set_auth_cookie(response: Response) -> None:
    """Set the session cookie on a response."""
    token = _create_token()
    expires = datetime.now(timezone.utc) + timedelta(seconds=SESSION_TTL)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # True behind nginx with SSL termination
        expires=expires,
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    """Remove the session cookie."""
    response.delete_cookie(key=COOKIE_NAME, path="/")


# ── API endpoints ────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    password: str


@router.post("/login")
async def login(body: LoginRequest):
    """Validate password and issue a session cookie."""
    if body.password != AUTH_PASSWORD:
        return JSONResponse(
            {"ok": False, "error": "密码错误"},
            status_code=401,
        )
    resp = JSONResponse({"ok": True})
    _set_auth_cookie(resp)
    return resp


@router.post("/logout")
async def logout():
    """Clear the session cookie."""
    resp = JSONResponse({"ok": True})
    _clear_auth_cookie(resp)
    return resp


@router.get("/status")
async def status(request: Request):
    """Check whether the current request has a valid session."""
    token = request.cookies.get(COOKIE_NAME, "")
    logged_in = verify_token(token) if token else False
    return {"logged_in": logged_in}


# ── middleware ────────────────────────────────────────────────────────

class AuthMiddleware(BaseHTTPMiddleware):
    """Redirect unauthenticated requests to the login page.

    Whitelisted prefixes are passed through without checking.
    All other paths require a valid session cookie.
    """

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Allow whitelisted paths
        for prefix in _AUTH_WHITELIST_PREFIX:
            if path.startswith(prefix):
                return await call_next(request)

        # Also allow exact match of root — we'll show login.html as the fallback
        # But actually root should also require auth

        # Check auth
        token = request.cookies.get(COOKIE_NAME, "")
        if token and verify_token(token):
            return await call_next(request)

        # Not authenticated — redirect to login
        redirect_url = f"/login.html?redirect={path}" if path != "/" else "/login.html"
        return RedirectResponse(url=redirect_url, status_code=302)
