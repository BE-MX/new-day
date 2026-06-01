from datetime import UTC, datetime, timedelta
import base64
import hashlib
import hmac

from fastapi import Cookie, Header, HTTPException, Response
from pydantic import BaseModel

from .config import get_settings


COOKIE_NAME = "newday_session"


class LoginRequest(BaseModel):
    username: str
    password: str


def _sign(payload: str) -> str:
    settings = get_settings()
    return hmac.new(settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def _encode(value: str) -> str:
    return base64.urlsafe_b64encode(value.encode("utf-8")).decode("ascii").rstrip("=")


def _decode(value: str) -> str:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}").decode("utf-8")


def create_session(username: str) -> str:
    expires_at = int((datetime.now(UTC) + timedelta(days=14)).timestamp())
    payload = _encode(f"{username}:{expires_at}")
    return f"{payload}.{_sign(payload)}"


def verify_session(token: str | None) -> str | None:
    if not token or "." not in token:
        return None
    payload, signature = token.rsplit(".", 1)
    if not hmac.compare_digest(signature, _sign(payload)):
        return None
    try:
        username, expires_raw = _decode(payload).rsplit(":", 1)
        if int(expires_raw) < int(datetime.now(UTC).timestamp()):
            return None
        return username
    except (ValueError, UnicodeDecodeError):
        return None


def set_session_cookie(response: Response, username: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=create_session(username),
        httponly=True,
        samesite="lax",
        max_age=14 * 24 * 60 * 60,
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME)


def require_actor(
    authorization: str | None = Header(default=None),
    session: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> dict:
    settings = get_settings()
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        if hmac.compare_digest(token, settings.agent_token):
            return {"type": "agent", "name": "agent"}

    username = verify_session(session)
    if username:
        return {"type": "owner", "name": username}

    raise HTTPException(status_code=401, detail="请先登录")


def optional_actor(
    authorization: str | None = Header(default=None),
    session: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> dict | None:
    try:
        return require_actor(authorization=authorization, session=session)
    except HTTPException:
        return None
