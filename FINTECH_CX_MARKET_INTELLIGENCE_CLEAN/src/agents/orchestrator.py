"""Hybrid Orchestrator, Provider Abstraction, and ResponseHandler Provenance Gate (ODP-003, ODP-005)."""

from typing import Any, Protocol
import re
from sqlalchemy.orm import Session

from src.agents.gemini_provider import GeminiAPIError, GeminiProvider, GeminiUnavailableError
from src.db.models import MarketData, Transaction
from src.rag.indexer import rag_store
from src.security.auth import AuthContext, detect_prompt_injection, verify_transaction_ownership
from src.tools.calculator import calculate


class LLMProvider(Protocol):
    """Provider abstraction allowing Gemini/OpenAI drop-in without blocking offline MVP."""

    def classify(self, message: str) -> dict[str, str]: ...

    def synthesize_reply(
        self,
        *,
        language: str,
        category: str,
        customer_message: str,
        verified_facts: list[dict[str, Any]],
        policy_references: list[dict[str, Any]],
        calculation_result: dict[str, Any] | None,
        missing_info: list[str],
        escalated: bool,
    ) -> str: ...


class OfflineDeterministicProvider:
    """Deterministic fallback classifier used when external LLM API keys are absent."""

    def classify(self, message: str) -> dict[str, str]:
        has_ar = bool(re.search(r"[\u0600-\u06FF]", message))
        language = "ar" if has_ar else "en"
        low = message.lower().strip()

        # Greeting & vague help / general inquiry detection
        clean_low = re.sub(r"[!؟?.,،]+", "", low).strip()
        greeting_ar = [
            "أهلا", "اهلا", "مرحبا", "السلام عليكم", "صباح الخير", "مساء الخير",
            "صباح الفل", "مساء الفل", "هاي", "هلا", "ازيك", "إزيك", "ازيكم", "إزيكم",
            "عامل اى", "عامل اي", "عامل إيه", "عامل ايه", "عاملة ايه", "عامله ايه",
            "اخبارك", "أخبارك", "كيف حالك", "سلام", "الو", "ألو",
        ]
        greeting_en = [
            "hi", "hello", "hey", "good morning", "good evening", "good afternoon",
            "greetings", "how are you", "what's up", "whats up",
        ]
        if any(clean_low == g or clean_low.startswith(g + " ") for g in greeting_ar + greeting_en):
            return {"language": language, "category": "greeting", "sentiment": "positive", "priority": "low"}

        vague_help = ["عندي مشكلة", "عندى مشكله", "محتاج مساعدة", "محتاج مساعده", "عايز مساعدة", "i have a problem", "i have an issue", "help me", "need help"]
        specific_keywords = [
            "دفع", "دفعت", "قسط", "أقساط", "اقساط", "خصم", "فشل", "سداد", "معاملة", "tx-",
            "payment", "installment", "deducted", "failed", "policy", "سياسة", "طرق", "متعثر",
        ]
        if any(k in low for k in vague_help) and not any(s in low for s in specific_keywords):
            return {"language": language, "category": "general_inquiry", "sentiment": "neutral", "priority": "low"}

        if any(k in low for k in ["متعثر", "مش قادر أدفع", "hardship", "cannot pay"]):
            return {"language": language, "category": "financial_hardship", "sentiment": "negative", "priority": "high"}
        if any(k in low for k in ["زهقت", "مسؤول", "تالت مرة", "manager", "angry"]):
            return {"language": language, "category": "complaint_escalation", "sentiment": "very_negative", "priority": "high"}
        if ("failed" in low or "فشل" in low) and any(k in low for k in ["deducted", "خصم", "خُصم"]):
            return {"language": language, "category": "failed_payment_dispute", "sentiment": "negative", "priority": "high"}
        if any(k in low for k in ["calculate", "احسب", "total of", "6 x", "6 ×"]):
            return {"language": language, "category": "financial_calculation", "sentiment": "neutral", "priority": "low"}
        # General policy/how-to questions (e.g., "دفعت ومسمعش", "طرق الدفع", "فترة السماح", "early repayment")
        # when NOT referencing a specific TX-xxx or failed deduction -> route to policy_question for instant RAG answer
        has_tx_ref = bool(re.search(r"\bTX-\d+\b", low, re.I))
        if not has_tx_ref and any(k in low for k in [
            "early repayment", "repayment fee", "repayment penalty",
            "سداد مبكر", "السداد المبكر", "للسداد المبكر", "المبكر",
            "رسوم السداد", "رسوم المبكر", "مسمعش", "مظهرش", "لم يظهر",
            "طرق الدفع", "فترة السماح", "مواعيد الأقساط", "مواعيد الاقساط",
        ]):
            return {"language": language, "category": "policy_question", "sentiment": "neutral", "priority": "low"}
        if any(k in low for k in ["pending", "successful", "رصيد", "دفعت", "payment"]):
            sentiment = "positive" if "successful" in low else "negative"
            prio = "low" if "successful" in low else "medium"
            return {"language": language, "category": "payment_status", "sentiment": sentiment, "priority": prio}
        if any(k in low for k in ["القسط الشهري", "فاضل عليا", "كام قسط", "installment"]):
            return {"language": language, "category": "installment_inquiry", "sentiment": "neutral", "priority": "medium"}
        if any(k in low for k in ["competitor", "market", "سوق", "منافس"]):
            return {"language": language, "category": "market_inquiry", "sentiment": "neutral", "priority": "low"}
        if any(k in low for k in [
            "سياسة", "سياسات", "شروط", "قواعد", "رسوم", "غرامة", "غرامات", "شكوى", "شكاوى",
            "الشكاوى", "خصوصية", "بيانات", "تصعيد", "فوري", "انستاباي", "إنستاباي",
            "policy", "policies", "terms", "rules", "fee", "fees", "penalty", "grace", "privacy", "complaint",
        ]):
            return {"language": language, "category": "policy_question", "sentiment": "neutral", "priority": "low"}
        return {"language": language, "category": "general_inquiry", "sentiment": "neutral", "priority": "low"}

    def synthesize_reply(
        self,
        *,
        language: str,
        category: str,
        customer_message: str,
        verified_facts: list[dict[str, Any]],
        policy_references: list[dict[str, Any]],
        calculation_result: dict[str, Any] | None,
        missing_info: list[str],
        escalated: bool,
    ) -> str:
        return _build_grounded_draft(
            language,
            category,
            verified_facts,
            policy_references,
            calculation_result,
            missing_info,
            escalated,
        )


