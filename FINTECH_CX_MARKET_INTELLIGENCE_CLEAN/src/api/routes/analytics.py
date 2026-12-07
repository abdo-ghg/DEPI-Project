"""Market intelligence, financial/CX analytics, and customer feedback endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.analytics.preprocessing import build_intelligence_payload
from src.api.schemas import FeedbackCreateRequest
from src.db.models import AuditLog, CustomerFeedback, MarketData, Ticket, Transaction
from src.db.session import get_db
from src.security.auth import AuthContext, require_staff, resolve_auth_context

router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/market-data")
def get_market_data(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    rows = db.query(MarketData).filter(MarketData.tenant_id == auth.tenant_id).all()
    records = [
        {
            "source_name": r.source_name,
            "product": r.product,
            "rate_percent": r.rate_percent,
            "fee_egp": r.fee_egp,
            "captured_at": r.captured_at,
            "source_url": r.source_url,
            "is_live_data": r.is_live_data,
        }
        for r in rows
    ]
    return {
        "records": records,
        "contains_demo_data": any(not r["is_live_data"] for r in records),
        "last_captured_at": records[0]["captured_at"] if records else None,
    }


@router.get("/analytics/intelligence")
def get_intelligence_analytics(
    status: str | None = None,
    payment_type: str | None = None,
    category: str | None = None,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    """Run data preprocessing, imputation, and feature engineering for the Intelligence Dashboard."""
    tx_q = db.query(Transaction).filter(Transaction.tenant_id == auth.tenant_id)
    tk_q = db.query(Ticket).filter(Ticket.tenant_id == auth.tenant_id)
    if auth.role == "customer" and auth.customer_id:
        tx_q = tx_q.filter(Transaction.customer_id == auth.customer_id)
        tk_q = tk_q.filter(Ticket.customer_id == auth.customer_id)

    tx_rows = [
        {
            "transaction_id": r.transaction_id,
            "customer_id": r.customer_id,
            "amount_egp": r.amount_egp,
            "status": r.status,
            "transaction_date": r.transaction_date,
            "installment_number": r.installment_number,
            "total_installments": r.total_installments,
        }
        for r in tx_q.all()
    ]
    tk_rows = [
        {
            "ticket_id": t.ticket_id,
            "language": t.language,
            "ticket_category": t.ticket_category,
            "sentiment": t.sentiment,
            "priority": t.priority,
            "workflow_state": t.workflow_state,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in tk_q.all()
    ]
    mkt_rows = [
        {
            "source_name": m.source_name,
            "product": m.product,
            "rate_percent": m.rate_percent,
            "fee_egp": m.fee_egp,
            "captured_at": m.captured_at,
            "is_live_data": m.is_live_data,
        }
        for m in db.query(MarketData).filter(MarketData.tenant_id == auth.tenant_id).all()
    ]

    payload = build_intelligence_payload(
        tx_rows,
        tk_rows,
        mkt_rows,
        status_filter=status,
        payment_type_filter=payment_type,
        category_filter=category,
    )
    payload["tenant_id"] = auth.tenant_id
    return payload


@router.post("/feedback")
def submit_feedback(
    req: FeedbackCreateRequest,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    """Allow customers (or staff) to submit service rating & review scoped to their tenant."""
    if req.rating < 1 or req.rating > 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_RATING", "message": "Rating must be between 1 and 5."},
        )
    if not req.comment.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "EMPTY_COMMENT", "message": "Feedback comment cannot be empty."},
        )
    sentiment_label = "positive" if req.rating >= 4 else ("neutral" if req.rating == 3 else "negative")
    fid = f"FDB-{uuid.uuid4().hex[:8].upper()}"
    row = CustomerFeedback(
        id=fid,
        tenant_id=auth.tenant_id,
        customer_id=auth.customer_id or auth.user_id,
        actor_id=auth.user_id,
        rating=req.rating,
        service_aspect=req.service_aspect.strip() or "خدمة العملاء",
        comment=req.comment.strip(),
        sentiment_label=sentiment_label,
    )
    db.add(row)
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action="CUSTOMER_FEEDBACK_SUBMITTED",
            target_id=fid,
            details=f"rating={req.rating}, aspect={row.service_aspect}",
        )
    )
    db.commit()
    return {
        "feedback_id": fid,
        "tenant_id": auth.tenant_id,
        "rating": row.rating,
        "service_aspect": row.service_aspect,
        "sentiment_label": sentiment_label,
        "status": "RECORDED",
    }


@router.get("/feedback/analytics")
def get_feedback_analytics(
    auth: AuthContext = Depends(require_staff),
    db: Session = Depends(get_db),
):
    """Staff-only Customer Feedback Analytics & Sentiment Dashboard payload."""
    if auth.role != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "STAFF_ONLY", "message": "Feedback analytics dashboard is restricted to staff."},
        )
    rows = (
        db.query(CustomerFeedback)
        .filter(CustomerFeedback.tenant_id == auth.tenant_id)
        .order_by(CustomerFeedback.created_at.desc())
        .all()
    )
    total = len(rows)
    avg_rating = round(sum(r.rating for r in rows) / total, 2) if total else 0.0
    positive_count = sum(1 for r in rows if r.rating >= 4)
    negative_count = sum(1 for r in rows if r.rating <= 2)
    neutral_count = total - positive_count - negative_count
    positive_rate = round((positive_count / total) * 100, 1) if total else 0.0
    nps_proxy = round(((positive_count - negative_count) / total) * 100, 1) if total else 0.0

    rating_dist = {str(star): sum(1 for r in rows if r.rating == star) for star in range(1, 6)}
    aspect_stats: dict[str, dict[str, float]] = {}
    for r in rows:
        bucket = aspect_stats.setdefault(r.service_aspect, {"count": 0, "sum": 0.0})
        bucket["count"] += 1
        bucket["sum"] += r.rating
    by_aspect = [
        {
            "aspect": asp,
            "count": int(v["count"]),
            "avg_rating": round(v["sum"] / v["count"], 2),
        }
        for asp, v in aspect_stats.items()
    ]

    return {
        "tenant_id": auth.tenant_id,
        "kpis": {
            "total_reviews": total,
            "average_rating": avg_rating,
            "positive_rate_pct": positive_rate,
            "nps_score": nps_proxy,
            "positive_count": positive_count,
            "neutral_count": neutral_count,
            "negative_count": negative_count,
        },
        "rating_distribution": rating_dist,
        "by_aspect": by_aspect,
        "reviews": [
            {
                "id": r.id,
                "customer_id": r.customer_id,
                "rating": r.rating,
                "service_aspect": r.service_aspect,
                "comment": r.comment,
                "sentiment_label": r.sentiment_label,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }
