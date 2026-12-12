"""Gemini API provider following LLMProvider abstraction with strict credential hygiene and fallback."""

import json
import os
import re
from typing import Any

import requests

ALLOWED_CATEGORIES = {
    "greeting",
    "general_inquiry",
    "payment_status",
    "failed_payment_dispute",
    "installment_inquiry",
    "financial_calculation",
    "complaint_escalation",
    "financial_hardship",
    "market_inquiry",
    "policy_question",
}
ALLOWED_SENTIMENTS = {"positive", "neutral", "negative", "very_negative", "unknown"}
ALLOWED_PRIORITIES = {"low", "medium", "high"}
ALLOWED_LANGUAGES = {"ar", "en"}


class GeminiUnavailableError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or disabled."""


class GeminiAPIError(RuntimeError):
    """Raised on Gemini HTTP errors, quota limits, timeouts, or invalid responses."""


class GeminiProvider:
    """Google Gemini REST API provider (never exposes API keys in URLs or logs)."""

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float = 20.0,
    ) -> None:
        self._api_key = (api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")).strip()
        self.model = (model or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")).strip()
        self.timeout_seconds = timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key)

    def _generate_text(self, prompt: str, *, temperature: float = 0.1, max_output_tokens: int = 450) -> str:
        if not self._api_key:
            raise GeminiUnavailableError("GEMINI_API_KEY is not configured in environment.")

        url = f"{self.BASE_URL}/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_output_tokens},
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout_seconds)
        except requests.Timeout as exc:
            raise GeminiAPIError(f"Gemini request timed out after {self.timeout_seconds}s.") from exc
        except requests.RequestException as exc:
            raise GeminiAPIError(f"Gemini network error: {type(exc).__name__}") from exc

        if resp.status_code == 429:
            raise GeminiAPIError("Gemini API quota or rate limit exceeded (HTTP 429).")
        if resp.status_code in (401, 403):
            raise GeminiAPIError(f"Gemini API authentication/permission error (HTTP {resp.status_code}).")
        if resp.status_code >= 400:
            raise GeminiAPIError(f"Gemini API returned HTTP {resp.status_code}.")

        try:
            data = resp.json()
            candidates = data.get("candidates") or []
            parts = candidates[0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts).strip()
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise GeminiAPIError("Gemini returned an unexpected or empty payload.") from exc

        if not text:
            raise GeminiAPIError("Gemini returned an empty text response.")
        return text

    def classify(self, message: str) -> dict[str, str]:
        """Classify language, category, sentiment, and priority via Gemini JSON output."""
        prompt = (
            "You are a FinTech customer support router. Classify the customer message strictly as JSON "
            "with keys: language, category, sentiment, priority.\n"
            f"Allowed language: {sorted(ALLOWED_LANGUAGES)}\n"
            f"Allowed category: {sorted(ALLOWED_CATEGORIES)}\n"
            "- Use 'greeting' for simple greetings or small talk (e.g., اهلا, مرحبا, ازيك, عامل ايه, اخبارك, hi, hello, how are you).\n"
            "- Use 'general_inquiry' for vague help requests, unclear/random messages, or non-policy chatter without details yet (e.g., عندي مشكلة, محتاج مساعدة, I have a problem, help me).\n"
            "- Use 'policy_question' for general questions about company policies, payment methods, grace periods, early repayment rules, or general 'what should I do if...' questions WITHOUT a specific TX-xxx ID.\n"
            "- Use 'payment_status' or 'failed_payment_dispute' ONLY when the customer reports a personal transaction issue (especially with a TX-xxx ID or asking to check/refund their specific deduction).\n"
            "- Use 'installment_inquiry' ONLY when asking about their personal remaining installments or contract schedule, NOT general grace-period policy.\n"
            "- Use 'complaint_escalation' ONLY when the customer expresses anger, repeated failure, or explicitly asks for a manager/human.\n"
            f"Allowed sentiment: {sorted(ALLOWED_SENTIMENTS)}\n"
            f"Allowed priority: {sorted(ALLOWED_PRIORITIES)}\n"
            "Return ONLY raw JSON without markdown fences.\n"
            f"Customer message: {json.dumps(message, ensure_ascii=False)}"
        )
        raw = self._generate_text(prompt, temperature=0.0, max_output_tokens=120)
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
        try:
            parsed = json.loads(cleaned)
        except ValueError as exc:
            raise GeminiAPIError("Gemini classification output was not valid JSON.") from exc

        language = str(parsed.get("language", "")).lower()
        category = str(parsed.get("category", "")).lower()
        sentiment = str(parsed.get("sentiment", "")).lower()
        priority = str(parsed.get("priority", "")).lower()

        if (
            language not in ALLOWED_LANGUAGES
            or category not in ALLOWED_CATEGORIES
            or sentiment not in ALLOWED_SENTIMENTS
            or priority not in ALLOWED_PRIORITIES
        ):
            raise GeminiAPIError("Gemini classification returned unsupported label values.")

        return {
            "language": language,
            "category": category,
            "sentiment": sentiment,
            "priority": priority,
        }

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
        """Generate a grounded reply using ONLY verified facts & company policy snippets — no general knowledge."""
        lang_label = "Arabic" if language == "ar" else "English"

        # --- Greeting / general inquiry: warm conversational reply, no policy lookup needed ---
        if category in ("greeting", "general_inquiry"):
            prompt = (
                f"You are a friendly FinTech customer support assistant. Reply in {lang_label}.\n"
                "- Greeting → welcome warmly and ask how you can help.\n"
                "- Vague help request (e.g. 'عندي مشكلة') → reassure and ask what specific issue "
                "(payment status, failed deduction, installment question, company policy) so you can assist immediately.\n"
                "Keep it concise, warm, natural (1-3 sentences). No jargon.\n\n"
                f"Customer message: {json.dumps(customer_message, ensure_ascii=False)}"
            )
            return self._generate_text(prompt, temperature=0.3)

        # --- Build structured context blocks for Gemini ---
        # Transaction facts (live DB data)
        tx_facts = [f["statement"] for f in verified_facts if f.get("fact_type") == "transaction"]
        # Calculation results (deterministic calculator)
        calc_facts = [f["statement"] for f in verified_facts if f.get("fact_type") == "calculation"]
        # Market data
        market_facts = [f["statement"] for f in verified_facts if f.get("fact_type") == "market"]
        # Policy snippets — pass the actual snippet text, not just section refs
        policy_blocks = []
        for pr in policy_references:
            section = pr.get("section_ref", "")
            snippet = pr.get("snippet", "")
            if snippet:
                policy_blocks.append(f"[{section}]: {snippet}")

        # Build human-readable context string
        context_lines: list[str] = []
        if tx_facts:
            context_lines.append("== معلومات المعاملة (Transaction Data) ==")
            context_lines.extend(f"• {f}" for f in tx_facts)
        if calc_facts:
            context_lines.append("== نتيجة الحساب (Calculation) ==")
            context_lines.extend(f"• {f}" for f in calc_facts)
        if market_facts:
            context_lines.append("== بيانات السوق (Market Data) ==")
            context_lines.extend(f"• {f}" for f in market_facts)
        if policy_blocks:
            context_lines.append("== أقسام سياسة الشركة المتاحة (Company Policy Sections) ==")
            context_lines.extend(policy_blocks)
        if missing_info:
            context_lines.append("== معلومات غير متوفرة (Missing Info) ==")
            context_lines.extend(f"• {m}" for m in missing_info)

        context_str = "\n".join(context_lines) if context_lines else "لا توجد بيانات متاحة."

        prompt = (
            f"أنت مساعد دعم عملاء لشركة FinTech. أجب دائمًا بـ{lang_label}.\n\n"
            "STRICT GROUNDING RULES:\n"
            "1. استخدم فقط المعلومات الموجودة في قسم [السياق المتاح] أدناه. لا تستخدم معلومات عامة من خارجه.\n"
            "2. إذا سأل العميل عن سياسة الشركة أو رسوم أو إجراءات → اعتمد فقط على أقسام [سياسة الشركة] الموجودة.\n"
            "3. إذا لم تجد إجابة واضحة في السياسة المتاحة → قل بأدب إن هذه المعلومة غير محددة في السياسة الحالية.\n"
            "4. لا تخترع أرقامًا أو نسبًا أو تواريخ أو مبالغ غير مذكورة.\n"
            "5. إذا كانت الحالة محولة لموظف بشري (escalated=True) → أعلم العميل بأدب أن متخصصًا سيراجع حالته.\n"
            "6. الرد يجب أن يكون طبيعيًا واحترافيًا ومختصرًا — لا JSON ولا مصطلحات تقنية.\n\n"
            f"رسالة العميل: {json.dumps(customer_message, ensure_ascii=False)}\n\n"
            f"[السياق المتاح]\n{context_str}\n\n"
            f"escalated: {escalated}\n\n"
            "الآن اكتب الرد المناسب للعميل فقط (بدون تعليقات إضافية):"
        )
        return self._generate_text(prompt, temperature=0.2)
