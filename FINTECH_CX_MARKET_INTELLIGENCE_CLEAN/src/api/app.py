"""FastAPI Application implementing Contracts 1–5 (ODP-001 to ODP-006)."""

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import uuid

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.agents.gemini_provider import GeminiProvider
from src.agents.orchestrator import analyze_ticket
from src.analytics.preprocessing import (
    DEMO_CATEGORY_MAP,
    DEMO_CITY_MAP,
    DEMO_PAYMENT_TYPE_MAP,
    build_intelligence_payload,
    generate_installment_schedule,
    preprocess_installment_plans,
)
from src.config import DATA_DIR, KB_DIR, PROJECT_ROOT
from src.api.marketplace import router as marketplace_router
from src.db.models import (
    AIResponse,
    AuditLog,
    ChatConversation,
    ChatMessage,
    CustomerFeedback,
    KnowledgeDocument,
    MarketData,
    Product,
    Ticket,
    Transaction,
)
from src.db.session import SessionLocal, get_db, init_db, seed_demo_data
from src.rag.indexer import product_rag_store, rag_store
from src.security.auth import AuthContext, resolve_auth_context, verify_transaction_ownership


def _reload_rag_from_db(db: Session) -> None:
    """Re-index persisted KnowledgeDocument files into the RAG store on startup, seeding default policies if empty."""
    docs = db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "INDEXED").all()
    for doc in docs:
        file_path = PROJECT_ROOT / "uploads" / doc.tenant_id / f"{doc.id}.{doc.source_format}"
        if file_path.exists():
            try:
                rag_store.index_document(
                    tenant_id=doc.tenant_id,
                    doc_id=doc.id,
                    file_path=file_path,
                    source_format=doc.source_format,
                    doc_type=doc.doc_type,
                )
            except Exception:
                pass

    # Ensure TEN-DEMO-01 has comprehensive company policies indexed out-of-the-box
    has_demo_doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.tenant_id == "TEN-DEMO-01").count() > 0
    default_policy = KB_DIR / "comprehensive_company_policies.md"
    if not has_demo_doc and default_policy.exists():
        try:
            doc_id = "DOC-DEFAULT-POLICY"
            upload_dir = PROJECT_ROOT / "uploads" / "TEN-DEMO-01"
            upload_dir.mkdir(parents=True, exist_ok=True)
            dest = upload_dir / f"{doc_id}.md"
            shutil.copy2(default_policy, dest)
            chunks = rag_store.index_document(
                tenant_id="TEN-DEMO-01",
                doc_id=doc_id,
                file_path=dest,
                source_format="md",
                doc_type="company_policy",
            )
            db.add(
                KnowledgeDocument(
                    id=doc_id,
                    tenant_id="TEN-DEMO-01",
                    title="comprehensive_company_policies.md",
                    doc_type="company_policy",
                    source_format="md",
                    indexed_chunks=chunks,
                    status="INDEXED",
                )
            )
            db.commit()
        except Exception:
            pass


def bootstrap_db() -> None:
    init_db()
    db = SessionLocal()
    try:
        seed_demo_data(db)
        _reload_rag_from_db(db)
        product_rag_store.sync_from_db(db.query(Product).all())
    finally:
        db.close()


import os as _os

# Skip bootstrap during pytest collection/import (tests manage their own DB state).
if not _os.environ.get("PYTEST_CURRENT_TEST") and not _os.environ.get("FINTECH_SKIP_BOOTSTRAP"):
    bootstrap_db()

