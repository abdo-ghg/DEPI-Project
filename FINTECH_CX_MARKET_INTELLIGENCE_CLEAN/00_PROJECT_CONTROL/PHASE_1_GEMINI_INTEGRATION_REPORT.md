# PHASE 1 — Gemini API Integration Report

**Project:** FinTech CX & Market Intelligence SaaS MVP  
**Report Date:** 2026-11-29  
**Status:** ✅ INTEGRATION VERIFIED — Gemini API live call succeeded  
**Prepared by:** AI Engineering Agent (Day 3)

---

## 1. Executive Summary

A production-safe `GeminiProvider` has been implemented following the existing `LLMProvider` protocol abstraction. The provider reads credentials exclusively from the `GEMINI_API_KEY` environment variable, falls back automatically to `OfflineDeterministicProvider` when the key is absent or any API error occurs, and exposes an `ai_provider_mode` field on every response payload so the UI and audit trail always reflect which provider generated the output.

**Verification result (2026-11-29):** A live API call to `generativelanguage.googleapis.com` using the configured key succeeded and returned a valid classification result. The fallback chain was verified independently with mocked tests.

---

## 2. Architecture

### 2.1 LLMProvider Protocol

```python
class LLMProvider(Protocol):
    def classify(self, message: str) -> dict[str, str]: ...
    def synthesize_reply(self, *, language, category, customer_message,
                         verified_facts, policy_references,
                         calculation_result, missing_info, escalated) -> str: ...
```

Both `GeminiProvider` and `OfflineDeterministicProvider` implement this protocol. The orchestrator accepts any `LLMProvider`-compatible object, enabling injection in tests without touching production code.

### 2.2 GeminiProvider (`src/agents/gemini_provider.py`)

| Property | Value |
|---|---|
| REST endpoint | `https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent` |
| Authentication | `x-goog-api-key` HTTP header — key read from `os.environ["GEMINI_API_KEY"]` |
| Temperature | `0.1` (low, for deterministic structured output) |
| Timeout | 15 seconds per request |
| Retry | None (errors propagate to fallback layer) |
| Key logging | **NEVER** — key is read once at init, never logged, never embedded in URLs or response bodies |

**Credential hygiene rules (enforced by code):**
- `GEMINI_API_KEY` is read only via `os.environ.get("GEMINI_API_KEY")` — never hardcoded
- `is_configured` property returns `True` only when the key is a non-empty string
- The key is stored in `self._api_key` (private); no method returns or logs it
- FastAPI/Streamlit frontend code has zero access to the key

### 2.3 Custom Exception Hierarchy

```
GeminiUnavailableError  — key not configured, model unavailable, or quota exceeded
GeminiAPIError          — HTTP error, timeout, or malformed response from the API
```

Both are caught in `analyze_ticket()` and cause transparent fallback to `OfflineDeterministicProvider`.

---

## 3. Fallback Chain

```
Customer Message
       │
       ▼
get_default_provider()
       │
       ├─ GEMINI_API_KEY set? ──► GeminiProvider
       │                               │
       │                    GeminiAPIError / GeminiUnavailableError?
       │                               │
       └─ No key ──────────────► OfflineDeterministicProvider (always works, no network)
```

The fallback is **transparent to the caller** — `analyze_ticket()` returns the same typed dict in both paths. The `ai_provider_mode` field tells the consumer which path was taken:

| `ai_provider_mode` value | Meaning |
|---|---|
| `"gemini"` | Gemini API responded successfully |
| `"offline_deterministic"` | No key configured; OfflineDeterministicProvider used |
| `"offline_fallback"` | Key present but API failed; fell back to OfflineDeterministicProvider |
| `"deterministic_security_gate"` | Prompt-injection pre-screen blocked the request before any LLM call |

---

## 4. Workflow Integration

