"""Tests for ChromaDB Hybrid RAG, Customer Feedback Analytics, Installment Plans Preprocessing & Schedule Simulator, and Smart Policy Auto-Reply."""

from fastapi import HTTPException
import pytest

from src.analytics.preprocessing import generate_installment_schedule, preprocess_installment_plans
from src.api.app import (
    FeedbackCreateRequest,
    InstallmentSimulateRequest,
    ChatMessageRequest,
    get_feedback_analytics,
    get_installment_plans,
    post_chat_message,
    simulate_installment_plan,
    submit_feedback,
)
from src.config import KB_DIR
from src.db.session import SessionLocal
from src.rag.indexer import TenantRAGStore, rag_store
from src.security.auth import AuthContext

STAFF_AUTH = AuthContext(user_id="USR-STAFF-01", tenant_id="TEN-DEMO-01", role="staff", customer_id=None)
CUS001_AUTH = AuthContext(user_id="USR-CUS-001", tenant_id="TEN-DEMO-01", role="customer", customer_id="CUS-001")


def test_chromadb_hybrid_rag_retrieval_and_isolation(tmp_path):
    """ChromaDB + TF-IDF Hybrid RAG retrieves relevant Arabic policy chunks and isolates tenants."""
    store = TenantRAGStore(persist_dir=None)
    policy_path = KB_DIR / "02_comprehensive_company_policies.md"
    chunks = store.index_document(
        tenant_id="TEN-DEMO-01",
        doc_id="DOC-COMP-01",
        file_path=policy_path,
        source_format="md",
        doc_type="company_policy",
    )
    assert chunks >= 5

    hits = store.search("TEN-DEMO-01", "دفعت القسط ومسمعش في حسابي", top_k=2)
    assert len(hits) >= 1
    assert hits[0]["retrieval_mode"] == "hybrid_chromadb_tfidf"
    assert "24" in hits[0]["snippet"] or "Pending" in hits[0]["snippet"]

    # Cross-tenant isolation: TEN-DEMO-02 must see nothing
    assert store.search("TEN-DEMO-02", "دفعت القسط ومسمعش", top_k=2) == []


def test_smart_payment_howto_auto_reply(test_db_setup):
    """General payment how-to ('دفعت القسط ومسمعش') without TX dispute auto-replies from company policy."""
    db = SessionLocal()
    try:
        rag_store.index_document(
            tenant_id="TEN-DEMO-01",
            doc_id="DOC-COMP-TEST",
            file_path=KB_DIR / "02_comprehensive_company_policies.md",
            source_format="md",
        )
        res = post_chat_message(
            req=ChatMessageRequest(customer_message="دفعت القسط ومسمعش في حسابي، أعمل إيه؟"),
            auth=CUS001_AUTH,
            db=db,
        )
        assert res["customer_visible_status"] == "AUTO_APPROVED"
        assert res["block_auto_reply"] is False
        assert len(res["policy_references"]) >= 1
    finally:
        db.close()


def test_feedback_submission_and_staff_analytics(test_db_setup):
    """Customer submits rating/review and staff sees aggregated KPIs; customer cannot access staff analytics."""
    db = SessionLocal()
    try:
        sub = submit_feedback(
            req=FeedbackCreateRequest(rating=5, service_aspect="سرعة الرد", comment="تجربة ممتازة ورد فوري!"),
            auth=CUS001_AUTH,
            db=db,
        )
        assert sub["status"] == "RECORDED"
        assert sub["sentiment_label"] == "positive"

        # Customer blocked from staff analytics
        with pytest.raises(HTTPException) as exc:
            get_feedback_analytics(auth=CUS001_AUTH, db=db)
        assert exc.value.status_code == 403

        # Staff receives KPIs + seeded + newly submitted review
        analytics = get_feedback_analytics(auth=STAFF_AUTH, db=db)
        assert analytics["kpis"]["total_reviews"] >= 11
        assert 1.0 <= analytics["kpis"]["average_rating"] <= 5.0
        assert any("تجربة ممتازة" in r["comment"] for r in analytics["reviews"])
    finally:
        db.close()


