"""Merchant Portal & Client Marketplace FastAPI Router (strict tenant & role isolation)."""

import csv
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import hmac
import io
import json
from typing import Any
import uuid

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, Response, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.db.models import AuditLog, CheckoutReservation, Merchant, Offer, Product
from src.db.session import get_db
from src.rag.indexer import product_rag_store
from src.security.auth import AuthContext, resolve_auth_context, verify_merchant_ownership
from src.tools.sales_tools import (
    calculate_installments,
    compute_offer_status,
    get_active_offers,
    get_customer_buying_power,
    to_decimal,
)

router = APIRouter(tags=["marketplace"])

ALLOWED_OFFER_TYPES = {"percentage_discount", "fixed_discount", "zero_interest_bnpl", "promo_code"}


def _require_merchant_or_staff(auth: AuthContext) -> str:
    """Return resolved merchant_id for merchant role (or default demo merchant for staff)."""
    if auth.role == "merchant":
        if not auth.merchant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "MERCHANT_SCOPE_MISSING", "message": "Merchant identity missing from token."},
            )
        return auth.merchant_id
    if auth.role == "staff":
        return "MER-TECH-01"
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"code": "MERCHANT_ROLE_REQUIRED", "message": "Only merchants or staff may access the Merchant Portal."},
    )


def _parse_iso_dt(value: str) -> datetime:
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_DATETIME", "message": f"Invalid ISO datetime: {value}"},
        ) from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _serialize_product(p: Product, merchant_name: str | None = None) -> dict[str, Any]:
    return {
        "product_id": p.product_id,
        "tenant_id": p.tenant_id,
        "merchant_id": p.merchant_id,
        "merchant_name": merchant_name or p.merchant_id,
        "sku": p.sku,
        "title": p.title,
        "description": p.description,
        "category": p.category,
        "price_egp": str(to_decimal(p.price_egp)),
        "stock_qty": p.stock_qty,
        "status": p.status,
        "image_url": p.image_url,
        "key_selling_points": p.key_selling_points,
        "target_audience": p.target_audience,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


def _serialize_offer_row(o: Offer) -> dict[str, Any]:
    return {
        "offer_id": o.offer_id,
        "tenant_id": o.tenant_id,
        "merchant_id": o.merchant_id,
        "product_id": o.product_id,
        "title": o.title,
        "offer_type": o.offer_type,
        "discount_value": str(to_decimal(o.discount_value)),
        "bnpl_months": o.bnpl_months,
        "promo_code": o.promo_code,
        "starts_at": o.starts_at.isoformat() if o.starts_at else None,
        "ends_at": o.ends_at.isoformat() if o.ends_at else None,
        "status": compute_offer_status(o),
    }


# ---------------------------------------------------------------------------
# Merchant Portal: Profile & Webhook Settings
# ---------------------------------------------------------------------------
@router.get("/api/merchant/profile")
def get_merchant_profile(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    merchant_id = _require_merchant_or_staff(auth)
    merchant = (
        db.query(Merchant)
        .filter(Merchant.merchant_id == merchant_id, Merchant.tenant_id == auth.tenant_id)
        .first()
    )
    if not merchant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "MERCHANT_NOT_FOUND", "message": "Merchant profile not found."},
        )
    return {
        "tenant_id": merchant.tenant_id,
        "merchant_id": merchant.merchant_id,
        "name": merchant.name,
        "webhook_url": "/api/merchant/webhook/sync",
        "webhook_secret": merchant.webhook_secret,
        "signature_header": "X-Webhook-Signature",
    }


# ---------------------------------------------------------------------------
# Merchant Portal: Products CRUD
# ---------------------------------------------------------------------------
class ProductUpsertRequest(BaseModel):
    sku: str
    title: str
    description: str = ""
    category: str
    price_egp: str | float | int
    stock_qty: int = 1
    status: str | None = None
    image_url: str = ""
    key_selling_points: str = ""
    target_audience: str = ""


