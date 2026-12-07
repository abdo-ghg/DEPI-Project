"""Authentication router (/api/auth/login) and signed token helpers for browser clients."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from src.config import DEMO_MODE

router = APIRouter(prefix="/api/auth", tags=["auth"])

TOKEN_TTL_SECONDS = int(os.getenv("SANAD_TOKEN_TTL_SECONDS", str(60 * 60 * 12)))
COOKIE_NAME = "sanad_access_token"

_FALLBACK_USERS: dict[str, dict[str, str | None]] = {
    "hana@nuqta.example": {
        "password": "changeme-staff",
        "role": "staff",
        "name": "Hana Sabry",
        "user_id": "USR-STAFF-01",
        "tenant_id": "TEN-DEMO-01",
        "customer_id": None,
    },
    "aya@nuqta.example": {
        "password": "changeme-client",
        "role": "client",
        "name": "Aya Mostafa",
        "user_id": "USR-CUS-001",
        "tenant_id": "TEN-DEMO-01",
        "customer_id": "CUS-001",
    },
    "staff": {
        "password": "admin",
        "role": "staff",
        "name": "Hana Sabry",
        "user_id": "USR-STAFF-01",
        "tenant_id": "TEN-DEMO-01",
        "customer_id": None,
    },
    "client": {
        "password": "123",
        "role": "client",
        "name": "Aya Mostafa",
        "user_id": "USR-CUS-001",
        "tenant_id": "TEN-DEMO-01",
        "customer_id": "CUS-001",
    },
}


def _users() -> dict[str, dict]:
    raw = os.getenv("SANAD_USERS")
    if not raw:
        if DEMO_MODE:
            return _FALLBACK_USERS
        raise RuntimeError("SANAD_USERS must be configured when SANAD_DEMO_MODE is disabled.")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"SANAD_USERS is not valid JSON: {exc}") from exc
    return {email.lower().strip(): user for email, user in parsed.items()}


def _secret() -> bytes:
    secret = os.getenv("SANAD_AUTH_SECRET")
    if not secret:
        if DEMO_MODE:
            secret = "dev-only-insecure-secret-change-me"
        else:
            raise RuntimeError("SANAD_AUTH_SECRET must be set when SANAD_DEMO_MODE is disabled.")
    return secret.encode()


def _is_truthy(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=TOKEN_TTL_SECONDS,
        httponly=True,
        secure=_is_truthy(os.getenv("SANAD_COOKIE_SECURE")),
        samesite=os.getenv("SANAD_COOKIE_SAMESITE", "lax"),
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        samesite=os.getenv("SANAD_COOKIE_SAMESITE", "lax"),
    )


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def issue_token(
    email: str,
    role: str,
    *,
    user_id: str | None = None,
    tenant_id: str = "TEN-DEMO-01",
    customer_id: str | None = None,
) -> str:
    """Issue a signed HMAC-SHA256 token encoding verified identity and tenant claims."""
    claims = {
        "email": email,
        "role": role,
        "user_id": user_id or ("USR-STAFF-01" if role == "staff" else "USR-CUS-001"),
        "tenant_id": tenant_id,
        "customer_id": customer_id,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    payload = json.dumps(claims, separators=(",", ":"), sort_keys=True).encode()
    body = _b64(payload)
    sig = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def read_token(token: str) -> dict:
    """Verify a signed token. Raises HTTPException(401) when missing, forged, or expired."""
    try:
        body, sig = token.split(".", 1)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Malformed token") from exc

    expected = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, expected):
        raise HTTPException(status_code=401, detail="Invalid token")

    try:
        data = json.loads(_unb64(body).decode())
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(status_code=401, detail="Malformed token") from exc

    exp = int(data.get("exp", 0))
    if exp < int(time.time()):
        raise HTTPException(status_code=401, detail="Token expired")

    return data


class LoginRequest(BaseModel):
    email: str
    password: str
    role: str | None = None


class LoginUser(BaseModel):
    email: str
    role: str
    name: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: LoginUser


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, response: Response) -> LoginResponse:
    email = payload.email.strip().lower()
    user = _users().get(email)

    if not user or not hmac.compare_digest(str(user.get("password", "")), payload.password):
        raise HTTPException(status_code=401, detail="Wrong email or password")

    raw_role = str(user.get("role", "client")).lower()
    ui_role = "staff" if raw_role == "staff" else "client"
    if payload.role:
        req_role = "staff" if payload.role.lower() == "staff" else "client"
        if req_role != ui_role:
            raise HTTPException(
                status_code=403,
                detail=f"This account signs in as {ui_role}, not {payload.role}",
            )

    tenant_id = str(user.get("tenant_id") or "TEN-DEMO-01")
    user_id = str(user.get("user_id") or ("USR-STAFF-01" if ui_role == "staff" else "USR-CUS-001"))
    customer_id = user.get("customer_id")
    if ui_role == "client" and not customer_id:
        customer_id = "CUS-001"

    token = issue_token(
        email,
        ui_role,
        user_id=user_id,
        tenant_id=tenant_id,
        customer_id=str(customer_id) if customer_id else None,
    )
    _set_auth_cookie(response, token)
    return LoginResponse(
        access_token=token,
        user=LoginUser(email=email, role=ui_role, name=str(user.get("name") or email)),
    )


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    _clear_auth_cookie(response)
    return {"status": "ok"}