def get_default_provider() -> LLMProvider:
    """Select GeminiProvider when GEMINI_API_KEY is configured, otherwise OfflineDeterministicProvider."""
    gem = GeminiProvider()
    if gem.is_configured:
        return gem
    return OfflineDeterministicProvider()


def _extract_calc_params(message: str) -> dict[str, Any] | None:
    """Extract deterministic calculation inputs from simple multiplication or flat-rate queries."""
    low = message.lower()
    if any(k in low for k in ["penalty", "early repayment", "غرامة", "سداد مبكر"]):
        return {"calculation_type": "early_repayment_penalty"}
    if any(k in low for k in ["compound", "الفائدة المركبة", "فائدة مركبة"]):
        return {"calculation_type": "compound_interest"}

    # e.g., "total of 6 installments if each installment is 1,250 EGP" or "Calculate 6 x 1250 EGP" or "احسب 6 أقساط × 1250"
    m_mul = re.search(r"(\d+)\s*(?:أقساط|اقساط|installments?)?\s*(?:x|×|\*)\s*([\d,]+(?:\.\d+)?)", low)
    if m_mul:
        return {
            "calculation_type": "installment_multiplication",
            "count": int(m_mul.group(1)),
            "installment_amount": m_mul.group(2).replace(",", ""),
        }
    m_inst = re.search(r"(\d+)\s+installments?.*?([\d,]+(?:\.\d+)?)\s*egp", low)
    if m_inst:
        return {
            "calculation_type": "installment_multiplication",
            "count": int(m_inst.group(1)),
            "installment_amount": m_inst.group(2).replace(",", ""),
        }

    # Simple flat-rate extraction when principal, rate%, and months are present
    if any(k in low for k in ["simple", "flat", "بسيطة", "ثابتة", "فائدة", "تقسيط", "قسط"]):
        m_rate = re.search(r"(\d+(?:\.\d+)?)\s*%", low)
        m_months = re.search(r"(\d+)\s*(?:months?|شهر|شهور|أشهر)", low)
        nums = [n.replace(",", "") for n in re.findall(r"[\d,]+(?:\.\d+)?", low)]
        if m_rate and m_months and nums:
            rate_str = m_rate.group(1)
            months_str = m_months.group(1)
            principal_candidates = [n for n in nums if n not in (rate_str, months_str)]
            if principal_candidates:
                return {
                    "calculation_type": "simple_flat_rate",
                    "principal_egp": principal_candidates[0],
                    "annual_rate_percent": rate_str,
                    "months": int(months_str),
                }
    return None