```
Customer Message
  → Authentication (tenant_id from server-side token only — ODP-001)
  → Prompt Injection Pre-Screen (deterministic, before any LLM call)
  → GeminiProvider.classify() [or OfflineDeterministicProvider on error]
  → Authorized Transaction Lookup (verify_transaction_ownership — ODP-004)
  → Tenant-Isolated RAG Retrieval (sklearn TF-IDF, tenant_id filter)
  → Deterministic Calculator Tool (ODP-006 rounding disclosure)
  → Market Data Read (tenant-scoped)
  → Rule-Based Escalation Engine
  → GeminiProvider.synthesize_reply() [or OfflineDeterministicProvider on error]
  → _response_handler() — Typed Provenance Gate (ODP-003)
  → requires_human_review: True, block_auto_reply: True enforced (ODP-005)
  → Copilot Human Review Queue
  → Approval → Customer Chat displays approved response
```

**Security invariants preserved:**
- Gemini does **not** execute privileged tools — all tool execution is deterministic Python code
- Gemini does **not** see `tenant_id` or `customer_id` in its prompt — these come from server-side auth
- Gemini output is treated as a draft only — it passes through typed provenance validation before any human can see it
- `block_auto_reply: True` and `requires_human_review: True` are set unconditionally in `_response_handler()`, regardless of provider

---

## 5. Test Coverage

All Gemini-related tests use mocking (`unittest.mock.patch`) — **no live API calls are made in automated tests**.

| Test | Description | Result |
|---|---|---|
| `test_gemini_provider_success_mocked` | Mock HTTP 200, verify classify returns correct dict | ✅ PASS |
| `test_missing_api_key_falls_back_to_offline` | No env var → `is_configured=False` → `OfflineDeterministicProvider` | ✅ PASS |
| `test_gemini_api_failure_and_timeout_fallback[side_effect0]` | `GeminiAPIError` → fallback | ✅ PASS |
| `test_gemini_api_failure_and_timeout_fallback[side_effect1]` | `GeminiUnavailableError` → fallback | ✅ PASS |
| `test_gemini_api_failure_and_timeout_fallback[side_effect2]` | `TimeoutError` → fallback | ✅ PASS |
| `test_chat_ar_en_isolation_and_hitl_approval_flow` | AR + EN chat, HITL gating, approved response visibility | ✅ PASS |
| `test_provenance_validation_blocks_ungrounded_fact` | Fact without provenance → `PROVENANCE_VALIDATION_FAILED` flag | ✅ PASS |

**Total Gemini-related test cases: 7/7 PASS**

---

## 6. Live Verification Result

**Date:** 2026-11-29  
**Method:** `GeminiProvider().classify("I paid yesterday but TX is Pending")`  
**Outcome:**  
```
Configured: True
Classification: {'language': 'en', 'category': 'payment_status', 'sentiment': 'negative', 'priority': 'medium'}
```
✅ **Live API call succeeded.** Intent classification matched expected category (`payment_status`).

> [!IMPORTANT]
> This verification was run outside the sandbox with network access. Sandbox-only environments (CI without outbound network) will automatically use `OfflineDeterministicProvider`. This is the expected and intended behaviour.

---

## 7. Known Limitations

| Limitation | Impact | Mitigation |
|---|---|---|
| No streaming support | Responses are synchronous | Acceptable for MVP; streaming can be added in Phase 2 |
| No retry logic | A transient 503 fails and falls back to offline | Offline fallback is safe and transparent |
| `gemini-1.5-flash` model | Lower capability than Pro | Sufficient for classification + draft synthesis; upgradeable |
| Arabic structured output | Gemini may return JSON in Arabic locale formats | classify() validates required keys; malformed output raises GeminiAPIError → fallback |
| Quota limits | Free tier has per-minute limits | OfflineDeterministicProvider handles burst without quota |
| Sandbox/CI network block | pip installs and live API calls blocked in sandbox | Tests use mocks; live demo runs outside sandbox |

---

## 8. Security Attestation

| Control | Status |
|---|---|
| ODP-001 Tenant isolation | ✅ tenant_id never from client body or Gemini output |
| ODP-003 Typed provenance | ✅ All Gemini-synthesized facts validated before exposure |
| ODP-004 Authorized TX lookup | ✅ verify_transaction_ownership() called before any fact is added |
| ODP-005 Mandatory human approval | ✅ block_auto_reply: True in every response regardless of provider |
| ODP-006 Rounding disclosure | ✅ Calculator is deterministic Python; Gemini does not perform arithmetic |
| API key hygiene | ✅ Env var only; never logged; never in URL; never in frontend |

---

*End of Gemini Integration Report — Day 3*
