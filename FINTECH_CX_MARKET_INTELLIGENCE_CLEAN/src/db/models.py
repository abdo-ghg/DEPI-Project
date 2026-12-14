"""SQLAlchemy relational models with mandatory tenant_id scoping (ODP-001)."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    doc_type = Column(String, nullable=False, default="company_policy")
    source_format = Column(String, nullable=False)
    indexed_chunks = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="INDEXED")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    customer_id = Column(String, nullable=False, index=True)
    amount_egp = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    transaction_date = Column(String, nullable=False)
    installment_number = Column(Integer, nullable=False)
    total_installments = Column(Integer, nullable=False)


class MarketData(Base):
    __tablename__ = "market_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(String, nullable=True, index=True)
    source_name = Column(String, nullable=False)
    product = Column(String, nullable=False)
    rate_percent = Column(Float, nullable=False)
    fee_egp = Column(Float, nullable=False)
    captured_at = Column(String, nullable=False)
    source_url = Column(String, nullable=False)
    is_live_data = Column(Boolean, nullable=False, default=False)


class Ticket(Base):
    __tablename__ = "tickets"

    ticket_id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    customer_id = Column(String, nullable=True, index=True)
    customer_message = Column(Text, nullable=False)
    transaction_id_hint = Column(String, nullable=True)
    language = Column(String, nullable=False, default="en")
    ticket_category = Column(String, nullable=False)
    sentiment = Column(String, nullable=False)
    priority = Column(String, nullable=False)
    workflow_state = Column(String, nullable=False, default="AWAITING_HUMAN_REVIEW")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AIResponse(Base):
    __tablename__ = "ai_responses"

    id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    ticket_id = Column(String, nullable=False, index=True)
    payload_json = Column(Text, nullable=False)
    review_status = Column(String, nullable=False, default="AWAITING_HUMAN_REVIEW")
    final_reply = Column(Text, nullable=True)
    reviewed_by = Column(String, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(String, nullable=False, index=True)
    actor_id = Column(String, nullable=False)
    action = Column(String, nullable=False)
    target_id = Column(String, nullable=False)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    conversation_id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    customer_id = Column(String, nullable=True, index=True)
    actor_id = Column(String, nullable=False)
    title = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(String, nullable=False, index=True)
    tenant_id = Column(String, nullable=False, index=True)
    sender_role = Column(String, nullable=False)  # "customer" | "assistant"
    content = Column(Text, nullable=False)
    ticket_id = Column(String, nullable=True, index=True)
    ai_response_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class CustomerFeedback(Base):
    __tablename__ = "customer_feedback"

    id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    customer_id = Column(String, nullable=True, index=True)
    actor_id = Column(String, nullable=False)
    rating = Column(Integer, nullable=False)  # 1..5
    service_aspect = Column(String, nullable=False, default="خدمة العملاء")
    comment = Column(Text, nullable=False)
    sentiment_label = Column(String, nullable=False, default="positive")  # positive | neutral | negative
    created_at = Column(DateTime(timezone=True), default=utcnow)


class CustomerProfile(Base):
    """Server-authoritative customer credit limit & buying power (never client-spoofable)."""

    __tablename__ = "customer_profiles"

    customer_id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    full_name = Column(String, nullable=False)
    credit_limit_egp = Column(String, nullable=False, default="25000.00")
    available_credit_limit_egp = Column(String, nullable=False, default="18000.00")
    updated_at = Column(DateTime(timezone=True), default=utcnow)


class Merchant(Base):
    __tablename__ = "merchants"

    merchant_id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    webhook_secret = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Product(Base):
    __tablename__ = "products"

    product_id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    merchant_id = Column(String, nullable=False, index=True)
    sku = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False, default="")
    category = Column(String, nullable=False, index=True)
    price_egp = Column(String, nullable=False)  # Stored as exact Decimal string e.g. "14500.00"
    stock_qty = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="ACTIVE")  # ACTIVE | OUT_OF_STOCK | DRAFT
    image_url = Column(String, nullable=False, default="")
    key_selling_points = Column(Text, nullable=False, default="")
    target_audience = Column(String, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow)


class Offer(Base):
    __tablename__ = "offers"

    offer_id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False, index=True)
    merchant_id = Column(String, nullable=False, index=True)
    product_id = Column(String, nullable=True, index=True)  # None => merchant-wide offer
    title = Column(String, nullable=False)
    offer_type = Column(String, nullable=False)  # percentage_discount | fixed_discount | zero_interest_bnpl | promo_code
    discount_value = Column(String, nullable=False, default="0.00")  # exact Decimal string
    bnpl_months = Column(Integer, nullable=True)  # e.g. 6, 12, 18
    promo_code = Column(String, nullable=True)
    starts_at = Column(DateTime(timezone=True), nullable=False)
    ends_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class CheckoutReservation(Base):
    __tablename__ = "checkout_reservations"

    reservation_id = Column(String, primary_key=True)
    token = Column(String, nullable=False, unique=True, index=True)
    tenant_id = Column(String, nullable=False, index=True)
    customer_id = Column(String, nullable=False, index=True)
    product_id = Column(String, nullable=False, index=True)
    offer_id = Column(String, nullable=True)
    plan_id = Column(String, nullable=False)
    months = Column(Integer, nullable=False)
    total_price_egp = Column(String, nullable=False)
    monthly_installment_egp = Column(String, nullable=False)
    status = Column(String, nullable=False, default="RESERVED")
    checkout_url = Column(String, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
