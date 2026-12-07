"""Shared ticket analysis and persistence service used by both Ticket and Chat routes."""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.orm import Session

from src.agents.orchestrator import analyze_ticket
from src.db.models import AIResponse, AuditLog, Ticket
from src.security.auth import AuthContext


def create_analyzed_ticket(
    *,
    db: Session,
    auth: AuthContext,
    customer_message: str,
    transaction_id_hint: str | None = None,
    include_audit: bool = True,
    commit: bool = True,
) -> tuple[str, str, dict[str, Any]]:
    """Run hybrid AI analysis and stage Ticket, AIResponse, and optional AuditLog records."""
    ticket_id = f"TCK-{uuid.uuid4().hex[:6].upper()}"
    response_id = f"RSP-{uuid.uuid4().hex[:8].upper()}"

    analysis = analyze_ticket(
        db=db,
        auth=auth,
        ticket_id=ticket_id,
        customer_message=customer_message,
        transaction_id_hint=transaction_id_hint,
    )

    is_auto_reply = not analysis.get("block_auto_reply", True)
    db.add(
        Ticket(
            ticket_id=ticket_id,
            tenant_id=auth.tenant_id,
            customer_id=auth.customer_id,
            customer_message=customer_message,
            transaction_id_hint=transaction_id_hint,
            language=analysis["language"],
            ticket_category=analysis["ticket_category"],
            sentiment=analysis["sentiment"],
            priority=analysis["priority"],
            workflow_state=analysis["workflow_state"],
        )
    )
    db.add(
        AIResponse(
            id=response_id,
            tenant_id=auth.tenant_id,
            ticket_id=ticket_id,
            payload_json=json.dumps(analysis, ensure_ascii=False),
            review_status="AUTO_APPROVED" if is_auto_reply else analysis["workflow_state"],
        )
    )
    if include_audit:
        db.add(
            AuditLog(
                tenant_id=auth.tenant_id,
                actor_id=auth.user_id,
                action="TICKET_ANALYZED",
                target_id=ticket_id,
                details=f"state={analysis['workflow_state']}",
            )
        )
    if commit:
        db.commit()

    return ticket_id, response_id, analysis
