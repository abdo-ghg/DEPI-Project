"""Installment plan preprocessing and deterministic schedule simulator endpoints."""

import csv

from fastapi import APIRouter, Depends, HTTPException, status

from src.analytics.preprocessing import generate_installment_schedule, preprocess_installment_plans
from src.api.schemas import InstallmentSimulateRequest
from src.config import DATA_DIR
from src.security.auth import AuthContext, resolve_auth_context

router = APIRouter(prefix="/api/installments", tags=["installments"])


def _load_raw_installment_plans() -> list[dict]:
    csv_path = DATA_DIR / "07_installment_plans_raw.csv"
    if not csv_path.exists():
        return []
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


@router.get("/plans")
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


@router.post("/simulate")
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
