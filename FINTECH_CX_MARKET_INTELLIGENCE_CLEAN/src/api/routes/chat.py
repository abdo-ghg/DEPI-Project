"""Customer-facing AI chat conversations and message visibility endpoints."""

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.api.schemas import ChatMessageRequest
from src.db.models import AIResponse, AuditLog, ChatConversation, ChatMessage
from src.db.session import get_db
from src.security.auth import AuthContext, resolve_auth_context
from src.services.tickets import create_analyzed_ticket

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _verify_conversation_access(auth: AuthContext, conv: ChatConversation | None) -> ChatConversation:
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found."},
        )
    if conv.tenant_id != auth.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "CROSS_TENANT_FORBIDDEN", "message": "Access denied across tenants."},
        )
    if auth.role == "customer" and conv.customer_id != auth.customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "CROSS_CUSTOMER_FORBIDDEN", "message": "Customers may only access their own conversations."},
        )
    return conv


def _customer_visible_message(resp: AIResponse | None, language: str) -> tuple[str, str]:
    """Return (customer_status, safe_visible_content) enforcing Copilot HITL gating."""
    if not resp:
        msg = "جاري معالجة رسالتك." if language == "ar" else "Your message is being processed."
        return "PENDING_HUMAN_REVIEW", msg

    payload = json.loads(resp.payload_json)
    is_auto_cat = (
        payload.get("ticket_category") in {"greeting", "general_inquiry", "policy_question", "market_inquiry", "financial_calculation"}
        and not payload.get("escalation_info", {}).get("escalated", False)
        and resp.review_status in ("AWAITING_HUMAN_REVIEW", "AUTO_APPROVED")
    )
    if (not payload.get("block_auto_reply", True) or is_auto_cat) and resp.review_status not in ("REJECTED", "ESCALATED_TO_SPECIALIST"):
        draft = payload.get("draft_reply", "")
        if draft:
            return "AUTO_APPROVED", draft

    if resp.review_status == "APPROVED":
        return "APPROVED", (resp.final_reply or payload.get("draft_reply", ""))

    if resp.review_status == "ESCALATED_TO_SPECIALIST":
        msg = (
            "تم تصعيد طلبك إلى فريق الدعم المختص للمراجعة، وسيتم الرد عليك قريبًا."
            if language == "ar"
            else "Your request has been escalated to a support specialist for review."
        )
        return "ESCALATED_TO_SPECIALIST", msg

    if resp.review_status == "REJECTED":
        msg = (
            "يقوم فريق الدعم حاليًا بإعداد رد مُحدّث لطلبك."
            if language == "ar"
            else "Our support team is preparing a revised response for your request."
        )
        return "REJECTED_NEEDS_FOLLOWUP", msg

    msg = (
        "تم استلام رسالتك وإعداد مسودة الرد، وهي حاليًا قيد مراجعة الموظف المختص قبل الإرسال."
        if language == "ar"
        else "Your message has been received. A response draft is pending human staff approval."
    )
    return "PENDING_HUMAN_REVIEW", msg


