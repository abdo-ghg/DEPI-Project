"""Tests for Customer AI Chat, GeminiProvider (mocked), offline fallback, and HITL delivery."""

from unittest.mock import MagicMock, patch
import pytest
import requests
from fastapi import HTTPException

from src.agents.gemini_provider import GeminiProvider
from src.agents.orchestrator import _response_handler, analyze_ticket
from src.api.app import (
    ChatMessageRequest,
    ReviewActionRequest,
    get_chat_conversation,
    get_provider_status,
    post_chat_message,
    review_response,
)
from src.config import KB_DIR
from src.db.session import SessionLocal
from src.rag.indexer import rag_store
from src.security.auth import AuthContext

CUS001_AUTH = AuthContext("USR-CUS-001", "TEN-DEMO-01", "customer", "CUS-001")
CUS002_AUTH = AuthContext("USR-CUS-002", "TEN-DEMO-01", "customer", "CUS-002")
STAFF_T1_AUTH = AuthContext("USR-STAFF-01", "TEN-DEMO-01", "staff", None)
STAFF_T2_AUTH = AuthContext("USR-STAFF-02", "TEN-DEMO-02", "staff", None)


def _mock_gemini_http(text_payload: str, status_code: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = {"candidates": [{"content": {"parts": [{"text": text_payload}]}}]}
    return resp


def test_gemini_provider_success_mocked(test_db_setup):
    """Gemini provider classifies and synthesizes a grounded draft when mocked HTTP 200 succeeds."""
    db = SessionLocal()
    try:
        rag_store.index_document("TEN-DEMO-01", "DOC-GEM-1", KB_DIR / "01_sample_company_policy.md", "md")
        provider = GeminiProvider(api_key="test-key-never-logged", model="gemini-2.5-flash")

        cls_json = '{"language": "en", "category": "payment_status", "sentiment": "negative", "priority": "medium"}'
        draft_text = "Your transaction TX-9001 is currently Pending per our policy."

        with patch("src.agents.gemini_provider.requests.post") as mock_post:
            mock_post.side_effect = [_mock_gemini_http(cls_json), _mock_gemini_http(draft_text)]
            res = analyze_ticket(
                db=db,
                auth=CUS001_AUTH,
                ticket_id="TCK-GEM-1",
                customer_message="I paid yesterday but TX-9001 says Pending.",
                transaction_id_hint="TX-9001",
                provider=provider,
            )

        assert res["ai_provider_mode"] == "gemini"
        assert res["ai_fallback_reason"] is None
        assert res["draft_reply"] == draft_text
        assert res["block_auto_reply"] is True
        assert res["requires_human_review"] is True
    finally:
        db.close()


def test_missing_api_key_falls_back_to_offline(test_db_setup, monkeypatch):
    """Missing GEMINI_API_KEY triggers clean offline fallback without crashing."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    status_info = get_provider_status()
    assert status_info["mode"] == "offline_deterministic"
    assert status_info["gemini_configured"] is False

    db = SessionLocal()
    try:
        provider = GeminiProvider(api_key="")
        res = analyze_ticket(
            db=db,
            auth=CUS001_AUTH,
            ticket_id="TCK-FALLBACK-1",
            customer_message="Calculate 6 x 1250 EGP",
            provider=provider,
        )
        assert res["ai_provider_mode"] == "offline_fallback"
        assert "GEMINI_API_KEY" in (res["ai_fallback_reason"] or "")
        assert res["calculation_result"]["exact_total_egp"] == "7500.00"
    finally:
        db.close()


@pytest.mark.parametrize(
    "side_effect",
    [
        requests.Timeout("timed out"),
        _mock_gemini_http("{}", status_code=429),
        _mock_gemini_http("{}", status_code=500),
    ],
)
def test_gemini_api_failure_and_timeout_fallback(test_db_setup, side_effect):
    """Gemini timeouts, HTTP 429 quota errors, and 500 errors fall back safely to OfflineDeterministicProvider."""
    db = SessionLocal()
    try:
        provider = GeminiProvider(api_key="test-key-never-logged")
        with patch("src.agents.gemini_provider.requests.post", side_effect=[side_effect]):
            res = analyze_ticket(
                db=db,
                auth=CUS001_AUTH,
                ticket_id="TCK-ERR-1",
                customer_message="أنا متعثر ومش قادر أدفع القسط.",
                provider=provider,
            )
        assert res["ai_provider_mode"] == "offline_fallback"
        assert res["ai_fallback_reason"]
        assert "test-key-never-logged" not in (res["ai_fallback_reason"] or "")
        assert res["workflow_state"] == "ESCALATED"
    finally:
        db.close()


def test_chat_ar_en_isolation_and_hitl_approval_flow(test_db_setup):
    """End-to-end Customer Chat: AR/EN messages, tenant/customer isolation, HITL gating, approve & reject."""
    db = SessionLocal()
    try:
        # 1. Customer CUS-001 sends English chat message -> held as PENDING_HUMAN_REVIEW
        c1 = post_chat_message(
            req=ChatMessageRequest(customer_message="My payment TX-9001 is still Pending.", transaction_id_hint="TX-9001"),
            auth=CUS001_AUTH,
            db=db,
        )
        conv_id = c1["conversation_id"]
        assert c1["customer_visible_status"] == "PENDING_HUMAN_REVIEW"
        assert c1["block_auto_reply"] is True

        # Before approval, customer MUST NOT see unapproved draft
        view_pending = get_chat_conversation(conversation_id=conv_id, auth=CUS001_AUTH, db=db)
        assert view_pending["messages"][-1]["status"] == "PENDING_HUMAN_REVIEW"
        assert "draft" in view_pending["messages"][-1]["content"].lower() or "pending" in view_pending["messages"][-1]["content"].lower()

        # 2. Cross-customer & cross-tenant conversation isolation
        with pytest.raises(HTTPException) as exc_cust:
            get_chat_conversation(conversation_id=conv_id, auth=CUS002_AUTH, db=db)
        assert exc_cust.value.status_code == 403

        with pytest.raises(HTTPException) as exc_ten:
            get_chat_conversation(conversation_id=conv_id, auth=STAFF_T2_AUTH, db=db)
        assert exc_ten.value.status_code == 403

        # 3. Staff approves response -> now visible in customer chat
        approved_text = "Verified TX-9001 is Pending; please allow bank clearing time."
        rev = review_response(
            response_id=c1["ai_response_id"],
            req=ReviewActionRequest(action="edit_and_approve", edited_reply=approved_text, review_note="Internal note: checked ledger"),
            auth=STAFF_T1_AUTH,
            db=db,
        )
        assert rev["review_status"] == "APPROVED"

        view_approved = get_chat_conversation(conversation_id=conv_id, auth=CUS001_AUTH, db=db)
        assert view_approved["messages"][-1]["status"] == "APPROVED"
        assert view_approved["messages"][-1]["content"] == approved_text
        assert "checked ledger" not in view_approved["messages"][-1]["content"]

        # 4. Arabic follow-up message (payment dispute) -> requires HITL -> rejected draft NEVER delivered
        # policy_question now auto-replies; use a payment dispute to exercise the HITL rejection path.
        c2 = post_chat_message(
            req=ChatMessageRequest(conversation_id=conv_id, customer_message="المبلغ اتخصم من حسابي لكن الدفعة لسه pending!", transaction_id_hint="TX-9001"),
            auth=CUS001_AUTH,
            db=db,
        )
        assert c2["language"] == "ar"
        assert c2["block_auto_reply"] is True, "payment dispute must require human review"
        review_response(
            response_id=c2["ai_response_id"],
            req=ReviewActionRequest(action="reject", review_note="Secret staff rejection note"),
            auth=STAFF_T1_AUTH,
            db=db,
        )
        view_rejected = get_chat_conversation(conversation_id=conv_id, auth=CUS001_AUTH, db=db)
        last_msg = view_rejected["messages"][-1]
        assert last_msg["status"] == "REJECTED_NEEDS_FOLLOWUP"
        assert "Secret staff rejection note" not in last_msg["content"]
    finally:
        db.close()


def test_provenance_validation_blocks_ungrounded_fact():
    """ResponseHandler rejects facts missing typed provenance and marks VALIDATION_FAILED."""
    out = _response_handler(
        ticket_id="TCK-PROV-1",
        language="en",
        category="payment_status",
        sentiment="neutral",
        priority="low",
        summary="Test",
        verified_facts=[{"fact_type": "transaction", "statement": "Fake TX", "provenance": {}}],
        policy_references=[],
        calculation_result=None,
        escalated=False,
        escalation_reason=None,
        missing_info=[],
        draft_reply="Draft",
        flags=[],
    )
    assert out["workflow_state"] == "VALIDATION_FAILED"
    assert out["verified_facts"] == []
    assert out["block_auto_reply"] is True