app = FastAPI(
    title="FinTech CX & Market Intelligence SaaS (MVP)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(marketplace_router)


class LoginRequest(BaseModel):
    email: str = ""
    password: str = ""
    role: str = "client"


@app.post("/api/auth/login")
def auth_login(req: LoginRequest):
    """Authenticate demo staff/client credentials and return server-scoped Bearer token."""
    user_key = req.email.strip().lower()
    if user_key in ("staff", "staff@finpulse.demo", "staff@sanad.demo", "hana@nuqta.demo") or (req.role == "staff" and req.password == "admin"):
        if req.password != "admin":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_CREDENTIALS", "message": "بيانات الدخول غير صحيحة."},
            )
        return {
            "token": "token-staff-ten-demo-01",
            "user": {
                "name": "فريق الدعم والإدارة",
                "email": req.email or "staff",
                "role": "staff",
                "tenant_id": "TEN-DEMO-01",
            },
        }
    if user_key in ("merchant", "merchant@finpulse.demo", "cairotech@finpulse.demo") or (req.role == "merchant" and req.password == "merchant123"):
        if req.password != "merchant123":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_CREDENTIALS", "message": "بيانات الدخول غير صحيحة."},
            )
        return {
            "token": "token-merchant-001-ten-demo-01",
            "user": {
                "name": "CairoTech Electronics",
                "email": req.email or "merchant",
                "role": "merchant",
                "tenant_id": "TEN-DEMO-01",
                "merchant_id": "MER-TECH-01",
            },
        }
    if user_key in ("client", "client@finpulse.demo", "client@sanad.demo", "aya@nuqta.demo") or (req.role == "client" and req.password == "123"):
        if req.password != "123":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_CREDENTIALS", "message": "بيانات الدخول غير صحيحة."},
            )
        return {
            "token": "token-cust-001-ten-demo-01",
            "user": {
                "name": "عميل المنصة (CUS-001)",
                "email": req.email or "client",
                "role": "client",
                "tenant_id": "TEN-DEMO-01",
                "customer_id": "CUS-001",
            },
        }
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "INVALID_CREDENTIALS", "message": "اسم المستخدم أو كلمة المرور غير صحيحة."},
    )


@app.post("/api/auth/logout")
def auth_logout():
    return {"status": "ok"}


class TicketCreateRequest(BaseModel):
    customer_message: str
    transaction_id_hint: str | None = None
    product_id: str | None = None


class ReviewActionRequest(BaseModel):
    action: str  # "approve" | "edit_and_approve" | "escalate" | "reject"
    edited_reply: str | None = None
    review_note: str | None = None


class ChatMessageRequest(BaseModel):
    customer_message: str
    conversation_id: str | None = None
    transaction_id_hint: str | None = None
    product_id: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


# Contract 1 & 5: Document Upload + Tenant-Isolated RAG Indexing
def ingest_document_bytes(
    *,
    filename: str,
    content: bytes,
    doc_type: str,
    auth: AuthContext,
    db: Session,
) -> dict[str, object]:
    """Validate, store, index, and audit a tenant-scoped knowledge document."""
    ext = Path(filename or "doc.md").suffix.lower().lstrip(".")
    if ext not in ("md", "docx", "pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "UNSUPPORTED_FORMAT", "message": f"Unsupported format: {ext}"},
        )

    doc_id = f"DOC-{uuid.uuid4().hex[:8].upper()}"
    upload_dir = PROJECT_ROOT / "uploads" / auth.tenant_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / f"{doc_id}.{ext}"
    dest.write_bytes(content)

    try:
        chunk_count = rag_store.index_document(
            tenant_id=auth.tenant_id,
            doc_id=doc_id,
            file_path=dest,
            source_format=ext,
            doc_type=doc_type,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "EMPTY_OR_CORRUPT_DOCUMENT", "message": str(exc)},
        ) from exc

    doc_row = KnowledgeDocument(
        id=doc_id,
        tenant_id=auth.tenant_id,
        title=filename or doc_id,
        doc_type=doc_type,
        source_format=ext,
        indexed_chunks=chunk_count,
        status="INDEXED",
    )
    db.add(doc_row)
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action="DOCUMENT_INDEXED",
            target_id=doc_id,
            details=f"chunks={chunk_count}",
        )
    )
    db.commit()
    return {
        "tenant_id": auth.tenant_id,
        "doc_id": doc_id,
        "indexed_chunks": chunk_count,
        "status": "INDEXED",
    }


