"""Deterministic Sales Agent tools strictly scoped to authenticated tenant_id & customer_id.

All monetary math uses Python Decimal and delegates to src.tools.calculator.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any
import uuid

from sqlalchemy.orm import Session

from src.db.models import AuditLog, CheckoutReservation, CustomerProfile, Merchant, Offer, Product
from src.rag.indexer import product_rag_store
from src.security.auth import AuthContext
from src.tools.calculator import calculate

TWO_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")

# Standard BNPL plans (tenure_months -> annual flat interest rate %)
STANDARD_BNPL_PLANS: list[tuple[str, int, Decimal]] = [
    ("PLAN-6M", 6, Decimal("12.00")),
    ("PLAN-12M", 12, Decimal("18.00")),
    ("PLAN-18M", 18, Decimal("22.00")),
    ("PLAN-24M", 24, Decimal("24.00")),
]


def _round2(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def to_decimal(value: Decimal | str | int | float) -> Decimal:
    """Safely convert numeric or string values to exact Decimal without float precision drift."""
    if isinstance(value, Decimal):
        return _round2(value)
    try:
        return _round2(Decimal(str(value).strip().replace(",", "")))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid monetary decimal value: {value!r}") from exc


def _to_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_offer_status(offer: Offer, now: datetime | None = None) -> str:
    """Return live status: SCHEDULED | ACTIVE | EXPIRED."""
    ref = _to_utc(now)
    starts = _to_utc(offer.starts_at)
    ends = _to_utc(offer.ends_at)
    if ref < starts:
        return "SCHEDULED"
    if ref > ends:
        return "EXPIRED"
    return "ACTIVE"


def get_customer_buying_power(db: Session, auth: AuthContext) -> dict[str, Any]:
    """Read server-authoritative customer credit limit from DB (never trust user input)."""
    if auth.customer_id:
        profile = (
            db.query(CustomerProfile)
            .filter(
                CustomerProfile.tenant_id == auth.tenant_id,
                CustomerProfile.customer_id == auth.customer_id,
            )
            .first()
        )
        if profile:
            return {
                "customer_id": profile.customer_id,
                "full_name": profile.full_name,
                "credit_limit_egp": to_decimal(profile.credit_limit_egp),
                "available_credit_limit_egp": to_decimal(profile.available_credit_limit_egp),
            }
    # Staff testing or unseeded demo customer fallback (conservative default)
    return {
        "customer_id": auth.customer_id or auth.user_id,
        "full_name": auth.user_id,
        "credit_limit_egp": Decimal("18000.00"),
        "available_credit_limit_egp": Decimal("18000.00"),
    }


def _ensure_product_rag_synced(db: Session, tenant_id: str) -> None:
    if tenant_id not in product_rag_store._items or not product_rag_store._items[tenant_id]:
        rows = db.query(Product).filter(Product.tenant_id == tenant_id).all()
        if rows:
            product_rag_store.sync_from_db(rows)


def _serialize_offer(o: Offer, now: datetime | None = None) -> dict[str, Any]:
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
        "starts_at": _to_utc(o.starts_at).isoformat(),
        "ends_at": _to_utc(o.ends_at).isoformat(),
        "status": compute_offer_status(o, now=now),
    }


# ---------------------------------------------------------------------------
# Tool 1: search_products
# ---------------------------------------------------------------------------
def search_products(
    db: Session,
    auth: AuthContext,
    query: str,
    max_price: Decimal | None = None,
    category: str | None = None,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Hybrid ChromaDB + SQLite product search returning in-stock tenant products + AI metadata."""
    _ensure_product_rag_synced(db, auth.tenant_id)

    q_db = db.query(Product).filter(
        Product.tenant_id == auth.tenant_id,
        Product.stock_qty > 0,
        Product.status == "ACTIVE",
    )
    if category and category.strip() and category.strip().lower() != "all":
        q_db = q_db.filter(Product.category.ilike(f"%{category.strip()}%"))

    candidates = q_db.all()
    if max_price is not None:
        max_dec = to_decimal(max_price)
        candidates = [p for p in candidates if to_decimal(p.price_egp) <= max_dec]

    if not candidates:
        return []

    merchants = {
        m.merchant_id: m.name
        for m in db.query(Merchant).filter(Merchant.tenant_id == auth.tenant_id).all()
    }
    by_id = {p.product_id: p for p in candidates}

    # Hybrid ranking: ChromaDB + TF-IDF semantic score + SQLite keyword boost
    semantic_hits = product_rag_store.search(auth.tenant_id, query, top_k=max(top_k * 3, 12)) if query.strip() else []
    score_map: dict[str, float] = {pid: sc for pid, sc in semantic_hits if pid in by_id}

    q_low = query.strip().lower()
    tokens = [t for t in q_low.split() if len(t) >= 2]
    for pid, p in by_id.items():
        hay = f"{p.title} {p.description} {p.category} {p.key_selling_points} {p.target_audience}".lower()
        kw_boost = 0.0
        if q_low and q_low in hay:
            kw_boost += 0.45
        elif tokens:
            hits = sum(1 for t in tokens if t in hay)
            if hits:
                kw_boost += 0.35 * (hits / len(tokens))
        if pid in score_map or kw_boost > 0 or not q_low:
            score_map[pid] = round(score_map.get(pid, 0.0) + kw_boost, 4)

    ranked_ids = sorted(
        score_map.keys() if score_map else list(by_id.keys()),
        key=lambda pid: (score_map.get(pid, 0.0), -float(to_decimal(by_id[pid].price_egp))),
        reverse=True,
    )

    results: list[dict[str, Any]] = []
    for pid in ranked_ids[:top_k]:
        p = by_id[pid]
        results.append(
            {
                "product_id": p.product_id,
                "tenant_id": p.tenant_id,
                "merchant_id": p.merchant_id,
                "merchant_name": merchants.get(p.merchant_id, p.merchant_id),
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
                "relevance_score": score_map.get(pid, 0.0),
            }
        )
    return results


