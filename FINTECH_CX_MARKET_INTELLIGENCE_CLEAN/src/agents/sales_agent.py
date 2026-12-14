"""Consultative Sales Agent with strict 6-step execution flow, Decimal BNPL math, and Offline Fallback."""

from datetime import datetime, timezone
from decimal import Decimal
import json
import re
from typing import Any

from sqlalchemy.orm import Session

from src.agents.gemini_provider import GeminiAPIError, GeminiProvider, GeminiUnavailableError
from src.db.models import Merchant, Product
from src.rag.indexer import rag_store
from src.security.auth import AuthContext
from src.tools.sales_tools import (
    calculate_installments,
    generate_checkout_link,
    get_active_offers,
    get_customer_buying_power,
    search_products,
    to_decimal,
)

_OBJECTION_KEYWORDS = [
    "too expensive", "expensive", "cheaper", "lower monthly", "lower installment", "budget",
    "غالي", "غالى", "مكلف", "أرخص", "ارخص", "قسط أقل", "قسط اقل", "أقل قسط", "اقل قسط", "مدة أطول", "فترة أطول",
]

_POLICY_OR_SUPPORT_MIDFLOW_KEYWORDS = [
    "late fee", "late payment", "grace period", "early repayment", "penalty", "refund",
    "failed", "deducted", "tx-", "dispute", "complaint", "hardship",
    "غرامة", "تأخير", "التأخير", "فترة السماح", "سداد مبكر", "السداد المبكر",
    "استرداد", "فشل", "خصم", "متعثر", "شكوى", "مسؤول",
]

_COMPLEX_HITL_SUPPORT_KEYWORDS = [
    "failed", "deducted", "tx-", "dispute", "complaint", "hardship", "manager", "angry",
    "فشل", "خصم", "خُصم", "متعثر", "شكوى", "مسؤول", "زهقت",
]


def _detect_language(message: str) -> str:
    return "ar" if re.search(r"[\u0600-\u06FF]", message) else "en"


def _extract_budget_egp(message: str) -> Decimal | None:
    """Extract customer budget constraint like '15 ألف', '15000', 'under 15k', 'في حدود 15,000'."""
    low = message.lower()
    m_ar_k = re.search(r"(\d+(?:\.\d+)?)\s*(?:ألف|الف)", low)
    if m_ar_k:
        return to_decimal(Decimal(m_ar_k.group(1)) * Decimal("1000"))
    m_en_k = re.search(r"(\d+(?:\.\d+)?)\s*k\b", low)
    if m_en_k:
        return to_decimal(Decimal(m_en_k.group(1)) * Decimal("1000"))
    m_num = re.search(r"(?:حدود|تحت|أقل من|اقل من|بحد أقصى|under|below|max|budget|around)\s*(\d[\d,]{2,})", low)
    if m_num:
        return to_decimal(m_num.group(1).replace(",", ""))
    return None


def _is_objection(message: str) -> bool:
    low = message.lower()
    return any(k in low for k in _OBJECTION_KEYWORDS)


def detect_midflow_support_intent(message: str) -> tuple[bool, bool]:
    """Return (is_support_question, requires_full_support_handoff)."""
    low = message.lower()
    is_support = any(k in low for k in _POLICY_OR_SUPPORT_MIDFLOW_KEYWORDS)
    needs_handoff = any(k in low for k in _COMPLEX_HITL_SUPPORT_KEYWORDS)
    return is_support, needs_handoff