@router.get("/api/merchant/products")
def list_merchant_products(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    merchant_id = _require_merchant_or_staff(auth)
    q = db.query(Product).filter(Product.tenant_id == auth.tenant_id)
    if auth.role == "merchant":
        q = q.filter(Product.merchant_id == merchant_id)
    rows = q.order_by(Product.created_at.desc()).all()
    merchants = {
        m.merchant_id: m.name
        for m in db.query(Merchant).filter(Merchant.tenant_id == auth.tenant_id).all()
    }
    return {
        "tenant_id": auth.tenant_id,
        "merchant_id": merchant_id,
        "products": [_serialize_product(p, merchants.get(p.merchant_id)) for p in rows],
    }


@router.post("/api/merchant/products", status_code=status.HTTP_201_CREATED)
def create_merchant_product(
    req: ProductUpsertRequest,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    merchant_id = _require_merchant_or_staff(auth)
    try:
        price = to_decimal(req.price_egp)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"code": "INVALID_PRICE", "message": str(exc)}) from exc
    if price <= Decimal("0.00"):
        raise HTTPException(status_code=400, detail={"code": "INVALID_PRICE", "message": "Price must be > 0."})
    if req.stock_qty < 0:
        raise HTTPException(status_code=400, detail={"code": "INVALID_STOCK", "message": "Stock cannot be negative."})

    pid = f"PRD-{uuid.uuid4().hex[:8].upper()}"
    derived_status = req.status or ("ACTIVE" if req.stock_qty > 0 else "OUT_OF_STOCK")
    if req.stock_qty == 0 and derived_status == "ACTIVE":
        derived_status = "OUT_OF_STOCK"

    image_url = req.image_url.strip() or f"https://placehold.co/480x320/1D1D1F/F6F2EA?text={req.title[:18].replace(' ', '+')}"
    prod = Product(
        product_id=pid,
        tenant_id=auth.tenant_id,
        merchant_id=merchant_id,
        sku=req.sku.strip(),
        title=req.title.strip(),
        description=req.description.strip(),
        category=req.category.strip(),
        price_egp=str(price),
        stock_qty=req.stock_qty,
        status=derived_status,
        image_url=image_url,
        key_selling_points=req.key_selling_points.strip(),
        target_audience=req.target_audience.strip(),
    )
    db.add(prod)
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action="MERCHANT_PRODUCT_CREATED",
            target_id=pid,
            details=f"merchant={merchant_id}, price={price}",
        )
    )
    db.commit()

    product_rag_store.upsert_product(
        tenant_id=prod.tenant_id,
        product_id=prod.product_id,
        merchant_id=prod.merchant_id,
        title=prod.title,
        description=prod.description,
        category=prod.category,
        key_selling_points=prod.key_selling_points,
        target_audience=prod.target_audience,
    )
    return _serialize_product(prod)


@router.put("/api/merchant/products/{product_id}")
def update_merchant_product(
    product_id: str,
    req: ProductUpsertRequest,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    _require_merchant_or_staff(auth)
    prod = db.query(Product).filter(Product.product_id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."})
    verify_merchant_ownership(auth, prod.tenant_id, prod.merchant_id)

    try:
        price = to_decimal(req.price_egp)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"code": "INVALID_PRICE", "message": str(exc)}) from exc
    if price <= Decimal("0.00") or req.stock_qty < 0:
        raise HTTPException(status_code=400, detail={"code": "INVALID_INPUT", "message": "Price must be > 0 and stock >= 0."})

    prod.sku = req.sku.strip()
    prod.title = req.title.strip()
    prod.description = req.description.strip()
    prod.category = req.category.strip()
    prod.price_egp = str(price)
    prod.stock_qty = req.stock_qty
    prod.status = req.status or ("ACTIVE" if req.stock_qty > 0 else "OUT_OF_STOCK")
    if req.image_url.strip():
        prod.image_url = req.image_url.strip()
    prod.key_selling_points = req.key_selling_points.strip()
    prod.target_audience = req.target_audience.strip()
    prod.updated_at = datetime.now(timezone.utc)
    db.commit()

    product_rag_store.upsert_product(
        tenant_id=prod.tenant_id,
        product_id=prod.product_id,
        merchant_id=prod.merchant_id,
        title=prod.title,
        description=prod.description,
        category=prod.category,
        key_selling_points=prod.key_selling_points,
        target_audience=prod.target_audience,
    )
    return _serialize_product(prod)