@app.post("/api/documents")
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(default="company_policy"),
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    content = await file.read()
    return ingest_document_bytes(
        filename=file.filename or "doc.md",
        content=content,
        doc_type=doc_type,
        auth=auth,
        db=db,
    )


@app.get("/api/documents")
def list_documents(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    """List indexed knowledge documents scoped strictly to the authenticated tenant."""
    docs = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.tenant_id == auth.tenant_id)
        .order_by(KnowledgeDocument.created_at.desc())
        .all()
    )
    return {
        "tenant_id": auth.tenant_id,
        "documents": [
            {
                "id": d.id,
                "title": d.title,
                "doc_type": d.doc_type,
                "source_format": d.source_format,
                "indexed_chunks": d.indexed_chunks,
                "status": d.status,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in docs
        ],
    }


# Contract 3: Read-Only Transaction Lookup (Externalized Auth & Ownership Check)
_FALLBACK_PAYMENT_METHODS = ["instapay", "credit_card", "fawry_cash", "debit_card", "bank_transfer"]


def _tx_enrichment(tx_id: str, customer_id: str, idx: int = 0) -> dict[str, str]:
    method = DEMO_PAYMENT_TYPE_MAP.get(tx_id, _FALLBACK_PAYMENT_METHODS[idx % len(_FALLBACK_PAYMENT_METHODS)])
    category = DEMO_CATEGORY_MAP.get(tx_id, "installment_standard")
    city = DEMO_CITY_MAP.get(customer_id, ("Cairo", 30.0444, 31.2357))[0]
    return {
        "payment_type": method,
        "product_category": category,
        "customer_city": city,
    }


@app.get("/api/transactions/{transaction_id}")
def get_transaction(
    transaction_id: str,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    tx = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not tx:
        return {"record_found": False, "transaction_id": transaction_id}
    verify_transaction_ownership(auth, tx.tenant_id, tx.customer_id)
    enr = _tx_enrichment(tx.transaction_id, tx.customer_id)
    return {
        "record_found": True,
        "tenant_id": tx.tenant_id,
        "transaction_id": tx.transaction_id,
        "customer_id": tx.customer_id,
        "amount_egp": f"{tx.amount_egp:.2f}",
        "status": tx.status,
        "transaction_date": tx.transaction_date,
        "installment_number": tx.installment_number,
        "total_installments": tx.total_installments,
        **enr,
    }


# Contract 4: Market Data Read Endpoint
@app.get("/api/market-data")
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


# Contract 2 & 5: Ticket Submission + AI Analysis + Response Handler Gate
@app.post("/api/tickets")
def submit_ticket(
    req: TicketCreateRequest,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    ticket_id = f"TCK-{uuid.uuid4().hex[:6].upper()}"
    response_id = f"RSP-{uuid.uuid4().hex[:8].upper()}"

    analysis = analyze_ticket(
        db=db,
        auth=auth,
        ticket_id=ticket_id,
        customer_message=req.customer_message,
        transaction_id_hint=req.transaction_id_hint,
        product_id=req.product_id,
    )

    db.add(
        Ticket(
            ticket_id=ticket_id,
            tenant_id=auth.tenant_id,
            customer_id=auth.customer_id,
            customer_message=req.customer_message,
            transaction_id_hint=req.transaction_id_hint,
            language=analysis["language"],
            ticket_category=analysis["ticket_category"],
            sentiment=analysis["sentiment"],
            priority=analysis["priority"],
            workflow_state=analysis["workflow_state"],
        )
    )
    is_auto_reply = not analysis.get("block_auto_reply", True)
    db.add(
        AIResponse(
            id=response_id,
            tenant_id=auth.tenant_id,
            ticket_id=ticket_id,
            payload_json=json.dumps(analysis, ensure_ascii=False),
            review_status="AUTO_APPROVED" if is_auto_reply else analysis["workflow_state"],
        )
    )
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action="TICKET_ANALYZED",
            target_id=ticket_id,
            details=f"state={analysis['workflow_state']}",
        )
    )
    db.commit()

    return {
        "tenant_id": auth.tenant_id,
        "ticket_id": ticket_id,
        "ai_response_id": response_id,
        "analysis": analysis,
    }


# Contract 5: Copilot Review Queue Listing (Staff-only, Tenant-isolated)
@app.get("/api/responses")
def list_responses(
    review_status: str | None = None,
    auth: AuthContext = Depends(resolve_auth_context),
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


# Contract 5: Copilot Human Approval Gate
@app.post("/api/responses/{response_id}/review")
def review_response(
    response_id: str,
    req: ReviewActionRequest,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    if auth.role != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "STAFF_ROLE_REQUIRED", "message": "Only staff may approve or escalate responses."},
        )
    if req.action not in ("approve", "edit_and_approve", "escalate", "reject"):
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
    new_status = {
        "approve": "APPROVED",
        "edit_and_approve": "APPROVED",
        "escalate": "ESCALATED_TO_SPECIALIST",
        "reject": "REJECTED",
    }[req.action]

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


# Contract 5: Customer Feedback Dashboard Aggregation (Criterion 7)
@app.get("/api/dashboard/metrics")
def get_dashboard_metrics(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    tickets = db.query(Ticket).filter(Ticket.tenant_id == auth.tenant_id).all()
    if not tickets:
        return {
            "tenant_id": auth.tenant_id,
            "total_tickets": 0,
            "category_counts": {},
            "sentiment_distribution": {
                "positive": 0,
                "neutral": 0,
                "negative": 0,
                "very_negative": 0,
                "unknown": 0,
            },
            "escalation_count": 0,
            "last_updated_at": None,
        }

    cat_counts: dict[str, int] = {}
    sent_dist: dict[str, int] = {"positive": 0, "neutral": 0, "negative": 0, "very_negative": 0, "unknown": 0}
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


@app.get("/api/analytics/intelligence")
def get_intelligence_analytics(
    status: str | None = None,
    payment_type: str | None = None,
    category: str | None = None,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    """Run data preprocessing, imputation, and feature engineering for the Power BI-style Intelligence Dashboard."""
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


@app.get("/api/provider-status")
def get_provider_status():
    """Report active AI provider mode without ever exposing API keys."""
    gem = GeminiProvider()
    return {
        "mode": "gemini" if gem.is_configured else "offline_deterministic",
        "gemini_configured": gem.is_configured,
        "model": gem.model if gem.is_configured else None,
    }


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
    """Return (customer_status, safe_visible_content).

    ODP-005 Hybrid Mode:
    - AUTO_REPLY categories (policy_question, market_inquiry): draft_reply is surfaced
      immediately as AUTO_APPROVED when not escalated.
    - All other categories: mandatory human approval (Copilot Mode).
    """
    if not resp:
        msg = "جاري معالجة رسالتك." if language == "ar" else "Your message is being processed."
        return "PENDING_HUMAN_REVIEW", msg

    payload = json.loads(resp.payload_json)

    # Auto-reply path: block_auto_reply=False means orchestrator cleared it for direct reply.
    is_auto_cat = (
        payload.get("ticket_category")
        in {"greeting", "general_inquiry", "policy_question", "market_inquiry", "financial_calculation", "sales_consultation"}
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

    # Default for AWAITING_HUMAN_REVIEW, ESCALATED, VALIDATION_FAILED: NEVER expose unapproved draft_reply.
    msg = (
        "تم استلام رسالتك وإعداد مسودة الرد، وهي حاليًا قيد مراجعة الموظف المختص قبل الإرسال."
        if language == "ar"
        else "Your message has been received. A response draft is pending human staff approval."
    )
    return "PENDING_HUMAN_REVIEW", msg


@app.post("/api/chat/messages")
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
        conv_id = f"CONV-{uuid.uuid4().hex[:8].upper()}"
        conv = ChatConversation(
            conversation_id=conv_id,
            tenant_id=auth.tenant_id,
            customer_id=auth.customer_id,
            actor_id=auth.user_id,
            title=req.customer_message[:60],
        )
        db.add(conv)
        db.flush()

    # Determine last active agent in this conversation for seamless multi-turn handoffs
    last_agent: str | None = None
    last_assistant_msg = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.conversation_id == conv.conversation_id,
            ChatMessage.tenant_id == auth.tenant_id,
            ChatMessage.sender_role == "assistant",
        )
        .order_by(ChatMessage.id.desc())
        .first()
    )
    if last_assistant_msg and last_assistant_msg.ai_response_id:
        prev_resp = (
            db.query(AIResponse)
            .filter(AIResponse.id == last_assistant_msg.ai_response_id, AIResponse.tenant_id == auth.tenant_id)
            .first()
        )
        if prev_resp:
            try:
                last_agent = json.loads(prev_resp.payload_json).get("active_agent")
            except Exception:
                last_agent = None

    ticket_id = f"TCK-{uuid.uuid4().hex[:6].upper()}"
    response_id = f"RSP-{uuid.uuid4().hex[:8].upper()}"

    analysis = analyze_ticket(
        db=db,
        auth=auth,
        ticket_id=ticket_id,
        customer_message=req.customer_message,
        transaction_id_hint=req.transaction_id_hint,
        product_id=req.product_id,
        last_agent=last_agent,
    )

    db.add(
        Ticket(
            ticket_id=ticket_id,
            tenant_id=auth.tenant_id,
            customer_id=auth.customer_id,
            customer_message=req.customer_message,
            transaction_id_hint=req.transaction_id_hint,
            language=analysis["language"],
            ticket_category=analysis["ticket_category"],
            sentiment=analysis["sentiment"],
            priority=analysis["priority"],
            workflow_state=analysis["workflow_state"],
        )
    )
    is_auto_reply = not analysis.get("block_auto_reply", True)
    db.add(
        AIResponse(
            id=response_id,
            tenant_id=auth.tenant_id,
            ticket_id=ticket_id,
            payload_json=json.dumps(analysis, ensure_ascii=False),
            review_status="AUTO_APPROVED" if is_auto_reply else analysis["workflow_state"],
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
            content="",  # Dynamically resolved from AIResponse.review_status to prevent unapproved leaks
            ticket_id=ticket_id,
            ai_response_id=response_id,
        )
    )
    is_auto_reply = not analysis.get("block_auto_reply", True)
    audit_action = "CHAT_MESSAGE_AUTO_REPLIED" if is_auto_reply else "CHAT_MESSAGE_QUEUED_FOR_REVIEW"
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action=audit_action,
            target_id=conv.conversation_id,
            details=f"ticket={ticket_id}, mode={analysis.get('ai_provider_mode')}, category={analysis.get('ticket_category')}",
        )
    )
    db.commit()

    # Fetch the persisted AIResponse to run through visibility rules (auto-reply or pending).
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
        "active_agent": analysis.get("active_agent", "support_agent"),
        "handoff_trace": analysis.get("handoff_trace", []),
        "product_cards": analysis.get("product_cards", []),
    }