# ---------------------------------------------------------------------------
# Tool 2: get_active_offers
# ---------------------------------------------------------------------------
def get_active_offers(
    db: Session,
    auth: AuthContext,
    merchant_id: str | None = None,
    product_id: str | None = None,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Return ONLY currently valid offers (starts_at <= now <= ends_at) for auth.tenant_id."""
    ref = _to_utc(now)
    q = db.query(Offer).filter(Offer.tenant_id == auth.tenant_id)
    if merchant_id:
        q = q.filter(Offer.merchant_id == merchant_id)

    rows = q.all()
    active: list[dict[str, Any]] = []
    for o in rows:
        starts = _to_utc(o.starts_at)
        ends = _to_utc(o.ends_at)
        if not (starts <= ref <= ends):
            continue
        if product_id is not None:
            # Include exact product offers and merchant-wide offers (product_id is None)
            if o.product_id is not None and o.product_id != product_id:
                continue
        active.append(_serialize_offer(o, now=ref))

    # Prefer product-specific offers first, then 0% BNPL, then highest discount
    active.sort(
        key=lambda item: (
            1 if item["product_id"] is not None else 0,
            1 if item["offer_type"] == "zero_interest_bnpl" else 0,
            Decimal(item["discount_value"]),
        ),
        reverse=True,
    )
    return active


# ---------------------------------------------------------------------------
# Tool 3: calculate_installments
# ---------------------------------------------------------------------------
def calculate_installments(
    price: Decimal | str | int | float,
    user_credit_limit: Decimal | str | int | float,
    offer_id: str | None = None,
    *,
    db: Session | None = None,
    auth: AuthContext | None = None,
    offer: dict[str, Any] | Offer | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Deterministic BNPL installment calculator backed by Python Decimal.

    - Strictly validates offer validity (starts_at <= now <= ends_at) and ignores expired/unstarted offers.
    - Delegates every plan calculation to src.tools.calculator.calculate('simple_flat_rate', ...).
    """
    ref = _to_utc(now)
    base_price = to_decimal(price)
    credit_limit = to_decimal(user_credit_limit)
    if base_price <= ZERO:
        raise ValueError("Product price must be greater than zero.")

    resolved_offer: dict[str, Any] | None = None
    offer_rejected_reason: str | None = None

    if offer is not None:
        if isinstance(offer, Offer):
            if compute_offer_status(offer, now=ref) == "ACTIVE":
                resolved_offer = _serialize_offer(offer, now=ref)
            else:
                offer_rejected_reason = f"Offer {offer.offer_id} is {compute_offer_status(offer, now=ref)}."
        else:
            starts = _to_utc(datetime.fromisoformat(str(offer["starts_at"])))
            ends = _to_utc(datetime.fromisoformat(str(offer["ends_at"])))
            if starts <= ref <= ends:
                resolved_offer = offer
            else:
                offer_rejected_reason = f"Offer {offer.get('offer_id')} is not active."
    elif offer_id and db is not None and auth is not None:
        row = (
            db.query(Offer)
            .filter(Offer.offer_id == offer_id, Offer.tenant_id == auth.tenant_id)
            .first()
        )
        if row and compute_offer_status(row, now=ref) == "ACTIVE":
            resolved_offer = _serialize_offer(row, now=ref)
        elif row:
            offer_rejected_reason = f"Offer {offer_id} is {compute_offer_status(row, now=ref)}."
        else:
            offer_rejected_reason = f"Offer {offer_id} not found for tenant."

    # Apply valid discount using exact Decimal math
    discount_egp = ZERO
    zero_interest_months: int | None = None
    if resolved_offer:
        otype = resolved_offer["offer_type"]
        dval = to_decimal(resolved_offer.get("discount_value", "0.00"))
        if otype in ("percentage_discount", "promo_code") and dval > ZERO:
            pct = min(dval, Decimal("90.00"))
            discount_egp = _round2(base_price * (pct / Decimal("100")))
        elif otype == "fixed_discount" and dval > ZERO:
            discount_egp = min(dval, base_price - Decimal("1.00"))
        elif otype == "zero_interest_bnpl":
            zero_interest_months = int(resolved_offer.get("bnpl_months") or 12)

    effective_price = _round2(max(Decimal("0.01"), base_price - discount_egp))
    affordable = effective_price <= credit_limit

    plans: list[dict[str, Any]] = []
    seen_months: set[int] = set()

    # If a 0% BNPL offer is active, include it prominently as the lead plan
    if zero_interest_months and zero_interest_months > 0:
        seen_months.add(zero_interest_months)
        calc = calculate(
            "simple_flat_rate",
            principal_egp=str(effective_price),
            annual_rate_percent="0.00",
            months=zero_interest_months,
        )
        plans.append(
            {
                "plan_id": f"PLAN-{zero_interest_months}M-0PCT",
                "months": zero_interest_months,
                "annual_rate_percent": "0.00",
                "is_zero_interest": True,
                "total_payable_egp": calc["exact_total_egp"],
                "total_interest_egp": "0.00",
                "monthly_installment_egp": calc["indicative_monthly_egp"],
                "rounding_difference_egp": calc["rounding_difference_egp"],
                "plan_label": f"{zero_interest_months} months @ 0% interest",
                "plan_label_ar": f"{zero_interest_months} شهر بدون فوائد (0%)",
                "eligible": affordable,
            }
        )

    for plan_id, months, rate in STANDARD_BNPL_PLANS:
        if months in seen_months:
            continue
        calc = calculate(
            "simple_flat_rate",
            principal_egp=str(effective_price),
            annual_rate_percent=str(rate),
            months=months,
        )
        total_payable = to_decimal(calc["exact_total_egp"])
        interest_egp = _round2(total_payable - effective_price)
        plans.append(
            {
                "plan_id": plan_id,
                "months": months,
                "annual_rate_percent": str(rate),
                "is_zero_interest": False,
                "total_payable_egp": calc["exact_total_egp"],
                "total_interest_egp": str(interest_egp),
                "monthly_installment_egp": calc["indicative_monthly_egp"],
                "rounding_difference_egp": calc["rounding_difference_egp"],
                "plan_label": f"{months} months @ {rate}% flat",
                "plan_label_ar": f"{months} شهر بفائدة {rate}%",
                "eligible": affordable,
            }
        )

    # Recommended plan: 0% plan if available, else 12-month standard plan
    recommended = next((p for p in plans if p["is_zero_interest"]), None) or next(
        (p for p in plans if p["months"] == 12), plans[0]
    )
    lowest_monthly = min(plans, key=lambda p: to_decimal(p["monthly_installment_egp"]))

    return {
        "base_price_egp": str(base_price),
        "discount_egp": str(discount_egp),
        "effective_price_egp": str(effective_price),
        "user_credit_limit_egp": str(credit_limit),
        "affordable": affordable,
        "shortfall_egp": str(_round2(max(ZERO, effective_price - credit_limit))),
        "applied_offer": resolved_offer,
        "offer_rejected_reason": offer_rejected_reason,
        "recommended_plan": recommended,
        "lowest_monthly_plan": lowest_monthly,
        "plans": plans,
    }


# ---------------------------------------------------------------------------
# Tool 4: generate_checkout_link
# ---------------------------------------------------------------------------
def generate_checkout_link(
    db: Session,
    auth: AuthContext,
    product_id: str,
    plan_id: str,
    offer_id: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Validate stock, active offer, and server-side credit limit, then issue a secure checkout token."""
    ref = _to_utc(now)
    product = (
        db.query(Product)
        .filter(Product.product_id == product_id, Product.tenant_id == auth.tenant_id)
        .first()
    )
    if not product:
        return {"ok": False, "error_code": "PRODUCT_NOT_FOUND", "message": "Product not found in tenant catalog."}
    if product.stock_qty <= 0 or product.status != "ACTIVE":
        return {"ok": False, "error_code": "OUT_OF_STOCK", "message": "Product is currently out of stock."}

    buying_power = get_customer_buying_power(db, auth)
    credit_limit = buying_power["available_credit_limit_egp"]

    # Validate explicit offer_id if provided, otherwise auto-select best active offer
    chosen_offer: dict[str, Any] | None = None
    if offer_id:
        active_offers = get_active_offers(db, auth, merchant_id=product.merchant_id, product_id=product.product_id, now=ref)
        chosen_offer = next((o for o in active_offers if o["offer_id"] == offer_id), None)
        if not chosen_offer:
            return {"ok": False, "error_code": "OFFER_EXPIRED_OR_INVALID", "message": "Offer is expired or not valid for this product."}
    else:
        active_offers = get_active_offers(db, auth, merchant_id=product.merchant_id, product_id=product.product_id, now=ref)
        chosen_offer = active_offers[0] if active_offers else None

    calc = calculate_installments(
        price=to_decimal(product.price_egp),
        user_credit_limit=credit_limit,
        offer=chosen_offer,
        now=ref,
    )
    if not calc["affordable"]:
        return {
            "ok": False,
            "error_code": "INSUFFICIENT_CREDIT_LIMIT",
            "message": f"Effective price {calc['effective_price_egp']} EGP exceeds available credit limit {calc['user_credit_limit_egp']} EGP.",
            "available_credit_limit_egp": calc["user_credit_limit_egp"],
            "effective_price_egp": calc["effective_price_egp"],
        }

    selected_plan = next((p for p in calc["plans"] if p["plan_id"] == plan_id), None) or calc["recommended_plan"]

    res_id = f"RES-{uuid.uuid4().hex[:8].upper()}"
    token = f"chk_{uuid.uuid4().hex[:16]}"
    checkout_url = f"/marketplace?checkout={token}&product_id={product.product_id}&plan={selected_plan['plan_id']}"

    row = CheckoutReservation(
        reservation_id=res_id,
        token=token,
        tenant_id=auth.tenant_id,
        customer_id=buying_power["customer_id"],
        product_id=product.product_id,
        offer_id=chosen_offer["offer_id"] if chosen_offer else None,
        plan_id=selected_plan["plan_id"],
        months=int(selected_plan["months"]),
        total_price_egp=selected_plan["total_payable_egp"],
        monthly_installment_egp=selected_plan["monthly_installment_egp"],
        status="RESERVED",
        checkout_url=checkout_url,
        expires_at=ref + timedelta(minutes=30),
    )
    db.add(row)
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action="CHECKOUT_LINK_GENERATED",
            target_id=res_id,
            details=f"product={product.product_id}, plan={selected_plan['plan_id']}, monthly={selected_plan['monthly_installment_egp']}",
        )
    )
    db.commit()

    return {
        "ok": True,
        "reservation_id": res_id,
        "token": token,
        "checkout_url": checkout_url,
        "product_id": product.product_id,
        "plan_id": selected_plan["plan_id"],
        "plan_label": selected_plan["plan_label"],
        "plan_label_ar": selected_plan["plan_label_ar"],
        "months": selected_plan["months"],
        "total_price_egp": selected_plan["total_payable_egp"],
        "monthly_installment_egp": selected_plan["monthly_installment_egp"],
        "offer_id": chosen_offer["offer_id"] if chosen_offer else None,
        "expires_at": _to_utc(row.expires_at).isoformat(),
    }