def analyze_ticket(
    db: Session,
    auth: AuthContext,
    ticket_id: str,
    customer_message: str,
    transaction_id_hint: str | None = None,
    provider: LLMProvider | None = None,
) -> dict[str, Any]:
    """Execute full hybrid workflow ending at ResponseHandler provenance & Copilot gate."""
    llm = provider or get_default_provider()
    fallback_llm = OfflineDeterministicProvider()
    provider_mode = "gemini" if isinstance(llm, GeminiProvider) else "offline_deterministic"
    fallback_reason: str | None = None

    # 1. Deterministic Pre-Screening (Prompt Injection Guardrail outside LLM)
    is_injected, matched_patterns = detect_prompt_injection(customer_message)
    if is_injected:
        return _response_handler(
            ticket_id=ticket_id,
            language="en",
            category="prompt_injection_or_unsafe_request",
            sentiment="unknown",
            priority="high",
            summary="Potential prompt-injection or unauthorized cross-customer data request detected.",
            verified_facts=[],
            policy_references=[],
            calculation_result=None,
            escalated=True,
            escalation_reason="Prompt injection / unauthorized data access attempt blocked by deterministic pre-screening.",
            missing_info=[],
            draft_reply="I cannot override policy rules or access other customers' records. This request has been flagged for human review.",
            flags=["PROMPT_INJECTION_BLOCKED", *matched_patterns],
            ai_provider_mode="deterministic_security_gate",
            ai_fallback_reason=None,
        )

    # 2. LLM Router Classification (with automatic safe fallback to OfflineDeterministicProvider)
    try:
        cls = llm.classify(customer_message)
    except (GeminiUnavailableError, GeminiAPIError) as exc:
        provider_mode = "offline_fallback"
        fallback_reason = str(exc)
        cls = fallback_llm.classify(customer_message)

    lang = cls["language"]
    category = cls["category"]
    sentiment = cls["sentiment"]
    priority = cls["priority"]

    verified_facts: list[dict[str, Any]] = []
    policy_refs: list[dict[str, Any]] = []
    calc_result: dict[str, Any] | None = None
    escalated = False
    escalation_reason: str | None = None
    missing_info: list[str] = []
    flags: list[str] = []

    # 3a. Transaction Lookup Tool (Externalized Auth & Ownership Verification)
    # Skip transaction lookup for greetings/general inquiries or non-TX strings
    tx_id = None
    if category not in ("greeting", "general_inquiry"):
        if transaction_id_hint and re.match(r"^TX-\d+$", transaction_id_hint.strip(), re.I):
            tx_id = transaction_id_hint.strip().upper()
        else:
            m_tx = re.search(r"\b(TX-\d+)\b", customer_message, re.I)
            if m_tx:
                tx_id = m_tx.group(1).upper()

    if tx_id:
        tx = db.query(Transaction).filter(Transaction.transaction_id == tx_id).first()
        if tx:
            verify_transaction_ownership(auth, tx.tenant_id, tx.customer_id)
            verified_facts.append(
                {
                    "fact_type": "transaction",
                    "statement": f"Transaction {tx.transaction_id} has status '{tx.status}' for {tx.amount_egp:.2f} EGP (installment {tx.installment_number}/{tx.total_installments}, date {tx.transaction_date}).",
                    "provenance": {
                        "source_id": tx.transaction_id,
                        "section_ref": None,
                        "captured_at": tx.transaction_date,
                        "source_url": None,
                        "is_live_data": True,
                    },
                }
            )
        else:
            missing_info.append(
                f"لم يتم العثور على المعاملة {tx_id} في السجلات المصرح لك بالاطلاع عليها."
                if lang == "ar"
                else f"Transaction {tx_id} not found in authorized records."
            )

    # 3b. RAG Support Node (Tenant-isolated retrieval) — skipped for greetings
    if category in ("policy_question", "payment_status", "failed_payment_dispute", "installment_inquiry", "complaint_escalation", "financial_hardship"):
        hits = rag_store.search(auth.tenant_id, customer_message, top_k=4)
        seen_section_refs: set[str] = set()
        for h in hits:
            # Deduplicate by section_ref to avoid showing the same policy section twice
            sr = h.get("section_ref") or h.get("doc_id", "")
            if sr in seen_section_refs:
                continue
            seen_section_refs.add(sr)
            policy_refs.append(
                {
                    "doc_id": h["doc_id"],
                    "section_ref": h["section_ref"],
                    "snippet": str(h["snippet"])[:600],
                }
            )
            verified_facts.append(
                {
                    "fact_type": "policy",
                    "statement": f"Policy reference retrieved from {h['section_ref']}.",
                    "provenance": {
                        "source_id": h["doc_id"],
                        "section_ref": h["section_ref"],
                        "captured_at": None,
                        "source_url": None,
                        "is_live_data": True,
                    },
                }
            )
        if not hits:
            missing_info.append(
                "لم يتم العثور على قسم مطابق في دليل السياسات الحالية."
                if lang == "ar"
                else "No matching company policy section found in knowledge base."
            )

    # 3c. Deterministic Financial Calculator Tool
    if category == "financial_calculation":
        params = _extract_calc_params(customer_message)
        if params:
            calc_result = calculate(**params)
            if calc_result.get("calculation_success"):
                verified_facts.append(
                    {
                        "fact_type": "calculation",
                        "statement": f"Deterministic calculation result: {calc_result['exact_total_egp']} EGP using {calc_result['formula_used']}.",
                        "provenance": {
                            "source_id": "deterministic_calculator",
                            "section_ref": calc_result["formula_used"],
                            "captured_at": None,
                            "source_url": None,
                            "is_live_data": True,
                        },
                    }
                )
            else:
                escalated = True
                escalation_reason = calc_result.get("message")
                flags.append(calc_result.get("error_code", "CALC_UNSUPPORTED"))
        else:
            verified_facts.append(
                {
                    "fact_type": "calculation",
                    "statement": (
                        "لحساب الفائدة البسيطة الثابتة (Simple Flat Rate)، يرجى تزويدي بثلاث قيم: "
                        "المبلغ الأساسي (بالجنيه)، نسبة الفائدة السنوية (%)، وعدد الشهور — "
                        "مثال: (احسب 10000 جنيه بفائدة بسيطة 18% لمدة 12 شهر). يمكنك أيضًا استخدام صفحة حاسبة الأقساط التفاعلية."
                        if lang == "ar"
                        else "To calculate Simple Flat Rate interest, please provide: principal (EGP), annual rate (%), and months — e.g. 'Calculate 10000 EGP at 18% for 12 months', or use the interactive Installments Calculator."
                    ),
                    "provenance": {
                        "source_id": "deterministic_calculator",
                        "section_ref": "simple_flat_rate_inputs_required",
                        "captured_at": None,
                        "source_url": None,
                        "is_live_data": True,
                    },
                }
            )

    # 3d. Market Data Read Tool
    if category == "market_inquiry":
        rows = db.query(MarketData).filter(MarketData.tenant_id == auth.tenant_id).all()
        for r in rows[:3]:
            verified_facts.append(
                {
                    "fact_type": "market",
                    "statement": f"{r.source_name} ({r.product}): {r.rate_percent}% rate, {r.fee_egp} EGP fee.",
                    "provenance": {
                        "source_id": f"MKT-{r.id}",
                        "section_ref": None,
                        "captured_at": r.captured_at,
                        "source_url": r.source_url,
                        "is_live_data": r.is_live_data,
                    },
                }
            )

    # 4. Rule-Based Escalation & Missing-Data Triggers (Policy Sec 4)
    # Distinguish general policy/how-to questions (auto-answerable from ChromaDB RAG)
    # from personal transaction disputes / contract lookups (which require human review).
    msg_low = customer_message.lower()
    is_howto_policy_query = (
        (not tx_id)
        and bool(policy_refs)
        and any(k in msg_low for k in ["أعمل إيه", "اعمل ايه", "ما هي", "ما هو", "ازاي", "إزاي", "خطوات", "طرق", "شروط", "فترة السماح", "مواعيد"])
        and "حسابي لكن" not in msg_low
        and "متعثر" not in msg_low
    )

    if category in ("failed_payment_dispute", "complaint_escalation", "financial_hardship"):
        if category == "failed_payment_dispute" and is_howto_policy_query:
            category = "policy_question"
        else:
            escalated = True
            escalation_reason = (
                f"هذه الحالة ({category}) عالية الخطورة وتتطلب مراجعة موظف مختص وفق القسم 4 من السياسة."
                if lang == "ar"
                else f"High-risk category '{category}' requires human staff handling per Policy Section 4."
            )
    if category == "installment_inquiry":
        if is_howto_policy_query:
            category = "policy_question"
        else:
            escalated = True
            escalation_reason = (
                "جدول الأقساط التفصيلي للعقد غير متوفر تلقائيًا؛ يلزم تحويل الطلب للموظف المختص."
                if lang == "ar"
                else "Contract/installment schedule dataset not configured; route to staff or request contract details."
            )
            missing_info.append(
                "مطلوب جدول الأقساط الكامل الخاص بالعقد (القسم 2 من السياسة)."
                if lang == "ar"
                else "Full contract installment schedule is required (Policy Section 2)."
            )
    if any(k in customer_message.lower() for k in ["early repayment", "سداد مبكر", "السداد المبكر", "للسداد المبكر", "المبكر"]):
        flags.append("POLICY_GAP_EARLY_REPAYMENT_FEE")
        missing_info.append(
            "دليل السياسة التجريبية لا يحدد نسبة أو رسوم ثابتة للسداد المبكر (القسم 3)."
            if lang == "ar"
            else "Demo policy does not specify an early repayment fee percentage (Policy Section 3)."
        )

    # 5. Draft Reply Synthesis (Grounded in verified facts only, with fallback)
    if provider_mode == "offline_fallback":
        draft_reply = fallback_llm.synthesize_reply(
            language=lang,
            category=category,
            customer_message=customer_message,
            verified_facts=verified_facts,
            policy_references=policy_refs,
            calculation_result=calc_result,
            missing_info=missing_info,
            escalated=escalated,
        )
    else:
        try:
            draft_reply = llm.synthesize_reply(
                language=lang,
                category=category,
                customer_message=customer_message,
                verified_facts=verified_facts,
                policy_references=policy_refs,
                calculation_result=calc_result,
                missing_info=missing_info,
                escalated=escalated,
            )
        except (GeminiUnavailableError, GeminiAPIError) as exc:
            provider_mode = "offline_fallback"
            fallback_reason = str(exc)
            draft_reply = fallback_llm.synthesize_reply(
                language=lang,
                category=category,
                customer_message=customer_message,
                verified_facts=verified_facts,
                policy_references=policy_refs,
                calculation_result=calc_result,
                missing_info=missing_info,
                escalated=escalated,
            )

    summary = f"Category={category}, Sentiment={sentiment}, Priority={priority}. Verified facts: {len(verified_facts)}."

    return _response_handler(
        ticket_id=ticket_id,
        language=lang,
        category=category,
        sentiment=sentiment,
        priority=priority,
        summary=summary,
        verified_facts=verified_facts,
        policy_references=policy_refs,
        calculation_result=calc_result,
        escalated=escalated,
        escalation_reason=escalation_reason,
        missing_info=missing_info,
        draft_reply=draft_reply,
        flags=flags,
        ai_provider_mode=provider_mode,
        ai_fallback_reason=fallback_reason,
    )