def _format_urgency_date(iso_str: str | None, lang: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        days_left = max(0, (dt.astimezone(timezone.utc) - datetime.now(timezone.utc)).days)
        date_str = dt.strftime("%Y-%m-%d")
        if lang == "ar":
            return f"ينتهي العرض في {date_str} (متبقي {days_left} يوم)"
        return f"Offer ends {date_str} ({days_left} days left)"
    except Exception:
        return ""


def _build_product_card(
    db: Session,
    auth: AuthContext,
    product: dict[str, Any],
    calc: dict[str, Any],
    plan: dict[str, Any],
    offer: dict[str, Any] | None,
    lang: str,
) -> dict[str, Any]:
    """Build structured Interactive Product Card payload using generate_checkout_link when affordable."""
    checkout_url = f"/marketplace?product_id={product['product_id']}"
    reservation_token: str | None = None

    if calc["affordable"]:
        chk = generate_checkout_link(
            db=db,
            auth=auth,
            product_id=product["product_id"],
            plan_id=plan["plan_id"],
            offer_id=offer["offer_id"] if offer else None,
        )
        if chk.get("ok"):
            checkout_url = chk["checkout_url"]
            reservation_token = chk["token"]

    offer_badge: str | None = None
    if offer:
        if offer["offer_type"] == "zero_interest_bnpl":
            offer_badge = f"0% BNPL · {offer.get('bnpl_months') or plan['months']}m"
        elif offer["offer_type"] in ("percentage_discount", "promo_code"):
            offer_badge = f"-{offer['discount_value']}% OFF"
        elif offer["offer_type"] == "fixed_discount":
            offer_badge = f"-{offer['discount_value']} EGP"

    return {
        "product_id": product["product_id"],
        "title": product["title"],
        "merchant_name": product.get("merchant_name", product.get("merchant_id", "")),
        "category": product.get("category", ""),
        "image": product.get("image_url", ""),
        "total_price": calc["effective_price_egp"],
        "original_price": calc["base_price_egp"],
        "monthly_installment": plan["monthly_installment_egp"],
        "plan_id": plan["plan_id"],
        "plan_label": plan["plan_label_ar"] if lang == "ar" else plan["plan_label"],
        "months": plan["months"],
        "is_zero_interest": bool(plan["is_zero_interest"]),
        "offer_id": offer["offer_id"] if offer else None,
        "offer_title": offer["title"] if offer else None,
        "offer_badge": offer_badge,
        "offer_ends_at": offer["ends_at"] if offer else None,
        "affordable": calc["affordable"],
        "checkout_url": checkout_url,
        "reservation_token": reservation_token,
        "key_selling_points": product.get("key_selling_points", ""),
    }


def _synthesize_sales_reply_deterministic(
    *,
    lang: str,
    buying_power: dict[str, Any],
    cards: list[dict[str, Any]],
    objection: bool,
    brief_policy_snippet: str | None = None,
) -> str:
    limit_str = str(buying_power["available_credit_limit_egp"])
    if not cards:
        if lang == "ar":
            return (
                f"بحثت لك في المنتجات المتاحة حاليًا ضمن رصيدك المتاح ({limit_str} جنيه)، "
                "ولم أجد منتجًا مطابقًا تمامًا لهذا الطلب الآن. يمكنك تجربة البحث بفئة أخرى مثل الموبايلات أو اللابتوبات أو الأجهزة المنزلية!"
            )
        return (
            f"I checked our in-stock catalog against your available limit ({limit_str} EGP) "
            "and couldn't find an exact match right now. Try asking for smartphones, laptops, audio, or home appliances!"
        )

    lead = cards[0]
    lines: list[str] = []

    if brief_policy_snippet:
        if lang == "ar":
            lines.append(f"بخصوص سؤالك عن السياسة: {brief_policy_snippet[:240]}")
        else:
            lines.append(f"Quick policy note: {brief_policy_snippet[:240]}")

    if objection:
        if lang == "ar":
            lines.append(
                f"أكيد، خليني أسهلها عليك بأقل قسط شهري ممكن! الخيار الأنسب لك هو **{lead['title']}** "
                f"بقسط شهري يبدأ من **{lead['monthly_installment']} جنيه/شهر** ({lead['plan_label']}) "
                f"ومتاح فورًا ضمن حدك الائتماني الحالي ({limit_str} جنيه)."
            )
        else:
            lines.append(
                f"Absolutely—let's bring the monthly payment down! Your best fit is **{lead['title']}** "
                f"at **{lead['monthly_installment']} EGP/month** ({lead['plan_label']}), "
                f"available immediately within your current limit ({limit_str} EGP)."
            )
    else:
        urgency = _format_urgency_date(lead.get("offer_ends_at"), lang)
        if lang == "ar":
            offer_txt = f" مع عرض ({lead['offer_title']})" if lead.get("offer_title") else ""
            urg_txt = f" — {urgency}" if urgency else ""
            afford_txt = (
                "ومتاح فورًا ضمن حدك الائتماني الحالي."
                if lead["affordable"]
                else f"ملاحظة: سعر المنتج ({lead['total_price']} جنيه) أعلى من رصيدك المتاح حاليًا ({limit_str} جنيه)، لكن رشحت لك بدائل مناسبة بالأسفل."
            )
            lines.append(
                f"بالتأكيد! أنصحك بـ **{lead['title']}** بقسط يبدأ من **{lead['monthly_installment']} جنيه/شهر** "
                f"({lead['plan_label']}){offer_txt}{urg_txt}. {afford_txt}"
            )
        else:
            offer_txt = f" with active offer ({lead['offer_title']})" if lead.get("offer_title") else ""
            urg_txt = f" — {urgency}" if urgency else ""
            afford_txt = (
                "Available immediately within your current credit limit."
                if lead["affordable"]
                else f"Note: total price ({lead['total_price']} EGP) exceeds your current limit ({limit_str} EGP)."
            )
            lines.append(
                f"Great choice! I recommend **{lead['title']}** starting at **{lead['monthly_installment']} EGP/month** "
                f"({lead['plan_label']}){offer_txt}{urg_txt}. {afford_txt}"
            )

    if len(cards) > 1:
        if lang == "ar":
            lines.append("إليك أبرز الخيارات المتاحة الآن:")
            for c in cards:
                badge = f" [{c['offer_badge']}]" if c.get("offer_badge") else ""
                lines.append(f"• {c['title']} — {c['monthly_installment']} جنيه/شهر ({c['plan_label']}) | الإجمالي {c['total_price']} جنيه{badge}")
            lines.append("اضغط على «اطلب الآن بالتقسيط» في البطاقة بالأسفل لإتمام الحجز فورًا!")
        else:
            lines.append("Here are your top available options:")
            for c in cards:
                badge = f" [{c['offer_badge']}]" if c.get("offer_badge") else ""
                lines.append(f"• {c['title']} — {c['monthly_installment']} EGP/mo ({c['plan_label']}) | Total {c['total_price']} EGP{badge}")
            lines.append("Click 'Order Now with Installments' on the card below to reserve it right away!")
    else:
        if lang == "ar":
            if lead.get("key_selling_points"):
                lines.append(f"أهم المميزات: {lead['key_selling_points']}.")
            lines.append("يمكنك الضغط على «اطلب الآن بالتقسيط» بالأسفل لتأكيد طلبك فورًا.")
        else:
            if lead.get("key_selling_points"):
                lines.append(f"Highlights: {lead['key_selling_points']}.")
            lines.append("Click 'Order Now with Installments' below to lock in this plan.")

    return "\n\n".join(lines)


def run_sales_agent(
    *,
    db: Session,
    auth: AuthContext,
    customer_message: str,
    product_id: str | None = None,
    handoff_context: dict[str, Any] | None = None,
    provider: Any = None,
) -> dict[str, Any]:
    """Execute the Sales Agent's strict 6-step consultative flow.

    Returns a dict with:
      - handoff_to_support: bool (True if complex/HITL support question detected mid-flow)
      - language, draft_reply, product_cards, verified_facts, policy_references,
        calculation_result, ai_provider_mode, ai_fallback_reason
    """
    lang = _detect_language(customer_message)
    objection = _is_objection(customer_message)

    # Step 6 (pre-check): Support Fallback if user asks a policy/late-fee/dispute question mid-flow
    is_support_q, needs_full_handoff = detect_midflow_support_intent(customer_message)
    if needs_full_handoff:
        return {
            "handoff_to_support": True,
            "handoff_reason": "Complex support/dispute/HITL intent detected inside Sales Agent.",
            "language": lang,
        }

    brief_policy_snippet: str | None = None
    policy_refs: list[dict[str, Any]] = []
    if is_support_q and not product_id:
        # Pure policy/late-fee question mid-flow -> silently hand back to Support Agent for authoritative Policy RAG
        return {
            "handoff_to_support": True,
            "handoff_reason": "Policy/late-fee question detected; silently handing back to Support Agent.",
            "language": lang,
        }
    elif is_support_q and product_id:
        # User asked a quick policy question while viewing a specific product -> answer briefly via Policy RAG
        hits = rag_store.search(auth.tenant_id, customer_message, top_k=1)
        if hits:
            brief_policy_snippet = str(hits[0]["snippet"])[:300]
            policy_refs.append(
                {
                    "doc_id": hits[0]["doc_id"],
                    "section_ref": hits[0]["section_ref"],
                    "snippet": brief_policy_snippet,
                }
            )

    # Step 1: Check Buying Power (server-authoritative, never ask user to confirm limit)
    buying_power = get_customer_buying_power(db, auth)
    credit_limit: Decimal = buying_power["available_credit_limit_egp"]

    # Step 2: Hybrid Search & Filter
    budget = _extract_budget_egp(customer_message)
    effective_max_price = min(credit_limit, budget) if budget is not None else credit_limit

    candidates: list[dict[str, Any]] = []
    if product_id:
        prod = (
            db.query(Product)
            .filter(Product.product_id == product_id, Product.tenant_id == auth.tenant_id)
            .first()
        )
        if prod and prod.stock_qty > 0 and prod.status == "ACTIVE":
            merchant = db.query(Merchant).filter(Merchant.merchant_id == prod.merchant_id).first()
            candidates.append(
                {
                    "product_id": prod.product_id,
                    "tenant_id": prod.tenant_id,
                    "merchant_id": prod.merchant_id,
                    "merchant_name": merchant.name if merchant else prod.merchant_id,
                    "sku": prod.sku,
                    "title": prod.title,
                    "description": prod.description,
                    "category": prod.category,
                    "price_egp": str(to_decimal(prod.price_egp)),
                    "stock_qty": prod.stock_qty,
                    "status": prod.status,
                    "image_url": prod.image_url,
                    "key_selling_points": prod.key_selling_points,
                    "target_audience": prod.target_audience,
                    "relevance_score": 1.0,
                }
            )

    if not candidates or objection:
        search_q = customer_message
        if objection and candidates:
            # Search cheaper alternatives in the same category
            alt = search_products(
                db=db,
                auth=auth,
                query=candidates[0]["category"],
                max_price=to_decimal(candidates[0]["price_egp"]) - Decimal("1.00"),
                category=candidates[0]["category"],
                top_k=2,
            )
            for a in alt:
                if a["product_id"] not in {c["product_id"] for c in candidates}:
                    candidates.append(a)
        else:
            found = search_products(
                db=db,
                auth=auth,
                query=search_q,
                max_price=effective_max_price,
                top_k=3,
            )
            if not found and budget is not None:
                # Broaden to credit limit if budget was slightly tight
                found = search_products(db=db, auth=auth, query=search_q, max_price=credit_limit, top_k=3)
            if not found:
                # Fallback to top credit-eligible in-stock products
                found = search_products(db=db, auth=auth, query="", max_price=credit_limit, top_k=3)
            candidates = found

    # Step 3 & 4 & 5: BNPL Framing (Decimal), Objection Handling (longer tenure), Closing (Interactive Product Cards)
    cards: list[dict[str, Any]] = []
    verified_facts: list[dict[str, Any]] = []
    lead_calc_result: dict[str, Any] | None = None

    for prod in candidates[:3]:
        active_offers = get_active_offers(
            db=db,
            auth=auth,
            merchant_id=prod["merchant_id"],
            product_id=prod["product_id"],
        )
        best_offer = active_offers[0] if active_offers else None
        calc = calculate_installments(
            price=to_decimal(prod["price_egp"]),
            user_credit_limit=credit_limit,
            offer=best_offer,
        )
        # Step 4: Objection handling -> choose longest tenure / lowest monthly installment
        chosen_plan = calc["lowest_monthly_plan"] if objection else calc["recommended_plan"]

        card = _build_product_card(db, auth, prod, calc, chosen_plan, best_offer, lang)
        cards.append(card)

        if lead_calc_result is None:
            lead_calc_result = {
                "calculation_success": True,
                "calculation_type": "bnpl_installment_plan",
                "exact_total_egp": chosen_plan["total_payable_egp"],
                "indicative_monthly_egp": chosen_plan["monthly_installment_egp"],
                "rounding_difference_egp": chosen_plan["rounding_difference_egp"],
                "formula_used": f"Decimal BNPL ({chosen_plan['plan_label']})",
                "affordable": calc["affordable"],
                "available_credit_limit_egp": calc["user_credit_limit_egp"],
            }

        verified_facts.append(
            {
                "fact_type": "calculation",
                "statement": (
                    f"{prod['title']}: {chosen_plan['monthly_installment_egp']} EGP/month "
                    f"({chosen_plan['plan_label']}, total {calc['effective_price_egp']} EGP, "
                    f"affordable={calc['affordable']} within {credit_limit} EGP limit)."
                ),
                "provenance": {
                    "source_id": "deterministic_calculator",
                    "section_ref": f"product:{prod['product_id']}|plan:{chosen_plan['plan_id']}",
                    "captured_at": datetime.now(timezone.utc).isoformat(),
                    "source_url": card["checkout_url"],
                    "is_live_data": True,
                },
            }
        )

    # Synthesize consultative reply (Gemini if configured, otherwise deterministic offline fallback)
    provider_mode = "offline_deterministic"
    fallback_reason: str | None = None
    draft_reply: str

    if isinstance(provider, GeminiProvider) and provider.is_configured:
        provider_mode = "gemini"
        try:
            lang_label = "Arabic" if lang == "ar" else "English"
            prompt = (
                f"You are FinPulse's friendly, consultative, persuasive BNPL Sales Agent. Reply in {lang_label}.\n"
                "STRICT RULES:\n"
                "1. NEVER ask the customer to confirm their credit limit; you already verified it.\n"
                "2. Lead with the monthly installment and any active 0% / discount offer from the verified JSON below.\n"
                "3. Naturally mention offer end dates (ends_at) for urgency when present.\n"
                "4. NEVER invent prices, offers, interest rates, or credit limits not in the verified JSON.\n"
                "5. Keep it concise (2-4 sentences) and invite them to click 'Order Now with Installments' on the product card.\n"
                f"Customer message: {json.dumps(customer_message, ensure_ascii=False)}\n"
                f"Objection detected (wants lower monthly / cheaper): {objection}\n"
                f"Verified buying power: {credit_limit} EGP\n"
                f"Verified product cards: {json.dumps(cards, ensure_ascii=False)}\n"
                f"Brief policy note (if any): {json.dumps(brief_policy_snippet, ensure_ascii=False)}\n"
                "Write ONLY the customer-facing reply:"
            )
            draft_reply = provider._generate_text(prompt, temperature=0.35, max_output_tokens=400)
        except (GeminiUnavailableError, GeminiAPIError) as exc:
            provider_mode = "offline_fallback"
            fallback_reason = str(exc)
            draft_reply = _synthesize_sales_reply_deterministic(
                lang=lang,
                buying_power=buying_power,
                cards=cards,
                objection=objection,
                brief_policy_snippet=brief_policy_snippet,
            )
    else:
        draft_reply = _synthesize_sales_reply_deterministic(
            lang=lang,
            buying_power=buying_power,
            cards=cards,
            objection=objection,
            brief_policy_snippet=brief_policy_snippet,
        )

    return {
        "handoff_to_support": False,
        "language": lang,
        "draft_reply": draft_reply,
        "product_cards": cards,
        "verified_facts": verified_facts,
        "policy_references": policy_refs,
        "calculation_result": lead_calc_result,
        "buying_power_egp": str(credit_limit),
        "ai_provider_mode": provider_mode,
        "ai_fallback_reason": fallback_reason,
    }