@router.post("/messages")
def post_chat_message(
    req: ChatMessageRequest,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    """Customer-facing conversational endpoint reusing Ticket, AIResponse, and Copilot Review Queue."""
    if req.conversation_id:
        conv = _verify_conversation_access(
            auth,
            db.query(ChatConversation).filter(ChatConversation.conversation_id == req.conversation_id).first(),
        )
    else:
        conv = ChatConversation(
            conversation_id=f"CONV-{uuid.uuid4().hex[:8].upper()}",
            tenant_id=auth.tenant_id,
            customer_id=auth.customer_id,
            actor_id=auth.user_id,
            title=req.customer_message[:60],
        )
        db.add(conv)
        db.flush()

    ticket_id, response_id, analysis = create_analyzed_ticket(
        db=db,
        auth=auth,
        customer_message=req.customer_message,
        transaction_id_hint=req.transaction_id_hint,
        include_audit=False,
        commit=False,
    )
    is_auto_reply = not analysis.get("block_auto_reply", True)
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action="CHAT_MESSAGE_AUTO_REPLIED" if is_auto_reply else "CHAT_MESSAGE_QUEUED_FOR_REVIEW",
            target_id=conv.conversation_id,
            details=(
                f"ticket={ticket_id}, mode={analysis.get('ai_provider_mode')}, "
                f"category={analysis.get('ticket_category')}"
            ),
        )
    )

    db.add(
        ChatMessage(
            conversation_id=conv.conversation_id,
            tenant_id=auth.tenant_id,
            sender_role="customer",
            content=req.customer_message,
            ticket_id=ticket_id,
        )
    )
    db.add(
        ChatMessage(
            conversation_id=conv.conversation_id,
            tenant_id=auth.tenant_id,
            sender_role="assistant",
            content="",  # Resolved dynamically from AIResponse.review_status to prevent unapproved leaks
            ticket_id=ticket_id,
            ai_response_id=response_id,
        )
    )
    db.commit()

    ai_resp = db.query(AIResponse).filter(AIResponse.id == response_id).first()
    visible_status, visible_msg = _customer_visible_message(ai_resp, analysis["language"])
    return {
        "conversation_id": conv.conversation_id,
        "tenant_id": auth.tenant_id,
        "ticket_id": ticket_id,
        "ai_response_id": response_id,
        "customer_visible_status": visible_status,
        "assistant_placeholder_message": visible_msg,
        "language": analysis["language"],
        "policy_references": analysis["policy_references"],
        "calculation_result": analysis["calculation_result"],
        "ai_provider_mode": analysis.get("ai_provider_mode"),
        "ai_fallback_reason": analysis.get("ai_fallback_reason"),
        "block_auto_reply": analysis.get("block_auto_reply", True),
    }


@router.get("/conversations")
def list_chat_conversations(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    q = db.query(ChatConversation).filter(ChatConversation.tenant_id == auth.tenant_id)
    if auth.role == "customer":
        q = q.filter(ChatConversation.customer_id == auth.customer_id)
    rows = q.order_by(ChatConversation.created_at.desc()).all()
    return {
        "tenant_id": auth.tenant_id,
        "conversations": [
            {
                "conversation_id": c.conversation_id,
                "customer_id": c.customer_id,
                "title": c.title,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in rows
        ],
    }


@router.get("/conversations/{conversation_id}")
def get_chat_conversation(
    conversation_id: str,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    conv = _verify_conversation_access(
        auth,
        db.query(ChatConversation).filter(ChatConversation.conversation_id == conversation_id).first(),
    )
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.conversation_id, ChatMessage.tenant_id == auth.tenant_id)
        .order_by(ChatMessage.id.asc())
        .all()
    )
    out_messages = []
    for m in msgs:
        if m.sender_role == "customer":
            out_messages.append(
                {
                    "id": m.id,
                    "sender_role": "customer",
                    "content": m.content,
                    "ticket_id": m.ticket_id,
                    "status": "SENT",
                    "policy_references": [],
                    "calculation_result": None,
                }
            )
        else:
            resp = (
                db.query(AIResponse)
                .filter(AIResponse.id == m.ai_response_id, AIResponse.tenant_id == auth.tenant_id)
                .first()
                if m.ai_response_id
                else None
            )
            payload = json.loads(resp.payload_json) if resp else {}
            lang = payload.get("language", "en")
            c_status, safe_text = _customer_visible_message(resp, lang)
            out_messages.append(
                {
                    "id": m.id,
                    "sender_role": "assistant",
                    "content": safe_text,
                    "ticket_id": m.ticket_id,
                    "ai_response_id": m.ai_response_id,
                    "status": c_status,
                    "policy_references": payload.get("policy_references", []) if c_status in ("APPROVED", "AUTO_APPROVED") else [],
                    "calculation_result": payload.get("calculation_result") if c_status == "APPROVED" else None,
                    "ai_provider_mode": payload.get("ai_provider_mode"),
                }
            )
    return {
        "conversation_id": conv.conversation_id,
        "tenant_id": conv.tenant_id,
        "customer_id": conv.customer_id,
        "messages": out_messages,
    }
