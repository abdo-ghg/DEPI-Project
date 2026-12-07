"""Ticket analysis, Copilot human-in-the-loop review queue, and ticket metrics endpoints."""

from datetime import datetime, timezone
import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.api.schemas import ReviewActionRequest, TicketCreateRequest
from src.db.models import AIResponse, AuditLog, Ticket
from src.db.session import get_db
from src.security.auth import AuthContext, require_staff
from src.services.tickets import create_analyzed_ticket

router = APIRouter(tags=["tickets"])

_REVIEW_STATUS_BY_ACTION = {
    "approve": "APPROVED",
    "edit_and_approve": "APPROVED",
    "escalate": "ESCALATED_TO_SPECIALIST",
    "reject": "REJECTED",
}


@router.post("/api/tickets")
def submit_ticket(
    req: TicketCreateRequest,
    auth: AuthContext = Depends(require_staff),
    db: Session = Depends(get_db),
):
    if auth.role != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "STAFF_ROLE_REQUIRED", "message": "Only staff may run direct ticket analysis."},
        )
    ticket_id, response_id, analysis = create_analyzed_ticket(
        db=db,
        auth=auth,
        customer_message=req.customer_message,
        transaction_id_hint=req.transaction_id_hint,
        commit=True,
    )
    return {
        "tenant_id": auth.tenant_id,
        "ticket_id": ticket_id,
        "ai_response_id": response_id,
        "analysis": analysis,
    }


@router.get("/api/responses")
def list_responses(
    review_status: str | None = None,
    auth: AuthContext = Depends(require_staff),
    db: Session = Depends(get_db),
):
    if auth.role != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "STAFF_ROLE_REQUIRED", "message": "Only staff may view the Copilot review queue."},
        )
    q = db.query(AIResponse).filter(AIResponse.tenant_id == auth.tenant_id)
    if review_status:
        q = q.filter(AIResponse.review_status == review_status)
    rows = q.order_by(AIResponse.created_at.desc()).all()
    items = []
    for r in rows:
        ticket = db.query(Ticket).filter(Ticket.ticket_id == r.ticket_id, Ticket.tenant_id == auth.tenant_id).first()
        items.append(
            {
                "response_id": r.id,
                "ticket_id": r.ticket_id,
                "customer_message": ticket.customer_message if ticket else "",
                "review_status": r.review_status,
                "final_reply": r.final_reply,
                "reviewed_by": r.reviewed_by,
                "analysis": json.loads(r.payload_json),
            }
        )
    return {"tenant_id": auth.tenant_id, "items": items}


@router.post("/api/responses/{response_id}/review")
def review_response(
    response_id: str,
    req: ReviewActionRequest,
    auth: AuthContext = Depends(require_staff),
    db: Session = Depends(get_db),
):
    if auth.role != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "STAFF_ROLE_REQUIRED", "message": "Only staff may approve or escalate responses."},
        )
    if req.action not in _REVIEW_STATUS_BY_ACTION:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_REVIEW_ACTION", "message": f"Unsupported action: {req.action}"},
        )

    resp = db.query(AIResponse).filter(AIResponse.id == response_id).first()
    if not resp or resp.tenant_id != auth.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RESPONSE_NOT_FOUND", "message": "Response not found for this tenant."},
        )

    payload = json.loads(resp.payload_json)
    final_reply = req.edited_reply if req.action == "edit_and_approve" and req.edited_reply else payload["draft_reply"]
    new_status = _REVIEW_STATUS_BY_ACTION[req.action]

    resp.review_status = new_status
    resp.final_reply = final_reply
    resp.reviewed_by = auth.user_id
    resp.reviewed_at = datetime.now(timezone.utc)

    ticket = db.query(Ticket).filter(Ticket.ticket_id == resp.ticket_id, Ticket.tenant_id == auth.tenant_id).first()
    if ticket:
        ticket.workflow_state = new_status

    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action=f"HUMAN_REVIEW_{new_status}",
            target_id=response_id,
            details=req.review_note or "",
        )
    )
    db.commit()
    return {
        "response_id": response_id,
        "ticket_id": resp.ticket_id,
        "review_status": new_status,
        "reviewed_by": auth.user_id,
    }


@router.get("/api/dashboard/metrics")
def get_dashboard_metrics(
    auth: AuthContext = Depends(require_staff),
    db: Session = Depends(get_db),
):
    if auth.role != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "STAFF_ROLE_REQUIRED", "message": "Only staff may view tenant ticket metrics."},
        )
    tickets = db.query(Ticket).filter(Ticket.tenant_id == auth.tenant_id).all()
    sent_dist: dict[str, int] = {"positive": 0, "neutral": 0, "negative": 0, "very_negative": 0, "unknown": 0}
    if not tickets:
        return {
            "tenant_id": auth.tenant_id,
            "total_tickets": 0,
            "category_counts": {},
            "sentiment_distribution": sent_dist,
            "escalation_count": 0,
            "last_updated_at": None,
        }

    cat_counts: dict[str, int] = {}
    escalation_count = 0
    for t in tickets:
        cat_counts[t.ticket_category] = cat_counts.get(t.ticket_category, 0) + 1
        sent_dist[t.sentiment] = sent_dist.get(t.sentiment, 0) + 1
        if t.workflow_state in ("ESCALATED", "ESCALATED_TO_SPECIALIST", "VALIDATION_FAILED"):
            escalation_count += 1

    latest = max((t.created_at for t in tickets if t.created_at), default=None)
    return {
        "tenant_id": auth.tenant_id,
        "total_tickets": len(tickets),
        "category_counts": cat_counts,
        "sentiment_distribution": sent_dist,
        "escalation_count": escalation_count,
        "last_updated_at": latest.isoformat() if latest else None,
    }
