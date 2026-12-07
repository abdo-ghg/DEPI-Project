"""Pydantic request schemas for the FinTech CX & Market Intelligence API."""

from pydantic import BaseModel, field_validator


def _non_empty_text(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Message cannot be empty or whitespace-only.")
    return cleaned


class TicketCreateRequest(BaseModel):
    customer_message: str
    transaction_id_hint: str | None = None

    @field_validator("customer_message")
    @classmethod
    def _validate_message(cls, v: str) -> str:
        return _non_empty_text(v)


class ReviewActionRequest(BaseModel):
    action: str  # "approve" | "edit_and_approve" | "escalate" | "reject"
    edited_reply: str | None = None
    review_note: str | None = None


class ChatMessageRequest(BaseModel):
    customer_message: str
    conversation_id: str | None = None
    transaction_id_hint: str | None = None

    @field_validator("customer_message")
    @classmethod
    def _validate_message(cls, v: str) -> str:
        return _non_empty_text(v)


class FeedbackCreateRequest(BaseModel):
    rating: int  # 1..5
    service_aspect: str = "خدمة العملاء"
    comment: str


class InstallmentSimulateRequest(BaseModel):
    total_price_egp: float
    down_payment_egp: float = 0.0
    annual_rate_percent: float = 12.0
    months: int = 12
    start_date: str = "2026-12-01"