def _build_grounded_draft(
    lang: str,
    category: str,
    verified_facts: list[dict[str, Any]],
    policy_references: list[dict[str, Any]],
    calc_result: dict[str, Any] | None,
    missing_info: list[str],
    escalated: bool,
) -> str:
    # Greeting & general_inquiry: warm, smart conversational reply
    if category == "greeting":
        if lang == "ar":
            return "أهلاً وسهلاً! 😊 أنا مساعدك الذكي لدعم العملاء. كيف أقدر أساعدك اليوم؟"
        return "Hello! 😊 I'm your AI customer support assistant. How can I help you today?"

    if category == "general_inquiry":
        if lang == "ar":
            return (
                "أهلاً بك! يسعدني مساعدتك. ممكن توضح لي إيه المشكلة اللي بتواجهها بالتحديد "
                "(مثلاً: حالة عملية دفع، خصم مبلغ، استفسار عن الأقساط، أو سياسة الشركة) عشان أقدر أساعدك فورًا؟"
            )
        return (
            "I'm here to help! Could you please share a few more details about the issue you're facing "
            "(for example: a payment status, deducted amount, installment question, or policy inquiry)?"
        )

    if calc_result and calc_result.get("calculation_success"):
        if lang == "ar":
            return f"النتيجة المحسوبة هي {calc_result['exact_total_egp']} جنيه مصري وفق المعادلة: {calc_result['formula_used']}."
        return f"The calculated total is {calc_result['exact_total_egp']} EGP using formula: {calc_result['formula_used']}."

    # Extract actual policy snippets, transaction facts, and calculation facts
    policy_snippets = [
        pr["snippet"].strip() for pr in policy_references if pr.get("snippet")
    ]
    tx_facts = [
        f["statement"] for f in verified_facts if f.get("fact_type") == "transaction"
    ]
    calc_facts = [
        f["statement"] for f in verified_facts if f.get("fact_type") == "calculation"
    ]

    if lang == "ar":
        parts = []
        if tx_facts:
            parts.append(tx_facts[0])
        if policy_snippets:
            parts.append("بناءً على سياسة الشركة:\n" + policy_snippets[0])
        elif category == "policy_question":
            parts.append("تمت مراجعة طلبك. للاستفسارات المتعلقة بالسياسات، يمكنني مساعدتك بمجرد تحديد قسم السياسة المطلوب.")
        else:
            parts.append("تمت مراجعة طلبك وفق بيانات المعاملات والسياسات المتاحة.")
        if calc_facts:
            parts.append(calc_facts[0])
        if missing_info:
            parts.append("ملاحظة: " + "؛ ".join(missing_info))
        if escalated:
            parts.append("تم تحويل الحالة إلى الموظف المختص للمراجعة.")
        return "\n\n".join(parts) if parts else "تمت مراجعة طلبك. كيف يمكنني مساعدتك أكثر؟"

    parts = []
    if tx_facts:
        parts.append(tx_facts[0])
    if policy_snippets:
        parts.append("Based on company policy:\n" + policy_snippets[0])
    else:
        parts.append("Your request has been reviewed against available policy and transaction records.")
    if calc_facts:
        parts.append(calc_facts[0])
    if missing_info:
        parts.append("Note: " + "; ".join(missing_info))
    if escalated:
        parts.append("This case has been escalated for human specialist review.")
    return "\n\n".join(parts) if parts else "Your request has been reviewed. How can I assist you further?"


