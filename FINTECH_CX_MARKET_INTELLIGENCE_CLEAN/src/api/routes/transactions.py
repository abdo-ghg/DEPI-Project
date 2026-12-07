"""Read-only tenant- and customer-scoped transaction endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.db.models import Transaction
from src.db.session import get_db
from src.security.auth import AuthContext, resolve_auth_context, verify_transaction_ownership

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


@router.get("")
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
            }
            for t in rows
        ],
    }


@router.get("/{transaction_id}")
def get_transaction(
    transaction_id: str,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    tx = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not tx:
        return {"record_found": False, "transaction_id": transaction_id}
    verify_transaction_ownership(auth, tx.tenant_id, tx.customer_id)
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
    }
