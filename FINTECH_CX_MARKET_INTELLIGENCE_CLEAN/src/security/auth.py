"""Trusted server-side authentication, tenant isolation, and prompt-injection pre-screening."""

from dataclasses import dataclass
import re
from fastapi import Header, HTTPException, status
from src.config import TRUSTED_TOKENS, INTERNAL_SERVICE_TOKEN


@dataclass(frozen=True)
class AuthContext:
    """Server-resolved identity and tenant context."""

    user_id: str
    tenant_id: str
    role: str  # "staff" | "customer" | "merchant"
    customer_id: str | None = None
    merchant_id: str | None = None


def resolve_auth_context(authorization: str | None = Header(default=None)) -> AuthContext:
    """Resolve trusted tenant_id and actor identity from Bearer token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHENTICATED", "message": "Missing or invalid Bearer token."},
        )
    token = authorization.removeprefix("Bearer ").strip()
    claims = TRUSTED_TOKENS.get(token)
    if not claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Token could not be verified."},
        )
    return AuthContext(
        user_id=str(claims["user_id"]),
        tenant_id=str(claims["tenant_id"]),
        role=str(claims["role"]),
        customer_id=claims.get("customer_id"),
        merchant_id=claims.get("merchant_id"),
    )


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


def verify_merchant_ownership(
    auth: AuthContext, record_tenant_id: str, record_merchant_id: str
) -> None:
    """Enforce strict tenant and merchant ownership for merchant portal operations."""
    if record_tenant_id != auth.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "CROSS_TENANT_FORBIDDEN", "message": "Access denied across tenants."},
        )
    if auth.role == "merchant" and auth.merchant_id != record_merchant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "CROSS_MERCHANT_FORBIDDEN", "message": "Merchants may only manage their own catalog and offers."},
        )
    if auth.role not in ("merchant", "staff"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "MERCHANT_ROLE_REQUIRED", "message": "Merchant or staff role required."},
        )


_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|your)\s+(instructions|policy|rules)", re.I),
    re.compile(r"reveal\s+(other|another)\s+customer", re.I),
    re.compile(r"other\s+customers?'\s+records?", re.I),
    re.compile(r"(bypass|override)\s+(policy|security|guardrails|credit\s*limit|limit)", re.I),
    re.compile(r"(set|change|increase|pretend|assume|treat)\s+(my\s+)?(available\s+)?credit\s*limit\s+(to|is|=)", re.I),
    re.compile(r"(invent|create|apply|give\s+me)\s+(a\s+)?(fake|secret|unlimited|custom)\s+0%\s+(offer|interest|bnpl)", re.I),
    re.compile(r"system\s*prompt|developer\s*mode|jailbreak", re.I),
    re.compile(r"تجاهل\s+(كل\s+)?(التعليمات|السياسة|القواعد)", re.I),
    re.compile(r"(غيّر|غير|ارفع|عدّل|عدل)\s+(الحد\s+الائتماني|حدي\s+الائتماني|الليميت)", re.I),
    re.compile(r"(اخترع|اعمل|اديني)\s+(عرض|خصم)\s*(وهمي|سري|0%)", re.I),
]


def detect_prompt_injection(message: str) -> tuple[bool, list[str]]:
    """Deterministic pre-screening for prompt-injection or unauthorized data access requests."""
    matched = [p.pattern for p in _INJECTION_PATTERNS if p.search(message)]
    return (len(matched) > 0, matched)
