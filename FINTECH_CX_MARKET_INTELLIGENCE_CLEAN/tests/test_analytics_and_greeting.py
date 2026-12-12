"""Tests for data preprocessing, feature engineering, and greeting auto-reply."""

from src.analytics.preprocessing import build_intelligence_payload, preprocess_transactions
from src.api.app import ChatMessageRequest, get_chat_conversation, post_chat_message
from src.db.session import SessionLocal
from src.security.auth import resolve_auth_context


def test_preprocessing_imputation_and_feature_engineering():
    raw_tx = [
        {
            "transaction_id": "TX-1",
            "customer_id": "CUS-001",
            "amount_egp": None,  # missing -> median imputed
            "status": "pending",
            "transaction_date": "2026-11-25",
            "installment_number": 3,
            "total_installments": 10,
        },
        {
            "transaction_id": "TX-1",  # duplicate -> removed
            "customer_id": "CUS-001",
            "amount_egp": 1000.0,
            "status": "pending",
            "transaction_date": "2026-11-25",
            "installment_number": 3,
            "total_installments": 10,
        },
        {
            "transaction_id": "TX-2",
            "customer_id": "CUS-002",
            "amount_egp": 1200.0,
            "status": "Successful",
            "transaction_date": None,  # missing date -> imputed
            "installment_number": 2,
            "total_installments": 8,
        },
    ]
    df, report = preprocess_transactions(raw_tx)
    assert report["raw_rows"] == 3
    assert report["cleaned_rows"] == 2
    assert report["duplicates_removed"] == 1
    assert report["missing_values_imputed"] >= 2
    assert "completion_ratio" in df.columns
    assert "remaining_balance_egp" in df.columns
    assert "amount_tier" in df.columns

    payload = build_intelligence_payload(
        raw_tx,
        [{"ticket_id": "T-1", "language": "ar", "ticket_category": None, "sentiment": "positive", "priority": "low", "workflow_state": "AWAITING_HUMAN_REVIEW"}],
        [{"source_name": "Demo", "product": "6M", "rate_percent": 18.0, "fee_egp": 100.0}],
    )
    assert payload["kpis"]["total_transactions"] == 2
    assert payload["kpis"]["satisfaction_level"] == 5.0


def test_arabic_greeting_auto_reply(test_db_setup):
    cus_auth = resolve_auth_context("Bearer token-cust-001-ten-demo-01")
    db = SessionLocal()
    try:
        res = post_chat_message(
            req=ChatMessageRequest(customer_message="اهلا"),
            auth=cus_auth,
            db=db,
        )
        assert res["customer_visible_status"] == "AUTO_APPROVED"
        assert res["block_auto_reply"] is False
        assert "أهلاً" in res["assistant_placeholder_message"] or len(res["assistant_placeholder_message"]) > 0

        conv = get_chat_conversation(conversation_id=res["conversation_id"], auth=cus_auth, db=db)
        assert conv["messages"][-1]["status"] == "AUTO_APPROVED"

        for msg in ("عامل اى", "ازيك"):
            g_res = post_chat_message(
                req=ChatMessageRequest(customer_message=msg),
                auth=cus_auth,
                db=db,
            )
            assert g_res["customer_visible_status"] == "AUTO_APPROVED"
            assert g_res["policy_references"] == []
            assert "أهلاً" in g_res["assistant_placeholder_message"]

        for msg in ("سيب", "يلنت"):
            u_res = post_chat_message(
                req=ChatMessageRequest(customer_message=msg),
                auth=cus_auth,
                db=db,
            )
            assert u_res["customer_visible_status"] == "AUTO_APPROVED"
            assert u_res["policy_references"] == []
            assert "بناءً على سياسة الشركة" not in u_res["assistant_placeholder_message"]
    finally:
        db.close()