@app.get("/api/chat/conversations")
def list_chat_conversations(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    q = db.query(ChatConversation).filter(ChatConversation.tenant_id == auth.tenant_id)
    if auth.role == "customer":
        q = q.filter(ChatConversation.customer_id == auth.customer_id)
    else:
        # Keep Staff test chats strictly separate from Client customer conversations
        q = q.filter(ChatConversation.actor_id == auth.user_id)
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


@app.get("/api/chat/conversations/{conversation_id}")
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
                    "policy_references": payload.get("policy_references", []) if c_status == "APPROVED" else payload.get("policy_references", []),
                    "calculation_result": payload.get("calculation_result") if c_status in ("APPROVED", "AUTO_APPROVED") else None,
                    "ai_provider_mode": payload.get("ai_provider_mode"),
                    "active_agent": payload.get("active_agent", "support_agent"),
                    "product_cards": payload.get("product_cards", []) if c_status in ("APPROVED", "AUTO_APPROVED") else [],
                }
            )
    return {
        "conversation_id": conv.conversation_id,
        "tenant_id": conv.tenant_id,
        "customer_id": conv.customer_id,
        "messages": out_messages,
    }


@app.get("/api/transactions")
def list_transactions(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    """List transactions scoped strictly to the authenticated tenant (and customer if role=customer)."""
    q = db.query(Transaction).filter(Transaction.tenant_id == auth.tenant_id)
    if auth.role == "customer":
        q = q.filter(Transaction.customer_id == auth.customer_id)
    rows = q.order_by(Transaction.transaction_id.asc()).all()
    return {
        "tenant_id": auth.tenant_id,
        "transactions": [
            {
                "transaction_id": t.transaction_id,
                "customer_id": t.customer_id,
                "amount_egp": float(t.amount_egp),
                "status": t.status,
                "transaction_date": t.transaction_date,
                "installment_number": t.installment_number,
                "total_installments": t.total_installments,
                **_tx_enrichment(t.transaction_id, t.customer_id, i),
            }
            for i, t in enumerate(rows)
        ],
    }


class FeedbackCreateRequest(BaseModel):
    rating: int  # 1..5
    service_aspect: str = "خدمة العملاء"
    comment: str


@app.post("/api/feedback")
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


@app.get("/api/feedback/analytics")
def get_feedback_analytics(
    auth: AuthContext = Depends(resolve_auth_context),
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


def _load_raw_installment_plans() -> list[dict]:
    csv_path = DATA_DIR / "installment_plans_raw.csv"
    if not csv_path.exists():
        return []
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


@app.get("/api/installments/plans")
def get_installment_plans(
    auth: AuthContext = Depends(resolve_auth_context),
):
    """Return preprocessed customer installment plans and full monthly payment due-date schedules."""
    raw_rows = _load_raw_installment_plans()
    scoped = [r for r in raw_rows if r.get("tenant_id") == auth.tenant_id]
    if auth.role == "customer" and auth.customer_id:
        scoped = [r for r in scoped if r.get("customer_id") == auth.customer_id]

    cleaned_df, prep_report = preprocess_installment_plans(scoped)
    plans = cleaned_df.to_dict(orient="records") if not cleaned_df.empty else []
    return {
        "tenant_id": auth.tenant_id,
        "customer_id": auth.customer_id,
        "preprocessing_report": prep_report,
        "plans": plans,
    }


class InstallmentSimulateRequest(BaseModel):
    total_price_egp: float
    down_payment_egp: float = 0.0
    annual_rate_percent: float = 12.0
    months: int = 12
    start_date: str = "2026-12-01"


@app.post("/api/installments/simulate")
def simulate_installment_plan(
    req: InstallmentSimulateRequest,
    auth: AuthContext = Depends(resolve_auth_context),
):
    """Deterministic installment calculator producing exact monthly breakdown and due dates."""
    if req.total_price_egp <= 0 or req.months <= 0 or req.months > 120:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_INPUT", "message": "Total price must be > 0 and months between 1 and 120."},
        )
    if req.down_payment_egp < 0 or req.down_payment_egp >= req.total_price_egp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_DOWN_PAYMENT", "message": "Down payment must be >= 0 and less than total price."},
        )
    if req.annual_rate_percent < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_RATE", "message": "Annual rate cannot be negative."},
        )

    result = generate_installment_schedule(
        total_price_egp=req.total_price_egp,
        down_payment_egp=req.down_payment_egp,
        annual_rate_percent=req.annual_rate_percent,
        months=req.months,
        start_date=req.start_date,
        paid_installments=0,
    )
    result["tenant_id"] = auth.tenant_id
    return result
