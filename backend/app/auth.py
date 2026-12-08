"""User accounts: registration, login and cookie sessions.

Every analysis belongs to the user who started it; other users cannot list, open,
stop or delete it (TC-11). Passwords are stored as salted scrypt hashes (standard
library, no extra dependency); the session cookie holds a random token whose SHA-256
hash is what the database stores, so a leaked database does not leak live sessions.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from . import config
from .db import Database
from .schemas import ErrorOut, LoginRequest, RegisterRequest, UserOut

COOKIE_NAME = "qg_session"
_SCRYPT_N, _SCRYPT_R, _SCRYPT_P, _SCRYPT_LEN = 2**14, 8, 1, 32

router = APIRouter(prefix="/api/auth", tags=["auth"])


# --- passwords -----------------------------------------------------------
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=_SCRYPT_LEN)
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt, digest = stored.split("$")
        expected = bytes.fromhex(digest)
        candidate = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p),
                                   dklen=len(expected))
    except ValueError:
        return False
    return scheme == "scrypt" and hmac.compare_digest(candidate, expected)


# Compared against when the username does not exist, so the response time does not reveal it.
_DUMMY_HASH = hash_password(secrets.token_hex(16))


# --- attempt limits ------------------------------------------------------
class AttemptLimiter:
    """At most `limit` events per key inside a sliding window (in memory, per process)."""

    def __init__(self, limit: int, window_s: float) -> None:
        self.limit = limit
        self.window_s = window_s
        self._events: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> list[float]:
        events = [t for t in self._events.get(key, []) if now - t < self.window_s]
        self._events[key] = events
        return events

    def blocked(self, key: str) -> bool:
        with self._lock:
            return len(self._recent(key, time.monotonic())) >= self.limit

    def record(self, key: str) -> None:
        with self._lock:
            now = time.monotonic()
            self._recent(key, now).append(now)

    def clear(self) -> None:
        with self._lock:
            self._events.clear()


login_failures = AttemptLimiter(config.MAX_LOGIN_FAILURES, config.LOGIN_WINDOW_S)
registrations = AttemptLimiter(config.MAX_REGISTRATIONS_PER_HOUR, 3600)


# --- sessions ------------------------------------------------------------
def _db(request: Request) -> Database:
    return request.app.state.db


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _start_session(request: Request, response: Response, user_id: str) -> None:
    token = secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(days=config.SESSION_DAYS)
    _db(request).create_session(_token_hash(token), user_id, expires.isoformat(timespec="seconds"))
    response.set_cookie(COOKIE_NAME, token, max_age=config.SESSION_DAYS * 86400, httponly=True, samesite="lax",
                        secure=request.url.scheme == "https", path="/")


def current_user(request: Request) -> dict:
    """Dependency: the signed-in user, or 401."""
    token = request.cookies.get(COOKIE_NAME)
    user = _db(request).get_session_user(_token_hash(token)) if token else None
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in.")
    return user


CurrentUser = Annotated[dict, Depends(current_user)]


def _user_out(user: dict) -> UserOut:
    return UserOut(username=user["username"], created_at=user["created_at"])


# --- endpoints -----------------------------------------------------------
@router.post("/register", status_code=201, response_model=UserOut,
             responses={403: {"model": ErrorOut}, 409: {"model": ErrorOut}, 429: {"model": ErrorOut}})
def register(body: RegisterRequest, request: Request, response: Response) -> UserOut:
    if not config.ALLOW_SIGNUP:
        raise HTTPException(status_code=403, detail="New accounts are not accepted at the moment.")
    ip = client_ip(request)
    if registrations.blocked(ip):
        raise HTTPException(status_code=429, detail="Too many new accounts from this address. Try again later.")
    user = _db(request).create_user(body.username, hash_password(body.password))
    if user is None:
        raise HTTPException(status_code=409, detail="This username is already taken.")
    registrations.record(ip)
    _start_session(request, response, user["id"])
    return _user_out(user)


@router.post("/login", response_model=UserOut, responses={401: {"model": ErrorOut}, 429: {"model": ErrorOut}})
def login(body: LoginRequest, request: Request, response: Response) -> UserOut:
    ip = client_ip(request)
    if login_failures.blocked(ip):
        raise HTTPException(status_code=429, detail="Too many failed sign-in attempts. Try again in a few minutes.")
    user = _db(request).get_user_by_username(body.username)
    if not verify_password(body.password, user["password_hash"] if user else _DUMMY_HASH) or user is None:
        login_failures.record(ip)
        raise HTTPException(status_code=401, detail="Wrong username or password.")
    _start_session(request, response, user["id"])
    return _user_out(user)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response) -> None:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        _db(request).delete_session(_token_hash(token))
    response.delete_cookie(COOKIE_NAME, path="/")


@router.get("/me", response_model=UserOut, responses={401: {"model": ErrorOut}})
def me(user: CurrentUser) -> UserOut:
    return _user_out(user)