def test_installment_preprocessing_and_schedule_simulation(test_db_setup):
    """Installment plans preprocessing cleans dirty rows, isolates customer plans, and simulates exact schedules."""
    raw = [
        {"plan_id": "P1", "tenant_id": "TEN-DEMO-01", "customer_id": "CUS-001", "product_name": "Item", "total_price_egp": 12000, "down_payment_egp": None, "annual_rate_percent": None, "months": 12, "paid_installments": 2, "start_date": "invalid", "due_day": 5},
        {"plan_id": "P1", "tenant_id": "TEN-DEMO-01", "customer_id": "CUS-001", "product_name": "Item", "total_price_egp": 12000, "down_payment_egp": None, "annual_rate_percent": None, "months": 12, "paid_installments": 2, "start_date": "invalid", "due_day": 5},
    ]
    df, rep = preprocess_installment_plans(raw)
    assert rep["duplicates_removed"] == 1
    assert rep["missing_values_imputed"] >= 2
    assert len(df) == 1
    assert len(df.iloc[0]["schedule"]) == 12

    # Customer endpoint sees only CUS-001 plans
    cus_plans = get_installment_plans(auth=CUS001_AUTH)
    assert len(cus_plans["plans"]) >= 2
    assert all(p["customer_id"] == "CUS-001" for p in cus_plans["plans"])

    # Simulator produces reconciled Decimal schedule
    sim = simulate_installment_plan(
        req=InstallmentSimulateRequest(
            total_price_egp=15000,
            down_payment_egp=3000,
            annual_rate_percent=12,
            months=12,
            start_date="2026-12-05",
        ),
        auth=CUS001_AUTH,
    )
    assert sim["financed_amount_egp"] == 12000.0
    assert sim["exact_total_payable_egp"] == 13440.0
    assert sim["monthly_installment_egp"] == 1120.0
    assert len(sim["schedule"]) == 12
    assert sim["schedule"][0]["due_date"] == "2026-12-05"
    assert sim["schedule"][11]["due_date"] == "2027-11-05"


def test_all_quick_chat_shortcuts_auto_reply_and_profit_forecast(test_db_setup):
    """All 6 quick service shortcuts auto-reply from policy/calculator, and profit forecasting computes target gap."""
    from src.analytics.preprocessing import build_intelligence_payload

    db = SessionLocal()
    try:
        rag_store.index_document(
            tenant_id="TEN-DEMO-01",
            doc_id="DOC-COMP-SHORTCUTS",
            file_path=KB_DIR / "02_comprehensive_company_policies.md",
            source_format="md",
        )
        shortcuts = [
            "دفعت القسط ومسمعش في حسابي، أعمل إيه؟",
            "ما هي طرق الدفع المتاحة ورسومها؟",
            "ما هي مواعيد الأقساط وفترة السماح قبل الغرامة؟",
            "ما هي شروط ورسوم السداد المبكر؟",
            "ما هي خطوات الحل إذا فشلت عملية الدفع وتم خصم المبلغ؟",
            "Can you calculate the total of 6 installments if each installment is 1,250 EGP?",
        ]
        for msg in shortcuts:
            res = post_chat_message(
                req=ChatMessageRequest(customer_message=msg),
                auth=CUS001_AUTH,
                db=db,
            )
            assert res["customer_visible_status"] == "AUTO_APPROVED", f"Failed shortcut: {msg}"
            assert res["block_auto_reply"] is False, f"Blocked shortcut: {msg}"

        # Profit & Target Forecast
        payload = build_intelligence_payload(
            [
                {"transaction_id": "T1", "customer_id": "C1", "amount_egp": 2000, "status": "Successful", "transaction_date": "2026-01-10", "installment_number": 1, "total_installments": 6},
                {"transaction_id": "T2", "customer_id": "C1", "amount_egp": 1500, "status": "Failed", "transaction_date": "2026-02-10", "installment_number": 2, "total_installments": 6},
            ],
            [],
            [],
        )
        pf = payload["profit_target_forecast"]
        assert pf["ytd_profit_egp"] == 300.0
        assert len(pf["monthly_series"]) >= 3
        assert len(pf["recommendations"]) >= 1
    finally:
        db.close()