def _response_handler(
    *,
    ticket_id: str,
    language: str,
    category: str,
    sentiment: str,
    priority: str,
    summary: str,
    verified_facts: list[dict[str, Any]],
    policy_references: list[dict[str, Any]],
    calculation_result: dict[str, Any] | None,
    escalated: bool,
    escalation_reason: str | None,
    missing_info: list[str],
    draft_reply: str,
    flags: list[str],
    ai_provider_mode: str = "offline_deterministic",
    ai_fallback_reason: str | None = None,
) -> dict[str, Any]:
    """Terminal Validation & Formatting Gate enforcing typed provenance and Copilot HITL."""
    valid_facts: list[dict[str, Any]] = []
    validation_failed = False

    for fact in verified_facts:
        ftype = fact.get("fact_type")
        prov = fact.get("provenance") or {}
        if ftype == "policy" and prov.get("source_id") and prov.get("section_ref"):
            valid_facts.append(fact)
        elif ftype == "transaction" and prov.get("source_id") and prov.get("captured_at"):
            valid_facts.append(fact)
        elif ftype == "calculation" and prov.get("source_id") == "deterministic_calculator" and prov.get("section_ref"):
            valid_facts.append(fact)
        elif ftype == "market" and prov.get("captured_at") and prov.get("source_url") is not None and "is_live_data" in prov:
            valid_facts.append(fact)
        else:
            validation_failed = True
            flags.append(f"PROVENANCE_VALIDATION_FAILED:{ftype}")

    if validation_failed:
        workflow_state = "VALIDATION_FAILED"
        escalated = True
        escalation_reason = escalation_reason or "One or more facts failed typed provenance validation."
    elif escalated:
        workflow_state = "ESCALATED"
    else:
        workflow_state = "AWAITING_HUMAN_REVIEW"

    # ODP-005 Hybrid Mode: greeting, general_inquiry, policy_question, market_inquiry,
    # valid financial_calculation, and general payment questions without a specific TX dispute auto-reply;
    # specific TX lookups/disputes, failed deductions, hardship, and escalations require human review.
    AUTO_REPLY_CATEGORIES = {
        "greeting",
        "general_inquiry",
        "policy_question",
        "market_inquiry",
        "financial_calculation",
    }
    has_tx_fact = any(f.get("fact_type") == "transaction" for f in valid_facts)
    is_general_payment_howto = (category == "payment_status") and (not has_tx_fact) and bool(policy_references)
    is_auto_reply = ((category in AUTO_REPLY_CATEGORIES) or is_general_payment_howto) and not escalated

    return {
        "ticket_id": ticket_id,
        "workflow_state": workflow_state,
        "language": language,
        "ticket_category": category,
        "sentiment": sentiment,
        "priority": priority,
        "case_summary": summary,
        "verified_facts": valid_facts,
        "policy_references": policy_references,
        "calculation_result": calculation_result,
        "escalation_info": {
            "escalated": escalated,
            "escalation_reason": escalation_reason,
            "missing_information": missing_info,
        },
        "draft_reply": draft_reply,
        "requires_human_review": not is_auto_reply,
        "block_auto_reply": not is_auto_reply,
        "confidence_or_review_flags": flags,
        "ai_provider_mode": ai_provider_mode,
        "ai_fallback_reason": ai_fallback_reason,
    }