@router.delete("/api/merchant/products/{product_id}")
def delete_merchant_product(
    product_id: str,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    _require_merchant_or_staff(auth)
    prod = db.query(Product).filter(Product.product_id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."})
    verify_merchant_ownership(auth, prod.tenant_id, prod.merchant_id)

    db.delete(prod)
    db.commit()
    product_rag_store.remove_product(auth.tenant_id, product_id)
    return {"deleted": True, "product_id": product_id}


# ---------------------------------------------------------------------------
# Merchant Portal: Bulk Upload Template & CSV/Excel Import
# ---------------------------------------------------------------------------
@router.get("/api/merchant/products/template")
def download_product_template(auth: AuthContext = Depends(resolve_auth_context)):
    _require_merchant_or_staff(auth)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "sku",
            "title",
            "category",
            "price_egp",
            "stock_qty",
            "description",
            "key_selling_points",
            "target_audience",
            "image_url",
        ]
    )
    writer.writerow(
        [
            "SAM-TAB-S9",
            "Samsung Galaxy Tab S9 FE",
            "Tablets",
            "13500.00",
            "10",
            "10.9-inch tablet with S Pen included",
            "S Pen in box, IP68 water resistant, 12-hour battery",
            "Students and note-takers",
            "",
        ]
    )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="products_template.csv"'},
    )


