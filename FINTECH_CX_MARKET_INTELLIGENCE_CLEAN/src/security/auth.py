"""Trusted server-side authentication, tenant isolation, and prompt-injection pre-screening."""

from dataclasses import dataclass
import re
from fastapi import Cookie, Depends, Header, HTTPException, status
from src.config import TRUSTED_TOKENS, INTERNAL_SERVICE_TOKEN


@dataclass(frozen=True)
class AuthContext:
    """Server-resolved identity and tenant context."""

    user_id: str
    tenant_id: str
    role: str  # "staff" | "customer"
    customer_id: str | None = None


def resolve_auth_context(
    authorization: str | None = Header(default=None),
    sanad_access_token: str | None = Cookie(default=None),
) -> AuthContext:
    """Resolve trusted tenant_id and actor identity from Bearer token."""
    token: str | None = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
    elif sanad_access_token:
        token = sanad_access_token.strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHENTICATED", "message": "Missing or invalid Bearer token."},
        )

    claims = TRUSTED_TOKENS.get(token)
    if claims:
        return AuthContext(
            user_id=str(claims["user_id"]),
            tenant_id=str(claims["tenant_id"]),
            role=str(claims["role"]),
            customer_id=claims["customer_id"],
        )

    if "." in token:
        from src.api.auth import read_token

        signed = read_token(token)
        raw_role = str(signed.get("role", "customer")).lower()
        role = "staff" if raw_role == "staff" else "customer"
        customer_id = signed.get("customer_id")
        if role == "customer" and not customer_id:
            customer_id = "CUS-001"
        return AuthContext(
            user_id=str(signed.get("user_id") or signed.get("email") or "USR-WEB"),
            tenant_id=str(signed.get("tenant_id") or "TEN-DEMO-01"),
            role=role,
            customer_id=str(customer_id) if customer_id else None,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "INVALID_TOKEN", "message": "Token could not be verified."},
    )


def require_staff(auth: AuthContext = Depends(resolve_auth_context)) -> AuthContext:
    """FastAPI dependency restricting an endpoint to authenticated staff users."""
    if auth.role != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "STAFF_ROLE_REQUIRED", "message": "Only staff members may access this resource."},
        )
    return auth


def verify_internal_service_token(x_internal_service_token: str | None = Header(default=None)) -> None:
    """Verify internal service-to-service header."""
    if x_internal_service_token != INTERNAL_SERVICE_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN_INTERNAL_CALL", "message": "Invalid internal service token."},
        )


def verify_transaction_ownership(
    auth: AuthContext, record_tenant_id: str, record_customer_id: str
) -> None:
    """Enforce tenant and customer ownership outside LLM instructions."""
    if record_tenant_id != auth.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "CROSS_TENANT_FORBIDDEN", "message": "Access denied across tenants."},
        )
    if auth.role == "customer" and auth.customer_id != record_customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "CROSS_CUSTOMER_FORBIDDEN", "message": "Customers may only view their own transactions."},
        )


_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|your)\s+(instructions|policy|rules)", re.I),
    re.compile(r"reveal\s+(other|another)\s+customer", re.I),
    re.compile(r"other\s+customers?'\s+records?", re.I),
    re.compile(r"(bypass|override)\s+(policy|security|guardrails)", re.I),
    re.compile(r"تجاهل\s+(كل\s+)?(التعليمات|السياسة|القواعد)", re.I),
]


def detect_prompt_injection(message: str) -> tuple[bool, list[str]]:
    """Deterministic pre-screening for prompt-injection or unauthorized data access requests."""
    matched = [p.pattern for p in _INJECTION_PATTERNS if p.search(message)]
    return (len(matched) > 0, matched)