@router.post("/api/merchant/products/bulk-upload")
async def bulk_upload_products(
    file: UploadFile = File(...),
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    merchant_id = _require_merchant_or_staff(auth)
    filename = (file.filename or "upload.csv").lower()
    raw_bytes = await file.read()

    rows: list[dict[str, Any]] = []
    if filename.endswith(".csv"):
        text = raw_bytes.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        rows = [dict(r) for r in reader]
    elif filename.endswith((".xlsx", ".xls")):
        try:
            import pandas as pd  # noqa: PLC0415

            df = pd.read_excel(io.BytesIO(raw_bytes))
            rows = df.fillna("").to_dict(orient="records")
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail={"code": "EXCEL_PARSE_ERROR", "message": f"Could not parse Excel file: {exc}"},
            ) from exc
    else:
        raise HTTPException(
            status_code=400,
            detail={"code": "UNSUPPORTED_FILE", "message": "Only CSV and Excel (.xlsx) files are supported."},
        )

    created_ids: list[str] = []
    errors: list[dict[str, Any]] = []

    for idx, r in enumerate(rows, start=2):
        sku = str(r.get("sku", "")).strip()
        title = str(r.get("title", "")).strip()
        category = str(r.get("category", "")).strip()
        price_raw = str(r.get("price_egp", "")).strip()
        stock_raw = str(r.get("stock_qty", "0")).strip()

        row_errs: list[str] = []
        if not sku:
            row_errs.append("Missing sku")
        if not title:
            row_errs.append("Missing title")
        if not category:
            row_errs.append("Missing category")
        try:
            price = to_decimal(price_raw)
            if price <= Decimal("0.00"):
                row_errs.append("price_egp must be > 0")
        except Exception:
            row_errs.append(f"Invalid price_egp: {price_raw!r}")
            price = Decimal("0.00")
        try:
            stock = int(float(stock_raw))
            if stock < 0:
                row_errs.append("stock_qty cannot be negative")
        except Exception:
            row_errs.append(f"Invalid stock_qty: {stock_raw!r}")
            stock = 0

        if row_errs:
            errors.append({"row": idx, "sku": sku, "errors": row_errs})
            continue

        pid = f"PRD-{uuid.uuid4().hex[:8].upper()}"
        img = str(r.get("image_url", "")).strip() or f"https://placehold.co/480x320/1D1D1F/F6F2EA?text={title[:18].replace(' ', '+')}"
        prod = Product(
            product_id=pid,
            tenant_id=auth.tenant_id,
            merchant_id=merchant_id,
            sku=sku,
            title=title,
            description=str(r.get("description", "")).strip(),
            category=category,
            price_egp=str(price),
            stock_qty=stock,
            status="ACTIVE" if stock > 0 else "OUT_OF_STOCK",
            image_url=img,
            key_selling_points=str(r.get("key_selling_points", "")).strip(),
            target_audience=str(r.get("target_audience", "")).strip(),
        )
        db.add(prod)
        created_ids.append(pid)
        product_rag_store.upsert_product(
            tenant_id=prod.tenant_id,
            product_id=prod.product_id,
            merchant_id=prod.merchant_id,
            title=prod.title,
            description=prod.description,
            category=prod.category,
            key_selling_points=prod.key_selling_points,
            target_audience=prod.target_audience,
            rebuild_tfidf=False,
        )

    db.commit()
    if created_ids:
        product_rag_store._rebuild_tfidf(auth.tenant_id)

    return {
        "tenant_id": auth.tenant_id,
        "merchant_id": merchant_id,
        "total_rows": len(rows),
        "imported_count": len(created_ids),
        "error_count": len(errors),
        "created_product_ids": created_ids,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Merchant Portal: HMAC-Signed Webhook Sync
# ---------------------------------------------------------------------------
@router.post("/api/merchant/webhook/sync")
async def merchant_webhook_sync(
    request: Request,
    x_merchant_id: str | None = Header(default=None),
    x_webhook_signature: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Receive HMAC-SHA256 signed product catalog updates from merchant ERP/storefront."""
    if not x_merchant_id or not x_webhook_signature:
        raise HTTPException(
            status_code=401,
            detail={"code": "WEBHOOK_AUTH_REQUIRED", "message": "Missing X-Merchant-Id or X-Webhook-Signature header."},
        )
    merchant = db.query(Merchant).filter(Merchant.merchant_id == x_merchant_id).first()
    if not merchant:
        raise HTTPException(status_code=404, detail={"code": "MERCHANT_NOT_FOUND", "message": "Unknown merchant."})

    raw_body = await request.body()
    expected = hmac.new(merchant.webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_webhook_signature.strip()):
        raise HTTPException(status_code=403, detail={"code": "INVALID_SIGNATURE", "message": "Invalid webhook signature."})

    payload = json.loads(raw_body.decode("utf-8"))
    items = payload.get("products", [])
    upserted = 0
    for item in items:
        sku = str(item.get("sku", "")).strip()
        if not sku:
            continue
        existing = (
            db.query(Product)
            .filter(
                Product.tenant_id == merchant.tenant_id,
                Product.merchant_id == merchant.merchant_id,
                Product.sku == sku,
            )
            .first()
        )
        price = to_decimal(item.get("price_egp", "0"))
        stock = int(item.get("stock_qty", 0))
        if existing:
            existing.title = str(item.get("title", existing.title))
            existing.price_egp = str(price)
            existing.stock_qty = stock
            existing.status = "ACTIVE" if stock > 0 else "OUT_OF_STOCK"
            existing.updated_at = datetime.now(timezone.utc)
            target = existing
        else:
            target = Product(
                product_id=f"PRD-{uuid.uuid4().hex[:8].upper()}",
                tenant_id=merchant.tenant_id,
                merchant_id=merchant.merchant_id,
                sku=sku,
                title=str(item.get("title", sku)),
                description=str(item.get("description", "")),
                category=str(item.get("category", "General")),
                price_egp=str(price),
                stock_qty=stock,
                status="ACTIVE" if stock > 0 else "OUT_OF_STOCK",
                image_url=str(item.get("image_url", "")),
                key_selling_points=str(item.get("key_selling_points", "")),
                target_audience=str(item.get("target_audience", "")),
            )
            db.add(target)
        upserted += 1
        product_rag_store.upsert_product(
            tenant_id=target.tenant_id,
            product_id=target.product_id,
            merchant_id=target.merchant_id,
            title=target.title,
            description=target.description,
            category=target.category,
            key_selling_points=target.key_selling_points,
            target_audience=target.target_audience,
            rebuild_tfidf=False,
        )
    db.commit()
    if upserted:
        product_rag_store._rebuild_tfidf(merchant.tenant_id)
    return {"ok": True, "merchant_id": merchant.merchant_id, "upserted": upserted}


# ---------------------------------------------------------------------------
# Merchant Portal: Offers & BNPL Plans CRUD
# ---------------------------------------------------------------------------
class OfferCreateRequest(BaseModel):
    product_id: str | None = None
    title: str
    offer_type: str  # percentage_discount | fixed_discount | zero_interest_bnpl | promo_code
    discount_value: str | float | int = "0.00"
    bnpl_months: int | None = None
    promo_code: str | None = None
    starts_at: str
    ends_at: str


@router.get("/api/merchant/offers")
def list_merchant_offers(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    merchant_id = _require_merchant_or_staff(auth)
    q = db.query(Offer).filter(Offer.tenant_id == auth.tenant_id)
    if auth.role == "merchant":
        q = q.filter(Offer.merchant_id == merchant_id)
    rows = q.order_by(Offer.created_at.desc()).all()
    return {
        "tenant_id": auth.tenant_id,
        "merchant_id": merchant_id,
        "offers": [_serialize_offer_row(o) for o in rows],
    }


@router.post("/api/merchant/offers", status_code=status.HTTP_201_CREATED)
def create_merchant_offer(
    req: OfferCreateRequest,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    merchant_id = _require_merchant_or_staff(auth)
    if req.offer_type not in ALLOWED_OFFER_TYPES:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_OFFER_TYPE", "message": f"offer_type must be one of {sorted(ALLOWED_OFFER_TYPES)}"},
        )
    starts_at = _parse_iso_dt(req.starts_at)
    ends_at = _parse_iso_dt(req.ends_at)
    if ends_at <= starts_at:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_DATE_RANGE", "message": "ends_at must be after starts_at."},
        )

    if req.product_id:
        prod = db.query(Product).filter(Product.product_id == req.product_id).first()
        if not prod:
            raise HTTPException(status_code=404, detail={"code": "PRODUCT_NOT_FOUND", "message": "Target product not found."})
        verify_merchant_ownership(auth, prod.tenant_id, prod.merchant_id)

    dval = to_decimal(req.discount_value)
    if dval < Decimal("0.00"):
        raise HTTPException(status_code=400, detail={"code": "INVALID_DISCOUNT", "message": "discount_value cannot be negative."})

    oid = f"OFF-{uuid.uuid4().hex[:8].upper()}"
    row = Offer(
        offer_id=oid,
        tenant_id=auth.tenant_id,
        merchant_id=merchant_id,
        product_id=req.product_id or None,
        title=req.title.strip(),
        offer_type=req.offer_type,
        discount_value=str(dval),
        bnpl_months=req.bnpl_months,
        promo_code=req.promo_code.strip().upper() if req.promo_code else None,
        starts_at=starts_at,
        ends_at=ends_at,
    )
    db.add(row)
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action="MERCHANT_OFFER_CREATED",
            target_id=oid,
            details=f"type={req.offer_type}, product={req.product_id or 'ALL'}",
        )
    )
    db.commit()
    return _serialize_offer_row(row)


@router.delete("/api/merchant/offers/{offer_id}")
def delete_merchant_offer(
    offer_id: str,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    _require_merchant_or_staff(auth)
    row = db.query(Offer).filter(Offer.offer_id == offer_id).first()
    if not row:
        raise HTTPException(status_code=404, detail={"code": "OFFER_NOT_FOUND", "message": "Offer not found."})
    verify_merchant_ownership(auth, row.tenant_id, row.merchant_id)
    db.delete(row)
    db.commit()
    return {"deleted": True, "offer_id": offer_id}


# ---------------------------------------------------------------------------
# Client Portal: Credit-Limit Aware Marketplace Feed & Hot Deals
# ---------------------------------------------------------------------------
@router.get("/api/marketplace/feed")
def get_marketplace_feed(
    q: str | None = None,
    category: str | None = None,
    merchant_id: str | None = None,
    within_limit: bool = True,
    sort: str = "lowest_monthly",
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    """Credit-limit aware Marketplace feed strictly scoped to auth.tenant_id & server buying power."""
    buying_power = get_customer_buying_power(db, auth)
    credit_limit = buying_power["available_credit_limit_egp"]

    all_merchants = db.query(Merchant).filter(Merchant.tenant_id == auth.tenant_id).all()
    merchant_map = {m.merchant_id: m.name for m in all_merchants}

    prod_q = db.query(Product).filter(
        Product.tenant_id == auth.tenant_id,
        Product.stock_qty > 0,
        Product.status == "ACTIVE",
    )
    all_active_products = prod_q.all()
    categories = sorted({p.category for p in all_active_products})

    if category and category.lower() != "all":
        all_active_products = [p for p in all_active_products if p.category.lower() == category.lower()]
    if merchant_id and merchant_id.lower() != "all":
        all_active_products = [p for p in all_active_products if p.merchant_id == merchant_id]
    if q and q.strip():
        ql = q.strip().lower()
        all_active_products = [
            p
            for p in all_active_products
            if ql in f"{p.title} {p.description} {p.category} {p.key_selling_points} {merchant_map.get(p.merchant_id, '')}".lower()
        ]

    enriched: list[dict[str, Any]] = []
    hot_deals: list[dict[str, Any]] = []

    for p in all_active_products:
        active_offers = get_active_offers(db, auth, merchant_id=p.merchant_id, product_id=p.product_id)
        best_offer = active_offers[0] if active_offers else None
        calc = calculate_installments(
            price=to_decimal(p.price_egp),
            user_credit_limit=credit_limit,
            offer=best_offer,
        )
        lead_plan = calc["recommended_plan"]
        lowest_plan = calc["lowest_monthly_plan"]

        item = {
            **_serialize_product(p, merchant_map.get(p.merchant_id)),
            "effective_price_egp": calc["effective_price_egp"],
            "discount_egp": calc["discount_egp"],
            "affordable": calc["affordable"],
            "active_offer": best_offer,
            "recommended_plan": lead_plan,
            "lowest_monthly_egp": lowest_plan["monthly_installment_egp"],
            "lead_monthly_egp": lead_plan["monthly_installment_egp"],
            "lead_plan_label": lead_plan["plan_label"],
            "lead_plan_label_ar": lead_plan["plan_label_ar"],
            "is_zero_interest": bool(lead_plan["is_zero_interest"]),
        }
        if best_offer:
            hot_deals.append(
                {
                    "offer_id": best_offer["offer_id"],
                    "offer_title": best_offer["title"],
                    "offer_type": best_offer["offer_type"],
                    "ends_at": best_offer["ends_at"],
                    "product_id": p.product_id,
                    "product_title": p.title,
                    "merchant_name": merchant_map.get(p.merchant_id, p.merchant_id),
                    "image_url": p.image_url,
                    "effective_price_egp": calc["effective_price_egp"],
                    "monthly_installment_egp": lead_plan["monthly_installment_egp"],
                    "plan_label": lead_plan["plan_label"],
                    "plan_label_ar": lead_plan["plan_label_ar"],
                    "affordable": calc["affordable"],
                }
            )
        if not within_limit or calc["affordable"]:
            enriched.append(item)

    if sort == "price_asc":
        enriched.sort(key=lambda x: to_decimal(x["effective_price_egp"]))
    elif sort == "price_desc":
        enriched.sort(key=lambda x: to_decimal(x["effective_price_egp"]), reverse=True)
    else:
        enriched.sort(key=lambda x: to_decimal(x["lead_monthly_egp"]))

    return {
        "tenant_id": auth.tenant_id,
        "customer_id": buying_power["customer_id"],
        "credit_limit_egp": str(buying_power["credit_limit_egp"]),
        "available_credit_limit_egp": str(credit_limit),
        "within_limit_only": within_limit,
        "hot_deals": hot_deals[:6],
        "categories": categories,
        "merchants": [{"merchant_id": m.merchant_id, "name": m.name} for m in all_merchants],
        "products": enriched,
    }


@router.get("/api/marketplace/products/{product_id}")
def get_marketplace_product_detail(
    product_id: str,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    prod = (
        db.query(Product)
        .filter(Product.product_id == product_id, Product.tenant_id == auth.tenant_id)
        .first()
    )
    if not prod:
        raise HTTPException(status_code=404, detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."})
    buying_power = get_customer_buying_power(db, auth)
    offers = get_active_offers(db, auth, merchant_id=prod.merchant_id, product_id=prod.product_id)
    best_offer = offers[0] if offers else None
    calc = calculate_installments(
        price=to_decimal(prod.price_egp),
        user_credit_limit=buying_power["available_credit_limit_egp"],
        offer=best_offer,
    )
    merchant = db.query(Merchant).filter(Merchant.merchant_id == prod.merchant_id).first()
    return {
        "product": _serialize_product(prod, merchant.name if merchant else prod.merchant_id),
        "active_offers": offers,
        "installment_options": calc,
    }


@router.get("/api/checkout/{token}")
def get_checkout_reservation(
    token: str,
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    res = (
        db.query(CheckoutReservation)
        .filter(CheckoutReservation.token == token, CheckoutReservation.tenant_id == auth.tenant_id)
        .first()
    )
    if not res:
        raise HTTPException(status_code=404, detail={"code": "RESERVATION_NOT_FOUND", "message": "Checkout link not found."})
    if auth.role == "customer" and auth.customer_id and res.customer_id != auth.customer_id:
        raise HTTPException(status_code=403, detail={"code": "CROSS_CUSTOMER_FORBIDDEN", "message": "Access denied."})
    prod = db.query(Product).filter(Product.product_id == res.product_id).first()
    return {
        "reservation_id": res.reservation_id,
        "token": res.token,
        "product_id": res.product_id,
        "product_title": prod.title if prod else res.product_id,
        "plan_id": res.plan_id,
        "months": res.months,
        "total_price_egp": res.total_price_egp,
        "monthly_installment_egp": res.monthly_installment_egp,
        "status": res.status,
        "expires_at": res.expires_at.isoformat() if res.expires_at else None,
    }
